"""Generic frozen benchmark runner for DeepWideSearch, GISA, or custom JSONL datasets.

Examples:
    # DeepWideSearch zero-shot transfer
    python eval/run_generic_benchmark.py \
        --benchmark-name DeepWideSearch \
        --dataset /path/to/deepwidesearch.jsonl \
        --id-field instance_id --query-field query \
        --n-repeats 4 --output eval/results/deepwidesearch

    # GISA zero-shot cross-benchmark generalization
    python eval/run_generic_benchmark.py \
        --benchmark-name GISA \
        --dataset /path/to/gisa.jsonl \
        --id-field id --query-field question \
        --n-repeats 4 --output eval/results/gisa
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "Memento-S"))

from dotenv import load_dotenv

load_dotenv(PROJECT_ROOT / ".env")

logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")
for noisy in ("httpx", "httpcore", "openai"):
    logging.getLogger(noisy).setLevel(logging.WARNING)

from orchestrator.llm_config import (
    DEFAULT_ORCHESTRATOR_MODEL,
    DEFAULT_WORKER_MODEL,
    build_chat_model,
    build_worker_env,
)
from orchestrator.orchestrator_agent import OrchestratorAgent
from training.utils import LOGS_DIR, recover_output_from_workboard, snapshot_skills_dir

WORKBOARD_PATH = PROJECT_ROOT / "Memento-S" / "workspace" / ".workboard.md"


def load_records(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".jsonl":
        return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, list) else data.get("data", [])


def _snapshot_logs() -> set[str]:
    if not LOGS_DIR.exists():
        return set()
    return {p.name for p in LOGS_DIR.glob("worker-*.jsonl")}


async def run_generic(args: argparse.Namespace) -> None:
    items = load_records(args.dataset)
    if args.n:
        items = items[: args.n]

    output_dir = Path(args.output)
    pred_dir = output_dir / "predictions"
    traj_root = (output_dir / "trajectories").resolve()
    wb_root = (output_dir / "workboards").resolve()
    pred_dir.mkdir(parents=True, exist_ok=True)
    traj_root.mkdir(parents=True, exist_ok=True)
    wb_root.mkdir(parents=True, exist_ok=True)

    skills_dir = Path(args.skills_dir).resolve() if args.skills_dir else (PROJECT_ROOT / "orchestrator_skills").resolve()
    frozen_worker = not args.allow_worker_evolution

    jobs = [(r_idx, idx, item) for r_idx in range(args.n_repeats) for idx, item in enumerate(items, start=1)]
    sem = asyncio.Semaphore(max(1, args.concurrency))
    results: list[dict[str, Any] | None] = [None] * len(jobs)
    t_start = time.perf_counter()

    async def _run_job(j_idx: int, r_idx: int, idx: int, item: dict[str, Any]) -> None:
        iid = str(item.get(args.id_field, f"item_{idx}"))
        query = str(item.get(args.query_field, ""))
        suffix = f"__r{r_idx}" if args.n_repeats > 1 else ""
        out_file = pred_dir / f"{iid}{suffix}.json"
        if out_file.exists() and not args.overwrite:
            results[j_idx] = json.loads(out_file.read_text(encoding="utf-8"))
            return

        async with sem:
            tag = f"{iid}__r{r_idx}"
            task_wb = (wb_root / f"{tag}.workboard.md").resolve()
            task_traj = (traj_root / tag).resolve()
            task_traj.mkdir(parents=True, exist_ok=True)
            if task_wb.exists():
                try:
                    task_wb.unlink()
                except Exception:
                    pass

            model = build_chat_model(
                role="orchestrator",
                model=args.orchestrator_model,
                api_key=args.api_key,
                base_url=args.orchestrator_base_url or args.base_url,
                temperature=0.0,
            )
            env = build_worker_env(
                worker_model=args.worker_model,
                worker_api_key=args.api_key,
                worker_base_url=args.worker_base_url or args.base_url,
                max_workers=args.max_workers,
                disable_worker_skills=args.no_worker_skills,
                frozen_worker_skills=frozen_worker,
                disable_workboard=args.no_workboard,
                skills_dir=str(skills_dir),
                workboard_path=str(task_wb),
                logs_dir=str(task_traj),
            )
            orchestrator = OrchestratorAgent(
                model=model,
                env=env,
                no_skills=args.no_skills,
                no_workboard=args.no_workboard,
                skills_dir=str(skills_dir),
            )
            t0 = time.perf_counter()
            err = None
            resp = ""
            await orchestrator.start()
            try:
                res = await asyncio.wait_for(orchestrator.run(query), timeout=args.timeout)
                resp = str(res.get("output", ""))
            except Exception as exc:
                err = f"{type(exc).__name__}: {exc}"
            finally:
                await orchestrator.close()
            elapsed = round(time.perf_counter() - t0, 2)

            trajs = [str(p.relative_to(traj_root)) for p in sorted(task_traj.glob("worker-*.jsonl"))]
            rec = {
                "instance_id": iid,
                "repeat": r_idx,
                "response": resp,
                "elapsed_seconds": elapsed,
                "error": err,
                "trajectory_files": trajs,
            }
            out_file.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
            results[j_idx] = rec
            logging.info("[%s r%d %d/%d] %s elapsed=%.1fs err=%s", args.benchmark_name, r_idx, idx, len(items), iid, elapsed, err)

    await asyncio.gather(*(_run_job(j, r, i, it) for j, (r, i, it) in enumerate(jobs)))
    final_res = [r for r in results if r is not None]

    with open(output_dir / "predictions.jsonl", "w", encoding="utf-8") as f:
        for rec in final_res:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    manifest = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "benchmark": args.benchmark_name,
        "dataset": str(args.dataset),
        "orchestrator_model": args.orchestrator_model,
        "worker_model": args.worker_model,
        "max_workers": args.max_workers,
        "concurrency": args.concurrency,
        "n_repeats": args.n_repeats,
        "ablations": {
            "no_skills": args.no_skills,
            "no_workboard": args.no_workboard,
            "no_worker_skills": args.no_worker_skills,
            "frozen_worker_skills": frozen_worker,
        },
        "skills_dir": str(skills_dir),
        "skills_manifest": snapshot_skills_dir(skills_dir) if not args.no_skills else {},
        "total_elapsed_seconds": round(time.perf_counter() - t_start, 2),
        "record_count": len(final_res),
    }
    (output_dir / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"{args.benchmark_name} run complete: {len(final_res)} records -> {output_dir}")

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Generic frozen benchmark runner (DeepWideSearch / GISA / custom)")
    p.add_argument("--benchmark-name", type=str, default="GenericBenchmark")
    p.add_argument("--dataset", type=Path, required=True)
    p.add_argument("--id-field", type=str, default="instance_id")
    p.add_argument("--query-field", type=str, default="query")
    p.add_argument("-n", type=int, default=None)
    p.add_argument("--n-repeats", type=int, default=1)
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--output", type=str, required=True)

    p.add_argument("--orchestrator-model", type=str, default=DEFAULT_ORCHESTRATOR_MODEL)
    p.add_argument("--worker-model", type=str, default=DEFAULT_WORKER_MODEL)
    p.add_argument("--base-url", type=str, default=None)
    p.add_argument("--orchestrator-base-url", type=str, default=None)
    p.add_argument("--worker-base-url", type=str, default=None)
    p.add_argument("--api-key", type=str, default=None)
    p.add_argument("--max-workers", type=int, default=10)
    p.add_argument("--concurrency", type=int, default=4, help="Concurrent queries with isolated workboards/logs")
    p.add_argument("--timeout", type=int, default=900)

    p.add_argument("--skills-dir", type=str, default=None)
    p.add_argument("--no-skills", action="store_true")
    p.add_argument("--no-workboard", action="store_true")
    p.add_argument("--no-worker-skills", action="store_true")
    p.add_argument("--allow-worker-evolution", action="store_true")
    return p


if __name__ == "__main__":
    asyncio.run(run_generic(build_parser().parse_args()))
