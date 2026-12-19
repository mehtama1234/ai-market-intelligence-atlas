from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

ROOT_DIR = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = ROOT_DIR / "schemas"
DATA_DIR = ROOT_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"

DEFAULT_DB_PATH = Path(
    r"C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite"
)
DEFAULT_SL_ROOT = Path(r"C:\Users\mehta\.gemini\antigravity\scratch\startups-landscape")
DEFAULT_PORTFOLIO_PKGS = Path(
    r"C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\packages"
)

EXPECTED_SQLITE_SHA256 = "8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B"

WAVE1_DOMAINS: tuple[str, ...] = ("D1", "D2", "D3", "D4", "D5", "D6")
WAVE2_DOMAINS: tuple[str, ...] = ("D7", "D8", "D9", "D10", "D11")
WAVE3_DOMAINS: tuple[str, ...] = ("D12", "D13", "D14", "D15")
ALL_DOMAINS: tuple[str, ...] = WAVE1_DOMAINS + WAVE2_DOMAINS + WAVE3_DOMAINS

EXPECTED_RUBRIC_WEIGHTS: dict[str, float] = {
    "hiring_demand_score": 0.30,
    "patent_white_space_score": 0.30,
    "literature_bottleneck_score": 0.25,
    "flagship_readiness_score": 0.15,
}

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

ALL_SCHEMA_FILES = (
    "cohort_manifest.schema.json",
    "crosswalk.schema.json",
    "dossiers.schema.json",
    "patents.schema.json",
    "literature.schema.json",
    "synthesis.schema.json",
    "longitudinal.schema.json",
    "state.schema.json",
)

PLAIN_TEXT_KEYS: frozenset[str] = frozenset(
    {
        "plain",
        "title_plain",
        "skill_plain",
        "layman_summary_plain",
        "claim_mechanism_plain",
        "notes",
        "gap_summary_plain",
        "summary_plain",
        "delta_note_plain",
        "label_plain",
        "supply_chain_summary_plain",
    }
)

FLAGSHIP_PROPER_NOUNS: tuple[str, ...] = (
    "VeriCite RAG",
    "TrustPlane Firewall",
    "InferLens Bench",
    "DataForge Align",
    "Clinical Audit Workbench",
    "AtlasMEP",
    "Agentic Enterprise Platform",
    "AI Platform Mesh",
    "Sim2Real Envelope",
    "Gauntlet Sim2Real",
    "AI Hardware Analysis",
    "Accel Roofline Calc",
    "Edge Thermal Budget",
    "Grid Forecast Dispatch",
    "GridCompute OS",
    "VoltDispatch",
    "Auralis Voice OS",
    "Voice Turn Latency",
    "SilentGrid C2",
    "Semantic Trust Plane",
    "Agentic Commerce OS",
    "GPU-SPV Credit",
    "GpuspvCredit",
    "Si-RMF-2 PAC",
    "Aegis-2400",
    "FleetCarbon dMRV",
)
PLAIN_ALLOWED_PROPER_PHRASES = FLAGSHIP_PROPER_NOUNS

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
PLAIN_ACRONYM_ALLOWLIST = set(ALLOWED_PLAIN_TOKENS)

PATENT_ID_RE = re.compile(r"^(?:US|EP|WO|CN|JP|KR|GB|DE)[0-9]{4,}[A-Z0-9]*$")
ACRONYM_TOKEN_RE = re.compile(r"\b[A-Z][A-Z0-9-]{1,}\b|\b[A-Z]{2,}s\b")


def validate_plain_copy(texts: list[tuple[str, str]], max_words: int = 25) -> list[str]:
    errors: list[str] = []
    for loc, raw_text in texts:
        text = raw_text.strip()
        if not text:
            continue
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
        for sent in sentences:
            word_count = len(re.findall(r"\S+", sent))
            if word_count > max_words:
                errors.append(
                    f"{loc}: plain sentence has {word_count} words (> {max_words}): {sent!r}"
                )

        sanitized = text
        for phrase in FLAGSHIP_PROPER_NOUNS:
            sanitized = sanitized.replace(phrase, " ")

        for m in ACRONYM_TOKEN_RE.finditer(sanitized):
            tok = m.group(0).rstrip("-")
            base = tok[:-1] if tok.endswith("s") and len(tok) > 2 and tok[:-1].isupper() else tok
            if tok in ALLOWED_PLAIN_TOKENS or base in ALLOWED_PLAIN_TOKENS:
                continue
            if PATENT_ID_RE.match(tok):
                continue
            explained = bool(
                re.search(
                    rf"\b{re.escape(tok)}\s*\([^)]+\)|\(\s*{re.escape(tok)}\s*\)",
                    sanitized,
                )
            )
            if not explained:
                errors.append(f"{loc}: unexplained technical acronym {tok!r} in plain text")
    return errors


def scan_unexplained_acronyms(obj: Any, path_prefix: str = "") -> list[str]:
    hits: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            sub = f"{path_prefix}.{k}" if path_prefix else k
            if k in PLAIN_TEXT_KEYS and isinstance(v, str):
                cleaned = v
                for proper in FLAGSHIP_PROPER_NOUNS:
                    cleaned = cleaned.replace(proper, "")
                tokens = re.findall(r"\b[A-Z]{2,}(?:-[A-Z0-9]+)?\b", cleaned)
                bad = [
                    tok
                    for tok in tokens
                    if tok not in ALLOWED_PLAIN_TOKENS and not PATENT_ID_RE.match(tok)
                ]
                if bad:
                    hits.append(f"{sub}: unexplained acronym(s) {bad} in {v!r}")
            else:
                hits.extend(scan_unexplained_acronyms(v, sub))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            hits.extend(scan_unexplained_acronyms(item, f"{path_prefix}[{idx}]"))
    return hits


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def scan_banned_cliches(obj: Any, path_prefix: str = "") -> list[str]:
    hits: list[str] = []
    if isinstance(obj, str):
        low = obj.lower()
        for phrase in BANNED_CLICHES:
            if phrase in low:
                hits.append(f"{path_prefix}: contains banned cliche {phrase!r}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            hits.extend(scan_banned_cliches(item, f"{path_prefix}[{idx}]"))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            sub = f"{path_prefix}.{k}" if path_prefix else k
            hits.extend(scan_banned_cliches(v, sub))
    return hits


def validate_json_schema(instance: Any, schema_path: Path, label: str) -> list[str]:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(instance), key=lambda e: list(e.absolute_path))
    messages: list[str] = []
    for err in errors[:15]:
        loc = ".".join(str(p) for p in err.absolute_path) or "<root>"
        messages.append(f"{label} schema error at {loc}: {err.message}")
    return messages


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def query_sqlite_ground_truth(
    db_path: Path,
) -> tuple[dict[str, int], dict[str, int], set[str]]:
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        cur = conn.cursor()
        theme_counts = {
            row[0]: int(row[1])
            for row in cur.execute(
                "SELECT canonical_theme_id, COUNT(*) FROM postings GROUP BY canonical_theme_id"
            ).fetchall()
        }
        company_counts = {
            row[0]: int(row[1])
            for row in cur.execute(
                "SELECT company, COUNT(*) FROM postings GROUP BY company"
            ).fetchall()
        }
        theme_ids = {row[0] for row in cur.execute("SELECT theme_id FROM themes").fetchall()}
    finally:
        conn.close()
    return theme_counts, company_counts, theme_ids


def validate_m1(
    db_path: Path,
    sl_root: Path,
    portfolio_pkgs_dir: Path,
    skip_external: bool = False,
) -> tuple[list[str], dict[str, Any], dict[str, Any], dict[str, int]]:
    errors: list[str] = []

    # 1. Verify all 8 schemas are valid Draft 2020-12 schemas
    for schema_name in ALL_SCHEMA_FILES:
        spath = SCHEMAS_DIR / schema_name
        if not spath.exists():
            errors.append(f"Missing schema file: {spath}")
        else:
            schema = load_json(spath)
            Draft202012Validator.check_schema(schema)

    # 2. Load cohort_manifest.json and crosswalk.json
    manifest_path = DATA_DIR / "cohort_manifest.json"
    crosswalk_path = DATA_DIR / "crosswalk.json"
    if not manifest_path.exists():
        errors.append(f"Missing {manifest_path}")
        return errors, {}, {}, {}
    if not crosswalk_path.exists():
        errors.append(f"Missing {crosswalk_path}")
        return errors, {}, {}, {}

    manifest = load_json(manifest_path)
    crosswalk = load_json(crosswalk_path)

    errors.extend(
        validate_json_schema(manifest, SCHEMAS_DIR / "cohort_manifest.schema.json", "cohort_manifest.json")
    )
    errors.extend(
        validate_json_schema(crosswalk, SCHEMAS_DIR / "crosswalk.schema.json", "crosswalk.json")
    )

    # 3. Query read-only SQLite ground truth (or use crosswalk index when --offline-ci and disk absent)
    company_counts: dict[str, int] = {}
    theme_counts: dict[str, int] = {}
    theme_ids: set[str] = {f"T{i:02d}" for i in range(1, 16)}

    if not skip_external:
        theme_counts, company_counts, theme_ids = query_sqlite_ground_truth(db_path)
        if sum(theme_counts.values()) != 3341:
            errors.append(f"SQLite posting total expected 3341, got {sum(theme_counts.values())}")
        if len(company_counts) != 389:
            errors.append(f"SQLite company total expected 389, got {len(company_counts)}")
        if len(theme_ids) != 15:
            errors.append(f"SQLite theme total expected 15, got {len(theme_ids)}")
    else:
        company_counts = {
            c["company"]: int(c["posting_count"]) for c in crosswalk.get("company_index", [])
        }

    # 4. Validate cohort_manifest domain distributions & source references (Wave 1 + Wave 2 + Wave 3 = 90 entities)
    w1_entities = manifest.get("wave1_entities", [])
    w2_entities = manifest.get("wave2_entities", [])
    w3_entities = manifest.get("wave3_entities", [])
    all_entities = w1_entities + w2_entities + w3_entities

    w1_dom_counts = Counter(e["domain_id"] for e in w1_entities)
    for dom in WAVE1_DOMAINS:
        if w1_dom_counts[dom] != 6:
            errors.append(f"cohort_manifest.wave1_entities[{dom}] expected 6, got {w1_dom_counts[dom]}")

    w2_dom_counts = Counter(e["domain_id"] for e in w2_entities)
    for dom in WAVE2_DOMAINS:
        if w2_dom_counts[dom] != 6:
            errors.append(f"cohort_manifest.wave2_entities[{dom}] expected 6, got {w2_dom_counts[dom]}")

    w3_dom_counts = Counter(e["domain_id"] for e in w3_entities)
    for dom in WAVE3_DOMAINS:
        if w3_dom_counts[dom] != 6:
            errors.append(f"cohort_manifest.wave3_entities[{dom}] expected 6, got {w3_dom_counts[dom]}")

    entity_ids = [e["entity_id"] for e in all_entities]
    if len(set(entity_ids)) != len(entity_ids):
        errors.append("cohort_manifest entities contain duplicate entity_id values")
    if len(all_entities) != 90:
        errors.append(f"cohort_manifest total entities expected 90, got {len(all_entities)}")

    if not skip_external:
        sl_records = load_json(sl_root / "data" / "research-records.json")
        sl_company_ids = {c["id"] for c in sl_records.get("companies", [])}
        pt_briefs = {
            p.stem for p in (sl_root / "products" / "_patterns" / "briefs" / "problem-types").glob("*.md")
        }

        for ent in all_entities:
            if ent["problem_type_id"] not in pt_briefs:
                errors.append(
                    f"cohort_manifest {ent['entity_id']}: unknown problem_type_id {ent['problem_type_id']!r}"
                )
            if ent["entity_kind"] != "cluster":
                if ent["sl_company_id"] not in sl_company_ids:
                    errors.append(
                        f"cohort_manifest {ent['entity_id']}: unknown sl_company_id {ent['sl_company_id']!r}"
                    )
                prod_dir = sl_root / "products" / ent["sl_theme"] / str(ent["sl_slug"])
                if not prod_dir.exists():
                    errors.append(f"cohort_manifest {ent['entity_id']}: missing SL folder {prod_dir}")
            sq_name = ent.get("sqlite_company_name")
            if sq_name is not None and sq_name not in company_counts:
                errors.append(
                    f"cohort_manifest {ent['entity_id']}: sqlite_company_name {sq_name!r} not in expansion.sqlite"
                )

    rc_dom_counts = Counter(rc["domain_id"] for rc in manifest.get("role_clusters", []))
    for dom in ALL_DOMAINS:
        if rc_dom_counts[dom] != 3:
            errors.append(f"cohort_manifest.role_clusters[{dom}] expected 3, got {rc_dom_counts[dom]}")

    inc_dom_counts = Counter(inc["domain_id"] for inc in manifest.get("incumbents", []))
    for dom in ALL_DOMAINS:
        if inc_dom_counts[dom] < 2:
            errors.append(f"cohort_manifest.incumbents[{dom}] expected >=2, got {inc_dom_counts[dom]}")

    # 5. Validate crosswalk accounting invariants & FK parity with cohort_manifest
    tmap = crosswalk.get("theme_to_domain_map", [])
    if {t["theme_id"] for t in tmap} != theme_ids:
        errors.append("crosswalk.theme_to_domain_map does not match all 15 theme_ids")
    if not skip_external:
        for t in tmap:
            exp_c = theme_counts.get(t["theme_id"], -1)
            if t["unique_postings"] != exp_c:
                errors.append(
                    f"crosswalk theme {t['theme_id']} postings={t['unique_postings']} != SQLite {exp_c}"
                )
    if sum(t["unique_postings"] for t in tmap) != 3341:
        errors.append("crosswalk theme_to_domain_map postings sum != 3341")

    cw_tracks = {tr for t in tmap for tr in t["portfolio_track_ids"]}
    cw_packages = {pkg for t in tmap for pkg in t["portfolio_packages"]}
    if len(cw_tracks) != 10:
        errors.append(f"crosswalk represented tracks expected 10, got {len(cw_tracks)}")
    if len(cw_packages) != 50:
        errors.append(f"crosswalk represented packages expected 50, got {len(cw_packages)}")
    if not skip_external:
        disk_packages = {p.name for p in portfolio_pkgs_dir.iterdir() if p.is_dir()}
        if cw_packages != disk_packages:
            errors.append(
                f"crosswalk represented packages mismatch: missing={sorted(disk_packages - cw_packages)}"
            )

    domains = crosswalk.get("domains", [])
    if tuple(d["domain_id"] for d in domains) != ALL_DOMAINS:
        errors.append(f"crosswalk.domains expected {ALL_DOMAINS}, got {[d['domain_id'] for d in domains]}")
    if sum(d["primary_postings_count"] for d in domains) != 3341:
        errors.append("crosswalk domains primary_postings_count sum != 3341")
    cw_totals = crosswalk.get("totals", {})
    if cw_totals.get("wave3_domains") != 4:
        errors.append(f"crosswalk.totals.wave3_domains expected 4, got {cw_totals.get('wave3_domains')}")
    if cw_totals.get("total_domains") != 15:
        errors.append(f"crosswalk.totals.total_domains expected 15, got {cw_totals.get('total_domains')}")

    manifest_rc_by_id = {rc["cluster_id"]: rc for rc in manifest.get("role_clusters", [])}
    manifest_ent_by_id = {e["entity_id"]: e for e in all_entities}

    seen_cw_rcs: set[str] = set()
    seen_cw_entities: set[str] = set()
    for d in domains:
        dom_id = d["domain_id"]
        for rc in d.get("under_explored_role_clusters", []):
            cid = rc["cluster_id"]
            seen_cw_rcs.add(cid)
            if cid not in manifest_rc_by_id or manifest_rc_by_id[cid]["domain_id"] != dom_id:
                errors.append(f"crosswalk role_cluster {cid} does not match cohort_manifest for {dom_id}")
        for sm in d.get("startup_hiring_mappings", []):
            eid = sm["entity_id"]
            seen_cw_entities.add(eid)
            if eid not in manifest_ent_by_id or manifest_ent_by_id[eid]["domain_id"] != dom_id:
                errors.append(f"crosswalk startup_hiring_mapping {eid} does not match cohort_manifest for {dom_id}")
            for rc_id in sm["hired_role_clusters"]:
                if rc_id not in manifest_rc_by_id:
                    errors.append(f"crosswalk {eid} references unknown role_cluster {rc_id}")

    if seen_cw_rcs != set(manifest_rc_by_id.keys()):
        errors.append("crosswalk under_explored_role_clusters missing cohort_manifest role_clusters")
    if seen_cw_entities != set(manifest_ent_by_id.keys()):
        errors.append("crosswalk startup_hiring_mappings missing cohort_manifest entities")

    cidx = crosswalk.get("company_index", [])
    cw_company_counts = {c["company"]: c["posting_count"] for c in cidx}
    if len(cidx) != 389 or sum(cw_company_counts.values()) != 3341:
        errors.append("crosswalk.company_index must contain 389 companies summing to 3341 postings")
    if not skip_external and cw_company_counts != company_counts:
        errors.append("crosswalk.company_index does not match SQLite exact 389 companies and counts")

    # 6. Cliché scan & plain-language checks on M1 JSONs
    errors.extend(scan_banned_cliches(manifest, "cohort_manifest.json"))
    errors.extend(scan_banned_cliches(crosswalk, "crosswalk.json"))

    m1_plain_texts: list[tuple[str, str]] = [
        (f"cohort_manifest.role_clusters[{rc['cluster_id']}].title_plain", rc["title_plain"])
        for rc in manifest.get("role_clusters", [])
    ]
    for d in domains:
        dom_id = d["domain_id"]
        m1_plain_texts.append((f"crosswalk.domains[{dom_id}].plain_name", d["plain_name"]))
        for rc in d.get("under_explored_role_clusters", []):
            m1_plain_texts.append(
                (f"crosswalk.domains[{dom_id}].{rc['cluster_id']}.title_plain", rc["title_plain"])
            )
        for sg in d.get("skill_demand_gaps", []):
            m1_plain_texts.append(
                (f"crosswalk.domains[{dom_id}].{sg['gap_id']}.skill_plain", sg["skill_plain"])
            )
    errors.extend(validate_plain_copy(m1_plain_texts))
    errors.extend(scan_unexplained_acronyms(crosswalk, "crosswalk.json"))

    return errors, manifest, crosswalk, company_counts


def validate_full_corpus(
    manifest: dict[str, Any],
    crosswalk: dict[str, Any],
    company_counts: dict[str, int],
    db_path: Path = DEFAULT_DB_PATH,
    skip_external: bool = False,
) -> list[str]:
    errors: list[str] = []

    dossiers_path = DATA_DIR / "dossiers.json"
    patents_path = DATA_DIR / "patents.json"
    literature_path = DATA_DIR / "literature.json"
    synthesis_path = DATA_DIR / "synthesis.json"
    longitudinal_path = DATA_DIR / "longitudinal.json"
    baseline_path = CACHE_DIR / "wave_snapshots_baseline.json"
    state_path = ROOT_DIR / "STATE.json"

    for req_path in (
        dossiers_path,
        patents_path,
        literature_path,
        synthesis_path,
        longitudinal_path,
        baseline_path,
        state_path,
    ):
        if not req_path.exists():
            errors.append(f"Missing required Wave 3 file: {req_path}")
    if errors:
        return errors

    dossiers = load_json(dossiers_path)
    patents = load_json(patents_path)
    literature = load_json(literature_path)
    synthesis = load_json(synthesis_path)
    longitudinal = load_json(longitudinal_path)
    baseline = load_json(baseline_path)
    state = load_json(state_path)

    errors.extend(validate_json_schema(dossiers, SCHEMAS_DIR / "dossiers.schema.json", "dossiers.json"))
    errors.extend(validate_json_schema(patents, SCHEMAS_DIR / "patents.schema.json", "patents.json"))
    errors.extend(validate_json_schema(literature, SCHEMAS_DIR / "literature.schema.json", "literature.json"))
    errors.extend(validate_json_schema(synthesis, SCHEMAS_DIR / "synthesis.schema.json", "synthesis.json"))
    errors.extend(validate_json_schema(longitudinal, SCHEMAS_DIR / "longitudinal.schema.json", "longitudinal.json"))
    errors.extend(validate_json_schema(state, SCHEMAS_DIR / "state.schema.json", "STATE.json"))

    all_entities = (
        manifest["wave1_entities"]
        + manifest.get("wave2_entities", [])
        + manifest.get("wave3_entities", [])
    )
    manifest_entities = {e["entity_id"]: e for e in all_entities}
    manifest_incumbents = {i["entity_id"]: i for i in manifest["incumbents"]}
    manifest_rcs = {r["cluster_id"]: r for r in manifest["role_clusters"]}

    # Dossiers FK parity (90 dossiers across D1-D15)
    dossier_items = dossiers.get("dossiers", [])
    if len(dossier_items) != 90:
        errors.append(f"dossiers.json expected 90 dossiers, got {len(dossier_items)}")
    dossier_ids = [d["entity_id"] for d in dossier_items]
    if set(dossier_ids) != set(manifest_entities.keys()):
        errors.append(
            f"dossiers.json entity_ids mismatch cohort_manifest: missing={sorted(set(manifest_entities) - set(dossier_ids))}"
        )
    doss_dom_counts = Counter(d["domain_id"] for d in dossier_items)
    for dom in ALL_DOMAINS:
        if doss_dom_counts[dom] != 6:
            errors.append(f"dossiers.json[{dom}] expected 6, got {doss_dom_counts[dom]}")

    for d in dossier_items:
        ent = manifest_entities.get(d["entity_id"])
        if ent:
            if d["domain_id"] != ent["domain_id"]:
                errors.append(f"dossiers {d['entity_id']}: domain_id mismatch")
            sq_name = ent["sqlite_company_name"]
            expected_count = company_counts.get(sq_name, 0) if sq_name else 0
            if d["sqlite_footprint"]["posting_count"] != expected_count:
                errors.append(
                    f"dossiers {d['entity_id']}: sqlite_footprint.posting_count={d['sqlite_footprint']['posting_count']} != {expected_count}"
                )
            repo = d["questions"]["q7_flagship_fit"]["flagship_repo"]
            if repo not in EXPECTED_FLAGSHIP_REPOS:
                errors.append(f"dossiers {d['entity_id']}: unexpected flagship_repo {repo!r}")

    # Patents FK & cache parity (120 entries covering 90 entities + 30 incumbents)
    patent_entries = patents.get("entries", [])
    if len(patent_entries) < 120:
        errors.append(f"patents.json expected >= 120 entries, got {len(patent_entries)}")
    patent_entry_ids = {p["entry_id"] for p in patent_entries}
    covered_patent_entities = {p["entity_id"] for p in patent_entries}
    expected_patent_entities = set(manifest_entities.keys()) | set(manifest_incumbents.keys())
    missing_patent_entities = expected_patent_entities - covered_patent_entities
    if missing_patent_entities:
        errors.append(f"patents.json missing coverage for entities: {sorted(missing_patent_entities)}")

    patents_raw = patents_path.read_text(encoding="utf-8")
    if "fetch_error" in patents_raw:
        errors.append("patents.json contains forbidden 'fetch_error'")

    patent_cache_path = CACHE_DIR / "patent_search_snapshots.json"
    if not patent_cache_path.exists():
        errors.append(f"Missing offline patent cache: {patent_cache_path}")
    else:
        patent_cache = load_json(patent_cache_path)
        cache_raw = json.dumps(patent_cache)
        for p in patent_entries:
            if p["status"] == "verified_filing" and p["patent_id"] not in cache_raw:
                errors.append(
                    f"patents.json {p['entry_id']}: patent_id {p['patent_id']} not backed in patent_search_snapshots.json"
                )
            elif (
                p["status"] == "negative_evidence"
                and p["entity_id"] not in cache_raw
                and p["entity_name"] not in cache_raw
            ):
                errors.append(
                    f"patents.json {p['entry_id']}: negative_evidence not backed in patent_search_snapshots.json"
                )

    # Literature FK & cache parity (90 papers across D1-D15)
    papers = literature.get("papers", [])
    if len(papers) != 90:
        errors.append(f"literature.json expected 90 papers, got {len(papers)}")
    paper_ids = {p["paper_id"] for p in papers}
    lit_dom_counts = Counter(p["domain_id"] for p in papers)
    for dom in ALL_DOMAINS:
        if lit_dom_counts[dom] != 6:
            errors.append(f"literature.json papers[{dom}] expected 6, got {lit_dom_counts[dom]}")

    openalex_cache_path = CACHE_DIR / "openalex_papers.json"
    extra_cache_path = CACHE_DIR / "literature_extra_records.json"
    lit_cache_raw = ""
    if openalex_cache_path.exists():
        lit_cache_raw += openalex_cache_path.read_text(encoding="utf-8")
    if extra_cache_path.exists():
        lit_cache_raw += extra_cache_path.read_text(encoding="utf-8")
    if not lit_cache_raw:
        errors.append("Missing literature offline cache files in data/cache/")

    for p in papers:
        for rc_id in p.get("downstream_job_roles", []):
            if rc_id not in manifest_rcs:
                errors.append(f"literature.json {p['paper_id']}: unknown role_cluster {rc_id}")
        for opp in p.get("downstream_patent_opportunities", []):
            if opp["patent_entry_id"] not in patent_entry_ids:
                errors.append(
                    f"literature.json {p['paper_id']}: unknown patent_entry_id {opp['patent_entry_id']}"
                )
        ids = p.get("identifiers", {})
        id_vals = [v for v in ids.values() if isinstance(v, str) and v]
        if lit_cache_raw and not any(val in lit_cache_raw for val in id_vals):
            errors.append(
                f"literature.json {p['paper_id']}: none of identifiers {id_vals} found in offline cache"
            )

    # Synthesis FK traceability, rubric math & deterministic ranking
    weights = synthesis.get("rubric", {}).get("weights", {})
    if weights != EXPECTED_RUBRIC_WEIGHTS:
        errors.append(f"synthesis.json rubric.weights mismatch: {weights} != {EXPECTED_RUBRIC_WEIGHTS}")

    domain_scores = synthesis.get("domain_scores", [])
    if [ds["domain_id"] for ds in domain_scores] != list(ALL_DOMAINS):
        errors.append("synthesis.json domain_scores must cover D1..D15 in order")

    opps = synthesis.get("opportunities", [])
    if len(opps) != 30:
        errors.append(f"synthesis.json expected 30 opportunities, got {len(opps)}")

    opp_dom_counts = Counter(o["domain_id"] for o in opps)
    for ds in domain_scores:
        did = ds["domain_id"]
        sub = ds["sub_scores"]
        expected_comp = round(sum(EXPECTED_RUBRIC_WEIGHTS[k] * sub[k] for k in EXPECTED_RUBRIC_WEIGHTS), 2)
        if abs(ds["composite_score"] - expected_comp) > 0.02:
            errors.append(
                f"synthesis.json domain_scores[{did}]: composite_score={ds['composite_score']} != weighted sum {expected_comp}"
            )
        if ds["opportunity_count"] != opp_dom_counts[did]:
            errors.append(
                f"synthesis.json domain_scores[{did}]: opportunity_count={ds['opportunity_count']} != {opp_dom_counts[did]}"
            )
        for repo in ds.get("flagship_repos", []):
            if repo not in EXPECTED_FLAGSHIP_REPOS:
                errors.append(f"synthesis.json domain_scores[{did}]: unexpected flagship_repo {repo!r}")

    for dom in ALL_DOMAINS:
        if opp_dom_counts[dom] < 1:
            errors.append(f"synthesis.json opportunities missing coverage for domain {dom}")

    ranks = [o["rank"] for o in opps]
    if ranks != list(range(1, len(opps) + 1)):
        errors.append(f"synthesis.json opportunities ranks must be strictly 1..{len(opps)}")

    expected_order = sorted(
        opps,
        key=lambda item: (-item["composite_score"], item["domain_id"], item["opportunity_id"]),
    )
    if [o["opportunity_id"] for o in opps] != [o["opportunity_id"] for o in expected_order]:
        errors.append("synthesis.json opportunities are not deterministically sorted by (-composite_score, domain_id, opportunity_id)")

    for o in opps:
        oid = o["opportunity_id"]
        sub = o["sub_scores"]
        expected_comp = round(sum(EXPECTED_RUBRIC_WEIGHTS[k] * sub[k] for k in EXPECTED_RUBRIC_WEIGHTS), 2)
        if abs(o["composite_score"] - expected_comp) > 0.02:
            errors.append(
                f"synthesis.json {oid}: composite_score={o['composite_score']} != weighted sum {expected_comp}"
            )
        for cid in o["cluster_ids"]:
            if cid not in manifest_rcs:
                errors.append(f"synthesis.json {oid}: unknown cluster_id {cid!r}")
        for eid in o["entity_ids"]:
            if eid not in manifest_entities:
                errors.append(f"synthesis.json {oid}: unknown entity_id {eid!r}")
        for pid in o["patent_entry_ids"]:
            if pid not in patent_entry_ids:
                errors.append(f"synthesis.json {oid}: unknown patent_entry_id {pid!r}")
        for lid in o["paper_ids"]:
            if lid not in paper_ids:
                errors.append(f"synthesis.json {oid}: unknown paper_id {lid!r}")
        if o["flagship_repo"] not in EXPECTED_FLAGSHIP_REPOS:
            errors.append(f"synthesis.json {oid}: unexpected flagship_repo {o['flagship_repo']!r}")

    # Longitudinal deltas & T08/T04 supply-chain reconciliation
    snaps = longitudinal.get("snapshot_summaries", [])
    if [s["wave"] for s in snaps] != ["wave-1", "wave-2", "wave-3"]:
        errors.append("longitudinal.json snapshot_summaries must cover wave-1, wave-2, wave-3 in order")
    elif len(snaps) == 3:
        w1_base = baseline.get("wave_1", {})
        w2_base = baseline.get("wave_2", {})
        for key in (
            "domains_count",
            "total_postings",
            "total_companies",
            "dossiers_count",
            "patent_entries_count",
            "verified_patents_count",
            "negative_evidence_count",
            "literature_papers_count",
            "opportunities_count",
        ):
            if snaps[0].get(key) != w1_base.get(key):
                errors.append(f"longitudinal.json wave-1 {key}={snaps[0].get(key)} != baseline {w1_base.get(key)}")
            if snaps[1].get(key) != w2_base.get(key):
                errors.append(f"longitudinal.json wave-2 {key}={snaps[1].get(key)} != baseline {w2_base.get(key)}")

        w3_ver = sum(1 for p in patent_entries if p["status"] == "verified_filing")
        w3_neg = sum(1 for p in patent_entries if p["status"] == "negative_evidence")
        expected_w3_snap = {
            "domains_count": len(crosswalk.get("domains", [])),
            "total_postings": crosswalk.get("totals", {}).get("unique_postings"),
            "total_companies": crosswalk.get("totals", {}).get("unique_companies"),
            "dossiers_count": len(dossier_items),
            "patent_entries_count": len(patent_entries),
            "verified_patents_count": w3_ver,
            "negative_evidence_count": w3_neg,
            "literature_papers_count": len(papers),
            "opportunities_count": len(opps),
        }
        for key, exp_val in expected_w3_snap.items():
            if snaps[2].get(key) != exp_val:
                errors.append(f"longitudinal.json wave-3 {key}={snaps[2].get(key)} != {exp_val}")

    dom_deltas = longitudinal.get("domain_deltas", [])
    if [d["domain_id"] for d in dom_deltas] != list(ALL_DOMAINS):
        errors.append("longitudinal.json domain_deltas must cover D1..D15 in order")
    else:
        cw_dom_map = {d["domain_id"]: d for d in crosswalk.get("domains", [])}
        syn_dom_map = {d["domain_id"]: d for d in domain_scores}
        w1_posts_map = baseline.get("wave_1", {}).get("postings_by_domain", {})
        w2_dom_map = baseline.get("wave_2", {}).get("domains", {})
        if sum(d["postings_w1"] for d in dom_deltas) != 3341:
            errors.append("longitudinal.json domain_deltas postings_w1 sum != 3341")
        if sum(d["postings_w2"] for d in dom_deltas) != 3341:
            errors.append("longitudinal.json domain_deltas postings_w2 sum != 3341")
        if sum(d["postings_w3"] for d in dom_deltas) != 3341:
            errors.append("longitudinal.json domain_deltas postings_w3 sum != 3341")
        for dd in dom_deltas:
            did = dd["domain_id"]
            if dd["postings_w1"] != w1_posts_map.get(did, 0):
                errors.append(f"longitudinal.json domain_deltas[{did}] postings_w1 mismatch")
            exp_w2_posts = w2_dom_map.get(did, {}).get("postings_w2", 0)
            if dd["postings_w2"] != exp_w2_posts:
                errors.append(f"longitudinal.json domain_deltas[{did}] postings_w2 mismatch")
            if dd["postings_w3"] != cw_dom_map[did]["primary_postings_count"]:
                errors.append(f"longitudinal.json domain_deltas[{did}] postings_w3 mismatch crosswalk")
            if dd["posting_delta_w1_w2"] != dd["postings_w2"] - dd["postings_w1"]:
                errors.append(f"longitudinal.json domain_deltas[{did}] posting_delta_w1_w2 math mismatch")
            if dd["posting_delta_w2_w3"] != dd["postings_w3"] - dd["postings_w2"]:
                errors.append(f"longitudinal.json domain_deltas[{did}] posting_delta_w2_w3 math mismatch")
            if dd["verified_patents_w3"] != syn_dom_map[did]["verified_patents_count"]:
                errors.append(f"longitudinal.json domain_deltas[{did}] verified_patents_w3 mismatch synthesis")
            if abs(dd["composite_score_w3"] - syn_dom_map[did]["composite_score"]) > 0.01:
                errors.append(f"longitudinal.json domain_deltas[{did}] composite_score_w3 mismatch synthesis")

    opp_deltas = longitudinal.get("opportunity_deltas", [])
    syn_opp_map = {o["opportunity_id"]: o for o in opps}
    w2_opp_map = {o["opportunity_id"]: o for o in baseline.get("wave_2", {}).get("opportunities", [])}
    if {o["opportunity_id"] for o in opp_deltas} != set(syn_opp_map.keys()):
        errors.append("longitudinal.json opportunity_deltas IDs mismatch synthesis.json opportunities")
    for od in opp_deltas:
        oid = od["opportunity_id"]
        if oid in syn_opp_map:
            if od["rank_w3"] != syn_opp_map[oid]["rank"]:
                errors.append(f"longitudinal.json opportunity_deltas[{oid}] rank_w3 mismatch")
            if abs(od["score_w3"] - syn_opp_map[oid]["composite_score"]) > 0.01:
                errors.append(f"longitudinal.json opportunity_deltas[{oid}] score_w3 mismatch")
        if oid in w2_opp_map:
            w2o = w2_opp_map[oid]
            if od["rank_w2"] != w2o["rank_w2"] or od["rank_delta_w2_w3"] != w2o["rank_w2"] - od["rank_w3"]:
                errors.append(f"longitudinal.json opportunity_deltas[{oid}] rank_delta_w2_w3 mismatch")
            if abs((od["score_delta_w2_w3"] or 0.0) - round(od["score_w3"] - w2o["score_w2"], 2)) > 0.02:
                errors.append(f"longitudinal.json opportunity_deltas[{oid}] score_delta_w2_w3 mismatch")

    sc_sig = longitudinal.get("supply_chain_signals", {})
    jur_counts = Counter(p["jurisdiction"] for p in patent_entries if p["status"] == "verified_filing")
    expected_jur_mix = {
        "USPTO": int(jur_counts.get("USPTO", 0)),
        "EPO": int(jur_counts.get("EPO", 0)),
        "WIPO": int(jur_counts.get("WIPO", 0)),
        "Google_Patents": int(jur_counts.get("Google Patents", 0)),
    }
    if sc_sig.get("patent_jurisdiction_mix") != expected_jur_mix:
        errors.append(
            f"longitudinal.json patent_jurisdiction_mix={sc_sig.get('patent_jurisdiction_mix')} != {expected_jur_mix}"
        )

    if not skip_external:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            sc_rows = conn.execute(
                "SELECT canonical_theme_id, company, first_seen_date, last_seen_date, cycles_json "
                "FROM postings WHERE canonical_theme_id IN ('T08', 'T04')"
            ).fetchall()
        finally:
            conn.close()
        t08_cnt = sum(1 for r in sc_rows if r[0] == "T08")
        t04_cnt = sum(1 for r in sc_rows if r[0] == "T04")
        t08_comps = len({r[1] for r in sc_rows if r[0] == "T08"})
        t04_comps = len({r[1] for r in sc_rows if r[0] == "T04"})
        first_min = min(r[2] for r in sc_rows if r[2])
        last_max = max(r[3] for r in sc_rows if r[3])
        multi_cyc = sum(1 for r in sc_rows if len(json.loads(r[4] or "[]")) > 1)
        cw_win = sc_sig.get("capture_window", {})
        if (
            sc_sig.get("total_postings") != len(sc_rows)
            or sc_sig.get("t08_postings") != t08_cnt
            or sc_sig.get("t08_companies") != t08_comps
            or sc_sig.get("t04_postings") != t04_cnt
            or sc_sig.get("t04_companies") != t04_comps
            or cw_win.get("first_seen_min") != first_min
            or cw_win.get("last_seen_max") != last_max
            or cw_win.get("multi_cycle_postings") != multi_cyc
        ):
            errors.append("longitudinal.json supply_chain_signals T08/T04 counts or capture_window mismatch SQLite")

    # STATE.json metrics & wave-3 completion parity
    if state.get("current_wave") != "wave-3":
        errors.append(f"STATE.json current_wave expected 'wave-3', got {state.get('current_wave')!r}")
    if state.get("wave_status", {}).get("wave-3") != "completed":
        errors.append("STATE.json wave_status.wave-3 must be 'completed'")
    if set(state.get("completed_domains", [])) != set(ALL_DOMAINS):
        errors.append("STATE.json completed_domains must cover D1..D15")
    w3_hooks = state.get("wave_3_continuation_hooks", [])
    if len(w3_hooks) != 5 or any(h.get("status") != "completed" for h in w3_hooks):
        errors.append("STATE.json wave_3_continuation_hooks must have 5 hooks all with status='completed'")

    metrics = state.get("metrics", {})
    if metrics.get("postings_accounted") != 3341:
        errors.append("STATE.json metrics.postings_accounted expected 3341")
    if metrics.get("companies_accounted") != 389:
        errors.append("STATE.json metrics.companies_accounted expected 389")
    if metrics.get("dossiers_count") != len(dossier_items):
        errors.append("STATE.json metrics.dossiers_count mismatch")
    if metrics.get("patent_entries_count") != len(patent_entries):
        errors.append("STATE.json metrics.patent_entries_count mismatch")
    if metrics.get("literature_papers_count") != len(papers):
        errors.append("STATE.json metrics.literature_papers_count mismatch")
    if metrics.get("synthesis_opportunities_count") != len(opps):
        errors.append("STATE.json metrics.synthesis_opportunities_count mismatch")

    # Plain-language sentence length (<= 25 words) and zero unexplained acronym checks across R2-R4 + synthesis
    full_plain_texts: list[tuple[str, str]] = []
    for d in dossier_items:
        eid = d["entity_id"]
        full_plain_texts.append((f"dossiers[{eid}].layman_summary_plain", d["layman_summary_plain"]))
        for qk, qv in d.get("questions", {}).items():
            full_plain_texts.append((f"dossiers[{eid}].{qk}.plain", qv["plain"]))
    for p in patent_entries:
        pid = p["entry_id"]
        if p["status"] == "verified_filing":
            full_plain_texts.append((f"patents[{pid}].claim_mechanism_plain", p["claim_mechanism_plain"]))
        else:
            full_plain_texts.append((f"patents[{pid}].notes", p["notes"]))
    for p in papers:
        lid = p["paper_id"]
        for qk, qv in p.get("lens_7q", {}).items():
            full_plain_texts.append((f"literature[{lid}].{qk}.plain", qv["plain"]))

    full_plain_texts.append(("synthesis.rubric.methodology_plain", synthesis["rubric"]["methodology_plain"]))
    full_plain_texts.append(("synthesis.what_this_does_not_show", synthesis["what_this_does_not_show"]))
    for ds in domain_scores:
        full_plain_texts.append((f"synthesis.domain_scores[{ds['domain_id']}].domain_plain_name", ds["domain_plain_name"]))
    for o in opps:
        oid = o["opportunity_id"]
        full_plain_texts.append((f"synthesis.opportunities[{oid}].title_plain", o["title_plain"]))
        full_plain_texts.append((f"synthesis.opportunities[{oid}].gap_summary_plain", o["gap_summary_plain"]))
        full_plain_texts.append((f"synthesis.opportunities[{oid}].what_this_does_not_show", o["what_this_does_not_show"]))

    for s in snaps:
        full_plain_texts.append((f"longitudinal.snapshot_summaries[{s['wave']}].summary_plain", s["summary_plain"]))
    for dd in dom_deltas:
        did = dd["domain_id"]
        full_plain_texts.append((f"longitudinal.domain_deltas[{did}].domain_plain_name", dd["domain_plain_name"]))
        full_plain_texts.append((f"longitudinal.domain_deltas[{did}].delta_note_plain", dd["delta_note_plain"]))
    for od in opp_deltas:
        full_plain_texts.append((f"longitudinal.opportunity_deltas[{od['opportunity_id']}].title_plain", od["title_plain"]))
    for cp in sc_sig.get("chokepoint_counts", []):
        full_plain_texts.append((f"longitudinal.chokepoint[{cp['chokepoint_id']}].label_plain", cp["label_plain"]))
    for rf in sc_sig.get("regional_footprints", []):
        full_plain_texts.append((f"longitudinal.region[{rf['region_id']}].label_plain", rf["label_plain"]))
    full_plain_texts.append(
        ("longitudinal.supply_chain_signals.supply_chain_summary_plain", sc_sig.get("supply_chain_summary_plain", ""))
    )
    full_plain_texts.append(("longitudinal.what_this_does_not_show", longitudinal.get("what_this_does_not_show", "")))

    errors.extend(validate_plain_copy(full_plain_texts))
    for label, doc in (
        ("dossiers.json", dossiers),
        ("patents.json", patents),
        ("literature.json", literature),
        ("synthesis.json", synthesis),
        ("longitudinal.json", longitudinal),
    ):
        errors.extend(scan_unexplained_acronyms(doc, label))

    # Cliché scan on R2-R4, synthesis, longitudinal, STATE, GOAL, HANDOFF, README
    errors.extend(scan_banned_cliches(dossiers, "dossiers.json"))
    errors.extend(scan_banned_cliches(patents, "patents.json"))
    errors.extend(scan_banned_cliches(literature, "literature.json"))
    errors.extend(scan_banned_cliches(synthesis, "synthesis.json"))
    errors.extend(scan_banned_cliches(longitudinal, "longitudinal.json"))
    errors.extend(scan_banned_cliches(state, "STATE.json"))
    for doc_name in ("GOAL.md", "HANDOFF.md", "README.md"):
        doc_path = ROOT_DIR / doc_name
        if not doc_path.exists():
            errors.append(f"Missing persistent doc: {doc_path}")
        else:
            errors.extend(scan_banned_cliches(doc_path.read_text(encoding="utf-8"), doc_name))

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Offline corpus validator for Wave 1 & Wave 2 AI Market Intelligence Atlas"
    )
    parser.add_argument("--stage", choices=["m1", "full"], default="full")
    parser.add_argument(
        "--offline-ci",
        action="store_true",
        help="Skip external disk checks ONLY when external paths are absent (e.g., Linux CI runner).",
    )
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    parser.add_argument("--sl-root", type=Path, default=DEFAULT_SL_ROOT)
    parser.add_argument("--packages-dir", type=Path, default=DEFAULT_PORTFOLIO_PKGS)
    args = parser.parse_args()

    external_present = args.db_path.exists() and args.sl_root.exists() and args.packages_dir.exists()
    skip_external = bool(args.offline_ci and not external_present)

    if not skip_external:
        if not args.db_path.exists():
            print(f"FAIL: Required reference database missing: {args.db_path}")
            return 1
        if not args.sl_root.exists():
            print(f"FAIL: Required startups-landscape root missing: {args.sl_root}")
            return 1
        if not args.packages_dir.exists():
            print(f"FAIL: Required portfolio packages dir missing: {args.packages_dir}")
            return 1
        pre_sha = compute_sha256(args.db_path)
        if pre_sha != EXPECTED_SQLITE_SHA256:
            print(f"FAIL: Pre-check SQLite SHA-256 mismatch: {pre_sha} != {EXPECTED_SQLITE_SHA256}")
            return 1

    errors, manifest, crosswalk, company_counts = validate_m1(
        db_path=args.db_path,
        sl_root=args.sl_root,
        portfolio_pkgs_dir=args.packages_dir,
        skip_external=skip_external,
    )

    if args.stage == "full" and not errors:
        errors.extend(
            validate_full_corpus(
                manifest=manifest,
                crosswalk=crosswalk,
                company_counts=company_counts,
                db_path=args.db_path,
                skip_external=skip_external,
            )
        )

    post_sha = "SKIPPED_OFFLINE_CI"
    if not skip_external:
        post_sha = compute_sha256(args.db_path)
        if post_sha != EXPECTED_SQLITE_SHA256:
            errors.append(f"Post-check SQLite SHA-256 changed: {post_sha} != {EXPECTED_SQLITE_SHA256}")

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)):")
        for err in errors:
            print(f"  - {err}")
        return 1

    total_entities = (
        len(manifest.get("wave1_entities", []))
        + len(manifest.get("wave2_entities", []))
        + len(manifest.get("wave3_entities", []))
    )
    print(
        f"VALIDATION PASSED (stage={args.stage}, offline_ci={skip_external}) | sqlite_sha256={post_sha} "
        f"| entities={total_entities} "
        f"| postings={crosswalk.get('totals', {}).get('unique_postings')} "
        f"| companies={crosswalk.get('totals', {}).get('unique_companies')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
