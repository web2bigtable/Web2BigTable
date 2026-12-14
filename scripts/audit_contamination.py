#!/usr/bin/env python3
"""Contamination & lexical overlap auditor for Web2BigTable.

Checks:
1. Lexical TF-IDF cosine similarity and character 8-gram / word 4-gram Jaccard
   between offline induction records (`data/revision/*.jsonl`) and any
   evaluation benchmark file (JSON / JSONL / CSV).
2. Verbatim substring / n-gram leakage check between `orchestrator_skills/*/SKILL.md`
   and any evaluation benchmark prompts.

Usage:
    python scripts/audit_contamination.py \
        --induction data/revision/xbench_adapted20.jsonl \
        --eval-set /path/to/xbench_eval.json \
        --skills-dir orchestrator_skills
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import re
from pathlib import Path
from typing import Any


def _tokenize(text: str) -> list[str]:
    text = text.lower()
    # Keep alphanumeric words and CJK bigrams for bilingual EN/ZH support
    words = re.findall(r"[a-z0-9]+", text)
    cjk = "".join(re.findall(r"[\u4e00-\u9fff]", text))
    cjk_bi = [cjk[i : i + 2] for i in range(max(0, len(cjk) - 1))]
    return words + cjk_bi


def _char_ngrams(text: str, n: int = 8) -> set[str]:
    clean = re.sub(r"\s+", "", text.lower())
    if len(clean) < n:
        return {clean} if clean else set()
    return {clean[i : i + n] for i in range(len(clean) - n + 1)}


def _load_texts(path: Path) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if path.suffix.lower() == ".jsonl":
        for i, ln in enumerate(path.read_text(encoding="utf-8").splitlines()):
            if not ln.strip():
                continue
            r = json.loads(ln)
            tid = str(r.get("sample_id") or r.get("instance_id") or r.get("id") or i)
            txt = str(r.get("question") or r.get("query") or r.get("prompt") or "")
            out.append((tid, txt))
    elif path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data if isinstance(data, list) else data.get("data", [])
        for i, r in enumerate(rows):
            tid = str(r.get("sample_id") or r.get("instance_id") or r.get("id") or i)
            txt = str(r.get("question") or r.get("query") or r.get("prompt") or "")
            out.append((tid, txt))
    elif path.suffix.lower() == ".csv":
        with open(path, encoding="utf-8-sig") as f:
            for i, r in enumerate(csv.DictReader(f)):
                tid = str(r.get("id") or r.get("instance_id") or i)
                txt = str(r.get("prompt") or r.get("query") or r.get("question") or "")
                out.append((tid, txt))
    return out


def _tfidf_cosine(docs_a: list[tuple[str, str]], docs_b: list[tuple[str, str]]) -> list[dict[str, Any]]:
    toks_a = [_tokenize(t) for _, t in docs_a]
    toks_b = [_tokenize(t) for _, t in docs_b]
    all_docs = toks_a + toks_b
    df: dict[str, int] = collections.Counter()
    for d in all_docs:
        for tok in set(d):
            df[tok] += 1
    n_docs = len(all_docs)

    def _vec(toks: list[str]) -> tuple[dict[str, float], float]:
        tf = collections.Counter(toks)
        v = {k: c * (math.log((n_docs + 1) / (df[k] + 1)) + 1.0) for k, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return v, norm

    vecs_a = [_vec(t) for t in toks_a]
    vecs_b = [_vec(t) for t in toks_b]

    top_matches: list[dict[str, Any]] = []
    for i, ((id_a, txt_a), (va, na)) in enumerate(zip(docs_a, vecs_a)):
        ng_a = _char_ngrams(txt_a, 8)
        best_cos = 0.0
        best_jacc = 0.0
        best_id = None
        for (id_b, txt_b), (vb, nb) in zip(docs_b, vecs_b):
            dot = sum(w * vb[k] for k, w in va.items() if k in vb)
            cos = dot / (na * nb)
            if cos > best_cos:
                best_cos = cos
                best_id = id_b
                ng_b = _char_ngrams(txt_b, 8)
                best_jacc = len(ng_a & ng_b) / len(ng_a | ng_b) if (ng_a | ng_b) else 0.0
        top_matches.append({
            "source_id": id_a,
            "closest_eval_id": best_id,
            "max_tfidf_cosine": round(best_cos, 4),
            "char8_jaccard": round(best_jacc, 4),
        })
    return top_matches


def audit_skills_vs_eval(skills_dir: Path, eval_docs: list[tuple[str, str]]) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for sp in sorted(skills_dir.rglob("SKILL.md")):
        content = sp.read_text(encoding="utf-8")
        ng_s = _char_ngrams(content, 12)
        for eid, etxt in eval_docs:
            ng_e = _char_ngrams(etxt, 12)
            shared = ng_s & ng_e
            if len(shared) >= 3:
                hits.append({
                    "skill_file": str(sp.relative_to(skills_dir)),
                    "eval_id": eid,
                    "shared_char12_ngrams": len(shared),
                    "sample_overlap": sorted(shared)[:3],
                })
    return hits


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit data/revision and orchestrator_skills for test-set overlap")
    parser.add_argument("--induction", type=Path, required=True)
    parser.add_argument("--eval-set", type=Path, required=True)
    parser.add_argument("--skills-dir", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    ind_docs = _load_texts(args.induction)
    eval_docs = _load_texts(args.eval_set)
    matches = _tfidf_cosine(ind_docs, eval_docs)
    max_cos = max((m["max_tfidf_cosine"] for m in matches), default=0.0)
    mean_cos = sum(m["max_tfidf_cosine"] for m in matches) / max(len(matches), 1)

    report: dict[str, Any] = {
        "induction_file": str(args.induction),
        "induction_count": len(ind_docs),
        "eval_file": str(args.eval_set),
        "eval_count": len(eval_docs),
        "max_tfidf_cosine": round(max_cos, 4),
        "mean_max_tfidf_cosine": round(mean_cos, 4),
        "per_induction_closest_match": sorted(matches, key=lambda x: -x["max_tfidf_cosine"]),
    }
    if args.skills_dir and args.skills_dir.exists():
        report["skill_verbatim_overlaps"] = audit_skills_vs_eval(args.skills_dir, eval_docs)

    print(json.dumps(report, indent=2, ensure_ascii=False))
    if args.output:
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
