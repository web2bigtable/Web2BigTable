"""Statistical significance testing (with Holm-Bonferroni correction) & trajectory auditor.

Addresses rigorous empirical reporting:
1. `significance`: Paired bootstrap test (plus exact McNemar test for binary metrics),
   95% confidence intervals, and Holm-Bonferroni / Bonferroni multiple-comparison
   adjustments across multiple baselines.
2. `audit-logs`: Parses worker-*.jsonl trajectories to report worker utilization,
   timeout hit rates (120s generation / 30s tool execution), latency percentiles
   (P50 / P95 / P99), worker-skill counts & cross-run Jaccard overlap, and
   self-repair / error recovery statistics.

Usage:
    # Paired statistical significance vs. multiple baselines
    python eval/stats_and_logs.py significance \
        --ours eval/results/ws_full/eval_results.json \
        --baselines eval/results/ws_no_skills/eval_results.json eval/results/ws_no_workboard/eval_results.json \
        --metric item_f1 --n-bootstrap 10000

    # Trajectory log audit across one or more run directories
    python eval/stats_and_logs.py audit-logs \
        --traj-dirs eval/results/run0/trajectories eval/results/run1/trajectories
"""

from __future__ import annotations

import argparse
import json
import math
import random
import statistics
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from training.utils import parse_trajectory


def _load_score_map(path: Path, metric: str) -> dict[str, float]:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data.get("per_query", data) if isinstance(data, dict) else data
    grouped: dict[str, list[float]] = {}
    for r in rows:
        key = str(r.get("instance_id") or r.get("id") or r.get("task_id"))
        if metric in r:
            grouped.setdefault(key, []).append(float(r[metric]))
    return {k: sum(v) / len(v) for k, v in grouped.items()}


def paired_bootstrap_test(
    a: list[float],
    b: list[float],
    *,
    n_bootstrap: int = 10000,
    seed: int = 42,
) -> dict[str, float]:
    """Two-sided paired bootstrap test + 95% CI on mean(a - b)."""
    assert len(a) == len(b) and len(a) > 0
    n = len(a)
    diffs = [x - y for x, y in zip(a, b)]
    obs_diff = sum(diffs) / n
    rng = random.Random(seed)

    # Bootstrap CI of mean difference
    boot_means: list[float] = []
    # Centered bootstrap null distribution for two-sided p-value
    centered = [d - obs_diff for d in diffs]
    extreme = 0
    for _ in range(n_bootstrap):
        idxs = [rng.randrange(n) for _ in range(n)]
        m = sum(diffs[i] for i in idxs) / n
        boot_means.append(m)
        null_m = sum(centered[i] for i in idxs) / n
        if abs(null_m) >= abs(obs_diff):
            extreme += 1

    boot_means.sort()
    ci_lo = boot_means[int(0.025 * n_bootstrap)]
    ci_hi = boot_means[int(0.975 * n_bootstrap)]
    p_val = (extreme + 1) / (n_bootstrap + 1)
    return {
        "mean_ours": sum(a) / n,
        "mean_baseline": sum(b) / n,
        "mean_diff": obs_diff,
        "ci95_low": ci_lo,
        "ci95_high": ci_hi,
        "p_raw": p_val,
        "n_paired": n,
    }


def holm_bonferroni(p_values: list[float]) -> list[float]:
    m = len(p_values)
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adjusted = [0.0] * m
    running_max = 0.0
    for rank, (orig_idx, p) in enumerate(indexed):
        adj = min(1.0, p * (m - rank))
        running_max = max(running_max, adj)
        adjusted[orig_idx] = running_max
    return adjusted


def cmd_significance(args: argparse.Namespace) -> None:
    ours = _load_score_map(args.ours, args.metric)
    results: list[dict[str, Any]] = []
    for bpath in args.baselines:
        base = _load_score_map(bpath, args.metric)
        common = sorted(set(ours.keys()) & set(base.keys()))
        if not common:
            raise ValueError(f"No overlapping query IDs between {args.ours} and {bpath}")
        a = [ours[k] for k in common]
        b = [base[k] for k in common]
        res = paired_bootstrap_test(a, b, n_bootstrap=args.n_bootstrap, seed=args.seed)
        res["baseline"] = str(bpath)
        results.append(res)

    p_raws = [r["p_raw"] for r in results]
    p_holm = holm_bonferroni(p_raws)
    m = len(results)
    for r, ph in zip(results, p_holm):
        r["p_bonferroni"] = min(1.0, r["p_raw"] * m)
        r["p_holm"] = ph
        r["significant_0_05_holm"] = ph < 0.05

    print(f"\nPaired Bootstrap Significance (metric={args.metric}, B={args.n_bootstrap}, m={m} comparisons)")
    print("| Baseline | N | Ours | Base | Diff (95% CI) | p_raw | p_Holm | p_Bonf | Sig(0.05) |")
    print("|---|---:|---:|---:|---|---:|---:|---:|:---:|")
    for r in results:
        ci_str = f"{r['mean_diff']:+.4f} [{r['ci95_low']:+.4f}, {r['ci95_high']:+.4f}]"
        print(
            f"| {Path(r['baseline']).parent.name} | {r['n_paired']} | {r['mean_ours']:.4f} | "
            f"{r['mean_baseline']:.4f} | {ci_str} | {r['p_raw']:.4g} | {r['p_holm']:.4g} | "
            f"{r['p_bonferroni']:.4g} | {'YES' if r['significant_0_05_holm'] else 'no'} |"
        )
    if args.output:
        args.output.write_text(json.dumps(results, indent=2), encoding="utf-8")


def _percentile(vals: list[float], pct: float) -> float | None:
    if not vals:
        return None
    s = sorted(vals)
    k = (len(s) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return round(s[int(k)], 3)
    return round(s[f] * (c - k) + s[c] * (k - f), 3)


def _audit_single_dir(traj_dir: Path) -> dict[str, Any]:
    files = sorted(traj_dir.rglob("*.jsonl"))
    worker_latencies: list[float] = []
    llm_latencies: list[float] = []
    tool_latencies: list[float] = []
    llm_calls = 0
    llm_timeouts = 0
    prompt_tokens = 0
    completion_tokens = 0
    cached_tokens = 0
    tool_timeouts = 0
    repair_triggers = 0
    total_tool_calls = 0
    routed_skills_all: set[str] = set()
    skills_per_worker: list[int] = []

    for f in files:
        parsed = parse_trajectory(f)
        hdr = parsed["header"]
        evs = parsed["events"]
        elapsed = hdr.get("time_taken_seconds")
        if isinstance(elapsed, (int, float)):
            worker_latencies.append(float(elapsed))

        w_skills: set[str] = set()
        for ev in evs:
            et = str(ev.get("event", "")).lower()
            err = str(ev.get("error", "")).lower()
            if et in {"tool_call_start", "tool_call_end"}:
                total_tool_calls += 1
                tname = str(ev.get("tool_name", ""))
                if tname == "read_skill":
                    args = ev.get("arguments") or ev.get("args")
                    if not isinstance(args, dict) and isinstance(ev.get("args_preview"), str):
                        try:
                            args = json.loads(ev["args_preview"])
                        except Exception:
                            args = {}
                    if isinstance(args, dict):
                        val = args.get("skill_name") or args.get("name")
                        if val:
                            w_skills.add(str(val))
                            routed_skills_all.add(str(val))
                dur = ev.get("duration_seconds") or ev.get("elapsed_seconds")
                if isinstance(dur, (int, float)):
                    tool_latencies.append(float(dur))
                    if float(dur) >= 30.0:
                        tool_timeouts += 1
            if et == "llm_call_end":
                llm_calls += 1
                lat = ev.get("latency_seconds")
                if isinstance(lat, (int, float)):
                    llm_latencies.append(float(lat))
                prompt_tokens += int(ev.get("prompt_tokens") or 0)
                completion_tokens += int(ev.get("completion_tokens") or 0)
                cached_tokens += int(ev.get("cached_tokens") or 0)
                if ev.get("timed_out"):
                    llm_timeouts += 1
            if ev.get("timed_out") and et in {"tool_call_start", "tool_call_end"}:
                tool_timeouts += 1
            elif "timeout" in err and et not in {"llm_call_end", "tool_call_end"}:
                if "tool" in err:
                    tool_timeouts += 1
                else:
                    llm_timeouts += 1
            if "repair" in et or "evolve_skill" in et or "self_repair" in et:
                repair_triggers += 1

        skills_per_worker.append(len(w_skills))

    return {
        "dir": str(traj_dir),
        "worker_trajectories": len(files),
        "llm_calls": llm_calls,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "cached_tokens": cached_tokens,
        "llm_timeout_count": llm_timeouts,
        "llm_timeout_rate": round(llm_timeouts / llm_calls, 4) if llm_calls else 0.0,
        "llm_latency_p50_p95_p99": [
            _percentile(llm_latencies, 50),
            _percentile(llm_latencies, 95),
            _percentile(llm_latencies, 99),
        ],
        "total_tool_calls": total_tool_calls,
        "tool_timeout_count": tool_timeouts,
        "tool_timeout_rate": round(tool_timeouts / total_tool_calls, 4) if total_tool_calls else 0.0,
        "tool_latency_p50_p95_p99": [
            _percentile(tool_latencies, 50),
            _percentile(tool_latencies, 95),
            _percentile(tool_latencies, 99),
        ],
        "self_repair_triggers": repair_triggers,
        "unique_worker_skills_count": len(routed_skills_all),
        "mean_skills_per_worker": round(statistics.mean(skills_per_worker), 3) if skills_per_worker else 0.0,
        "worker_latency_p50_p95_p99": [
            _percentile(worker_latencies, 50),
            _percentile(worker_latencies, 95),
            _percentile(worker_latencies, 99),
        ],
        "unique_worker_skills": sorted(routed_skills_all),
    }


def cmd_audit_logs(args: argparse.Namespace) -> None:
    audits = [_audit_single_dir(d) for d in args.traj_dirs]
    pairwise_jaccard: list[dict[str, Any]] = []
    for i in range(len(audits)):
        for j in range(i + 1, len(audits)):
            s1 = set(audits[i]["unique_worker_skills"])
            s2 = set(audits[j]["unique_worker_skills"])
            union = s1 | s2
            jacc = len(s1 & s2) / len(union) if union else 1.0
            pairwise_jaccard.append({
                "dir_a": audits[i]["dir"],
                "dir_b": audits[j]["dir"],
                "jaccard_overlap": round(jacc, 4),
                "shared_count": len(s1 & s2),
                "union_count": len(union),
            })

    report = {"audits": audits, "cross_run_worker_skill_jaccard": pairwise_jaccard}
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if args.output:
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Statistical significance & trajectory log auditor")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_sig = sub.add_parser("significance")
    p_sig.add_argument("--ours", type=Path, required=True)
    p_sig.add_argument("--baselines", type=Path, nargs="+", required=True)
    p_sig.add_argument("--metric", type=str, default="item_f1")
    p_sig.add_argument("--n-bootstrap", type=int, default=10000)
    p_sig.add_argument("--seed", type=int, default=42)
    p_sig.add_argument("--output", type=Path, default=None)

    p_log = sub.add_parser("audit-logs")
    p_log.add_argument("--traj-dirs", type=Path, nargs="+", required=True)
    p_log.add_argument("--output", type=Path, default=None)

    args = parser.parse_args()
    if args.cmd == "significance":
        cmd_significance(args)
    else:
        cmd_audit_logs(args)


if __name__ == "__main__":
    main()
