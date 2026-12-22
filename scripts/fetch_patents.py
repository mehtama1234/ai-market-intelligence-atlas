from __future__ import annotations

import argparse
import json
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"
SCHEMAS_DIR = ROOT_DIR / "schemas"

DEFAULT_MANIFEST_PATH = DATA_DIR / "cohort_manifest.json"
DEFAULT_CACHE_PATH = CACHE_DIR / "patent_search_snapshots.json"
DEFAULT_OUTPUT_PATH = DATA_DIR / "patents.json"
DEFAULT_SCHEMA_PATH = SCHEMAS_DIR / "patents.schema.json"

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

LIVE_REGISTRY_PROBES: tuple[tuple[str, str], ...] = (
    ("Google Patents", "https://patents.google.com/"),
    ("USPTO PatentsView", "https://search.patentsview.org/api/v1/patent/"),
    ("EPO OPS", "https://ops.epo.org/3.2/rest-services/published-data/search"),
)


ALLOWED_PLAIN_TOKENS: frozenset[str] = frozenset(
    {
        "AI",
        "US",
        "USA",
        "UK",
        "EU",
        "PDF",
        "NVIDIA",
        "BMW",
        "IBM",
        "AG",
        "MIT",
        "USPTO",
        "EPO",
        "WIPO",
    }
)
PATENT_ID_RE = re.compile(r"^(?:US|EP|WO|CN|JP|KR|GB|DE)[0-9]{4,}[A-Z0-9]*$")


def split_sentences(text: str) -> list[str]:
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    return parts


def check_plain_sentence_lengths(entries: list[dict[str, Any]], max_words: int = 25) -> list[str]:
    errors: list[str] = []
    for entry in entries:
        field_name = (
            "claim_mechanism_plain" if entry["status"] == "verified_filing" else "notes"
        )
        text = str(entry.get(field_name, ""))
        for idx, sentence in enumerate(split_sentences(text)):
            word_count = len(sentence.split())
            if word_count > max_words:
                errors.append(
                    f"{entry['entry_id']}.{field_name}[{idx}] has {word_count} words (> {max_words}): {sentence!r}"
                )
    return errors


def check_plain_acronyms(entries: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    for entry in entries:
        field_name = (
            "claim_mechanism_plain" if entry["status"] == "verified_filing" else "notes"
        )
        text = str(entry.get(field_name, ""))
        tokens = re.findall(r"\b[A-Z]{2,}(?:-[A-Z0-9]+)?\b", text)
        bad = [
            tok
            for tok in tokens
            if tok not in ALLOWED_PLAIN_TOKENS and not PATENT_ID_RE.match(tok)
        ]
        if bad:
            errors.append(
                f"{entry['entry_id']}.{field_name} contains unexplained acronyms {bad}: {text!r}"
            )
    return errors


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


def probe_live_registries(timeout_s: int = 10) -> None:
    """Query live patent endpoints. Never masks 4xx/5xx/403 errors as negative_evidence."""
    failures: list[str] = []
    headers = {"User-Agent": "ai-market-intelligence-atlas/1.0"}
    for name, url in LIVE_REGISTRY_PROBES:
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                status_code = getattr(resp, "status", 200)
                if status_code >= 400:
                    failures.append(f"{name} ({url}) returned HTTP {status_code}")
        except urllib.error.HTTPError as exc:
            failures.append(f"{name} ({url}) returned HTTP {exc.code} ({exc.reason})")
        except urllib.error.URLError as exc:
            failures.append(f"{name} ({url}) network error: {exc.reason}")
        except TimeoutError:
            failures.append(f"{name} ({url}) timed out after {timeout_s}s")

    if failures:
        joined = "; ".join(failures)
        raise RuntimeError(
            f"fetch_error: Live patent registry refresh blocked or failed ({joined}). "
            "Refusing to convert transport/policy errors into negative_evidence. "
            "Run in default --offline mode to compile from verified cache snapshots."
        )


def build_patents_from_cache(
    manifest_path: Path,
    cache_path: Path,
) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cache = json.loads(cache_path.read_text(encoding="utf-8"))

    expected_entities: dict[str, dict[str, str]] = {}
    all_entities = (
        list(manifest.get("wave1_entities", []))
        + list(manifest.get("wave2_entities", []))
        + list(manifest.get("wave3_entities", []))
        + list(manifest.get("wave4_entities", []))
    )
    for ent in all_entities:
        expected_entities[ent["entity_id"]] = {
            "name": ent["name"],
            "domain_id": ent["domain_id"],
            "entity_kind": ent["entity_kind"],
        }
    for inc in manifest.get("incumbents", []):
        expected_entities[inc["entity_id"]] = {
            "name": inc["name"],
            "domain_id": inc["domain_id"],
            "entity_kind": "incumbent",
        }

    snapshots = cache.get("snapshots", [])
    by_entity_id: dict[str, dict[str, Any]] = {}
    for snap in snapshots:
        eid = snap["entity_id"]
        if eid in by_entity_id:
            raise ValueError(f"Duplicate entity_id in patent_search_snapshots.json: {eid}")
        by_entity_id[eid] = snap

    missing = sorted(set(expected_entities.keys()) - set(by_entity_id.keys()))
    if missing:
        raise ValueError(f"patent_search_snapshots.json missing entities: {missing}")

    entries: list[dict[str, Any]] = []
    ordered_ids = [e["entity_id"] for e in all_entities] + [
        i["entity_id"] for i in manifest.get("incumbents", [])
    ]
    for eid in ordered_ids:
        snap = by_entity_id[eid]
        meta = expected_entities[eid]
        status = snap["status"]
        if status == "verified_filing":
            entry: dict[str, Any] = {
                "entry_id": snap["entry_id"],
                "entity_id": eid,
                "entity_name": meta["name"],
                "entity_kind": meta["entity_kind"],
                "domain_id": meta["domain_id"],
                "status": "verified_filing",
                "patent_id": snap["patent_id"],
                "jurisdiction": snap["jurisdiction"],
                "title": snap["title"],
                "assignee": snap["assignee"],
                "filing_or_pub_date": snap["filing_or_pub_date"],
                "source_url": snap["source_url"],
                "claim_mechanism_plain": snap["claim_mechanism_plain"],
                "claim_mechanism_technical": snap["claim_mechanism_technical"],
                "moat_strength": snap["moat_strength"],
                "moat_vs_workaround": snap["moat_vs_workaround"],
                "white_space_gap": snap["white_space_gap"],
            }
        elif status == "negative_evidence":
            entry = {
                "entry_id": snap["entry_id"],
                "entity_id": eid,
                "entity_name": meta["name"],
                "entity_kind": meta["entity_kind"],
                "domain_id": meta["domain_id"],
                "status": "negative_evidence",
                "patent_id": None,
                "source_url": None,
                "queries_run": snap["queries_run"],
                "sources_checked": snap["sources_checked"],
                "checked_at": snap["checked_at"],
                "findings_count": 0,
                "notes": snap["notes"],
                "white_space_gap": snap["white_space_gap"],
            }
        else:
            raise ValueError(f"Invalid snapshot status {status!r} for {eid}")
        entries.append(entry)

    if manifest.get("wave4_entities"):
        wave = "wave-4"
    elif manifest.get("wave3_entities"):
        wave = "wave-3"
    elif manifest.get("wave2_entities"):
        wave = "wave-2"
    else:
        wave = manifest.get("wave", "wave-1")

    return {
        "schema_version": "1.0.0",
        "generated_at": cache.get("generated_at_utc", "2026-12-18T15:55:00Z"),
        "wave": wave,
        "entries": entries,
    }


def validate_patents_payload(payload: dict[str, Any], schema_path: Path) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errs = sorted(validator.iter_errors(payload), key=lambda e: list(e.absolute_path))
    if errs:
        msgs = [f"{'.'.join(str(p) for p in e.absolute_path)}: {e.message}" for e in errs[:10]]
        raise ValueError(f"patents.json schema validation failed: {msgs}")

    raw = json.dumps(payload)
    if "fetch_error" in raw:
        raise ValueError("patents.json contains forbidden 'fetch_error'")

    sentence_errs = check_plain_sentence_lengths(payload["entries"], max_words=25)
    if sentence_errs:
        raise ValueError(f"Plain sentence length check failed: {sentence_errs[:5]}")

    acronym_errs = check_plain_acronyms(payload["entries"])
    if acronym_errs:
        raise ValueError(f"Plain acronym check failed: {acronym_errs[:5]}")

    cliche_hits = scan_cliches(payload, "patents.json")
    if cliche_hits:
        raise ValueError(f"Banned cliche check failed: {cliche_hits[:5]}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build R3 source-backed patent ledger from verified offline cache or live refresh."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--offline",
        action="store_true",
        default=True,
        help="Compile deterministically from data/cache/patent_search_snapshots.json (default).",
    )
    mode.add_argument(
        "--refresh",
        action="store_true",
        help="Attempt live registry probes; fail explicitly on HTTP 4xx/5xx without faking negative_evidence.",
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA_PATH)
    args = parser.parse_args()

    if args.refresh:
        probe_live_registries()

    payload = build_patents_from_cache(manifest_path=args.manifest, cache_path=args.cache)
    validate_patents_payload(payload, schema_path=args.schema)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    verified = sum(1 for e in payload["entries"] if e["status"] == "verified_filing")
    neg = sum(1 for e in payload["entries"] if e["status"] == "negative_evidence")
    print(
        f"PATENTS BUILT ({'refresh' if args.refresh else 'offline'}) | "
        f"total={len(payload['entries'])} | verified_filing={verified} | negative_evidence={neg}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
