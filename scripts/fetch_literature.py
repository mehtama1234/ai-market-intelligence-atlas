from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.request
from collections import Counter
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


def fetch_openalex_work_by_url(url: str, label: str, timeout_s: int = 20) -> dict[str, Any]:
    headers = {"User-Agent": "ai-market-intelligence-atlas/1.0 (mailto:atlas-research@example.org)"}
    last_exc: Exception | None = None
    for attempt in range(3):
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                status_code = getattr(resp, "status", 200)
                if status_code >= 400:
                    raise RuntimeError(f"fetch_error: OpenAlex returned HTTP {status_code} for {label}")
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last_exc = exc
            if exc.code == 429 and attempt < 2:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise RuntimeError(
                f"fetch_error: OpenAlex API returned HTTP {exc.code} ({exc.reason}) for {url}"
            ) from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"fetch_error: OpenAlex network error for {url}: {exc.reason}") from exc
        except TimeoutError as exc:
            raise RuntimeError(f"fetch_error: OpenAlex timeout after {timeout_s}s for {url}") from exc
    raise RuntimeError(f"fetch_error: Failed OpenAlex lookup for {label}: {last_exc}")


def fetch_openalex_work_by_doi(doi: str, timeout_s: int = 20) -> dict[str, Any]:
    url = f"https://api.openalex.org/works/https://doi.org/{doi}"
    return fetch_openalex_work_by_url(url, f"DOI {doi}", timeout_s=timeout_s)


def fetch_openalex_work_for_record(rec: dict[str, Any], timeout_s: int = 20) -> dict[str, Any] | None:
    if rec.get("metadata_source") == "extra_cache_fallback":
        if not (rec.get("title") and rec.get("authors") and rec.get("year")):
            raise ValueError(
                f"{rec['paper_id']}: extra_cache_fallback requires title, authors, and year"
            )
        return None
    if rec.get("openalex_id"):
        oa_short = str(rec["openalex_id"]).rsplit("/", 1)[-1]
        url = f"https://api.openalex.org/works/{oa_short}"
        return fetch_openalex_work_by_url(url, oa_short, timeout_s=timeout_s)
    if rec.get("doi"):
        return fetch_openalex_work_by_doi(str(rec["doi"]), timeout_s=timeout_s)
    if rec.get("arxiv_id"):
        arxiv_doi = f"10.48550/arXiv.{rec['arxiv_id']}"
        return fetch_openalex_work_by_doi(arxiv_doi, timeout_s=timeout_s)
    raise ValueError(
        f"{rec['paper_id']}: must provide openalex_id, doi, arxiv_id, or metadata_source=extra_cache_fallback"
    )


def refresh_openalex_cache(
    extra_cache_path: Path,
    openalex_cache_path: Path,
) -> dict[str, Any]:
    extra = json.loads(extra_cache_path.read_text(encoding="utf-8"))
    records = extra.get("records", [])
    works: list[dict[str, Any]] = []
    for rec in records:
        raw_work = fetch_openalex_work_for_record(rec)
        if raw_work is None:
            continue
        queried_key = rec.get("doi") or rec.get("openalex_id") or rec.get("arxiv_id")
        # Store clean verified OpenAlex work payload alongside paper_id mapping
        works.append(
            {
                "paper_id": rec["paper_id"],
                "queried_doi": queried_key,
                "id": raw_work.get("id"),
                "doi": raw_work.get("doi"),
                "ids": raw_work.get("ids"),
                "title": raw_work.get("title"),
                "publication_year": raw_work.get("publication_year"),
                "publication_date": raw_work.get("publication_date"),
                "type": raw_work.get("type"),
                "cited_by_count": raw_work.get("cited_by_count"),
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
        )
        time.sleep(0.2)

    cache_payload = {
        "schema_version": "1.0.0",
        "source": "https://api.openalex.org/works",
        "captured_at": extra.get("captured_at", "2026-12-18"),
        "works": works,
    }
    openalex_cache_path.parent.mkdir(parents=True, exist_ok=True)
    openalex_cache_path.write_text(json.dumps(cache_payload, indent=2) + "\n", encoding="utf-8")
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
        elif rec.get("metadata_source") == "extra_cache_fallback":
            title = str(rec.get("title") or "").strip()
            authors = [str(a).strip() for a in rec.get("authors", []) if str(a).strip()]
            year_raw = rec.get("year")
            if not (title and authors and year_raw):
                raise ValueError(f"extra_cache_fallback record incomplete for {pid}")
            year = int(year_raw)
            oa_short_id = rec.get("openalex_id")
            pmcid = normalize_pmcid(rec.get("pmcid"))
        else:
            raise ValueError(f"OpenAlex cache missing paper_id {pid}")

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
            "commercialization_status": rec["commercialization_status"],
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
        "wave-4"
        if has_wave4
        else ("wave-3" if has_wave3 else ("wave-2" if has_wave2 else "wave-1"))
    )

    return {
        "schema_version": "1.0.0",
        "generated_at": extra.get("generated_at_utc", "2026-12-22T04:15:00Z"),
        "wave": wave,
        "papers": papers,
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
    if wave == "wave-4":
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
    if wave == "wave-4" and patents.get("wave") != "wave-4":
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
