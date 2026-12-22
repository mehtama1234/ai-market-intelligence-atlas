from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_crosswalk import (  # noqa: E402
    DOMAIN_CONFIG,
    EXPECTED_SQLITE_SHA256,
    assign_posting_primary_domain,
    compute_sha256,
)
from build_role_matrix import (  # noqa: E402
    JOB_FAMILY_DEFS,
    classify_posting_job_family,
)
from validate_corpus import (  # noqa: E402
    scan_banned_cliches,
    scan_unexplained_acronyms,
    validate_plain_copy,
)

DEFAULT_DB_PATH = Path(
    r"C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite"
)
DEFAULT_PANEL_PATH = Path(
    r"C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\config\matched-panel.json"
)
DEFAULT_CACHE_PATH = ROOT_DIR / "data" / "cache" / "ats_delta_snapshot.json"
DEFAULT_OUTPUT_PATH = ROOT_DIR / "data" / "ats_deltas.json"
DEFAULT_SCHEMA_PATH = ROOT_DIR / "schemas" / "ats_deltas.schema.json"

ALL_DOMAINS: tuple[str, ...] = tuple(d["domain_id"] for d in DOMAIN_CONFIG)
ALL_FAMILIES: tuple[str, ...] = tuple(jf["family_id"] for jf in JOB_FAMILY_DEFS)

DOMAIN_META: dict[str, dict[str, str]] = {
    d["domain_id"]: {"name": d["name"], "plain_name": d["plain_name"]}
    for d in DOMAIN_CONFIG
}
FAMILY_META: dict[str, dict[str, str]] = {
    jf["family_id"]: {"name": jf["name"], "plain_name": jf["plain_name"]}
    for jf in JOB_FAMILY_DEFS
}

USER_AGENT = "ai-market-intelligence-atlas/1.0 (+https://github.com/ai-market-intelligence-atlas)"
TRANSIENT_HTTP_CODES = frozenset({429, 500, 502, 503, 504})

GREENHOUSE_HOSTS = frozenset(
    {
        "boards.greenhouse.io",
        "job-boards.greenhouse.io",
        "boards.eu.greenhouse.io",
        "job-boards.eu.greenhouse.io",
    }
)
GREENHOUSE_EU_HOSTS = frozenset(
    {
        "boards.eu.greenhouse.io",
        "job-boards.eu.greenhouse.io",
    }
)
LEVER_HOSTS = frozenset({"jobs.lever.co", "jobs.eu.lever.co"})


def utc_now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_ats_board(source_url: str) -> tuple[str, str, str] | None:
    """Parse (provider, raw_board_slug, host) from a public Ashby/Greenhouse/Lever posting URL."""
    parsed = urllib.parse.urlparse((source_url or "").strip())
    host = parsed.netloc.lower()
    parts = [p for p in parsed.path.split("/") if p]
    if host == "jobs.ashbyhq.com" and parts:
        return ("ashby", parts[0], host)
    if host in GREENHOUSE_HOSTS and parts:
        if parts[0].lower() == "embed":
            qs = urllib.parse.parse_qs(parsed.query)
            if qs.get("for"):
                return ("greenhouse", qs["for"][0], host)
        return ("greenhouse", parts[0], host)
    if host in LEVER_HOSTS and parts:
        return ("lever", parts[0], host)
    return None


def normalize_board_key(provider: str, board: str) -> tuple[str, str]:
    unquoted = urllib.parse.unquote(board).strip().lower()
    return (provider.strip().lower(), unquoted)


def unquote_board_slug(board: str) -> str:
    return urllib.parse.unquote(board).strip()


def canonicalize_posting_url(url: str) -> str:
    """Strip query/fragment, lowercase scheme+host, collapse Greenhouse host variants, unquote path."""
    raw = (url or "").strip()
    if not raw:
        return ""
    parsed = urllib.parse.urlparse(raw)
    scheme = (parsed.scheme or "https").lower()
    host = parsed.netloc.lower()
    if host in GREENHOUSE_HOSTS:
        host = "boards.greenhouse.io"
    elif host in LEVER_HOSTS:
        host = "jobs.lever.co"
    path = urllib.parse.unquote(parsed.path or "").strip().rstrip("/").lower()
    return f"{scheme}://{host}{path}"


def normalize_title(title: str) -> str:
    return " ".join((title or "").strip().lower().split())


def build_board_api_url(provider: str, unquoted_board: str, *, eu_greenhouse: bool = False) -> str:
    encoded_board = urllib.parse.quote(unquoted_board, safe="")
    if provider == "greenhouse":
        api_host = "boards-api.eu.greenhouse.io" if eu_greenhouse else "boards-api.greenhouse.io"
        return f"https://{api_host}/v1/boards/{encoded_board}/jobs?content=true"
    if provider == "ashby":
        return f"https://api.ashbyhq.com/posting-api/job-board/{encoded_board}"
    if provider == "lever":
        return f"https://api.lever.co/v0/postings/{encoded_board}?mode=json"
    raise ValueError(f"Unsupported ATS provider: {provider!r}")


def _extract_live_jobs(provider: str, payload: Any) -> list[dict[str, str]]:
    jobs_out: list[dict[str, str]] = []
    if provider == "greenhouse":
        if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
            raise ValueError("Unexpected Greenhouse JSON shape (missing 'jobs' list)")
        for item in payload["jobs"]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            url = str(item.get("absolute_url") or "").strip()
            if not title and not url:
                continue
            depts = [
                str(d.get("name")).strip()
                for d in (item.get("departments") or [])
                if isinstance(d, dict) and d.get("name")
            ]
            jobs_out.append(
                {
                    "title": title,
                    "url": url,
                    "department": ", ".join(depts),
                }
            )
        return jobs_out

    if provider == "ashby":
        if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
            raise ValueError("Unexpected Ashby JSON shape (missing 'jobs' list)")
        for item in payload["jobs"]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            url = str(item.get("jobUrl") or item.get("applyUrl") or "").strip()
            if not title and not url:
                continue
            dept = str(item.get("department") or item.get("team") or "").strip()
            jobs_out.append(
                {
                    "title": title,
                    "url": url,
                    "department": dept,
                }
            )
        return jobs_out

    if provider == "lever":
        if not isinstance(payload, list):
            raise ValueError("Unexpected Lever JSON shape (expected list)")
        for item in payload:
            if not isinstance(item, dict):
                continue
            title = str(item.get("text") or "").strip()
            url = str(item.get("hostedUrl") or item.get("applyUrl") or "").strip()
            if not title and not url:
                continue
            cats = item.get("categories") or {}
            dept = ""
            if isinstance(cats, dict):
                dept = str(cats.get("department") or cats.get("team") or "").strip()
            jobs_out.append(
                {
                    "title": title,
                    "url": url,
                    "department": dept,
                }
            )
        return jobs_out

    raise ValueError(f"Unsupported provider {provider!r}")


def _http_get_json(url: str, timeout: float, max_retries: int = 2) -> tuple[int, Any]:
    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = int(resp.status)
                raw = resp.read().decode("utf-8", errors="replace")
                stripped = raw.lstrip().lower()
                if stripped.startswith("<!doctype") or stripped.startswith("<html"):
                    raise ValueError("HTML shell returned instead of JSON")
                data = json.loads(raw)
                return status, data
        except urllib.error.HTTPError as exc:
            if exc.code in TRANSIENT_HTTP_CODES and attempt < max_retries:
                time.sleep(0.5 * (2**attempt))
                last_exc = exc
                continue
            raise
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            if attempt < max_retries:
                time.sleep(0.5 * (2**attempt))
                last_exc = exc
                continue
            raise
    assert last_exc is not None
    raise last_exc


def fetch_single_board(board_spec: dict[str, Any], timeout: float = 15.0) -> dict[str, Any]:
    provider = board_spec["provider"]
    unquoted_board = board_spec["unquoted_board"]
    has_eu_host = bool(board_spec.get("has_eu_host", False))
    api_url = build_board_api_url(provider, unquoted_board, eu_greenhouse=False)
    fetched_at = utc_now_iso()

    try:
        try:
            status, payload = _http_get_json(api_url, timeout=timeout)
        except urllib.error.HTTPError as exc:
            if provider == "greenhouse" and has_eu_host and exc.code == 404:
                eu_url = build_board_api_url(provider, unquoted_board, eu_greenhouse=True)
                status, payload = _http_get_json(eu_url, timeout=timeout)
                api_url = eu_url
            else:
                raise
        live_jobs = _extract_live_jobs(provider, payload)
        return {
            "board_status": "ok",
            "http_status": status,
            "api_url": api_url,
            "fetched_at_utc": fetched_at,
            "live_jobs": live_jobs,
            "error_detail": None,
        }
    except urllib.error.HTTPError as exc:
        return {
            "board_status": "http_error",
            "http_status": int(exc.code),
            "api_url": api_url,
            "fetched_at_utc": fetched_at,
            "live_jobs": None,
            "error_detail": f"HTTP {exc.code}",
        }
    except ValueError as exc:
        return {
            "board_status": "http_error",
            "http_status": 200,
            "api_url": api_url,
            "fetched_at_utc": fetched_at,
            "live_jobs": None,
            "error_detail": str(exc),
        }
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {
            "board_status": "network_error",
            "http_status": None,
            "api_url": api_url,
            "fetched_at_utc": fetched_at,
            "live_jobs": None,
            "error_detail": str(exc),
        }


def load_baseline_universe(
    db_path: Path,
    panel_path: Path,
) -> dict[str, Any]:
    """Load and deduplicate baseline postings and boards from read-only SQLite + matched-panel.json."""
    if not db_path.exists():
        raise FileNotFoundError(f"Missing required reference database: {db_path}")
    if not panel_path.exists():
        raise FileNotFoundError(f"Missing required matched-panel config: {panel_path}")

    pre_sha = compute_sha256(db_path)
    if pre_sha != EXPECTED_SQLITE_SHA256:
        raise RuntimeError(
            f"SQLite SHA-256 mismatch before read: {pre_sha} != {EXPECTED_SQLITE_SHA256}"
        )

    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT posting_id, canonical_url, source_url, company, title,
                   canonical_theme_id, raw_subthemes_json, evidence_spans_json
            FROM postings
            ORDER BY posting_id
            """
        ).fetchall()
    finally:
        conn.close()

    panel_doc = json.loads(panel_path.read_text(encoding="utf-8"))
    panel_sources = panel_doc.get("sources", [])

    boards_map: dict[tuple[str, str], dict[str, Any]] = {}
    custom_map: dict[tuple[str, str], dict[str, Any]] = {}
    all_companies: set[str] = set()
    public_companies: set[str] = set()
    custom_companies: set[str] = set()

    for r in rows:
        item = {
            "posting_id": r["posting_id"],
            "canonical_url": r["canonical_url"],
            "source_url": r["source_url"],
            "company": r["company"],
            "title": r["title"],
            "canonical_theme_id": r["canonical_theme_id"],
            "raw_subthemes_json": r["raw_subthemes_json"] or "[]",
            "evidence_spans_json": r["evidence_spans_json"] or "[]",
        }
        dom_id = assign_posting_primary_domain(item)
        jf_id = classify_posting_job_family(item, dom_id)
        item["domain_id"] = dom_id
        item["family_id"] = jf_id
        item["canon_url"] = canonicalize_posting_url(r["source_url"] or r["canonical_url"])
        item["norm_title"] = normalize_title(r["title"])
        all_companies.add(r["company"])

        parsed = parse_ats_board(r["source_url"])
        if parsed is not None:
            provider, raw_board, host = parsed
            key = normalize_board_key(provider, raw_board)
            unquoted = unquote_board_slug(raw_board)
            public_companies.add(r["company"])
            entry = boards_map.get(key)
            if entry is None:
                entry = {
                    "key": key,
                    "provider": provider,
                    "norm_board": key[1],
                    "unquoted_board": unquoted,
                    "has_eu_host": host in GREENHOUSE_EU_HOSTS,
                    "in_matched_panel": False,
                    "panel_company": None,
                    "panel_theme_id": None,
                    "company_counts": Counter(),
                    "theme_counts": Counter(),
                    "postings": [],
                }
                boards_map[key] = entry
            elif host in GREENHOUSE_EU_HOSTS:
                entry["has_eu_host"] = True
            entry["company_counts"][r["company"]] += 1
            entry["theme_counts"][r["canonical_theme_id"]] += 1
            entry["postings"].append(item)
        else:
            host = urllib.parse.urlparse(r["source_url"] or "").netloc.lower() or "custom-portal"
            ckey = (r["company"], host)
            custom_companies.add(r["company"])
            centry = custom_map.get(ckey)
            if centry is None:
                centry = {
                    "provider": "custom",
                    "board": host,
                    "company": r["company"],
                    "postings": [],
                }
                custom_map[ckey] = centry
            centry["postings"].append(item)

    # Merge matched-panel.json boards using the exact same deduplication key
    for src in panel_sources:
        provider = str(src["provider"]).strip().lower()
        raw_board = str(src["board"]).strip()
        key = normalize_board_key(provider, raw_board)
        unquoted = unquote_board_slug(raw_board)
        entry = boards_map.get(key)
        if entry is None:
            boards_map[key] = {
                "key": key,
                "provider": provider,
                "norm_board": key[1],
                "unquoted_board": unquoted,
                "has_eu_host": False,
                "in_matched_panel": True,
                "panel_company": str(src["company"]).strip(),
                "panel_theme_id": str(src.get("theme_id") or "T03").strip(),
                "company_counts": Counter(),
                "theme_counts": Counter(),
                "postings": [],
            }
        else:
            entry["in_matched_panel"] = True
            entry["panel_company"] = str(src["company"]).strip()
            entry["panel_theme_id"] = str(src.get("theme_id") or "T03").strip()
            # Prefer mixed-case panel slug when available (e.g. "Hippocratic AI", "WRITER")
            if unquoted.lower() == entry["unquoted_board"].lower():
                entry["unquoted_board"] = unquoted

    # Finalize canonical company name and default theme per board
    boards_list: list[dict[str, Any]] = []
    for key in sorted(boards_map.keys()):
        entry = boards_map[key]
        if entry["company_counts"]:
            canonical_company = sorted(
                entry["company_counts"].items(), key=lambda kv: (-kv[1], kv[0])
            )[0][0]
            default_theme = sorted(
                entry["theme_counts"].items(), key=lambda kv: (-kv[1], kv[0])
            )[0][0]
        else:
            canonical_company = entry["panel_company"] or entry["unquoted_board"]
            default_theme = entry["panel_theme_id"] or "T03"

        entry["company"] = canonical_company
        entry["default_theme_id"] = default_theme
        boards_list.append(entry)

    custom_list = [custom_map[k] for k in sorted(custom_map.keys())]

    post_sha = compute_sha256(db_path)
    if post_sha != EXPECTED_SQLITE_SHA256:
        raise RuntimeError(
            f"SQLite SHA-256 changed after read: {post_sha} != {EXPECTED_SQLITE_SHA256}"
        )

    total_public_postings = sum(len(b["postings"]) for b in boards_list)
    total_custom_postings = sum(len(c["postings"]) for c in custom_list)
    if total_public_postings + total_custom_postings != len(rows):
        raise RuntimeError(
            f"Baseline partition mismatch: {total_public_postings} + {total_custom_postings} != {len(rows)}"
        )

    return {
        "total_postings": len(rows),
        "total_companies": len(all_companies),
        "public_ats_companies": len(public_companies),
        "public_ats_baseline_postings": total_public_postings,
        "custom_portal_companies": len(custom_companies),
        "custom_portal_postings": total_custom_postings,
        "boards": boards_list,
        "custom_portals": custom_list,
    }


def match_board_postings(
    board_entry: dict[str, Any],
    live_jobs: list[dict[str, str]],
) -> dict[str, Any]:
    """Strictly per-board 1-to-1 matching by canonical URL first, then normalized title."""
    baseline_posts = board_entry["postings"]
    matched_baseline_idx: set[int] = set()
    matched_live_idx: set[int] = set()

    # Index baseline postings by canon_url for O(1) lookup
    base_by_url: dict[str, list[int]] = defaultdict(list)
    for b_idx, b in enumerate(baseline_posts):
        if b["canon_url"]:
            base_by_url[b["canon_url"]].append(b_idx)

    # Pass 1: exact canonical URL match within this board only
    for l_idx, lj in enumerate(live_jobs):
        l_url = canonicalize_posting_url(lj.get("url", ""))
        if not l_url:
            continue
        candidates = base_by_url.get(l_url)
        if candidates:
            for b_idx in candidates:
                if b_idx not in matched_baseline_idx:
                    matched_baseline_idx.add(b_idx)
                    matched_live_idx.add(l_idx)
                    break

    # Pass 2: fallback normalized title match within this board only
    base_by_title: dict[str, list[int]] = defaultdict(list)
    for b_idx, b in enumerate(baseline_posts):
        if b_idx not in matched_baseline_idx and b["norm_title"]:
            base_by_title[b["norm_title"]].append(b_idx)

    for l_idx, lj in enumerate(live_jobs):
        if l_idx in matched_live_idx:
            continue
        l_title = normalize_title(lj.get("title", ""))
        if not l_title:
            continue
        candidates = base_by_title.get(l_title)
        if candidates:
            for b_idx in candidates:
                if b_idx not in matched_baseline_idx:
                    matched_baseline_idx.add(b_idx)
                    matched_live_idx.add(l_idx)
                    break

    retained_by_dom: Counter[str] = Counter()
    retained_by_jf: Counter[str] = Counter()
    removed_by_dom: Counter[str] = Counter()
    removed_by_jf: Counter[str] = Counter()
    added_by_dom: Counter[str] = Counter()
    added_by_jf: Counter[str] = Counter()

    for b_idx, b in enumerate(baseline_posts):
        if b_idx in matched_baseline_idx:
            retained_by_dom[b["domain_id"]] += 1
            retained_by_jf[b["family_id"]] += 1
        else:
            removed_by_dom[b["domain_id"]] += 1
            removed_by_jf[b["family_id"]] += 1

    company_name = board_entry["company"]
    default_theme = board_entry["default_theme_id"]
    for l_idx, lj in enumerate(live_jobs):
        if l_idx in matched_live_idx:
            continue
        dept = lj.get("department", "")
        sub_json = json.dumps([dept]) if dept else "[]"
        synth_posting = {
            "company": company_name,
            "title": lj.get("title", ""),
            "canonical_theme_id": default_theme,
            "raw_subthemes_json": sub_json,
            "evidence_spans_json": "[]",
        }
        dom_id = assign_posting_primary_domain(synth_posting)
        jf_id = classify_posting_job_family(synth_posting, dom_id)
        added_by_dom[dom_id] += 1
        added_by_jf[jf_id] += 1

    retained_count = len(matched_baseline_idx)
    removed_count = len(baseline_posts) - retained_count
    added_count = len(live_jobs) - len(matched_live_idx)

    return {
        "live_count": len(live_jobs),
        "retained_count": retained_count,
        "removed_count": removed_count,
        "added_count": added_count,
        "net_delta": added_count - removed_count,
        "retained_by_domain": dict(sorted(retained_by_dom.items())),
        "retained_by_family": dict(sorted(retained_by_jf.items())),
        "removed_by_domain": dict(sorted(removed_by_dom.items())),
        "removed_by_family": dict(sorted(removed_by_jf.items())),
        "added_by_domain": dict(sorted(added_by_dom.items())),
        "added_by_family": dict(sorted(added_by_jf.items())),
    }


def _count_by_dim(postings: list[dict[str, Any]], key: str) -> dict[str, int]:
    c = Counter(p[key] for p in postings)
    return {k: int(c[k]) for k in sorted(c.keys())}


def refresh_snapshot_cache(
    db_path: Path,
    panel_path: Path,
    cache_path: Path,
    workers: int = 12,
    timeout: float = 15.0,
) -> dict[str, Any]:
    """Query live public Ashby/Greenhouse/Lever endpoints and persist self-contained snapshot cache."""
    universe = load_baseline_universe(db_path=db_path, panel_path=panel_path)
    boards = universe["boards"]

    fetch_results: dict[tuple[str, str], dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        future_map = {
            pool.submit(fetch_single_board, b, timeout): b["key"]
            for b in boards
        }
        for fut in as_completed(future_map):
            bkey = future_map[fut]
            fetch_results[bkey] = fut.result()

    board_snapshots: list[dict[str, Any]] = []
    for b in boards:
        res = fetch_results[b["key"]]
        base_by_dom = _count_by_dim(b["postings"], "domain_id")
        base_by_jf = _count_by_dim(b["postings"], "family_id")
        base_count = len(b["postings"])

        snap: dict[str, Any] = {
            "provider": b["provider"],
            "board": b["unquoted_board"],
            "norm_board": b["norm_board"],
            "company": b["company"],
            "in_matched_panel": b["in_matched_panel"],
            "default_theme_id": b["default_theme_id"],
            "board_status": res["board_status"],
            "http_status": res["http_status"],
            "api_url": res["api_url"],
            "fetched_at_utc": res["fetched_at_utc"],
            "error_detail": res["error_detail"],
            "baseline_count": base_count,
            "baseline_postings_by_domain": base_by_dom,
            "baseline_postings_by_family": base_by_jf,
        }

        if res["board_status"] == "ok":
            matched = match_board_postings(b, res["live_jobs"] or [])
            snap.update(
                {
                    "live_count": matched["live_count"],
                    "added_count": matched["added_count"],
                    "removed_count": matched["removed_count"],
                    "retained_count": matched["retained_count"],
                    "net_delta": matched["net_delta"],
                    "retained_by_domain": matched["retained_by_domain"],
                    "retained_by_family": matched["retained_by_family"],
                    "removed_by_domain": matched["removed_by_domain"],
                    "removed_by_family": matched["removed_by_family"],
                    "added_by_domain": matched["added_by_domain"],
                    "added_by_family": matched["added_by_family"],
                }
            )
        else:
            snap.update(
                {
                    "live_count": None,
                    "added_count": None,
                    "removed_count": None,
                    "retained_count": None,
                    "net_delta": None,
                    "retained_by_domain": {},
                    "retained_by_family": {},
                    "removed_by_domain": {},
                    "removed_by_family": {},
                    "added_by_domain": {},
                    "added_by_family": {},
                }
            )
        board_snapshots.append(snap)

    custom_snapshots: list[dict[str, Any]] = []
    custom_dom_totals: Counter[str] = Counter()
    custom_jf_totals: Counter[str] = Counter()
    for c in universe["custom_portals"]:
        c_by_dom = _count_by_dim(c["postings"], "domain_id")
        c_by_jf = _count_by_dim(c["postings"], "family_id")
        custom_dom_totals.update(c_by_dom)
        custom_jf_totals.update(c_by_jf)
        custom_snapshots.append(
            {
                "provider": "custom",
                "board": c["board"],
                "company": c["company"],
                "board_status": "custom_portal_skipped",
                "http_status": None,
                "baseline_count": len(c["postings"]),
                "live_count": None,
                "added_count": None,
                "removed_count": None,
                "retained_count": None,
                "net_delta": None,
                "fetched_at_utc": None,
                "baseline_postings_by_domain": c_by_dom,
                "baseline_postings_by_family": c_by_jf,
            }
        )

    snapshot_payload = {
        "schema_version": "1.0.0",
        "captured_at_utc": utc_now_iso(),
        "sqlite_sha256": EXPECTED_SQLITE_SHA256,
        "baseline_totals": {
            "postings": universe["total_postings"],
            "companies": universe["total_companies"],
            "public_ats_boards": len(board_snapshots),
            "public_ats_companies": universe["public_ats_companies"],
            "public_ats_baseline_postings": universe["public_ats_baseline_postings"],
            "custom_portal_companies": universe["custom_portal_companies"],
            "custom_portal_postings": universe["custom_portal_postings"],
        },
        "custom_portal_baseline": {
            "companies": universe["custom_portal_companies"],
            "postings": universe["custom_portal_postings"],
            "by_domain": {k: int(custom_dom_totals[k]) for k in ALL_DOMAINS if custom_dom_totals[k] > 0},
            "by_family": {k: int(custom_jf_totals[k]) for k in ALL_FAMILIES if custom_jf_totals[k] > 0},
        },
        "domain_metadata": [
            {"domain_id": d, "name": DOMAIN_META[d]["name"], "plain_name": DOMAIN_META[d]["plain_name"]}
            for d in ALL_DOMAINS
        ],
        "job_family_metadata": [
            {"family_id": jf, "name": FAMILY_META[jf]["name"], "plain_name": FAMILY_META[jf]["plain_name"]}
            for jf in ALL_FAMILIES
        ],
        "board_snapshots": board_snapshots,
        "custom_portal_snapshots": custom_snapshots,
    }

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(snapshot_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return snapshot_payload


def build_ats_deltas_from_cache(cache_path: Path) -> dict[str, Any]:
    """Deterministically compile data/ats_deltas.json from data/cache/ats_delta_snapshot.json."""
    if not cache_path.exists():
        raise FileNotFoundError(
            f"Missing ATS snapshot cache {cache_path}. Run with --refresh first to populate it."
        )
    cache = json.loads(cache_path.read_text(encoding="utf-8"))

    baseline_totals = cache["baseline_totals"]
    board_snaps = cache["board_snapshots"]
    custom_snaps = cache["custom_portal_snapshots"]

    dom_meta = {m["domain_id"]: m for m in cache.get("domain_metadata", [])} or DOMAIN_META
    jf_meta = {m["family_id"]: m for m in cache.get("job_family_metadata", [])} or FAMILY_META

    dom_base: Counter[str] = Counter()
    dom_polled_ok_base: Counter[str] = Counter()
    dom_custom_base: Counter[str] = Counter()
    dom_failed_base: Counter[str] = Counter()
    dom_retained: Counter[str] = Counter()
    dom_removed: Counter[str] = Counter()
    dom_added: Counter[str] = Counter()

    jf_base: Counter[str] = Counter()
    jf_polled_ok_base: Counter[str] = Counter()
    jf_custom_base: Counter[str] = Counter()
    jf_failed_base: Counter[str] = Counter()
    jf_retained: Counter[str] = Counter()
    jf_removed: Counter[str] = Counter()
    jf_added: Counter[str] = Counter()

    boards_attempted = len(board_snaps)
    boards_succeeded = 0
    boards_failed = 0
    live_observed_total = 0
    polled_ok_base_total = 0
    added_total = 0
    removed_total = 0
    retained_total = 0

    board_receipts: list[dict[str, Any]] = []

    for b in board_snaps:
        status = b["board_status"]
        b_dom = b.get("baseline_postings_by_domain", {})
        b_jf = b.get("baseline_postings_by_family", {})
        for did, cnt in b_dom.items():
            dom_base[did] += int(cnt)
        for jfid, cnt in b_jf.items():
            jf_base[jfid] += int(cnt)

        if status == "ok":
            boards_succeeded += 1
            live_observed_total += int(b["live_count"])
            polled_ok_base_total += int(b["baseline_count"])
            added_total += int(b["added_count"])
            removed_total += int(b["removed_count"])
            retained_total += int(b["retained_count"])

            for did, cnt in b_dom.items():
                dom_polled_ok_base[did] += int(cnt)
            for jfid, cnt in b_jf.items():
                jf_polled_ok_base[jfid] += int(cnt)

            for did, cnt in b.get("retained_by_domain", {}).items():
                dom_retained[did] += int(cnt)
            for did, cnt in b.get("removed_by_domain", {}).items():
                dom_removed[did] += int(cnt)
            for did, cnt in b.get("added_by_domain", {}).items():
                dom_added[did] += int(cnt)

            for jfid, cnt in b.get("retained_by_family", {}).items():
                jf_retained[jfid] += int(cnt)
            for jfid, cnt in b.get("removed_by_family", {}).items():
                jf_removed[jfid] += int(cnt)
            for jfid, cnt in b.get("added_by_family", {}).items():
                jf_added[jfid] += int(cnt)

            board_receipts.append(
                {
                    "provider": b["provider"],
                    "board": b["board"],
                    "company": b["company"],
                    "board_status": "ok",
                    "http_status": b["http_status"],
                    "baseline_count": int(b["baseline_count"]),
                    "live_count": int(b["live_count"]),
                    "added_count": int(b["added_count"]),
                    "removed_count": int(b["removed_count"]),
                    "retained_count": int(b["retained_count"]),
                    "net_delta": int(b["net_delta"]),
                    "fetched_at_utc": b["fetched_at_utc"],
                }
            )
        else:
            if status not in ("http_error", "network_error"):
                raise ValueError(f"Unexpected board_status in cache: {status!r}")
            boards_failed += 1
            for did, cnt in b_dom.items():
                dom_failed_base[did] += int(cnt)
            for jfid, cnt in b_jf.items():
                jf_failed_base[jfid] += int(cnt)

            board_receipts.append(
                {
                    "provider": b["provider"],
                    "board": b["board"],
                    "company": b["company"],
                    "board_status": status,
                    "http_status": b["http_status"],
                    "baseline_count": int(b["baseline_count"]),
                    "live_count": None,
                    "added_count": None,
                    "removed_count": None,
                    "retained_count": None,
                    "net_delta": None,
                    "fetched_at_utc": b["fetched_at_utc"],
                }
            )

    for c in custom_snaps:
        c_dom = c.get("baseline_postings_by_domain", {})
        c_jf = c.get("baseline_postings_by_family", {})
        for did, cnt in c_dom.items():
            dom_base[did] += int(cnt)
            dom_custom_base[did] += int(cnt)
        for jfid, cnt in c_jf.items():
            jf_base[jfid] += int(cnt)
            jf_custom_base[jfid] += int(cnt)
        board_receipts.append(
            {
                "provider": "custom",
                "board": c["board"],
                "company": c["company"],
                "board_status": "custom_portal_skipped",
                "http_status": None,
                "baseline_count": int(c["baseline_count"]),
                "live_count": None,
                "added_count": None,
                "removed_count": None,
                "retained_count": None,
                "net_delta": None,
                "fetched_at_utc": None,
            }
        )

    net_delta_total = added_total - removed_total
    churn_rate_total = round(
        ((added_total + removed_total) / max(1, polled_ok_base_total)) * 100.0,
        2,
    )

    domain_deltas: list[dict[str, Any]] = []
    for did in ALL_DOMAINS:
        base_cnt = int(dom_base[did])
        ok_base = int(dom_polled_ok_base[did])
        custom_cnt = int(dom_custom_base[did])
        failed_cnt = int(dom_failed_base[did])
        ret_cnt = int(dom_retained[did])
        rem_cnt = int(dom_removed[did])
        add_cnt = int(dom_added[did])
        live_cnt = ret_cnt + add_cnt
        net_cnt = add_cnt - rem_cnt
        denom = max(1, ok_base)
        churn_pct = round(((add_cnt + rem_cnt) / denom) * 100.0, 2) if ok_base > 0 else 0.0
        vel_pct = round((net_cnt / denom) * 100.0, 2) if ok_base > 0 else 0.0
        domain_deltas.append(
            {
                "domain_id": did,
                "domain_name": dom_meta[did]["name"],
                "domain_plain_name": dom_meta[did]["plain_name"],
                "baseline_postings": base_cnt,
                "polled_ok_baseline_postings": ok_base,
                "custom_portal_postings": custom_cnt,
                "failed_board_postings": failed_cnt,
                "live_postings_observed": live_cnt,
                "added_postings": add_cnt,
                "removed_postings": rem_cnt,
                "retained_postings": ret_cnt,
                "net_delta": net_cnt,
                "churn_rate_pct": churn_pct,
                "velocity_pct": vel_pct,
            }
        )

    job_family_deltas: list[dict[str, Any]] = []
    for jfid in ALL_FAMILIES:
        base_cnt = int(jf_base[jfid])
        ok_base = int(jf_polled_ok_base[jfid])
        custom_cnt = int(jf_custom_base[jfid])
        failed_cnt = int(jf_failed_base[jfid])
        ret_cnt = int(jf_retained[jfid])
        rem_cnt = int(jf_removed[jfid])
        add_cnt = int(jf_added[jfid])
        live_cnt = ret_cnt + add_cnt
        net_cnt = add_cnt - rem_cnt
        denom = max(1, ok_base)
        churn_pct = round(((add_cnt + rem_cnt) / denom) * 100.0, 2) if ok_base > 0 else 0.0
        vel_pct = round((net_cnt / denom) * 100.0, 2) if ok_base > 0 else 0.0
        job_family_deltas.append(
            {
                "family_id": jfid,
                "family_name": jf_meta[jfid]["name"],
                "family_plain_name": jf_meta[jfid]["plain_name"],
                "baseline_postings": base_cnt,
                "polled_ok_baseline_postings": ok_base,
                "custom_portal_postings": custom_cnt,
                "failed_board_postings": failed_cnt,
                "live_postings_observed": live_cnt,
                "added_postings": add_cnt,
                "removed_postings": rem_cnt,
                "retained_postings": ret_cnt,
                "net_delta": net_cnt,
                "churn_rate_pct": churn_pct,
                "velocity_pct": vel_pct,
            }
        )

    custom_skipped = len(custom_snaps)
    summary_plain = (
        f"Checked {boards_attempted} public hiring boards and reached {boards_succeeded} without errors. "
        f"Observed {live_observed_total:,} live openings, adding {added_total:,} and removing {removed_total:,} "
        f"across {polled_ok_base_total:,} baseline listings."
    )
    summary_technical = (
        f"Polled {boards_attempted} deduplicated Ashby/Greenhouse/Lever boards ({boards_succeeded} HTTP 200 ok, "
        f"{boards_failed} http_error/network_error) and skipped {custom_skipped} custom career portals "
        f"({baseline_totals['custom_portal_postings']} baseline postings). Across {polled_ok_base_total} polled-ok "
        f"baseline postings, observed {live_observed_total} live jobs (+{added_total} added, -{removed_total} removed, "
        f"{retained_total} retained, net {net_delta_total:+d}, churn {churn_rate_total:.2f}%)."
    )
    what_not_shown = (
        f"Live checks cover {boards_succeeded} reachable public hiring boards only. "
        f"Custom company websites ({custom_skipped} portals) and {boards_failed} unreachable boards are excluded "
        "and never counted as removed jobs. "
        "These numbers do not show total team headcount or roles filled without public listings."
    )

    payload: dict[str, Any] = {
        "schema_version": "1.0.0",
        "generated_at": cache["captured_at_utc"],
        "wave": "wave-5",
        "hook_id": "w5-live-ats-delta-refresh",
        "sqlite_sha256": EXPECTED_SQLITE_SHA256,
        "baseline_totals": baseline_totals,
        "poll_summary": {
            "boards_attempted": boards_attempted,
            "boards_succeeded": boards_succeeded,
            "boards_failed": boards_failed,
            "custom_portals_skipped": custom_skipped,
            "live_postings_observed": live_observed_total,
            "polled_ok_baseline_postings": polled_ok_base_total,
            "added_postings": added_total,
            "removed_postings": removed_total,
            "retained_postings": retained_total,
            "net_delta": net_delta_total,
            "churn_rate_pct": churn_rate_total,
        },
        "domain_deltas": domain_deltas,
        "job_family_deltas": job_family_deltas,
        "board_receipts": board_receipts,
        "summary_plain": summary_plain,
        "summary_technical": summary_technical,
        "what_this_does_not_show": what_not_shown,
    }
    return payload


def validate_ats_deltas_payload(payload: dict[str, Any], schema_path: Path) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(payload)

    raw_text = json.dumps(payload)
    if "fetch_error" in raw_text:
        raise RuntimeError("Forbidden 'fetch_error' token found in ats_deltas payload")

    dom_deltas = payload["domain_deltas"]
    jf_deltas = payload["job_family_deltas"]
    ps = payload["poll_summary"]

    if sum(d["baseline_postings"] for d in dom_deltas) != 3341:
        raise RuntimeError("domain_deltas baseline_postings sum != 3341")
    if sum(j["baseline_postings"] for j in jf_deltas) != 3341:
        raise RuntimeError("job_family_deltas baseline_postings sum != 3341")
    if sum(d["polled_ok_baseline_postings"] for d in dom_deltas) != ps["polled_ok_baseline_postings"]:
        raise RuntimeError("domain_deltas polled_ok_baseline_postings sum mismatch")
    if sum(j["polled_ok_baseline_postings"] for j in jf_deltas) != ps["polled_ok_baseline_postings"]:
        raise RuntimeError("job_family_deltas polled_ok_baseline_postings sum mismatch")
    if sum(d["net_delta"] for d in dom_deltas) != ps["net_delta"]:
        raise RuntimeError("domain_deltas net_delta sum mismatch")
    if sum(j["net_delta"] for j in jf_deltas) != ps["net_delta"]:
        raise RuntimeError("job_family_deltas net_delta sum mismatch")

    for r in payload["board_receipts"]:
        if r["board_status"] == "ok":
            if None in (r["live_count"], r["added_count"], r["removed_count"], r["retained_count"], r["net_delta"]):
                raise RuntimeError(f"ok board receipt has null counts: {r}")
        else:
            if any(
                r[k] is not None
                for k in ("live_count", "added_count", "removed_count", "retained_count", "net_delta")
            ):
                raise RuntimeError(f"non-ok board receipt must have null live/delta counts: {r}")

    plain_checks = [
        ("ats_deltas.summary_plain", payload["summary_plain"]),
        ("ats_deltas.what_this_does_not_show", payload["what_this_does_not_show"]),
    ]
    plain_errs = validate_plain_copy(plain_checks)
    if plain_errs:
        raise RuntimeError("Plain-language validation failed:\n" + "\n".join(plain_errs))

    acr_errs = scan_unexplained_acronyms(
        {
            "summary_plain": payload["summary_plain"],
            "what_this_does_not_show": payload["what_this_does_not_show"],
        },
        "ats_deltas.json",
        extra_keys={"what_this_does_not_show"},
    )
    if acr_errs:
        raise RuntimeError("Unexplained acronyms in plain fields:\n" + "\n".join(acr_errs))

    cliche_errs = scan_banned_cliches(payload, "ats_deltas.json")
    if cliche_errs:
        raise RuntimeError("Banned cliche check failed:\n" + "\n".join(cliche_errs))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Collect Wave 5 live ATS board snapshots and compute domain/job-family churn deltas."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--offline",
        action="store_true",
        default=True,
        help="Deterministically build data/ats_deltas.json from data/cache/ats_delta_snapshot.json (default).",
    )
    mode.add_argument(
        "--refresh",
        action="store_true",
        help="Query live public Ashby/Greenhouse/Lever boards first and persist snapshot cache.",
    )
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--panel-path", type=Path, default=DEFAULT_PANEL_PATH)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA_PATH)
    parser.add_argument(
        "--offline-ci",
        action="store_true",
        help="Skip external SQLite/matched-panel disk checks when absent on CI runners.",
    )
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args()

    if args.db_path.exists():
        pre_sha = compute_sha256(args.db_path)
        if pre_sha != EXPECTED_SQLITE_SHA256:
            raise RuntimeError(
                f"SQLite SHA-256 mismatch before run: {pre_sha} != {EXPECTED_SQLITE_SHA256}"
            )
    elif args.refresh:
        raise FileNotFoundError(f"Missing required reference database for --refresh: {args.db_path}")

    if args.refresh:
        refresh_snapshot_cache(
            db_path=args.db_path,
            panel_path=args.panel_path,
            cache_path=args.cache,
            workers=args.workers,
            timeout=args.timeout,
        )

    payload = build_ats_deltas_from_cache(cache_path=args.cache)
    validate_ats_deltas_payload(payload=payload, schema_path=args.schema)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.db_path.exists():
        post_sha = compute_sha256(args.db_path)
        if post_sha != EXPECTED_SQLITE_SHA256:
            raise RuntimeError(
                f"SQLite SHA-256 changed after run: {post_sha} != {EXPECTED_SQLITE_SHA256}"
            )

    ps = payload["poll_summary"]
    print(
        f"ATS DELTAS BUILT ({'refresh' if args.refresh else 'offline'}) | "
        f"attempted={ps['boards_attempted']} | ok={ps['boards_succeeded']} | failed={ps['boards_failed']} | "
        f"custom_skipped={ps['custom_portals_skipped']} | live={ps['live_postings_observed']} | "
        f"added={ps['added_postings']} | removed={ps['removed_postings']} | "
        f"net={ps['net_delta']:+d} | churn={ps['churn_rate_pct']:.2f}%"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
