"""Evaluate Web2BigTable predictions using the official WideSearch evaluator.

Usage:
    python eval/evaluate_widesearch.py \
        --predictions eval/results/ws_full/predictions.jsonl \
        --benchmark-path /path/to/WideSearch \
        --output eval/results/ws_full/eval_results.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv

load_dotenv(PROJECT_ROOT / ".env")

from orchestrator.llm_config import resolve_llm_config


def resolve_benchmark_path(cli_arg: str | None) -> Path:
    raw = cli_arg or os.getenv("WIDESEARCH_BENCHMARK_PATH")
    if not raw:
        raise ValueError(
            "WideSearch official repo path is required. Pass --benchmark-path /path/to/WideSearch "
            "or set WIDESEARCH_BENCHMARK_PATH."
        )
    p = Path(raw).resolve()
    if not p.exists():
        raise FileNotFoundError(f"WideSearch benchmark path not found: {p}")
    return p


def load_predictions(path: Path) -> list[dict[str, Any]]:
    if path.is_dir():
        return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(path.glob("*.json"))]
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    data = json.loads(path.read_text(encoding="utf-8"))
    return data if isinstance(data, list) else [data]


def main() -> None:
    parser = argparse.ArgumentParser(description="Score WideSearch predictions via official evaluator")
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--benchmark-path", type=str, default=None)
    parser.add_argument("--judge-model", type=str, default=None)
    parser.add_argument("--judge-base-url", type=str, default=None)
    parser.add_argument("--api-key", type=str, default=None)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    bench_path = resolve_benchmark_path(args.benchmark_path)
    sys.path.insert(0, str(bench_path))

    cfg = resolve_llm_config(
        role="judge",
        model=args.judge_model,
        api_key=args.api_key,
        base_url=args.judge_base_url,
        default_model="openai/gpt-5.1",
    )
    os.environ.setdefault("OPENAI_API_KEY", cfg.api_key)
    if cfg.base_url:
        os.environ.setdefault("OPENAI_BASE_URL", cfg.base_url)

    from src.evaluation.data_loader import WideSearchDataLoaderHF, WideSearchResponse
    from src.evaluation.evaluation import evaluate_single_query
    from src.utils.config import model_config

    model_config["default_eval_config"] = {
        "model_name": cfg.model,
        "base_url": cfg.base_url or "https://openrouter.ai/api/v1",
        "api_key": cfg.api_key,
        "generate_kwargs": {"max_tokens": 16384, "extra_body": {"reasoning": {"effort": cfg.reasoning_effort}}} if cfg.reasoning_effort else {"max_tokens": 16384},
        "temperature": 0,
    }

    loader = WideSearchDataLoaderHF()
    preds = load_predictions(args.predictions)

    per_query: list[dict[str, Any]] = []
    for item in preds:
        iid = str(item["instance_id"])
        resp_text = str(item.get("response") or item.get("output") or "")
        q = loader.load_query_by_instance_id(iid)
        res = evaluate_single_query(q, WideSearchResponse(instance_id=iid, response=resp_text))
        per_query.append({
            "instance_id": iid,
            "repeat": item.get("repeat", 0),
            "success_rate": float(getattr(res, "score", 0.0)),
            "row_f1": float(getattr(res, "row_f1", 0.0)),
            "item_f1": float(getattr(res, "item_f1", 0.0)),
        })

    n = max(len(per_query), 1)
    summary = {
        "count": len(per_query),
        "mean_sr": round(sum(r["success_rate"] for r in per_query) / n, 6),
        "mean_row_f1": round(sum(r["row_f1"] for r in per_query) / n, 6),
        "mean_item_f1": round(sum(r["item_f1"] for r in per_query) / n, 6),
    }
    out = {"summary": summary, "per_query": per_query}
    out_path = args.output or (args.predictions.parent / "eval_results.json")
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(f"Saved detailed evaluation results to {out_path}")


if __name__ == "__main__":
    main()
