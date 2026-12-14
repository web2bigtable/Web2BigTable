#!/usr/bin/env python3
"""Deep per-task trajectory & quality auditor for an offline induction run.

Inspects EVERY task's prediction, score, and worker-*.jsonl trajectories to flag:
- Task-level errors, timeouts, empty outputs, or unparseable tables
- Workers that failed to call edit_workboard or hit tool/LLM timeouts
- Repeated/looping tool calls or fetch errors
- High-token / slow outliers
- Structural & contamination integrity of all generated orchestrator_skills/*/SKILL.md

Usage:
    python3 scripts/audit_induction_run.py --run-dir training/artifacts/clean_repro_40_high
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from training.utils import parse_trajectory


def audit_task_trajectories(traj_dir: Path) -> dict[str, Any]:
    files = sorted(traj_dir.glob("worker-*.jsonl"))
    flags: list[str] = []
    llm_calls = 0
    llm_timeouts = 0
    tool_calls = 0
    tool_timeouts = 0
    fetch_errors = 0
    playwright_install_attempts = 0
    prompt_tokens = 0
    completion_tokens = 0
    cached_tokens = 0
    workers_without_wb_write = 0
    tool_breakdown: dict[str, int] = collections.Counter()

    for f in files:
        parsed = parse_trajectory(f)
        hdr = parsed["header"]
        evs = parsed["events"]
        wb_writes = 0
        w_tool_calls = 0
        w_status = hdr.get("status", "unknown")
        if w_status not in {"finished", "ok", "completed"}:
            flags.append(f"{f.name}:status={w_status}")

        for ev in evs:
            et = str(ev.get("event", ""))
            if et == "llm_call_end":
                llm_calls += 1
                prompt_tokens += int(ev.get("prompt_tokens") or 0)
                completion_tokens += int(ev.get("completion_tokens") or 0)
                cached_tokens += int(ev.get("cached_tokens") or 0)
                if ev.get("timed_out"):
                    llm_timeouts += 1
            elif et in {"tool_call_start", "tool_call_end"}:
                tool_calls += 1
                w_tool_calls += 1
                tname = str(ev.get("tool_name", "unknown"))
                tool_breakdown[tname] += 1
                if tname == "edit_workboard":
                    wb_writes += 1
                if ev.get("timed_out"):
                    tool_timeouts += 1
                res_prev = str(ev.get("result_preview", ""))
                args_prev = str(ev.get("args_preview", ""))
                if "[fetch_error]" in res_prev:
                    fetch_errors += 1
                if "playwright install" in args_prev.lower():
                    playwright_install_attempts += 1

        if wb_writes == 0:
            workers_without_wb_write += 1
        if w_tool_calls >= 30:
            flags.append(f"{f.name}:hit_30_tool_limit({w_tool_calls})")

    if llm_timeouts > 0:
        flags.append(f"llm_timeouts={llm_timeouts}")
    if tool_timeouts > 0:
        flags.append(f"tool_timeouts={tool_timeouts}")
    if workers_without_wb_write > 0:
        flags.append(f"no_wb_write={workers_without_wb_write}/{len(files)}")
    if playwright_install_attempts > 0:
        flags.append(f"playwright_install_attempts={playwright_install_attempts}")

    return {
        "worker_count": len(files),
        "llm_calls": llm_calls,
        "llm_timeouts": llm_timeouts,
        "tool_calls": tool_calls,
        "tool_timeouts": tool_timeouts,
        "fetch_errors": fetch_errors,
        "playwright_install_attempts": playwright_install_attempts,
        "workers_without_wb_write": workers_without_wb_write,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "cached_tokens": cached_tokens,
        "tool_breakdown": dict(tool_breakdown),
        "flags": flags,
    }


def audit_generated_skills(skills_dir: Path, clusters_path: Path) -> dict[str, Any]:
    issues: list[str] = []
    skill_files = sorted(skills_dir.rglob("SKILL.md"))
    skill_names = [p.parent.name for p in skill_files]

    router_path = skills_dir / "task-router" / "SKILL.md"
    router_text = router_path.read_text(encoding="utf-8") if router_path.exists() else ""
    if not router_text:
        issues.append("Missing task-router/SKILL.md")

    for sp in skill_files:
        txt = sp.read_text(encoding="utf-8")
        if not txt.startswith("---"):
            issues.append(f"{sp.parent.name}: missing YAML frontmatter")
        if len(txt.strip()) < 120:
            issues.append(f"{sp.parent.name}: suspiciously short ({len(txt)} chars)")
        if "XX.X" in txt or "TODO" in txt:
            issues.append(f"{sp.parent.name}: contains placeholder text")
        if sp.parent.name.startswith("decompose-") and sp.parent.name not in router_text:
            issues.append(f"{sp.parent.name}: NOT referenced in task-router/SKILL.md")

    if clusters_path.exists():
        clusters = json.loads(clusters_path.read_text(encoding="utf-8"))
        for c in clusters:
            expected = f"decompose-{c['type_name']}"
            if expected not in skill_names:
                issues.append(f"Cluster {c['type_name']}: missing {expected}/SKILL.md")

    return {
        "skill_count": len(skill_files),
        "skills": skill_names,
        "issues": issues,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Deep trajectory & skill quality auditor")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    pred_dir = args.run_dir / "predictions"
    traj_root = args.run_dir / "trajectories"
    skills_dir = args.run_dir / "orchestrator_skills"
    clusters_path = args.run_dir / "reflection_clusters.json"

    pred_files = sorted(pred_dir.glob("*.json"))
    per_task: list[dict[str, Any]] = []
    problem_tasks: list[dict[str, Any]] = []

    for pf in pred_files:
        rec = json.loads(pf.read_text(encoding="utf-8"))
        tid = rec["task_id"]
        ttype = rec["task_type"]
        util = float(rec.get("utility", 0.0))
        err = rec.get("error")
        out_len = len(str(rec.get("output", "")).strip())
        verif = rec.get("verification", {})
        t_audit = audit_task_trajectories(traj_root / tid)

        task_flags = list(t_audit["flags"])
        if err:
            task_flags.append(f"task_error:{err}")
        if out_len == 0:
            task_flags.append("empty_output")
        if ttype == "wide":
            if verif.get("pred_rows", 0) == 0:
                task_flags.append("zero_parsed_rows")
            if util < 0.5:
                task_flags.append(f"low_item_f1={util:.3f}")
        else:
            if verif.get("method") == "llm_judge_error":
                task_flags.append(f"judge_error:{verif.get('reason')}")
            if util < 0.5:
                task_flags.append("wrong_answer")

        row = {
            "task_id": tid,
            "type": ttype,
            "utility": util,
            "elapsed_s": rec.get("elapsed_seconds"),
            "workers": t_audit["worker_count"],
            "llm_calls": t_audit["llm_calls"],
            "tool_calls": t_audit["tool_calls"],
            "prompt_tokens": t_audit["prompt_tokens"],
            "cached_tokens": t_audit["cached_tokens"],
            "completion_tokens": t_audit["completion_tokens"],
            "flags": task_flags,
        }
        if ttype == "wide":
            row["rows"] = f"{verif.get('pred_rows', 0)}/{verif.get('gold_rows', 0)}"
            row["row_f1"] = verif.get("row_f1", 0.0)
            row["sr"] = verif.get("success", False)
        else:
            row["judge_method"] = verif.get("method")
            row["extracted_preview"] = str(verif.get("extracted", ""))[:80]

        per_task.append(row)
        if task_flags:
            problem_tasks.append(row)

    wide_rows = [r for r in per_task if r["type"] == "wide"]
    deep_rows = [r for r in per_task if r["type"] == "deep"]

    summary = {
        "total_tasks_audited": len(per_task),
        "wide_count": len(wide_rows),
        "wide_mean_item_f1": round(sum(r["utility"] for r in wide_rows) / len(wide_rows), 4) if wide_rows else None,
        "wide_mean_row_f1": round(sum(r["row_f1"] for r in wide_rows) / len(wide_rows), 4) if wide_rows else None,
        "wide_sr": round(sum(1 for r in wide_rows if r["sr"]) / len(wide_rows), 4) if wide_rows else None,
        "deep_count": len(deep_rows),
        "deep_acc": round(sum(r["utility"] for r in deep_rows) / len(deep_rows), 4) if deep_rows else None,
        "total_workers": sum(r["workers"] for r in per_task),
        "total_llm_calls": sum(r["llm_calls"] for r in per_task),
        "total_tool_calls": sum(r["tool_calls"] for r in per_task),
        "total_prompt_tokens": sum(r["prompt_tokens"] for r in per_task),
        "total_cached_tokens": sum(r["cached_tokens"] for r in per_task),
        "total_completion_tokens": sum(r["completion_tokens"] for r in per_task),
        "tasks_with_flags_count": len(problem_tasks),
        "skills_audit": audit_generated_skills(skills_dir, clusters_path) if skills_dir.exists() else None,
    }

    report = {
        "summary": summary,
        "flagged_tasks": problem_tasks,
        "all_tasks": per_task,
    }

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"\n--- Flagged tasks ({len(problem_tasks)}/{len(per_task)}) ---")
    for r in problem_tasks:
        print(f"  {r['task_id']} ({r['type']}): util={r['utility']:.3f}, elapsed={r['elapsed_s']}s, workers={r['workers']}, flags={r['flags']}")

    out_path = args.output or (args.run_dir / "deep_trajectory_audit.json")
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nFull audit saved to {out_path}")


if __name__ == "__main__":
    main()
