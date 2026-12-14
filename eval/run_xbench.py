"""Run XBench-DeepSearch frozen evaluation & ablations with Web2BigTable.

Supports official encrypted CSV (with `canary` column), decoded JSON, or JSONL,
with zero hardcoded personal paths, full ablation switches, frozen worker skills
by default, and open-source OpenAI-compatible model endpoints.

Example:
    python eval/run_xbench.py --dataset /path/to/DeepSearch-2510.csv \
        --n-repeats 4 --max-workers 5 --output eval/results/xbench_full
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import csv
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
from training.utils import LOGS_DIR, recover_output_from_workboard, score_deep_prediction, snapshot_skills_dir

WORKBOARD_PATH = PROJECT_ROOT / "Memento-S" / "workspace" / ".workboard.md"


def _xor_decrypt(data: bytes, key: str) -> bytes:
    kb = key.encode("utf-8")
    return bytes(data[i] ^ kb[i % len(kb)] for i in range(len(data)))


def load_xbench_questions(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".csv":
        rows: list[dict[str, Any]] = []
        with open(path, encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                canary = r.get("canary", "")
                if canary:
                    prompt = _xor_decrypt(base64.b64decode(r["prompt"]), canary).decode("utf-8")
                    answer = _xor_decrypt(base64.b64decode(r["answer"]), canary).decode("utf-8")
                else:
                    prompt = r["prompt"]
                    answer = r["answer"]
                rows.append({"id": str(r["id"]), "prompt": prompt, "answer": answer})
        return rows
    if path.suffix.lower() == ".jsonl":
        return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, list) else data.get("questions", [])


def _snapshot_logs() -> set[str]:
    if not LOGS_DIR.exists():
        return set()
    return {p.name for p in LOGS_DIR.glob("worker-*.jsonl")}


async def run_xbench(args: argparse.Namespace) -> None:
    questions = load_xbench_questions(args.dataset)
    if args.n:
        questions = questions[: args.n]

    output_dir = Path(args.output)
    pred_dir = output_dir / "predictions"
    traj_root = (output_dir / "trajectories").resolve()
    wb_root = (output_dir / "workboards").resolve()
    pred_dir.mkdir(parents=True, exist_ok=True)
    traj_root.mkdir(parents=True, exist_ok=True)
    wb_root.mkdir(parents=True, exist_ok=True)

    skills_dir = Path(args.skills_dir).resolve() if args.skills_dir else (PROJECT_ROOT / "orchestrator_skills").resolve()
    frozen_worker = not args.allow_worker_evolution

    sem = asyncio.Semaphore(max(1, args.concurrency))
    per_query_records: list[dict[str, Any] | None] = [None] * len(questions)
    t_total = time.perf_counter()

    async def _run_question(idx: int, q: dict[str, Any]) -> None:
        qid = str(q["id"])
        cache_file = pred_dir / f"xb_{qid}.json"
        if cache_file.exists():
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if not cached.get("error") and any(str(x).strip() for x in (cached.get("outputs") or [])):
                per_query_records[idx - 1] = cached
                return

        async with sem:
            prompt = str(q.get("prompt") or q.get("question", ""))
            gold = str(q.get("answer", ""))
            repeat_scores: list[float] = []
            repeat_outputs: list[str] = []
            q_trajs: list[str] = []

            for r in range(args.n_repeats):
                tag = f"xb_{qid}__r{r}"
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
                out = ""
                await orchestrator.start()
                try:
                    res = await asyncio.wait_for(orchestrator.run(prompt), timeout=args.timeout)
                    out = str(res.get("output", ""))
                except Exception as exc:
                    err = f"{type(exc).__name__}: {exc}"
                    recovered = recover_output_from_workboard(task_wb)
                    if recovered:
                        out = recovered
                        err = f"{err} (recovered {len(recovered)} chars from workboard)"
                finally:
                    await orchestrator.close()
                elapsed = round(time.perf_counter() - t0, 2)

                q_trajs.extend(str(p.relative_to(traj_root)) for p in sorted(task_traj.glob("worker-*.jsonl")))
                grade = score_deep_prediction(
                    prompt,
                    out,
                    gold,
                    use_llm_judge=not args.skip_llm_judge,
                    judge_model=args.judge_model,
                    judge_base_url=args.judge_base_url or args.base_url,
                    judge_api_key=(
                        args.judge_api_key
                        or (os.getenv("OPENROUTER_API_KEY") if (args.judge_base_url and "openrouter.ai" in args.judge_base_url) else args.api_key)
                    ),
                )
                repeat_scores.append(float(grade["score"]))
                repeat_outputs.append(out)
                logging.info("[%d/%d] qid=%s r=%d score=%.1f elapsed=%.1fs err=%s", idx, len(questions), qid, r, grade["score"], elapsed, err)

            avg_s = sum(repeat_scores) / len(repeat_scores) if repeat_scores else 0.0
            rec = {
                "id": qid,
                "avg_score": round(avg_s, 4),
                "pass_at_k": 1.0 if any(s > 0.5 for s in repeat_scores) else 0.0,
                "repeat_scores": repeat_scores,
                "outputs": repeat_outputs,
                "trajectory_files": q_trajs,
                "error": err,
            }
            if any(str(x).strip() for x in repeat_outputs) and (not err or "recovered" in str(err)):
                cache_file.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
            per_query_records[idx - 1] = rec

    await asyncio.gather(*(_run_question(i, q) for i, q in enumerate(questions, start=1)))
    final_recs = [r for r in per_query_records if r is not None]
    overall_avg = sum(r["avg_score"] for r in final_recs) / len(final_recs) if final_recs else 0.0

    with open(output_dir / "results.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "avg_score", "pass_at_k", "repeat_scores"])
        w.writeheader()
        for r in final_recs:
            w.writerow({
                "id": r["id"],
                "avg_score": r["avg_score"],
                "pass_at_k": r["pass_at_k"],
                "repeat_scores": json.dumps(r["repeat_scores"]),
            })

    (output_dir / "per_query_scores.json").write_text(
        json.dumps({"overall_avg": round(overall_avg, 6), "per_query": final_recs}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    manifest = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "benchmark": "XBench-DeepSearch",
        "dataset": str(args.dataset),
        "orchestrator_model": args.orchestrator_model,
        "worker_model": args.worker_model,
        "judge_model": args.judge_model,
        "max_workers": args.max_workers,
        "concurrency": args.concurrency,
        "n_repeats": args.n_repeats,
        "overall_avg_score": round(overall_avg, 6),
        "ablations": {
            "no_skills": args.no_skills,
            "no_workboard": args.no_workboard,
            "no_worker_skills": args.no_worker_skills,
            "frozen_worker_skills": frozen_worker,
        },
        "skills_dir": str(skills_dir),
        "skills_manifest": snapshot_skills_dir(skills_dir) if not args.no_skills else {},
        "total_elapsed_seconds": round(time.perf_counter() - t_total, 2),
    }
    (output_dir / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"XBench run complete: overall_avg={overall_avg:.4f} ({len(final_recs)} questions) -> {output_dir}")

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Run XBench-DeepSearch with Web2BigTable")
    p.add_argument("--dataset", type=Path, required=True, help="Path to DeepSearch-2510.csv or decoded JSON/JSONL")
    p.add_argument("-n", type=int, default=None, help="Run first N questions")
    p.add_argument("--n-repeats", type=int, default=4)
    p.add_argument("--output", type=str, default=str(PROJECT_ROOT / "eval" / "results" / "xbench"))

    p.add_argument("--orchestrator-model", type=str, default=DEFAULT_ORCHESTRATOR_MODEL)
    p.add_argument("--worker-model", type=str, default=DEFAULT_WORKER_MODEL)
    p.add_argument("--judge-model", type=str, default="google/gemini-3-flash-preview")
    p.add_argument("--base-url", type=str, default=None)
    p.add_argument("--orchestrator-base-url", type=str, default=None)
    p.add_argument("--worker-base-url", type=str, default=None)
    p.add_argument("--judge-base-url", type=str, default=None)
    p.add_argument("--api-key", type=str, default=None)
    p.add_argument("--judge-api-key", type=str, default=None)
    p.add_argument("--max-workers", type=int, default=10)
    p.add_argument("--concurrency", type=int, default=4, help="Concurrent questions with isolated workboards/logs")
    p.add_argument("--timeout", type=int, default=600)
    p.add_argument("--skip-llm-judge", action="store_true")

    p.add_argument("--skills-dir", type=str, default=None)
    p.add_argument("--no-skills", action="store_true")
    p.add_argument("--no-workboard", action="store_true")
    p.add_argument("--no-worker-skills", action="store_true")
    p.add_argument("--allow-worker-evolution", action="store_true")
    return p


if __name__ == "__main__":
    asyncio.run(run_xbench(build_parser().parse_args()))
