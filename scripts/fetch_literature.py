from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"
SCHEMAS_DIR = ROOT_DIR / "schemas"

DEFAULT_MANIFEST_PATH = DATA_DIR / "cohort_manifest.json"
DEFAULT_PATENTS_PATH = DATA_DIR / "patents.json"
DEFAULT_OPENALEX_CACHE_PATH = CACHE_DIR / "openalex_papers.json"
DEFAULT_EXTRA_CACHE_PATH = CACHE_DIR / "literature_extra_records.json"
DEFAULT_OUTPUT_PATH = DATA_DIR / "literature.json"
DEFAULT_SCHEMA_PATH = SCHEMAS_DIR / "literature.schema.json"

EXPECTED_FLAGSHIP_REPOS: frozenset[str] = frozenset(
    {
        "trustplane-firewall",
        "vericite-rag",
        "inferlens-bench",
        "dataforge-align",
        "clinical-audit-workbench",
        "atlas-mep",
        "agentic-enterprise-platform",
        "ai-platform-mesh",
        "sim2real-envelope",
        "gauntlet-sim2real",
        "ai-hardware-analysis",
        "grid-forecast-dispatch",
        "gridcompute-os",
        "voltdispatch",
        "auralis-voice-os",
        "voice-turn-latency",
        "silentgrid-c2",
        "semantic-trust-plane",
        "agentic-commerce-os",
        "gpuspv-credit",
        "si-rmf-2-pac",
        "fleetcarbon-dmrv",
        "meridian",
        "ai-for-sciences",
        "neuro-foundation-platform",
        "mech-trust-os",
        "continual-rl-os",
        "worldaction-os",
        "llm-training-inference",
        "inference-north-star",
        "verifiable-rules-platform",
    }
)

BANNED_CLICHES: tuple[str, ...] = (
    "game-changer",
    "game changer",
    "game-changing",
    "revolutionary",
    "unleash the power",
    "unlock the power",
    "supercharge",
    "supercharge your",
    "seamless",
    "seamlessly",
    "seamless synergy",
    "cutting-edge",
    "world-class",
    "paradigm shift",
    "leverage synergies",
    "breakthrough",
    "unprecedented",
    "best-in-class",
    "state-of-the-art",
    "next-generation",
    "effortless",
    "turbocharge",
    "mission-critical",
    "enterprise-grade",
    "military-grade",
    "bank-grade",
)


TRANSIENT_HTTP_CODES: frozenset[int] = frozenset({429, 500, 502, 503, 504})
DEFAULT_REFERENCE_YEAR = 2026

UNCHANGED_TRANSITION_NOTES: dict[str, tuple[str, str]] = {
    "academic_only": (
        "This paper remains in academic research without a verified product or open software release yet.",
        "Status unchanged from Wave 4 (academic_only); no verified open-source artifact or commercial deployment recorded through 2026.",
    ),
    "open_source_library": (
        "This work remains an open software library used by builders without a standalone startup product change.",
        "Status unchanged from Wave 4 (open_source_library); maintained as public research code or benchmark package.",
    ),
    "startup_productized": (
        "This work stays productized by startups, with updated citation velocity tracked in Wave 5.",
        "Status unchanged from Wave 4 (startup_productized); commercialized in startup product workflows prior to Wave 5.",
    ),
    "incumbent_deployed": (
        "This work stays deployed inside major company platforms, with citation growth tracked in Wave 5.",
        "Status unchanged from Wave 4 (incumbent_deployed); productionized across incumbent vendor stacks prior to Wave 5.",
    ),
}


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def scan_cliches(obj: Any, prefix: str = "") -> list[str]:
    hits: list[str] = []
    if isinstance(obj, str):
        low = obj.lower()
        for phrase in BANNED_CLICHES:
            if phrase in low:
                hits.append(f"{prefix}: contains banned cliche {phrase!r}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            hits.extend(scan_cliches(item, f"{prefix}[{idx}]"))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            sub = f"{prefix}.{k}" if prefix else k
            hits.extend(scan_cliches(v, sub))
    return hits


def _retry_delay_seconds(attempt: int, retry_after_header: str | None = None) -> float:
    if retry_after_header:
        try:
            parsed = float(retry_after_header.strip())
            if parsed > 0:
                return min(parsed, 30.0)
        except ValueError:
            pass
    return 1.5 * (2**attempt)


def fetch_openalex_work_by_url(
    url: str,
    label: str,
    timeout_s: int = 20,
    max_attempts: int = 4,
) -> dict[str, Any]:
    headers = {"User-Agent": "ai-market-intelligence-atlas/1.0 (mailto:atlas-research@example.org)"}
    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                status_code = getattr(resp, "status", 200)
                if status_code >= 400:
                    raise RuntimeError(f"fetch_error: OpenAlex returned HTTP {status_code} for {label}")
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last_exc = exc
            if exc.code in TRANSIENT_HTTP_CODES and attempt < max_attempts - 1:
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                time.sleep(_retry_delay_seconds(attempt, retry_after))
                continue
            raise RuntimeError(
                f"fetch_error: OpenAlex API returned HTTP {exc.code} ({exc.reason}) for {url}"
            ) from exc
        except urllib.error.URLError as exc:
            last_exc = exc
            if attempt < max_attempts - 1:
                time.sleep(_retry_delay_seconds(attempt))
                continue
            raise RuntimeError(f"fetch_error: OpenAlex network error for {url}: {exc.reason}") from exc
        except TimeoutError as exc:
            last_exc = exc
            if attempt < max_attempts - 1:
                time.sleep(_retry_delay_seconds(attempt))
                continue
            raise RuntimeError(f"fetch_error: OpenAlex timeout after {timeout_s}s for {url}") from exc
    raise RuntimeError(f"fetch_error: Failed OpenAlex lookup for {label}: {last_exc}")


def fetch_openalex_work_by_doi(doi: str, timeout_s: int = 20) -> dict[str, Any]:
    url = f"https://api.openalex.org/works/https://doi.org/{doi}"
    return fetch_openalex_work_by_url(url, f"DOI {doi}", timeout_s=timeout_s)


def fetch_openalex_work_for_record(
    rec: dict[str, Any],
    timeout_s: int = 20,
    fallback_openalex_id: str | None = None,
) -> dict[str, Any] | None:
    if rec.get("metadata_source") == "extra_cache_fallback":
        if not (rec.get("title") and rec.get("authors") and rec.get("year")):
            raise ValueError(
                f"{rec['paper_id']}: extra_cache_fallback requires title, authors, and year"
            )
        return None
    oa_candidate = rec.get("openalex_id") or fallback_openalex_id
    if oa_candidate:
        oa_short = str(oa_candidate).rsplit("/", 1)[-1]
        url = f"https://api.openalex.org/works/{oa_short}"
        try:
            return fetch_openalex_work_by_url(url, oa_short, timeout_s=timeout_s)
        except RuntimeError as exc:
            if "HTTP 404" not in str(exc) or not (rec.get("doi") or rec.get("arxiv_id")):
                raise
    if rec.get("doi"):
        return fetch_openalex_work_by_doi(str(rec["doi"]), timeout_s=timeout_s)
    if rec.get("arxiv_id"):
        arxiv_doi = f"10.48550/arXiv.{rec['arxiv_id']}"
        return fetch_openalex_work_by_doi(arxiv_doi, timeout_s=timeout_s)
    raise ValueError(
        f"{rec['paper_id']}: must provide openalex_id, doi, arxiv_id, or metadata_source=extra_cache_fallback"
    )


def _utc_now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def refresh_openalex_cache(
    extra_cache_path: Path,
    openalex_cache_path: Path,
) -> dict[str, Any]:
    extra = json.loads(extra_cache_path.read_text(encoding="utf-8"))
    records = extra.get("records", [])

    existing_cache: dict[str, Any] = {}
    if openalex_cache_path.exists():
        existing_cache = json.loads(openalex_cache_path.read_text(encoding="utf-8"))

    existing_by_pid: dict[str, dict[str, Any]] = {
        w["paper_id"]: dict(w)
        for w in existing_cache.get("works", [])
        if isinstance(w, dict) and w.get("paper_id")
    }
    works_by_pid: dict[str, dict[str, Any]] = {pid: dict(w) for pid, w in existing_by_pid.items()}
    reference_year = int(existing_cache.get("reference_year") or DEFAULT_REFERENCE_YEAR)

    def _ordered_works() -> list[dict[str, Any]]:
        seen: set[str] = set()
        ordered: list[dict[str, Any]] = []
        for rec in records:
            pid = rec["paper_id"]
            if pid in works_by_pid:
                ordered.append(works_by_pid[pid])
                seen.add(pid)
        for pid, work in works_by_pid.items():
            if pid not in seen:
                ordered.append(work)
        return ordered

    def _persist_cache(refreshed_at: str) -> dict[str, Any]:
        payload = {
            "schema_version": "1.0.0",
            "source": "https://api.openalex.org/works",
            "captured_at": refreshed_at[:10],
            "reference_year": reference_year,
            "refreshed_at_utc": refreshed_at,
            "works": _ordered_works(),
        }
        openalex_cache_path.parent.mkdir(parents=True, exist_ok=True)
        openalex_cache_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return payload

    run_refreshed_at = _utc_now_iso()
    try:
        for idx, rec in enumerate(records, start=1):
            pid = rec["paper_id"]
            prev = existing_by_pid.get(pid, {})
            raw_work = fetch_openalex_work_for_record(
                rec,
                fallback_openalex_id=prev.get("id"),
            )
            if raw_work is None:
                continue

            if prev.get("baseline_w4_cited_by_count") is not None:
                baseline_w4 = int(prev["baseline_w4_cited_by_count"])
            elif prev.get("cited_by_count") is not None:
                baseline_w4 = int(prev["cited_by_count"])
            elif raw_work.get("cited_by_count") is not None:
                baseline_w4 = int(raw_work["cited_by_count"])
            else:
                baseline_w4 = 0

            queried_key = rec.get("doi") or rec.get("openalex_id") or rec.get("arxiv_id") or prev.get("queried_doi")
            item_refreshed_at = _utc_now_iso()
            works_by_pid[pid] = {
                "paper_id": pid,
                "queried_doi": queried_key,
                "id": raw_work.get("id"),
                "doi": raw_work.get("doi"),
                "ids": raw_work.get("ids"),
                "title": raw_work.get("title"),
                "publication_year": raw_work.get("publication_year"),
                "publication_date": raw_work.get("publication_date"),
                "type": raw_work.get("type"),
                "baseline_w4_cited_by_count": baseline_w4,
                "cited_by_count": int(raw_work.get("cited_by_count") or 0),
                "refreshed_at_utc": item_refreshed_at,
                "open_access": raw_work.get("open_access"),
                "primary_location": raw_work.get("primary_location"),
                "authorships": [
                    {
                        "author_position": a.get("author_position"),
                        "author": {
                            "id": (a.get("author") or {}).get("id"),
                            "display_name": (a.get("author") or {}).get("display_name"),
                        },
                    }
                    for a in raw_work.get("authorships", [])
                ],
            }
            if idx % 15 == 0:
                _persist_cache(item_refreshed_at)
            time.sleep(0.15)
        run_refreshed_at = _utc_now_iso()
    finally:
        cache_payload = _persist_cache(run_refreshed_at)

    return cache_payload


def normalize_pmcid(raw_pmcid: str | None) -> str | None:
    if not raw_pmcid:
        return None
    if raw_pmcid.startswith("PMC"):
        return raw_pmcid
    m = re.search(r"/articles/(?:PMC)?(\d+)", raw_pmcid)
    if m:
        return f"PMC{m.group(1)}"
    return raw_pmcid


def _build_transition_record(rec: dict[str, Any]) -> dict[str, Any]:
    status = rec["commercialization_status"]
    prev_status = rec.get("commercialization_status_prev", status)
    changed = status != prev_status
    explicit = rec.get("commercialization_transition")
    if isinstance(explicit, dict):
        return {
            "changed": bool(changed),
            "from_status": str(explicit.get("from_status") or prev_status),
            "to_status": str(explicit.get("to_status") or status),
            "transition_note_plain": str(explicit["transition_note_plain"]).strip(),
            "transition_note_technical": str(explicit["transition_note_technical"]).strip(),
        }
    if changed:
        raise ValueError(
            f"{rec['paper_id']}: status changed {prev_status} -> {status} without commercialization_transition notes"
        )
    plain_note, tech_note = UNCHANGED_TRANSITION_NOTES[status]
    return {
        "changed": False,
        "from_status": prev_status,
        "to_status": status,
        "transition_note_plain": plain_note,
        "transition_note_technical": tech_note,
    }


def _to_velocity_highlight(paper: dict[str, Any]) -> dict[str, Any]:
    return {
        "domain_id": paper["domain_id"],
        "paper_id": paper["paper_id"],
        "title": paper["title"],
        "citations_per_year": paper["citations_per_year"],
        "cited_by_count": paper["cited_by_count"],
        "translation_lag_years": paper["translation_lag_years"],
        "commercialization_status": paper["commercialization_status"],
        "top_bottleneck": paper["unsolved_bottlenecks"][0],
    }


def build_literature_from_cache(
    openalex_cache_path: Path,
    extra_cache_path: Path,
) -> dict[str, Any]:
    if not openalex_cache_path.exists():
        raise FileNotFoundError(
            f"Missing OpenAlex offline cache: {openalex_cache_path}. Run with --refresh first."
        )
    openalex_cache = json.loads(openalex_cache_path.read_text(encoding="utf-8"))
    extra = json.loads(extra_cache_path.read_text(encoding="utf-8"))

    reference_year = int(openalex_cache.get("reference_year") or DEFAULT_REFERENCE_YEAR)
    oa_by_paper_id = {w["paper_id"]: w for w in openalex_cache.get("works", [])}
    papers: list[dict[str, Any]] = []

    records = extra.get("records", [])
    for rec in records:
        pid = rec["paper_id"]
        oa = oa_by_paper_id.get(pid)
        if oa:
            oa_full_id = str(oa.get("id") or "")
            oa_short_id = oa_full_id.rsplit("/", 1)[-1] if oa_full_id else None
            authors = [
                str((a.get("author") or {}).get("display_name") or "").strip()
                for a in oa.get("authorships", [])
                if (a.get("author") or {}).get("display_name")
            ]
            if not authors:
                raise ValueError(f"OpenAlex cache has no authors for {pid}")

            oa_pmcid = normalize_pmcid((oa.get("ids") or {}).get("pmcid"))
            pmcid = oa_pmcid or rec.get("pmcid")
            title = str(oa["title"]).strip()
            year = int(oa["publication_year"])
            if oa.get("cited_by_count") is None:
                raise ValueError(f"OpenAlex cache missing cited_by_count for {pid}")
            cited_by_count = int(oa["cited_by_count"])
        elif rec.get("metadata_source") == "extra_cache_fallback":
            title = str(rec.get("title") or "").strip()
            authors = [str(a).strip() for a in rec.get("authors", []) if str(a).strip()]
            year_raw = rec.get("year")
            if not (title and authors and year_raw):
                raise ValueError(f"extra_cache_fallback record incomplete for {pid}")
            year = int(year_raw)
            oa_short_id = rec.get("openalex_id")
            pmcid = normalize_pmcid(rec.get("pmcid"))
            cited_by_count = int(rec.get("cited_by_count") or 0)
        else:
            raise ValueError(f"OpenAlex cache missing paper_id {pid}")

        status = rec["commercialization_status"]
        status_prev = rec.get("commercialization_status_prev", status)
        raw_comm_year = rec.get("commercialization_year")
        if status == "academic_only":
            if raw_comm_year is not None:
                raise ValueError(f"{pid}: academic_only must have commercialization_year=null")
            commercialization_year: int | None = None
            translation_lag_years: int | None = None
        else:
            if raw_comm_year is None:
                raise ValueError(f"{pid}: non-academic_only paper missing commercialization_year")
            commercialization_year = int(raw_comm_year)
            translation_lag_years = max(0, commercialization_year - year)

        citations_per_year = round(cited_by_count / max(1, reference_year - year + 1), 2)
        transition = _build_transition_record(rec)

        paper = {
            "paper_id": pid,
            "domain_id": rec["domain_id"],
            "title": title,
            "authors": authors,
            "year": year,
            "venue": rec["venue"],
            "identifiers": {
                "openalex_id": oa_short_id,
                "arxiv_id": rec.get("arxiv_id"),
                "doi": rec.get("doi"),
                "pmcid": pmcid,
            },
            "source_url": rec["source_url"],
            "lens_7q": rec["lens_7q"],
            "commercialization_status": status,
            "commercialization_status_prev": status_prev,
            "commercialization_year": commercialization_year,
            "translation_lag_years": translation_lag_years,
            "cited_by_count": cited_by_count,
            "citations_per_year": citations_per_year,
            "commercialization_transition": transition,
            "unsolved_bottlenecks": rec["unsolved_bottlenecks"],
            "downstream_job_roles": rec["downstream_job_roles"],
            "downstream_patent_opportunities": rec["downstream_patent_opportunities"],
        }
        papers.append(paper)

    has_wave4 = any(
        rec.get("domain_id") in ("D16", "D17", "D18", "D19", "D20") for rec in records
    )
    has_wave3 = any(
        rec.get("domain_id") in ("D12", "D13", "D14", "D15") for rec in records
    )
    has_wave2 = any(
        rec.get("domain_id") in ("D7", "D8", "D9", "D10", "D11") for rec in records
    )
    wave = (
        "wave-5"
        if has_wave4
        else ("wave-3" if has_wave3 else ("wave-2" if has_wave2 else "wave-1"))
    )

    total_citations = sum(p["cited_by_count"] for p in papers)
    mean_citations_per_year = (
        round(sum(p["citations_per_year"] for p in papers) / len(papers), 2) if papers else 0.0
    )
    status_transitions_count = sum(1 for p in papers if p["commercialization_transition"]["changed"])

    fastest_by_domain: list[dict[str, Any]] = []
    for dom in (f"D{i}" for i in range(1, 21)):
        dom_papers = [p for p in papers if p["domain_id"] == dom]
        if dom_papers:
            top_dom_paper = min(dom_papers, key=lambda p: (-p["citations_per_year"], p["paper_id"]))
            fastest_by_domain.append(_to_velocity_highlight(top_dom_paper))

    top_accelerating_bottlenecks = [
        _to_velocity_highlight(p)
        for p in sorted(papers, key=lambda p: (-p["citations_per_year"], p["paper_id"]))[:10]
    ]

    velocity_summary = {
        "reference_year": reference_year,
        "total_citations": total_citations,
        "mean_citations_per_year": mean_citations_per_year,
        "status_transitions_count": status_transitions_count,
        "fastest_accelerating_by_domain": fastest_by_domain,
        "top_accelerating_bottlenecks": top_accelerating_bottlenecks,
    }

    return {
        "schema_version": "1.0.0",
        "generated_at": openalex_cache.get("refreshed_at_utc")
        or extra.get("generated_at_utc", "2026-12-22T07:00:00Z"),
        "wave": wave,
        "papers": papers,
        "velocity_summary": velocity_summary,
    }


def validate_literature_payload(
    payload: dict[str, Any],
    schema_path: Path,
    manifest_path: Path,
    patents_path: Path,
) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errs = sorted(validator.iter_errors(payload), key=lambda e: list(e.absolute_path))
    if errs:
        msgs = [f"{'.'.join(str(p) for p in e.absolute_path)}: {e.message}" for e in errs[:10]]
        raise ValueError(f"literature.json schema validation failed: {msgs}")

    papers = payload["papers"]
    dom_counts = Counter(p["domain_id"] for p in papers)
    wave = payload.get("wave")
    if wave in ("wave-4", "wave-5"):
        expected_domains: tuple[str, ...] = tuple(f"D{i}" for i in range(1, 21))
    elif wave == "wave-3":
        expected_domains = tuple(f"D{i}" for i in range(1, 16))
    elif wave == "wave-2":
        expected_domains = tuple(f"D{i}" for i in range(1, 12))
    else:
        expected_domains = ("D1", "D2", "D3", "D4", "D5", "D6")
    for dom in expected_domains:
        if dom_counts[dom] != 6:
            raise ValueError(f"literature.json domain {dom} expected 6 papers, got {dom_counts[dom]}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    valid_rcs = {rc["cluster_id"] for rc in manifest.get("role_clusters", [])}
    patents = json.loads(patents_path.read_text(encoding="utf-8"))
    valid_patents = {e["entry_id"] for e in patents.get("entries", [])}
    if wave in ("wave-4", "wave-5") and patents.get("wave") not in ("wave-4", "wave-5"):
        for ent in manifest.get("wave4_entities", []):
            valid_patents.add(f"pat-{ent['entity_id']}")
        for inc in manifest.get("incumbents", []):
            if inc.get("domain_id") in ("D16", "D17", "D18", "D19", "D20"):
                valid_patents.add(f"pat-{inc['entity_id']}")

    for p in papers:
        for rc_id in p["downstream_job_roles"]:
            if rc_id not in valid_rcs:
                raise ValueError(f"{p['paper_id']}: unknown role_cluster {rc_id}")
        for opp in p["downstream_patent_opportunities"]:
            if opp["patent_entry_id"] not in valid_patents:
                raise ValueError(f"{p['paper_id']}: unknown patent_entry_id {opp['patent_entry_id']}")
        for src in p["lens_7q"]["q7_flagship_fit"]["sources"]:
            if src.startswith("repo://"):
                repo_slug = src.removeprefix("repo://")
                if repo_slug not in EXPECTED_FLAGSHIP_REPOS:
                    raise ValueError(f"{p['paper_id']}: unknown flagship repo {repo_slug!r}")
        for q_key, q_obj in p["lens_7q"].items():
            for idx, sent in enumerate(split_sentences(q_obj["plain"])):
                wc = len(sent.split())
                if wc > 25:
                    raise ValueError(
                        f"{p['paper_id']}.lens_7q.{q_key}.plain[{idx}] has {wc} words (> 25): {sent!r}"
                    )
        tr = p["commercialization_transition"]
        for idx, sent in enumerate(split_sentences(tr["transition_note_plain"])):
            wc = len(sent.split())
            if wc > 25:
                raise ValueError(
                    f"{p['paper_id']}.commercialization_transition.transition_note_plain[{idx}] has {wc} words (> 25): {sent!r}"
                )
        if p["commercialization_status"] == "academic_only":
            if p["commercialization_year"] is not None or p["translation_lag_years"] is not None:
                raise ValueError(f"{p['paper_id']}: academic_only must have null commercialization_year and translation_lag_years")
        else:
            if p["commercialization_year"] is None or p["translation_lag_years"] is None:
                raise ValueError(f"{p['paper_id']}: non-academic_only must have integer commercialization_year and translation_lag_years")

    vs = payload["velocity_summary"]
    if vs["total_citations"] != sum(p["cited_by_count"] for p in papers):
        raise ValueError("velocity_summary.total_citations mismatch")
    if vs["status_transitions_count"] != sum(
        1 for p in papers if p["commercialization_transition"]["changed"]
    ):
        raise ValueError("velocity_summary.status_transitions_count mismatch")
    if [item["domain_id"] for item in vs["fastest_accelerating_by_domain"]] != list(expected_domains):
        raise ValueError("velocity_summary.fastest_accelerating_by_domain must cover D1..D20 in order")

    cliche_hits = scan_cliches(payload, "literature.json")
    if cliche_hits:
        raise ValueError(f"Banned cliche check failed: {cliche_hits[:5]}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build R4 anchor literature corpus from verified OpenAlex cache or live refresh."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--offline",
        action="store_true",
        default=True,
        help="Compile deterministically from data/cache/openalex_papers.json + literature_extra_records.json (default).",
    )
    mode.add_argument(
        "--refresh",
        action="store_true",
        help="Query api.openalex.org live for configured papers and persist raw responses to data/cache/openalex_papers.json.",
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--patents", type=Path, default=DEFAULT_PATENTS_PATH)
    parser.add_argument("--openalex-cache", type=Path, default=DEFAULT_OPENALEX_CACHE_PATH)
    parser.add_argument("--extra-cache", type=Path, default=DEFAULT_EXTRA_CACHE_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA_PATH)
    args = parser.parse_args()

    if args.refresh:
        refresh_openalex_cache(extra_cache_path=args.extra_cache, openalex_cache_path=args.openalex_cache)

    payload = build_literature_from_cache(
        openalex_cache_path=args.openalex_cache,
        extra_cache_path=args.extra_cache,
    )
    validate_literature_payload(
        payload=payload,
        schema_path=args.schema,
        manifest_path=args.manifest,
        patents_path=args.patents,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    dom_counts = dict(sorted(Counter(p["domain_id"] for p in payload["papers"]).items()))
    print(
        f"LITERATURE BUILT ({'refresh' if args.refresh else 'offline'}) | "
        f"total={len(payload['papers'])} | per_domain={dom_counts}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
