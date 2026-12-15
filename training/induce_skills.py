"""Unified, reproducible offline skill-induction pipeline (Run -> Verify -> Reflect).

Strictly consumes the frozen revision induction datasets under `data/revision/`:
  - `data/revision/wideseek_r1_external20.jsonl` (20 breadth-oriented tasks)
  - `data/revision/xbench_adapted20.jsonl`      (20 depth-oriented tasks)

Produces:
  - Unified orchestrator skill bank (`orchestrator_skills/decompose-*/SKILL.md`
    and `orchestrator_skills/task-router/SKILL.md`, or a custom `--skills-dir`)
  - Complete verifiable provenance artifacts under `--output-dir`:
      * `predictions/`              (per-task raw outputs + scores)
      * `trajectories/`             (copied worker-*.jsonl traces)
      * `verify_report.json`        (per-task verification & error digest)
      * `reflection_clusters.json`  (structural decomposition clusters)
      * `induction_manifest.json`   (input SHA256s, episode order, output SKILL.md SHA256s,
                                     worker skill usage stats, exact CLI args)

Usage:
    # Full 40-task (20 wide + 20 deep) reproducible offline induction into an isolated dir
    python training/induce_skills.py \\
        --skills-dir training/artifacts/repro_40/orchestrator_skills \\
        --output-dir training/artifacts/repro_40

    # Scaling ablation (e.g., 5+5 = 10 tasks, seed 0)
    python training/induce_skills.py --wide-limit 5 --deep-limit 5 --seed 0 \\
        --skills-dir training/artifacts/scale10_s0/orchestrator_skills \\
        --output-dir training/artifacts/scale10_s0

    # Zero-shot XBench ablation (wide-only induction: 20 wide + 0 deep)
    python training/induce_skills.py --wide-limit 20 --deep-limit 0 \\
        --skills-dir training/artifacts/wide_only20/orchestrator_skills \\
        --output-dir training/artifacts/wide_only20

    # Open-source / open-weights model induction (via vLLM / SGLang OpenAI-compatible server)
    python training/induce_skills.py \\
        --orchestrator-model Qwen/Qwen3-32B --worker-model Qwen/Qwen3-32B \\
        --reflect-model Qwen/Qwen3-32B --base-url http://localhost:8000/v1 \\
        --skills-dir training/artifacts/qwen3_skills --output-dir training/artifacts/qwen3_run
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import re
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

from orchestrator.llm_config import (
    DEFAULT_ORCHESTRATOR_MODEL,
    DEFAULT_WORKER_MODEL,
    build_chat_model,
    build_worker_env,
)
from orchestrator.orchestrator_agent import OrchestratorAgent
from training.utils import (
    DEFAULT_DEEP_DATA,
    DEFAULT_WIDE_DATA,
    LOGS_DIR,
    call_llm,
    load_deep_induction_tasks,
    load_wide_induction_tasks,
    recover_output_from_workboard,
    score_deep_prediction,
    score_table_prediction,
    sha256_file,
    snapshot_skills_dir,
    summarize_trajectories_locally,
)

WORKBOARD_PATH = PROJECT_ROOT / "Memento-S" / "workspace" / ".workboard.md"


def _snapshot_logs() -> set[str]:
    if not LOGS_DIR.exists():
        return set()
    return {p.name for p in LOGS_DIR.glob("worker-*.jsonl")}


def _clean_skill_markdown(raw: str, skill_name: str) -> str:
    match = re.search(r"```(?:markdown|md)?\s*\n(---.*?)```", raw, re.DOTALL)
    if match:
        return match.group(1).strip() + "\n"
    if raw.strip().startswith("---"):
        return raw.strip() + "\n"
    return f"---\nname: {skill_name}\ndescription: Induced orchestrator decomposition skill.\n---\n\n{raw.strip()}\n"


def _parse_json_response(raw: str) -> Any:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*\n", "", text)
        text = re.sub(r"\n```\s*$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\[.*\]", text, re.DOTALL)
        if m:
            return json.loads(m.group(0))
        raise


# ---------------------------------------------------------------------------
# Stage 1 + 2: Run & Verify
# ---------------------------------------------------------------------------

async def run_and_verify_tasks(
    tasks: list[dict[str, Any]],
    *,
    output_dir: Path,
    skills_dir: Path,
    orchestrator_model: str,
    worker_model: str,
    orchestrator_base_url: str | None,
    worker_base_url: str | None,
    api_key: str | None,
    max_workers: int,
    timeout: int,
    no_skills_during_run: bool,
    use_llm_judge: bool,
    judge_model: str | None,
    judge_base_url: str | None,
    concurrency: int = 1,
) -> list[dict[str, Any]]:
    pred_dir = output_dir / "predictions"
    traj_root = (output_dir / "trajectories").resolve()
    wb_root = (output_dir / "workboards").resolve()
    pred_dir.mkdir(parents=True, exist_ok=True)
    traj_root.mkdir(parents=True, exist_ok=True)
    wb_root.mkdir(parents=True, exist_ok=True)

    sem = asyncio.Semaphore(max(1, concurrency))
    results: list[dict[str, Any] | None] = [None] * len(tasks)

    async def _run_one(idx: int, task: dict[str, Any]) -> None:
        tid = task["task_id"]
        pred_file = pred_dir / f"{tid}.json"
        if pred_file.exists():
            print(f"[{idx}/{len(tasks)}] Resuming cached record for {tid}")
            results[idx - 1] = json.loads(pred_file.read_text(encoding="utf-8"))
            return

        async with sem:
            task_wb = (wb_root / f"{tid}.workboard.md").resolve()
            task_traj_dir = (traj_root / tid).resolve()
            task_traj_dir.mkdir(parents=True, exist_ok=True)
            if task_wb.exists():
                try:
                    task_wb.unlink()
                except Exception:
                    pass

            model = build_chat_model(
                role="orchestrator",
                model=orchestrator_model,
                api_key=api_key,
                base_url=orchestrator_base_url,
                temperature=0.0,
            )
            env = build_worker_env(
                worker_model=worker_model,
                worker_api_key=api_key,
                worker_base_url=worker_base_url,
                max_workers=max_workers,
                frozen_worker_skills=False,  # Offline induction allows worker skill evolution
                skills_dir=str(skills_dir),
                workboard_path=str(task_wb),
                logs_dir=str(task_traj_dir),
            )
            orchestrator = OrchestratorAgent(
                model=model,
                env=env,
                no_skills=no_skills_during_run,
                skills_dir=str(skills_dir),
            )

            print(f"[{idx}/{len(tasks)}] Running ({task['task_type']}) {tid} (concurrency={concurrency})...")
            t0 = time.perf_counter()
            error_msg = None
            raw_output = ""
            await orchestrator.start()
            try:
                res = await asyncio.wait_for(orchestrator.run(task["query"]), timeout=timeout)
                raw_output = str(res.get("output", ""))
            except asyncio.TimeoutError:
                recovered = recover_output_from_workboard(task_wb)
                if recovered:
                    raw_output = recovered
                    error_msg = f"timeout after {timeout}s (recovered {len(recovered)} chars from workboard)"
                else:
                    error_msg = f"timeout after {timeout}s"
            except Exception as exc:
                error_msg = f"{type(exc).__name__}: {exc}"
            finally:
                await orchestrator.close()
            elapsed = round(time.perf_counter() - t0, 2)

            traj_paths = sorted(task_traj_dir.glob("worker-*.jsonl"))
            traj_summary = summarize_trajectories_locally(traj_paths)

            if task["task_type"] == "wide":
                score = score_table_prediction(
                    raw_output,
                    task["gold_answer"],
                    unique_columns=task.get("unique_columns"),
                )
                utility = score["item_f1"]
            else:
                score = score_deep_prediction(
                    task["query"],
                    raw_output,
                    task["gold_answer"],
                    use_llm_judge=use_llm_judge,
                    judge_model=judge_model,
                    judge_base_url=judge_base_url,
                    judge_api_key=api_key,
                )
                utility = score["score"]

            rec = {
                "episode_index": idx - 1,
                "task_id": tid,
                "task_type": task["task_type"],
                "source_file": task["source_file"],
                "query_preview": task["query"][:400],
                "elapsed_seconds": elapsed,
                "error": error_msg,
                "utility": utility,
                "verification": score,
                "trajectory_files": [str(p.relative_to(traj_root)) for p in traj_paths],
                "trajectory_summary": traj_summary,
                "output": raw_output,
            }
            pred_file.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
            results[idx - 1] = rec
            print(f"    -> [{tid}] utility={utility:.4f}, workers={traj_summary['worker_count']}, elapsed={elapsed}s")

    await asyncio.gather(*(_run_one(i, t) for i, t in enumerate(tasks, start=1)))
    return [r for r in results if r is not None]

# ---------------------------------------------------------------------------
# Stage 3: Reflect & Synthesize Unified Orchestrator Skill Bank
# ---------------------------------------------------------------------------

def _compact_str(val: Any, max_chars: int = 300) -> str:
    s = str(val or "")
    s = re.sub(r"<think>.*?</think>", "", s, flags=re.DOTALL)
    if "<think>" in s:
        s = s.split("<think>", 1)[0]
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > max_chars:
        return s[:max_chars] + "... [truncated]"
    return s


def _compact_verification(ver: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in (ver or {}).items():
        if k in {"missing_keys_sample", "mapped_columns"}:
            continue
        if isinstance(v, str):
            out[k] = _compact_str(v, max_chars=240)
        else:
            out[k] = v
    return out


def cluster_and_synthesize_skills(
    records: list[dict[str, Any]],
    *,
    skills_dir: Path,
    reflect_model: str | None,
    reflect_base_url: str | None,
    api_key: str | None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Cluster verified trajectories by decomposition pattern and write SKILL.md files."""
    skills_dir.mkdir(parents=True, exist_ok=True)

    # Preserve workboard skill if present in repo root
    default_wb = PROJECT_ROOT / "orchestrator_skills" / "workboard" / "SKILL.md"
    target_wb = skills_dir / "workboard" / "SKILL.md"
    if default_wb.exists() and not target_wb.exists():
        target_wb.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(default_wb, target_wb)

    wide_recs = [r for r in records if r["task_type"] == "wide"]
    deep_recs = [r for r in records if r["task_type"] == "deep"]

    all_clusters: list[dict[str, Any]] = []
    written_files: list[str] = []

    for regime, subset in [("wide", wide_recs), ("deep", deep_recs)]:
        if not subset:
            continue
        summaries = [
            {
                "task_id": r["task_id"],
                "query_preview": _compact_str(r["query_preview"], max_chars=280),
                "utility": r["utility"],
                "verification": _compact_verification(r["verification"]),
                "worker_count": r["trajectory_summary"]["worker_count"],
                "error": _compact_str(r["error"], max_chars=240) if r["error"] else None,
            }
            for r in subset
        ]

        n_groups = "4-8" if regime == "wide" else "3-4"
        cluster_prompt = f"""You are an AI systems engineer designing generalizable task-decomposition skills for a bi-level multi-agent web search system.

Regime: {regime.upper()} ({'breadth-oriented structured table extraction' if regime == 'wide' else 'depth-oriented multi-hop reasoning'})

Analyze these {len(summaries)} offline training episodes and cluster them into {n_groups} groups strictly by STRUCTURAL DECOMPOSITION PATTERN (NOT by domain/topic).

Episodes:
{json.dumps(summaries, indent=2, ensure_ascii=False)}

STRICT ANTI-OVERFITTING RULES:
- Use ONLY abstract structural placeholders (e.g., [Entity], [TimeRange], [Attribute], [Constraint]).
- NEVER copy specific proper nouns, named entities, or verbatim questions from the episodes into cluster names or descriptions.
- Every task_id must belong to exactly one cluster.
- Each `type_name` must be lowercase kebab-case (max 32 chars).

Return ONLY a valid JSON array (no markdown fences):
[
  {{
    "regime": "{regime}",
    "type_name": "split-by-time-period",
    "description": "When and why to use this structural decomposition pattern...",
    "task_ids": ["..."],
    "decomposition_pattern": "Abstract rule for partitioning subtasks across workers..."
  }}
]"""
        raw_clusters = call_llm(
            cluster_prompt,
            role="reflect",
            model=reflect_model,
            base_url=reflect_base_url,
            api_key=api_key,
            max_tokens=8192,
        )
        clusters = _parse_json_response(raw_clusters)
        for c in clusters:
            c["regime"] = regime
            all_clusters.append(c)

            c_recs = [r for r in subset if r["task_id"] in set(c.get("task_ids", []))]
            error_digest = [
                {
                    "task_id": r["task_id"],
                    "utility": r["utility"],
                    "verification": _compact_verification(r["verification"]),
                    "worker_count": r["trajectory_summary"]["worker_count"],
                    "timeout_events": r["trajectory_summary"]["timeout_events"],
                    "error": _compact_str(r["error"], max_chars=240) if r["error"] else None,
                }
                for r in c_recs
            ]

            skill_name = f"decompose-{c['type_name']}"
            skill_prompt = f"""Synthesize a concise, generalizable orchestrator decomposition skill (`{skill_name}`) from the following offline Run-Verify-Reflect error digest.

Cluster metadata:
{json.dumps(c, indent=2, ensure_ascii=False)}

Verified episode outcomes:
{json.dumps(error_digest, indent=2, ensure_ascii=False)}

STRICT ANTI-OVERFITTING RULES:
- Use ONLY generic structural placeholders (e.g., [Entity], [Category], [TimeWindow], [Hop_1]).
- Do NOT mention any specific company, person, benchmark name, task ID, or verbatim training prompt.

Output ONLY the Markdown file starting with YAML frontmatter (no surrounding code fences):
---
name: {skill_name}
description: <one-line description of when to apply this decomposition strategy>
---

## When to Use
...

## Decomposition Template
...

## Worker Assignment Rules
...

## Verification & Anti-Patterns
..."""
            raw_skill = call_llm(
                skill_prompt,
                role="reflect",
                model=reflect_model,
                base_url=reflect_base_url,
                api_key=api_key,
                max_tokens=8192,
            )
            skill_md = _clean_skill_markdown(raw_skill, skill_name)
            skill_path = skills_dir / skill_name / "SKILL.md"
            skill_path.parent.mkdir(parents=True, exist_ok=True)
            skill_path.write_text(skill_md, encoding="utf-8")
            written_files.append(str(skill_path))
            print(f"  Generated {skill_path}")

    # Generate unified task-router skill covering all induced clusters
    router_prompt = f"""Generate the unified `task-router` SKILL.md that routes unseen user queries to the appropriate `decompose-<type_name>` skill.

Induced skill clusters:
{json.dumps(all_clusters, indent=2, ensure_ascii=False)}

STRICT ANTI-OVERFITTING & FORMATTING RULES:
- Use ONLY synthetic generic structural examples (NEVER quote real benchmark or training questions).
- Check depth-oriented (short-answer) patterns first, then breadth-oriented (table/list) patterns.
- For EVERY single cluster listed above, you MUST include the exact line `**Load skill:** `decompose-<type_name>`` using the verbatim `type_name` from the JSON above.
- Include a clear Default Fallback section referencing exact `decompose-<type_name>` skill names.

Output ONLY the Markdown file starting with YAML frontmatter (no surrounding code fences):
---
name: task-router
description: Identifies query structure and routes the orchestrator to the matching decomposition skill.
---"""
    raw_router = call_llm(
        router_prompt,
        role="reflect",
        model=reflect_model,
        base_url=reflect_base_url,
        api_key=api_key,
        max_tokens=8192,
    )
    router_md = _clean_skill_markdown(raw_router, "task-router")
    router_path = skills_dir / "task-router" / "SKILL.md"
    router_path.parent.mkdir(parents=True, exist_ok=True)
    router_path.write_text(router_md, encoding="utf-8")
    written_files.append(str(router_path))
    print(f"  Generated {router_path}")

    return all_clusters, written_files


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Reproducible offline Run-Verify-Reflect skill induction from data/revision/"
    )
    parser.add_argument("--wide-data", type=Path, default=DEFAULT_WIDE_DATA)
    parser.add_argument("--deep-data", type=Path, default=DEFAULT_DEEP_DATA)
    parser.add_argument("--wide-limit", type=int, default=None, help="Number of WideSeek-R1 tasks (default: all 20; 0 to skip)")
    parser.add_argument("--deep-limit", type=int, default=None, help="Number of adapted XBench tasks (default: all 20; 0 to skip)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for episode ordering")
    parser.add_argument("--skills-dir", type=Path, default=PROJECT_ROOT / "training" / "artifacts" / "induced_skills")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "training" / "artifacts" / "induction_run")
    parser.add_argument("--orchestrator-model", type=str, default=DEFAULT_ORCHESTRATOR_MODEL)
    parser.add_argument("--worker-model", type=str, default=DEFAULT_WORKER_MODEL)
    parser.add_argument("--reflect-model", type=str, default=None, help="Model for Verify/Reflect (defaults to orchestrator model)")
    parser.add_argument("--judge-model", type=str, default=None, help="Model for XBench LLM judge")
    parser.add_argument("--base-url", type=str, default=None, help="Shared OpenAI-compatible base URL (e.g. vLLM/SGLang/OpenRouter)")
    parser.add_argument("--orchestrator-base-url", type=str, default=None)
    parser.add_argument("--worker-base-url", type=str, default=None)
    parser.add_argument("--reflect-base-url", type=str, default=None)
    parser.add_argument("--api-key", type=str, default=None)
    parser.add_argument("--max-workers", type=int, default=10)
    parser.add_argument("--concurrency", type=int, default=4, help="Number of tasks to run concurrently (isolated workboards/logs)")
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--skip-run", action="store_true", help="Skip Run stage and reflect from existing verify_report.json")
    parser.add_argument("--skip-llm-judge", action="store_true", help="Disable LLM judge during deep task verification")
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    args.skills_dir.mkdir(parents=True, exist_ok=True)

    wide_tasks = [] if args.wide_limit == 0 else load_wide_induction_tasks(args.wide_data, args.wide_limit)
    deep_tasks = [] if args.deep_limit == 0 else load_deep_induction_tasks(args.deep_data, args.deep_limit)
    tasks = wide_tasks + deep_tasks

    rng = random.Random(args.seed)
    rng.shuffle(tasks)

    print("=" * 70)
    print("Web2BigTable Offline Skill Induction (Run -> Verify -> Reflect)")
    print(f"  Wide tasks:  {len(wide_tasks)} ({args.wide_data})")
    print(f"  Deep tasks:  {len(deep_tasks)} ({args.deep_data})")
    print(f"  Seed:        {args.seed}")
    print(f"  Skills dir:  {args.skills_dir}")
    print(f"  Output dir:  {args.output_dir}")
    print("=" * 70)

    report_path = args.output_dir / "verify_report.json"
    t_start = time.perf_counter()

    if args.skip_run:
        if not report_path.exists():
            raise FileNotFoundError(f"--skip-run set but {report_path} not found")
        report_data = json.loads(report_path.read_text(encoding="utf-8"))
        records = report_data["records"]
    else:
        records = asyncio.run(
            run_and_verify_tasks(
                tasks,
                output_dir=args.output_dir,
                skills_dir=args.skills_dir,
                orchestrator_model=args.orchestrator_model,
                worker_model=args.worker_model,
                orchestrator_base_url=args.orchestrator_base_url or args.base_url,
                worker_base_url=args.worker_base_url or args.base_url,
                api_key=args.api_key,
                max_workers=args.max_workers,
                timeout=args.timeout,
                no_skills_during_run=True,  # Cold-start baseline induction
                use_llm_judge=not args.skip_llm_judge,
                judge_model=args.judge_model or args.reflect_model or args.orchestrator_model,
                judge_base_url=args.reflect_base_url or args.base_url,
                concurrency=args.concurrency,
            )
        )
        wide_scores = [r["utility"] for r in records if r["task_type"] == "wide"]
        deep_scores = [r["utility"] for r in records if r["task_type"] == "deep"]
        report_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "summary": {
                "total_tasks": len(records),
                "wide_count": len(wide_scores),
                "wide_mean_item_f1": round(sum(wide_scores) / len(wide_scores), 4) if wide_scores else None,
                "deep_count": len(deep_scores),
                "deep_mean_acc": round(sum(deep_scores) / len(deep_scores), 4) if deep_scores else None,
            },
            "records": records,
        }
        report_path.write_text(json.dumps(report_data, indent=2, ensure_ascii=False), encoding="utf-8")

    clusters, written_files = cluster_and_synthesize_skills(
        records,
        skills_dir=args.skills_dir,
        reflect_model=args.reflect_model or args.orchestrator_model,
        reflect_base_url=args.reflect_base_url or args.base_url,
        api_key=args.api_key,
    )

    clusters_path = args.output_dir / "reflection_clusters.json"
    clusters_path.write_text(json.dumps(clusters, indent=2, ensure_ascii=False), encoding="utf-8")

    # Aggregate worker skill statistics across all induction episodes
    all_worker_skills = sorted(
        {s for r in records for s in r.get("trajectory_summary", {}).get("routed_skills", [])}
    )

    manifest = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": round(time.perf_counter() - t_start, 2),
        "seed": args.seed,
        "models": {
            "orchestrator": args.orchestrator_model,
            "worker": args.worker_model,
            "reflect": args.reflect_model or args.orchestrator_model,
        },
        "input_datasets": {
            "wide": {
                "path": str(args.wide_data),
                "sha256": sha256_file(args.wide_data) if args.wide_data.exists() else None,
                "count": len(wide_tasks),
            },
            "deep": {
                "path": str(args.deep_data),
                "sha256": sha256_file(args.deep_data) if args.deep_data.exists() else None,
                "count": len(deep_tasks),
            },
        },
        "episode_order": [t["task_id"] for t in tasks],
        "clusters_count": len(clusters),
        "unique_worker_skills_used": len(all_worker_skills),
        "worker_skills_used": all_worker_skills,
        "generated_skills_dir": str(args.skills_dir),
        "generated_skills_manifest": snapshot_skills_dir(args.skills_dir),
    }
    manifest_path = args.output_dir / "induction_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=" * 70)
    print(f"Induction complete! Generated {len(written_files)} skill files.")
    print(f"  Verify report:       {report_path}")
    print(f"  Clusters:            {clusters_path}")
    print(f"  Provenance manifest: {manifest_path}")
    print("=" * 70)


if __name__ == "__main__":
    main()
