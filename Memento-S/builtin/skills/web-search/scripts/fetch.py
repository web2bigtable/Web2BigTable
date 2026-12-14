"""Fast-first 3-tier URL fetcher with Markdown table preservation and loop guardrails.

Tier 1: Direct HTTP via httpx + BeautifulSoup HTML-to-Markdown (milliseconds, preserves <table>)
Tier 2: crawl4ai headless browser (only when Tier 1 returns JS shell / blocked / too short)
Tier 3: r.jina.ai Markdown reader fallback (when browser unavailable or blocked)
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx
from bs4 import BeautifulSoup, Tag

_DOWNLOAD_LIKE_EXTENSIONS = {
    ".7z", ".bz2", ".csv", ".doc", ".docx", ".gz", ".jsonl", ".parquet",
    ".pdf", ".ppt", ".pptx", ".rar", ".tar", ".tgz", ".tsv", ".xls",
    ".xlsx", ".xml", ".xz", ".zip",
}
_DEFAULT_FETCH_BLOCK_SUBSTRINGS = "arxiv.org/src/,/download?,download=1,download=true"
_DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
}


def _int_env(name: str, default: int, *, minimum: int = 1, maximum: int = 200000) -> int:
    try:
        value = int(str(os.getenv(name, str(default))).strip())
    except Exception:
        value = default
    return max(minimum, min(maximum, value))


def _guard_state_path() -> Path:
    raw = str(os.getenv("WEB_FETCH_GUARD_STATE_FILE") or "").strip()
    p = Path(raw).expanduser() if raw else Path(".agent") / "web_fetch_guard_state.json"
    p = p.resolve() if p.is_absolute() else (Path.cwd() / p).resolve()
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _load_state(path: Path) -> dict:
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {"url": {}, "host": {}}


def _save_state(path: Path, state: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _normalize_url(raw_url: str) -> tuple[str, str, str] | None:
    text = str(raw_url or "").strip()
    if not text:
        return None
    try:
        parsed = urlsplit(text)
    except Exception:
        return None
    scheme = (parsed.scheme or "").lower()
    if scheme not in {"http", "https"}:
        return None
    host = (parsed.netloc or "").strip().lower()
    if not host:
        return None
    if host.startswith("www."):
        host = host[4:]
    path = parsed.path or "/"
    query = urlencode(sorted(parse_qsl(parsed.query, keep_blank_values=True)))
    normalized = urlunsplit((scheme, host, path, query, ""))
    return normalized, path.lower(), host


def _is_download_like(normalized_url: str, path_lower: str) -> tuple[bool, str]:
    blocks = tuple(
        token.strip().lower()
        for token in str(os.getenv("WEB_FETCH_BLOCK_SUBSTRINGS") or _DEFAULT_FETCH_BLOCK_SUBSTRINGS).split(",")
        if token.strip()
    )
    low = normalized_url.lower()
    for token in blocks:
        if token and token in low:
            return True, f"blocked_pattern:{token}"
    if "/src/" in path_lower:
        return True, "download_source_path"
    for ext in _DOWNLOAD_LIKE_EXTENSIONS:
        if path_lower.endswith(ext):
            return True, f"download_extension:{ext}"
    try:
        for key, value in parse_qsl(urlsplit(normalized_url).query, keep_blank_values=True):
            k = key.lower()
            v = value.lower()
            if k in {"download", "attachment", "filename", "file", "format"}:
                if k == "format" and v in {"html", "htm", "md", "txt"}:
                    continue
                return True, f"download_query:{k}"
    except Exception:
        pass
    return False, ""


def _enforce_fetch_guard(raw_url: str) -> tuple[bool, str]:
    normalized = _normalize_url(raw_url)
    if normalized is None:
        return False, "invalid_or_unsupported_url"
    url_key, path_lower, host_key = normalized

    blocked, reason = _is_download_like(url_key, path_lower)
    if blocked:
        return False, f"blocked download-like URL ({reason}); use skill `download`"

    url_limit = _int_env("WEB_FETCH_MAX_REPEAT_PER_URL", 4, minimum=1, maximum=50)
    host_limit = _int_env("WEB_FETCH_MAX_PER_HOST", 15, minimum=2, maximum=200)

    state_path = _guard_state_path()
    state = _load_state(state_path)
    url_counts = state.get("url") if isinstance(state.get("url"), dict) else {}
    host_counts = state.get("host") if isinstance(state.get("host"), dict) else {}
    if len(url_counts) > 2048:
        url_counts = {}
    if len(host_counts) > 1024:
        host_counts = {}

    url_seen = int(url_counts.get(url_key, 0)) + 1
    host_seen = int(host_counts.get(host_key, 0)) + 1
    url_counts[url_key] = url_seen
    host_counts[host_key] = host_seen
    state["url"] = url_counts
    state["host"] = host_counts
    try:
        _save_state(state_path, state)
    except Exception:
        pass

    if url_seen > url_limit:
        return False, f"duplicate_fetch_blocked: URL already fetched {url_seen - 1} times"
    if host_seen > host_limit:
        return False, f"host_fetch_limit_reached: host {host_key} already fetched {host_seen - 1} times"
    return True, ""


def _table_to_markdown(table: Tag) -> str:
    rows: list[list[str]] = []
    for tr in table.find_all("tr"):
        cells = [
            re.sub(r"\s+", " ", cell.get_text(" ", strip=True)).replace("|", "\\|")
            for cell in tr.find_all(["th", "td"])
        ]
        if any(cells):
            rows.append(cells)
    if not rows:
        return ""
    max_cols = max(len(r) for r in rows)
    norm_rows = [r + [""] * (max_cols - len(r)) for r in rows]
    lines = [
        "| " + " | ".join(norm_rows[0]) + " |",
        "| " + " | ".join(["---"] * max_cols) + " |",
    ]
    for r in norm_rows[1:]:
        lines.append("| " + " | ".join(r) + " |")
    return "\n" + "\n".join(lines) + "\n"


def _html_to_clean_markdown(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "iframe", "nav", "footer", "aside"]):
        tag.decompose()

    # Convert HTML tables to Markdown tables in-place before extracting text
    for table in soup.find_all("table"):
        md = _table_to_markdown(table)
        if md:
            table.replace_with(soup.new_string(md))

    # Preserve heading hierarchy
    for lvl in range(1, 5):
        for h in soup.find_all(f"h{lvl}"):
            txt = re.sub(r"\s+", " ", h.get_text(" ", strip=True))
            if txt:
                h.replace_with(soup.new_string(f"\n{'#' * lvl} {txt}\n"))

    root = soup.find("main") or soup.find("article") or soup.body or soup
    text = root.get_text("\n")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.splitlines()]
    cleaned: list[str] = []
    blank = 0
    for ln in lines:
        if not ln:
            blank += 1
            if blank <= 1:
                cleaned.append("")
        else:
            blank = 0
            cleaned.append(ln)
    return "\n".join(cleaned).strip()


def _looks_like_js_block(text: str) -> bool:
    if len(text.strip()) < 220:
        return True
    low = text[:1500].lower()
    block_markers = (
        "enable javascript",
        "just a moment...",
        "checking your browser",
        "access denied",
        "captcha",
        "please verify you are a human",
    )
    return any(m in low for m in block_markers)


async def _tier1_http_fetch(url: str, timeout: float = 15.0) -> str | None:
    try:
        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=timeout,
            headers=_DEFAULT_HEADERS,
        ) as client:
            resp = await client.get(url)
            if resp.status_code >= 400:
                return None
            ctype = (resp.headers.get("content-type") or "").lower()
            if "text/plain" in ctype or "application/json" in ctype or "text/markdown" in ctype:
                return resp.text.strip()
            if "html" in ctype or "<html" in resp.text[:500].lower():
                return _html_to_clean_markdown(resp.text)
            return resp.text.strip()
    except Exception:
        return None


async def _tier2_crawl4ai_fetch(url: str) -> str | None:
    if str(os.getenv("WEB_FETCH_DISABLE_BROWSER", "")).strip().lower() in {"1", "true", "yes"}:
        return None
    try:
        from crawl4ai import AsyncWebCrawler

        async with AsyncWebCrawler(verbose=False) as crawler:
            result = await asyncio.wait_for(crawler.arun(url=url), timeout=20.0)
            if result and getattr(result, "success", False):
                return (getattr(result, "markdown", None) or getattr(result, "cleaned_html", None) or "").strip()
    except Exception:
        return None
    return None


async def _tier3_jina_fetch(url: str, timeout: float = 15.0) -> str | None:
    try:
        jina_url = f"https://r.jina.ai/{url}"
        headers = {"Accept": "text/markdown", "User-Agent": _DEFAULT_HEADERS["User-Agent"]}
        async with httpx.AsyncClient(follow_redirects=True, timeout=timeout, headers=headers) as client:
            resp = await client.get(jina_url)
            if resp.status_code == 200 and len(resp.text.strip()) > 100:
                return resp.text.strip()
    except Exception:
        return None
    return None


async def fetch_url(url: str, max_chars: int | None = None) -> str:
    """Fetch URL content via fast-first 3-tier strategy."""
    allowed, reason = _enforce_fetch_guard(url)
    if not allowed:
        return f"[fetch_guard] {reason}"

    budget = max_chars or _int_env("WEB_FETCH_MAX_CHARS", 8000, minimum=500, maximum=100000)

    # Tier 1: Fast HTTP + BeautifulSoup (milliseconds, preserves tables)
    content = await _tier1_http_fetch(url)
    source_tier = "http"

    # Tier 2: Browser fallback only if Tier 1 failed or returned a JS shell
    if not content or _looks_like_js_block(content):
        t2 = await _tier2_crawl4ai_fetch(url)
        if t2 and len(t2) > len(content or ""):
            content = t2
            source_tier = "crawl4ai"

    # Tier 3: Jina Markdown reader fallback
    if not content or _looks_like_js_block(content):
        t3 = await _tier3_jina_fetch(url)
        if t3 and len(t3) > len(content or ""):
            content = t3
            source_tier = "jina"

    if not content:
        return f"[fetch_error] Unable to retrieve readable content from {url}. Try another source URL."

    if len(content) > budget:
        content = (
            content[:budget]
            + f"\n\n[truncated at {budget}/{len(content)} chars via {source_tier}; "
            "pass a larger max_chars argument if more content is needed]"
        )
    return content


if __name__ == "__main__":
    import argparse
    import sys

    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("pos_url", nargs="?", default=None)
    ap.add_argument("pos_limit", nargs="?", default=None)
    ap.add_argument("--url", "-u", dest="opt_url", default=None)
    ap.add_argument("--max_chars", "--limit", "-m", dest="opt_limit", default=None)
    known, _ = ap.parse_known_args()
    target_url = known.opt_url or known.pos_url
    if not target_url:
        print("Usage: fetch.py <url> [max_chars]")
        sys.exit(1)
    raw_lim = known.opt_limit or known.pos_limit
    try:
        limit = int(raw_lim) if raw_lim is not None else None
    except Exception:
        limit = None
    print(asyncio.run(fetch_url(target_url, max_chars=limit)))
