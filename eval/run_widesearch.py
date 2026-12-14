"""Unified WideSearch frozen benchmark & ablation runner for Web2BigTable.

Replaces separate full / no-skills / no-workboard / no-worker-skills scripts
with a single CLI that enforces frozen read-only skills by default and supports
both proprietary APIs (OpenRouter/OpenAI) and self-hosted open-weight models
via any OpenAI-compatible server (vLLM, SGLang, Ollama).

Examples:
    # Full frozen system (4 repeats for Avg@4 / Max@4)
    python eval/run_widesearch.py --all --n-repeats 4 --output eval/results/ws_full

    # Ablations
    python eval/run_widesearch.py --all --no-skills --output eval/results/ws_no_skills
    python eval/run_widesearch.py --all --no-workboard --output eval/results/ws_no_workboard
    python eval/run_widesearch.py --all --no-worker-skills --output eval/results/ws_no_worker_skills

    # Open-source / open-weights evaluation (e.g. vLLM server on localhost:8000)
    python eval/run_widesearch.py --all --n-repeats 4 \
        --orchestrator-model Qwen/Qwen3-32B --worker-model Qwen/Qwen3-32B \
        --base-url http://localhost:8000/v1 --output eval/results/ws_qwen3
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

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s:%(name)s:%(message)s",
    handlers=[logging.StreamHandler()],
)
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


def load_widesearch_dataset(local_path: str | None = None) -> dict[str, dict[str, Any]]:
    """Load WideSearch from a local JSONL file or HuggingFace (`ByteDance-Seed/WideSearch`)."""
    if local_path:
        ds: dict[str, dict[str, Any]] = {}
        with open(local_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                item = json.loads(line)
                ds[str(item["instance_id"])] = item
        return ds

    from datasets import load_dataset

    hf_ds = load_dataset("ByteDance-Seed/WideSearch")
    return {str(item["instance_id"]): dict(item) for item in hf_ds["full"]}


def load_instance_ids_from_file(file_path: str) -> list[str]:
    ids: list[str] = []
    with open(file_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                ids.append(line)
    return ids


def _snapshot_logs() -> set[str]:
    if not LOGS_DIR.exists():
        return set()
    return {p.name for p in LOGS_DIR.glob("worker-*.jsonl")}


async def run_single_query(
    orchestrator: OrchestratorAgent,
    instance_id: str,
    query: str,
    *,
    repeat_idx: int,
    traj_dir: Path,
    timeout: int,
    max_retries: int,
) -> dict[str, Any]:
    for attempt in range(1, max_retries + 1):
        if WORKBOARD_PATH.exists():
            try:
                WORKBOARD_PATH.unlink()
            except Exception:
                pass
        before_logs = _snapshot_logs()
        t0 = time.perf_counter()
        try:
            res = await asyncio.wait_for(orchestrator.run(query), timeout=timeout)
            elapsed = round(time.perf_counter() - t0, 2)
            after_logs = _snapshot_logs()
            copied: list[str] = []
            for fname in sorted(after_logs - before_logs):
                src = LOGS_DIR / fname
                dst_name = f"{instance_id}__r{repeat_idx}__{fname}"
                if src.exists():
                    shutil.copy2(src, traj_dir / dst_name)
                    copied.append(dst_name)
            return {
                "instance_id": instance_id,
                "repeat": repeat_idx,
                "response": str(res.get("output", "")),
                "elapsed_seconds": elapsed,
                "attempt": attempt,
                "error": None,
                "trajectory_files": copied,
            }
        except Exception as exc:
            elapsed = round(time.perf_counter() - t0, 2)
            logging.warning(
                "[%s r%d] Attempt %d/%d failed after %.1fs: %s",
                instance_id, repeat_idx, attempt, max_retries, elapsed, exc,
            )
            if attempt == max_retries:
                return {
                    "instance_id": instance_id,
                    "repeat": repeat_idx,
                    "response": "",
                    "elapsed_seconds": elapsed,
                    "attempt": attempt,
                    "error": f"{type(exc).__name__}: {exc}",
                    "trajectory_files": [],
                }
            await asyncio.sleep(2)
    raise RuntimeError("unreachable")


async def run_benchmark(args: argparse.Namespace) -> None:
    ds = load_widesearch_dataset(args.dataset)
    if args.instance_id:
        instance_ids = [args.instance_id]
    elif args.instance_ids:
        instance_ids = list(args.instance_ids)
    elif args.instance_file:
        instance_ids = load_instance_ids_from_file(args.instance_file)
    elif args.all:
        instance_ids = sorted(ds.keys())
    elif args.n:
        instance_ids = sorted(ds.keys())[: args.n]
    else:
        instance_ids = sorted(ds.keys())[:1]

    output_dir = Path(args.output)
    pred_dir = output_dir / "predictions"
    traj_root = (output_dir / "trajectories").resolve()
    wb_root = (output_dir / "workboards").resolve()
    pred_dir.mkdir(parents=True, exist_ok=True)
    traj_root.mkdir(parents=True, exist_ok=True)
    wb_root.mkdir(parents=True, exist_ok=True)

    skills_dir = Path(args.skills_dir).resolve() if args.skills_dir else (PROJECT_ROOT / "orchestrator_skills").resolve()
    frozen_worker = not args.allow_worker_evolution

    jobs: list[tuple[int, str]] = [
        (r_idx, iid)
        for r_idx in range(args.n_repeats)
        for iid in instance_ids
        if iid in ds
    ]
    sem = asyncio.Semaphore(max(1, args.concurrency))
    all_records: list[dict[str, Any] | None] = [None] * len(jobs)
    total_start = time.perf_counter()

    async def _run_job(j_idx: int, r_idx: int, iid: str) -> None:
        suffix = f"__r{r_idx}" if args.n_repeats > 1 else ""
        out_file = pred_dir / f"{iid}{suffix}.json"
        if out_file.exists() and not args.overwrite:
            logging.info("[%d/%d] Skipping cached %s (r%d)", j_idx + 1, len(jobs), iid, r_idx)
            all_records[j_idx] = json.loads(out_file.read_text(encoding="utf-8"))
            return

        async with sem:
            tag = f"{iid}__r{r_idx}"
            task_wb = (wb_root / f"{tag}.workboard.md").resolve()
            task_traj = (traj_root / tag).resolve()
            task_traj.mkdir(parents=True, exist_ok=True)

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
            logging.info("[%d/%d] Running %s (r%d, concurrency=%d)...", j_idx + 1, len(jobs), iid, r_idx, args.concurrency)
            await orchestrator.start()
            rec: dict[str, Any] | None = None
            try:
                for attempt in range(1, args.max_retries + 1):
                    if task_wb.exists():
                        try:
                            task_wb.unlink()
                        except Exception:
                            pass
                    t0 = time.perf_counter()
                    try:
                        res = await asyncio.wait_for(orchestrator.run(ds[iid]["query"]), timeout=args.timeout)
                        elapsed = round(time.perf_counter() - t0, 2)
                        trajs = [str(p.relative_to(traj_root)) for p in sorted(task_traj.glob("worker-*.jsonl"))]
                        rec = {
                            "instance_id": iid,
                            "repeat": r_idx,
                            "response": str(res.get("output", "")),
                            "elapsed_seconds": elapsed,
                            "attempt": attempt,
                            "error": None,
                            "trajectory_files": trajs,
                        }
                        break
                    except Exception as exc:
                        elapsed = round(time.perf_counter() - t0, 2)
                        logging.warning("[%s r%d] Attempt %d/%d failed: %s", iid, r_idx, attempt, args.max_retries, exc)
                        if attempt == args.max_retries:
                            rec = {
                                "instance_id": iid,
                                "repeat": r_idx,
                                "response": recover_output_from_workboard(task_wb),
                                "elapsed_seconds": elapsed,
                                "attempt": attempt,
                                "error": f"{type(exc).__name__}: {exc}",
                                "trajectory_files": [str(p.relative_to(traj_root)) for p in sorted(task_traj.glob("worker-*.jsonl"))],
                            }
                        else:
                            await asyncio.sleep(2)
            finally:
                await orchestrator.close()

            assert rec is not None
            out_file.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
            all_records[j_idx] = rec

    await asyncio.gather(*(_run_job(i, r_idx, iid) for i, (r_idx, iid) in enumerate(jobs)))
    final_records = [r for r in all_records if r is not None]

    with open(output_dir / "predictions.jsonl", "w", encoding="utf-8") as f:
        for rec in final_records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    if args.n_repeats > 1:
        for r_idx in range(args.n_repeats):
            with open(output_dir / f"predictions_run{r_idx}.jsonl", "w", encoding="utf-8") as f:
                for rec in final_records:
                    if rec.get("repeat") == r_idx:
                        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    manifest = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "benchmark": "WideSearch",
        "orchestrator_model": args.orchestrator_model,
        "worker_model": args.worker_model,
        "orchestrator_base_url": args.orchestrator_base_url or args.base_url,
        "worker_base_url": args.worker_base_url or args.base_url,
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
        "total_elapsed_seconds": round(time.perf_counter() - total_start, 2),
        "record_count": len(final_records),
    }
    (output_dir / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"WideSearch run complete: {len(final_records)} records saved to {output_dir}")

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Run WideSearch benchmark with Web2BigTable")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--instance_id", type=str)
    group.add_argument("--instance_ids", nargs="+")
    group.add_argument("--instance_file", type=str)
    group.add_argument("--all", action="store_true")
    group.add_argument("-n", type=int, default=None)

    p.add_argument("--dataset", type=str, default=None, help="Optional local JSONL path (defaults to HF ByteDance-Seed/WideSearch)")
    p.add_argument("--output", type=str, default=str(PROJECT_ROOT / "eval" / "results" / "widesearch"))
    p.add_argument("--n-repeats", type=int, default=1)
    p.add_argument("--overwrite", action="store_true")

    p.add_argument("--orchestrator-model", type=str, default=DEFAULT_ORCHESTRATOR_MODEL)
    p.add_argument("--worker-model", type=str, default=DEFAULT_WORKER_MODEL)
    p.add_argument("--base-url", type=str, default=None, help="Shared OpenAI-compatible base URL (for open-weights or OpenRouter)")
    p.add_argument("--orchestrator-base-url", type=str, default=None)
    p.add_argument("--worker-base-url", type=str, default=None)
    p.add_argument("--api-key", type=str, default=None)
    p.add_argument("--max-workers", type=int, default=10)
    p.add_argument("--concurrency", type=int, default=4, help="Concurrent queries with isolated workboards/logs")
    p.add_argument("--timeout", type=int, default=900)
    p.add_argument("--max-retries", type=int, default=2)

    p.add_argument("--skills-dir", type=str, default=None, help="Path to frozen orchestrator_skills directory")
    p.add_argument("--no-skills", action="store_true", help="Ablation: disable learned orchestrator skills")
    p.add_argument("--no-workboard", action="store_true", help="Ablation: disable shared workboard coordination")
    p.add_argument("--no-worker-skills", action="store_true", help="Ablation: disable worker skill library/routing")
    p.add_argument("--allow-worker-evolution", action="store_true", help="Disable FROZEN_WORKER_SKILLS read-only lock (not for standard eval)")
    return p


if __name__ == "__main__":
    asyncio.run(run_benchmark(build_parser().parse_args()))
