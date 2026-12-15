"""Shared utilities for offline skill induction and verification.

Provides:
- Unified OpenAI-compatible / OpenRouter LLM call helper
- Markdown table parsing and cell-level Item-F1 / Row-F1 / SR verification
- Revision induction dataset loaders (WideSeek-R1 external20 + adapted XBench20)
- Worker JSONL trajectory parsing and provenance hashing
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse



PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_REVISION_DIR = PROJECT_ROOT / "data" / "revision"
DEFAULT_WIDE_DATA = DATA_REVISION_DIR / "wideseek_r1_external20.jsonl"
DEFAULT_DEEP_DATA = DATA_REVISION_DIR / "xbench_adapted20.jsonl"
LOGS_DIR = PROJECT_ROOT / "logs"

XBENCH_GRADER_PROMPT = """你是一个严谨的事实核查评分专家。请判断模型给出的【预测答案】与【标准答案】在核心事实上是否一致。

【问题】：{question}
【标准答案】：{gold_answer}
【预测答案】：{prediction}

评分规则：
1. 关注最终结论的核心实体、数值或事实是否等价（忽略表述格式、单位换算等价或额外解释文字）。
2. 若数值存在微小四舍五入差异但在合理误差范围内（相对误差 <= 1%），视为正确。
3. 若预测答案为空、拒绝回答、或给出了错误实体/数值，视为错误。

请仅输出 JSON（不要代码块）：
{{"correct": true/false, "reason": "简短说明原因"}}
"""


# ---------------------------------------------------------------------------
# Provenance hashing
# ---------------------------------------------------------------------------

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot_skills_dir(skills_dir: Path) -> dict[str, dict[str, Any]]:
    """Return a deterministic manifest of all SKILL.md files under skills_dir."""
    if not skills_dir.exists():
        return {}
    snap: dict[str, dict[str, Any]] = {}
    for p in sorted(skills_dir.rglob("SKILL.md")):
        rel = str(p.relative_to(skills_dir))
        snap[rel] = {
            "sha256": sha256_file(p),
            "bytes": p.stat().st_size,
            "lines": len(p.read_text(encoding="utf-8").splitlines()),
        }
    return snap


# ---------------------------------------------------------------------------
# Unified OpenAI-compatible LLM helper
# ---------------------------------------------------------------------------

def call_llm(
    prompt: str,
    *,
    system: str = "",
    role: str = "reflect",
    model: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    temperature: float = 0.0,
    max_tokens: int = 8192,
    timeout: float = 360.0,
    retries: int = 3,
) -> str:
    """Call any OpenAI-compatible or OpenRouter chat-completions endpoint."""
    import httpx
    from orchestrator.llm_config import resolve_llm_config
    cfg = resolve_llm_config(
        role=role,
        model=model,
        api_key=api_key,
        base_url=base_url,
    )
    endpoint_base = (cfg.base_url or "https://api.openai.com/v1").rstrip("/")
    headers = {
        "Authorization": f"Bearer {cfg.api_key}",
        "Content-Type": "application/json",
    }
    if cfg.api_provider == "openrouter":
        headers["HTTP-Referer"] = "https://github.com/web2bigtable/Web2BigTable"

    messages: list[dict[str, str]] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    payload: dict[str, Any] = {
        "model": cfg.model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    _is_local = any(h in endpoint_base for h in ("127.0.0.1", "localhost"))
    if _is_local and "qwen3" in cfg.model.lower():
        payload["max_tokens"] = min(int(max_tokens), 12288)
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    elif cfg.reasoning_effort:
        if cfg.api_provider == "openrouter":
            payload["reasoning"] = {"effort": cfg.reasoning_effort}
        else:
            payload["reasoning_effort"] = cfg.reasoning_effort
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(
                    f"{endpoint_base}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"] or ""
        except Exception as exc:
            last_err = exc
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"LLM call ({cfg.model}) failed after {retries} attempts: {last_err}")


# ---------------------------------------------------------------------------
# Revision induction dataset loaders
# ---------------------------------------------------------------------------

def load_wide_induction_tasks(
    path: Path = DEFAULT_WIDE_DATA,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Load WideSeek-R1 external induction tasks (JSONL)."""
    tasks: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            tasks.append({
                "task_id": str(row.get("sample_id") or row.get("instance_id") or row.get("id")),
                "task_type": "wide",
                "query": row.get("question") or row.get("query") or row.get("prompt", ""),
                "gold_answer": row.get("answer", ""),
                "unique_columns": row.get("unique_columns") or [],
                "source_file": str(path),
            })
    if limit is not None:
        tasks = tasks[:limit]
    return tasks


def load_deep_induction_tasks(
    path: Path = DEFAULT_DEEP_DATA,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Load manually adapted XBench depth-oriented induction tasks (JSONL)."""
    tasks: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            tasks.append({
                "task_id": f"xbench_adapted_{row.get('id')}",
                "raw_id": str(row.get("id")),
                "task_type": "deep",
                "query": row.get("prompt") or row.get("question", ""),
                "gold_answer": str(row.get("answer", "")),
                "reference_steps": row.get("reference_steps", ""),
                "source_file": str(path),
            })
    if limit is not None:
        tasks = tasks[:limit]
    return tasks


# ---------------------------------------------------------------------------
# Markdown table parsing & cell-level evaluation
# ---------------------------------------------------------------------------

def parse_markdown_table(md_text: str) -> list[dict[str, str]]:
    """Parse the largest markdown table from text (fenced or inline)."""
    if not md_text:
        return []

    code_matches = re.findall(r"```(?:markdown|md)?\s*\n(.*?)```", md_text, re.DOTALL)
    candidates = code_matches + [md_text]

    best_rows: list[dict[str, str]] = []
    for table_text in candidates:
        lines = [ln.strip() for ln in table_text.splitlines() if ln.strip().startswith("|")]
        if len(lines) < 3:
            lines = [
                ln.strip()
                for ln in table_text.splitlines()
                if "|" in ln and not ln.strip().startswith("```")
            ]
        if len(lines) < 3:
            continue

        def _split_row(line: str) -> list[str]:
            line = line.strip()
            if line.startswith("|"):
                line = line[1:]
            if line.endswith("|"):
                line = line[:-1]
            return [c.strip() for c in line.split("|")]

        headers = _split_row(lines[0])
        data_start = 2 if re.match(r"^[\s|:\-]+$", lines[1]) else 1
        rows: list[dict[str, str]] = []
        for ln in lines[data_start:]:
            if re.match(r"^[\s|:\-]+$", ln):
                continue
            cells = _split_row(ln)
            row = {
                headers[i].strip(): (cells[i].strip() if i < len(cells) else "")
                for i in range(len(headers))
                if headers[i].strip()
            }
            if any(v for v in row.values()):
                rows.append(row)
        if len(rows) > len(best_rows):
            best_rows = rows

    return best_rows


def normalize_column_name(name: str) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]", "", str(name).lower())


def norm_str(s: Any) -> str:
    s = str(s or "").lower().strip()
    return re.sub(r"\s+", " ", s)


def extract_number(s: Any) -> float | None:
    s = str(s or "").replace(",", "")
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    return float(m.group()) if m else None


def url_normalize(url: str) -> str:
    url = norm_str(url)
    parsed = urlparse(url if "://" in url else f"https://{url}")
    host = parsed.netloc.removeprefix("www.")
    path = parsed.path.rstrip("/")
    return f"{host}{path}"


def match_columns(output_headers: list[str], gold_headers: list[str]) -> dict[str, str]:
    """Map gold column name -> predicted column name."""
    mapping: dict[str, str] = {}
    norm_to_orig = {normalize_column_name(h): h for h in output_headers}
    for gcol in gold_headers:
        ng = normalize_column_name(gcol)
        if ng in norm_to_orig:
            mapping[gcol] = norm_to_orig[ng]
        else:
            for nh, orig in norm_to_orig.items():
                if ng and nh and (ng in nh or nh in ng):
                    mapping[gcol] = orig
                    break
    return mapping


def _cell_equal(pred_val: str, gold_val: str) -> bool:
    p = norm_str(pred_val)
    g = norm_str(gold_val)
    if p == g:
        return True
    if not p or not g:
        return False
    # URL comparison
    if ("http" in g or "www." in g) and url_normalize(p) == url_normalize(g):
        return True
    # Numeric comparison (1% tolerance)
    pn = extract_number(p)
    gn = extract_number(g)
    if pn is not None and gn is not None:
        if gn == 0:
            return abs(pn) < 1e-6
        if abs(pn - gn) / max(abs(gn), 1e-9) <= 0.01:
            return True
    # Token-overlap fallback for minor formatting variations
    if len(g) >= 4 and (g in p or p in g):
        return True
    return False


def score_table_prediction(
    pred_markdown: str,
    gold_markdown: str,
    unique_columns: list[str] | None = None,
) -> dict[str, Any]:
    """Compute cell-level Item-F1, Row-F1, Success Rate, and structured error report."""
    gold_rows = parse_markdown_table(gold_markdown)
    pred_rows = parse_markdown_table(pred_markdown)

    if not gold_rows:
        return {
            "success": False,
            "row_f1": 0.0,
            "item_f1": 0.0,
            "gold_rows": 0,
            "pred_rows": len(pred_rows),
            "matched_rows": 0,
            "missing_keys": [],
            "column_accuracy": {},
            "error": "Failed to parse gold table",
        }

    gold_headers = list(gold_rows[0].keys())
    pred_headers = list(pred_rows[0].keys()) if pred_rows else []
    col_map = match_columns(pred_headers, gold_headers)

    key_cols = [c for c in (unique_columns or []) if c in gold_headers] or [gold_headers[0]]

    def _row_key(row: dict[str, str], use_map: bool) -> str:
        parts = []
        for kc in key_cols:
            col = col_map.get(kc, kc) if use_map else kc
            parts.append(norm_str(row.get(col, "")))
        return " | ".join(parts)

    pred_by_key: dict[str, dict[str, str]] = {}
    for pr in pred_rows:
        k = _row_key(pr, use_map=True)
        if k and k not in pred_by_key:
            pred_by_key[k] = pr

    matched_rows = 0
    exact_rows = 0
    missing_keys: list[str] = []
    col_correct = {c: 0 for c in gold_headers}
    col_total = {c: 0 for c in gold_headers}
    matched_cells = 0

    for gr in gold_rows:
        gk = _row_key(gr, use_map=False)
        pr = pred_by_key.get(gk)
        if pr is None:
            # Fuzzy key fallback (substring match on key)
            for pk, cand in pred_by_key.items():
                if gk and pk and (gk in pk or pk in gk):
                    pr = cand
                    break
        if pr is None:
            missing_keys.append(gk)
            for c in gold_headers:
                col_total[c] += 1
            continue

        matched_rows += 1
        row_all_ok = True
        for c in gold_headers:
            col_total[c] += 1
            pcol = col_map.get(c)
            pval = pr.get(pcol, "") if pcol else ""
            if _cell_equal(pval, gr.get(c, "")):
                col_correct[c] += 1
                matched_cells += 1
            else:
                row_all_ok = False
        if row_all_ok:
            exact_rows += 1

    n_gold = len(gold_rows)
    n_pred = len(pred_rows)
    n_cols = len(gold_headers)

    row_prec = exact_rows / n_pred if n_pred else 0.0
    row_rec = exact_rows / n_gold if n_gold else 0.0
    row_f1 = (2 * row_prec * row_rec / (row_prec + row_rec)) if (row_prec + row_rec) else 0.0

    total_gold_cells = n_gold * n_cols
    total_pred_cells = n_pred * max(len(pred_headers), 1)
    item_prec = matched_cells / total_pred_cells if total_pred_cells else 0.0
    item_rec = matched_cells / total_gold_cells if total_gold_cells else 0.0
    item_f1 = (2 * item_prec * item_rec / (item_prec + item_rec)) if (item_prec + item_rec) else 0.0

    col_acc = {
        c: round(col_correct[c] / col_total[c], 4) if col_total[c] else 0.0
        for c in gold_headers
    }

    success = (exact_rows == n_gold) and (n_pred == n_gold)
    return {
        "success": success,
        "row_f1": round(row_f1, 4),
        "item_f1": round(item_f1, 4),
        "gold_rows": n_gold,
        "pred_rows": n_pred,
        "matched_rows": matched_rows,
        "exact_rows": exact_rows,
        "missing_count": len(missing_keys),
        "missing_keys_sample": missing_keys[:20],
        "column_accuracy": col_acc,
        "mapped_columns": col_map,
    }


def score_deep_prediction(
    question: str,
    prediction: str,
    gold_answer: str,
    *,
    use_llm_judge: bool = True,
    judge_model: str | None = None,
    judge_base_url: str | None = None,
    judge_api_key: str | None = None,
) -> dict[str, Any]:
    """Evaluate a short-answer depth-oriented prediction (exact match + optional LLM judge)."""
    pred_clean = prediction.strip()
    m = re.search(r"最终答案[:：]\s*(.+)", pred_clean)
    extracted = m.group(1).strip() if m else pred_clean

    if norm_str(extracted) == norm_str(gold_answer) or (
        len(norm_str(gold_answer)) >= 2 and norm_str(gold_answer) in norm_str(extracted)
    ):
        return {"correct": True, "score": 1.0, "extracted": extracted, "method": "exact_match"}

    if not use_llm_judge:
        return {"correct": False, "score": 0.0, "extracted": extracted, "method": "exact_match"}

    try:
        raw = call_llm(
            XBENCH_GRADER_PROMPT.format(
                question=question,
                gold_answer=gold_answer,
                prediction=(
                    extracted
                    if len(extracted) <= 4000
                    else (extracted[:2000] + "\n... [middle omitted] ...\n" + extracted[-2000:])
                ),
            ),
            role="judge",
            model=judge_model,
            base_url=judge_base_url,
            api_key=judge_api_key,
            max_tokens=4096,
        )
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.DOTALL)
        parsed = json.loads(raw)
        ok = bool(parsed.get("correct", False))
        return {
            "correct": ok,
            "score": 1.0 if ok else 0.0,
            "extracted": extracted,
            "reason": parsed.get("reason", ""),
            "method": "llm_judge",
        }
    except Exception as exc:
        return {
            "correct": False,
            "score": 0.0,
            "extracted": extracted,
            "reason": f"judge_error: {exc}",
            "method": "llm_judge_error",
        }


# ---------------------------------------------------------------------------
# Trajectory parsing & compression
# ---------------------------------------------------------------------------

def parse_trajectory(path: Path) -> dict[str, Any]:
    """Parse a worker-*.jsonl trajectory file into header + events."""
    header: dict[str, Any] = {}
    events: list[dict[str, Any]] = []
    if not path.exists():
        return {"header": header, "events": events}
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if i == 0 and ("subtask" in obj or "worker_index" in obj):
                header = obj
            else:
                events.append(obj)
    return {"header": header, "events": events}


def summarize_trajectories_locally(traj_paths: list[Path]) -> dict[str, Any]:
    """Extract deterministic structural stats from worker trajectories (no LLM needed)."""
    worker_summaries = []
    routed_skills: list[str] = []
    tool_counts: dict[str, int] = {}
    timeouts = 0
    errors = 0

    for p in traj_paths:
        parsed = parse_trajectory(p)
        hdr = parsed["header"]
        evs = parsed["events"]
        w_tools: dict[str, int] = {}
        for ev in evs:
            ev_type = str(ev.get("event", ""))
            if ev_type in {"tool_call_start", "tool_call_end"}:
                tname = str(ev.get("tool_name", "unknown"))
                w_tools[tname] = w_tools.get(tname, 0) + 1
                tool_counts[tname] = tool_counts.get(tname, 0) + 1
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
                            routed_skills.append(str(val))
            if "timeout" in ev_type.lower() or "timeout" in str(ev.get("error", "")).lower():
                timeouts += 1
            if ev.get("error") or "error" in ev_type.lower():
                errors += 1

        worker_summaries.append({
            "file": p.name,
            "worker_index": hdr.get("worker_index"),
            "status": hdr.get("status"),
            "elapsed_seconds": hdr.get("time_taken_seconds"),
            "subtask_preview": str(hdr.get("subtask", ""))[:220],
            "tool_counts": w_tools,
        })

    return {
        "worker_count": len(traj_paths),
        "tool_counts": tool_counts,
        "routed_skills": sorted(set(routed_skills)),
        "timeout_events": timeouts,
        "error_events": errors,
        "workers": worker_summaries,
    }


def recover_output_from_workboard(workboard_path: Path) -> str:
    """Recover concatenated worker results from a workboard if the outer task timed out."""
    if not workboard_path.exists():
        return ""
    text = workboard_path.read_text(encoding="utf-8", errors="replace")
    slots = re.findall(r"<t\d+_result>(.*?)</t\d+_result>", text, flags=re.DOTALL)
    non_empty = [s.strip() for s in slots if s.strip()]
    if not non_empty:
        return ""

    # Try merging markdown tables across slots cleanly (keeping header once)
    header_line: str | None = None
    sep_line: str | None = None
    data_rows: list[str] = []
    seen_rows: set[str] = set()
    for slot in non_empty:
        lines = [ln.strip() for ln in slot.splitlines() if ln.strip().startswith("|")]
        if len(lines) < 2:
            continue
        idx = 0
        if len(lines) >= 2 and re.match(r"^[\s|:\-]+$", lines[1]):
            if header_line is None:
                header_line, sep_line = lines[0], lines[1]
            idx = 2
        for ln in lines[idx:]:
            if re.match(r"^[\s|:\-]+$", ln):
                continue
            key = norm_str(ln)
            if key not in seen_rows:
                seen_rows.add(key)
                data_rows.append(ln)

    if header_line and sep_line and data_rows:
        return "\n".join([header_line, sep_line] + data_rows)
    return "\n\n".join(non_empty)
