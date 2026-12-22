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
WAVE4_DOMAINS: tuple[str, ...] = ("D16", "D17", "D18", "D19", "D20")
ALL_DOMAINS: tuple[str, ...] = WAVE1_DOMAINS + WAVE2_DOMAINS + WAVE3_DOMAINS + WAVE4_DOMAINS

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

ALL_SCHEMA_FILES = (
    "cohort_manifest.schema.json",
    "crosswalk.schema.json",
    "domains.schema.json",
    "dossiers.schema.json",
    "patents.schema.json",
    "literature.schema.json",
    "role_matrix.schema.json",
    "startup_universe.schema.json",
    "ats_deltas.schema.json",
    "flagship_telemetry.schema.json",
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
        "plain_name",
        "disjoint_split_rule_plain",
        "skill_gaps_plain",
        "north_star_plain",
        "problem_summary",
        "uvp_summary",
        "transition_note_plain",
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
    "Meridian",
    "AI for Sciences",
    "NeuroFlow Platform",
    "MechTrust OS",
    "ContinualRL OS",
    "WorldAction OS",
    "LLM Training & Inference",
    "Inference North Star",
    "Verifiable Rules Platform",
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


def scan_unexplained_acronyms(
    obj: Any,
    path_prefix: str = "",
    extra_keys: set[str] | frozenset[str] | None = None,
) -> list[str]:
    hits: list[str] = []
    target_keys = PLAIN_TEXT_KEYS if not extra_keys else (PLAIN_TEXT_KEYS | frozenset(extra_keys))
    if isinstance(obj, dict):
        for k, v in obj.items():
            sub = f"{path_prefix}.{k}" if path_prefix else k
            if k in target_keys and isinstance(v, str):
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
                hits.extend(scan_unexplained_acronyms(v, sub, extra_keys=extra_keys))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            hits.extend(scan_unexplained_acronyms(item, f"{path_prefix}[{idx}]", extra_keys=extra_keys))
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

    # 1. Verify all 13 schemas are valid Draft 2020-12 schemas
    for schema_name in ALL_SCHEMA_FILES:
        spath = SCHEMAS_DIR / schema_name
        if not spath.exists():
            errors.append(f"Missing schema file: {spath}")
        else:
            schema = load_json(spath)
            Draft202012Validator.check_schema(schema)

    # 2. Load cohort_manifest.json, crosswalk.json, and domains.json
    manifest_path = DATA_DIR / "cohort_manifest.json"
    crosswalk_path = DATA_DIR / "crosswalk.json"
    domains_path = DATA_DIR / "domains.json"
    if not manifest_path.exists():
        errors.append(f"Missing {manifest_path}")
        return errors, {}, {}, {}
    if not crosswalk_path.exists():
        errors.append(f"Missing {crosswalk_path}")
        return errors, {}, {}, {}
    if not domains_path.exists():
        errors.append(f"Missing {domains_path}")
        return errors, {}, {}, {}

    manifest = load_json(manifest_path)
    crosswalk = load_json(crosswalk_path)
    domains_doc = load_json(domains_path)

    errors.extend(
        validate_json_schema(manifest, SCHEMAS_DIR / "cohort_manifest.schema.json", "cohort_manifest.json")
    )
    errors.extend(
        validate_json_schema(crosswalk, SCHEMAS_DIR / "crosswalk.schema.json", "crosswalk.json")
    )
    errors.extend(
        validate_json_schema(domains_doc, SCHEMAS_DIR / "domains.schema.json", "domains.json")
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

    # 4. Validate cohort_manifest domain distributions & source references (Wave 1..5 = 140 entities)
    w1_entities = manifest.get("wave1_entities", [])
    w2_entities = manifest.get("wave2_entities", [])
    w3_entities = manifest.get("wave3_entities", [])
    w4_entities = manifest.get("wave4_entities", [])
    w5_entities = manifest.get("wave5_entities", [])
    all_entities = w1_entities + w2_entities + w3_entities + w4_entities + w5_entities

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

    w4_dom_counts = Counter(e["domain_id"] for e in w4_entities)
    for dom in WAVE4_DOMAINS:
        if w4_dom_counts[dom] != 6:
            errors.append(f"cohort_manifest.wave4_entities[{dom}] expected 6, got {w4_dom_counts[dom]}")

    w5_dom_counts = Counter(e["domain_id"] for e in w5_entities)
    for dom in ALL_DOMAINS:
        if w5_dom_counts[dom] != 1:
            errors.append(f"cohort_manifest.wave5_entities[{dom}] expected 1, got {w5_dom_counts[dom]}")

    entity_ids = [e["entity_id"] for e in all_entities]
    if len(set(entity_ids)) != len(entity_ids):
        errors.append("cohort_manifest entities contain duplicate entity_id values")
    if len(all_entities) != 140:
        errors.append(f"cohort_manifest total entities expected 140, got {len(all_entities)}")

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
            if ent["entity_kind"] not in ("cluster", "external_startup") and ent["sl_company_id"] is not None:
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
    if cw_totals.get("wave4_domains") != 5:
        errors.append(f"crosswalk.totals.wave4_domains expected 5, got {cw_totals.get('wave4_domains')}")
    if cw_totals.get("total_domains") != 20:
        errors.append(f"crosswalk.totals.total_domains expected 20, got {cw_totals.get('total_domains')}")

    # Validate domains.json parity against crosswalk.json
    dom_entries = domains_doc.get("domains", [])
    if tuple(d["domain_id"] for d in dom_entries) != ALL_DOMAINS:
        errors.append(f"domains.json expected {ALL_DOMAINS}, got {[d['domain_id'] for d in dom_entries]}")
    if sum(d["primary_postings_count"] for d in dom_entries) != 3341:
        errors.append("domains.json primary_postings_count sum != 3341")
    cw_dom_lookup = {d["domain_id"]: d for d in domains}
    for dd in dom_entries:
        did = dd["domain_id"]
        cw_d = cw_dom_lookup.get(did)
        if cw_d:
            if dd["primary_postings_count"] != cw_d["primary_postings_count"]:
                errors.append(f"domains.json[{did}] primary_postings_count mismatch crosswalk")
            if dd["unique_companies_count"] != cw_d["unique_companies_count"]:
                errors.append(f"domains.json[{did}] unique_companies_count mismatch crosswalk")
            if dd["name"] != cw_d["name"] or dd["plain_name"] != cw_d["plain_name"]:
                errors.append(f"domains.json[{did}] name/plain_name mismatch crosswalk")
        for repo in dd.get("flagship_repos", []):
            if repo not in EXPECTED_FLAGSHIP_REPOS:
                errors.append(f"domains.json[{did}]: unexpected flagship_repo {repo!r}")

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
    errors.extend(scan_banned_cliches(domains_doc, "domains.json"))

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
    for dd in dom_entries:
        dom_id = dd["domain_id"]
        m1_plain_texts.append((f"domains[{dom_id}].plain_name", dd["plain_name"]))
        m1_plain_texts.append((f"domains[{dom_id}].disjoint_split_rule_plain", dd["disjoint_split_rule_plain"]))
    errors.extend(validate_plain_copy(m1_plain_texts))
    errors.extend(scan_unexplained_acronyms(crosswalk, "crosswalk.json"))
    errors.extend(scan_unexplained_acronyms(domains_doc, "domains.json"))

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
    role_matrix_path = DATA_DIR / "role_matrix.json"
    startup_universe_path = DATA_DIR / "startup_universe.json"
    ats_deltas_path = DATA_DIR / "ats_deltas.json"
    flagship_telemetry_path = DATA_DIR / "flagship_telemetry.json"
    synthesis_path = DATA_DIR / "synthesis.json"
    longitudinal_path = DATA_DIR / "longitudinal.json"
    baseline_path = CACHE_DIR / "wave_snapshots_baseline.json"
    state_path = ROOT_DIR / "STATE.json"

    for req_path in (
        dossiers_path,
        patents_path,
        literature_path,
        role_matrix_path,
        startup_universe_path,
        ats_deltas_path,
        flagship_telemetry_path,
        synthesis_path,
        longitudinal_path,
        baseline_path,
        state_path,
    ):
        if not req_path.exists():
            errors.append(f"Missing required Wave 5 file: {req_path}")
    if errors:
        return errors

    dossiers = load_json(dossiers_path)
    patents = load_json(patents_path)
    literature = load_json(literature_path)
    role_matrix = load_json(role_matrix_path)
    startup_universe = load_json(startup_universe_path)
    ats_deltas = load_json(ats_deltas_path)
    flagship_telemetry = load_json(flagship_telemetry_path)
    synthesis = load_json(synthesis_path)
    longitudinal = load_json(longitudinal_path)
    baseline = load_json(baseline_path)
    state = load_json(state_path)

    errors.extend(validate_json_schema(dossiers, SCHEMAS_DIR / "dossiers.schema.json", "dossiers.json"))
    errors.extend(validate_json_schema(patents, SCHEMAS_DIR / "patents.schema.json", "patents.json"))
    errors.extend(validate_json_schema(literature, SCHEMAS_DIR / "literature.schema.json", "literature.json"))
    errors.extend(validate_json_schema(role_matrix, SCHEMAS_DIR / "role_matrix.schema.json", "role_matrix.json"))
    errors.extend(
        validate_json_schema(startup_universe, SCHEMAS_DIR / "startup_universe.schema.json", "startup_universe.json")
    )
    errors.extend(validate_json_schema(ats_deltas, SCHEMAS_DIR / "ats_deltas.schema.json", "ats_deltas.json"))
    errors.extend(
        validate_json_schema(
            flagship_telemetry, SCHEMAS_DIR / "flagship_telemetry.schema.json", "flagship_telemetry.json"
        )
    )
    errors.extend(validate_json_schema(synthesis, SCHEMAS_DIR / "synthesis.schema.json", "synthesis.json"))
    errors.extend(validate_json_schema(longitudinal, SCHEMAS_DIR / "longitudinal.schema.json", "longitudinal.json"))
    errors.extend(validate_json_schema(state, SCHEMAS_DIR / "state.schema.json", "STATE.json"))

    all_entities = (
        manifest["wave1_entities"]
        + manifest.get("wave2_entities", [])
        + manifest.get("wave3_entities", [])
        + manifest.get("wave4_entities", [])
        + manifest.get("wave5_entities", [])
    )
    manifest_entities = {e["entity_id"]: e for e in all_entities}
    manifest_incumbents = {i["entity_id"]: i for i in manifest["incumbents"]}
    manifest_rcs = {r["cluster_id"]: r for r in manifest["role_clusters"]}
    cw_dom_map = {d["domain_id"]: d for d in crosswalk.get("domains", [])}
    cw_gap_ids = {
        sg["gap_id"]
        for d in crosswalk.get("domains", [])
        for sg in d.get("skill_demand_gaps", [])
    }

    # Dossiers FK parity (140 dossiers across D1-D20, 7 per domain)
    dossier_items = dossiers.get("dossiers", [])
    if len(dossier_items) != 140:
        errors.append(f"dossiers.json expected 140 dossiers, got {len(dossier_items)}")
    dossier_ids = [d["entity_id"] for d in dossier_items]
    if set(dossier_ids) != set(manifest_entities.keys()):
        errors.append(
            f"dossiers.json entity_ids mismatch cohort_manifest: missing={sorted(set(manifest_entities) - set(dossier_ids))}"
        )
    doss_dom_counts = Counter(d["domain_id"] for d in dossier_items)
    for dom in ALL_DOMAINS:
        if doss_dom_counts[dom] != 7:
            errors.append(f"dossiers.json[{dom}] expected 7, got {doss_dom_counts[dom]}")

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

    # Patents FK & cache parity (180 entries covering 140 entities + 40 incumbents)
    patent_entries = patents.get("entries", [])
    if len(patent_entries) < 180:
        errors.append(f"patents.json expected >= 180 entries, got {len(patent_entries)}")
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

    # Literature FK & cache parity (120 papers across D1-D20)
    papers = literature.get("papers", [])
    if len(papers) != 120:
        errors.append(f"literature.json expected 120 papers, got {len(papers)}")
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
        if p.get("commercialization_status") == "academic_only":
            if p.get("commercialization_year") is not None or p.get("translation_lag_years") is not None:
                errors.append(
                    f"literature.json {p['paper_id']}: academic_only must have null commercialization_year and translation_lag_years"
                )
        else:
            cy = p.get("commercialization_year")
            tl = p.get("translation_lag_years")
            if cy is None or tl != max(0, cy - p["year"]):
                errors.append(
                    f"literature.json {p['paper_id']}: translation_lag_years={tl} != max(0, {cy}-{p['year']})"
                )

    vel_summary = literature.get("velocity_summary", {})
    if vel_summary.get("total_citations") != sum(p.get("cited_by_count", 0) for p in papers):
        errors.append("literature.json velocity_summary.total_citations mismatch sum of cited_by_count")
    if [x["domain_id"] for x in vel_summary.get("fastest_accelerating_by_domain", [])] != list(ALL_DOMAINS):
        errors.append("literature.json velocity_summary.fastest_accelerating_by_domain must cover D1..D20 in order")
    if len(vel_summary.get("top_accelerating_bottlenecks", [])) != 10:
        errors.append("literature.json velocity_summary.top_accelerating_bottlenecks expected 10 items")

    # Role-Function Matrix (12 job families x 20 domains = 240 cells, 3,341 postings)
    rm_families = role_matrix.get("job_families", [])
    rm_domains = role_matrix.get("domains", [])
    rm_cells = role_matrix.get("cells", [])
    if len(rm_families) != 12:
        errors.append(f"role_matrix.json expected 12 job_families, got {len(rm_families)}")
    if [d["domain_id"] for d in rm_domains] != list(ALL_DOMAINS):
        errors.append("role_matrix.json domains must cover D1..D20 in order")
    if len(rm_cells) != 240:
        errors.append(f"role_matrix.json expected 240 cells, got {len(rm_cells)}")
    if sum(c["posting_count"] for c in rm_cells) != 3341:
        errors.append("role_matrix.json cells posting_count sum != 3341")

    rm_dom_map = {d["domain_id"]: d for d in rm_domains}
    rm_jf_map = {jf["family_id"]: jf for jf in rm_families}
    if set(rm_jf_map.keys()) != {f"JF{i:02d}" for i in range(1, 13)}:
        errors.append("role_matrix.json job_families must cover JF01..JF12")
    for did in ALL_DOMAINS:
        cell_sum = sum(c["posting_count"] for c in rm_cells if c["domain_id"] == did)
        cw_posts = cw_dom_map.get(did, {}).get("primary_postings_count")
        if cell_sum != cw_posts:
            errors.append(f"role_matrix.json domain {did} cell sum {cell_sum} != crosswalk {cw_posts}")
        if rm_dom_map.get(did, {}).get("total_postings") != cw_posts:
            errors.append(f"role_matrix.json domains[{did}].total_postings != crosswalk {cw_posts}")
    for jf in rm_families:
        fid = jf["family_id"]
        jf_cell_sum = sum(c["posting_count"] for c in rm_cells if c["family_id"] == fid)
        if jf_cell_sum != jf["total_postings"]:
            errors.append(f"role_matrix.json job_family {fid} cell sum {jf_cell_sum} != {jf['total_postings']}")
        for repo in jf.get("flagship_repos", []):
            if repo not in EXPECTED_FLAGSHIP_REPOS:
                errors.append(f"role_matrix.json job_family {fid}: unexpected flagship_repo {repo!r}")
    for cell in rm_cells:
        for repo in cell.get("flagship_repos", []):
            if repo not in EXPECTED_FLAGSHIP_REPOS:
                errors.append(
                    f"role_matrix.json cell ({cell['family_id']},{cell['domain_id']}): unexpected flagship_repo {repo!r}"
                )
        for gid in cell.get("linked_skill_gaps", []):
            if gid not in cw_gap_ids:
                errors.append(
                    f"role_matrix.json cell ({cell['family_id']},{cell['domain_id']}): unknown gap_id {gid!r}"
                )

    # Startup Universe Index (670 startups = 140 Tier-A + 530 Tier-B)
    su_counts = startup_universe.get("counts", {})
    su_startups = startup_universe.get("startups", [])
    if len(su_startups) != 670:
        errors.append(f"startup_universe.json expected 670 startups, got {len(su_startups)}")
    tier_a_rows = [s for s in su_startups if s["evidence_tier"] == "tier_a"]
    tier_b_rows = [s for s in su_startups if s["evidence_tier"] == "tier_b"]
    if len(tier_a_rows) != 140 or su_counts.get("tier_a_count") != 140:
        errors.append(f"startup_universe.json expected 140 tier_a startups, got {len(tier_a_rows)}")
    if len(tier_b_rows) != 530 or su_counts.get("tier_b_count") != 530:
        errors.append(f"startup_universe.json expected 530 tier_b startups, got {len(tier_b_rows)}")
    su_company_ids = [s["company_id"] for s in su_startups]
    if len(set(su_company_ids)) != len(su_company_ids):
        errors.append("startup_universe.json contains duplicate company_id values")

    dossier_id_set = set(dossier_ids)
    non_null_tier_a_fks = 0
    for s in su_startups:
        fk = s.get("tier_a_dossier_id")
        if s["evidence_tier"] == "tier_a":
            if s.get("four_pillar_summary") is None:
                errors.append(f"startup_universe.json tier_a {s['company_id']} missing four_pillar_summary")
            if fk is not None:
                non_null_tier_a_fks += 1
                if fk not in dossier_id_set:
                    errors.append(f"startup_universe.json {s['company_id']}: unknown tier_a_dossier_id {fk!r}")
        elif fk is not None:
            errors.append(f"startup_universe.json tier_b {s['company_id']} must have tier_a_dossier_id=null")
    if non_null_tier_a_fks != 137:
        errors.append(f"startup_universe.json expected 137 non-null tier_a_dossier_id FKs, got {non_null_tier_a_fks}")

    # Live ATS Delta accounting & zero error-masking (Wave 5)
    ats_raw = ats_deltas_path.read_text(encoding="utf-8")
    if "fetch_error" in ats_raw:
        errors.append("ats_deltas.json contains forbidden 'fetch_error'")
    if ats_deltas.get("wave") != "wave-5":
        errors.append(f"ats_deltas.json wave expected 'wave-5', got {ats_deltas.get('wave')!r}")
    ats_poll = ats_deltas.get("poll_summary", {})
    ats_dom_deltas = ats_deltas.get("domain_deltas", [])
    ats_jf_deltas = ats_deltas.get("job_family_deltas", [])
    if [d["domain_id"] for d in ats_dom_deltas] != list(ALL_DOMAINS):
        errors.append("ats_deltas.json domain_deltas must cover D1..D20 in order")
    if [j["family_id"] for j in ats_jf_deltas] != [f"JF{i:02d}" for i in range(1, 13)]:
        errors.append("ats_deltas.json job_family_deltas must cover JF01..JF12 in order")
    if sum(d["baseline_postings"] for d in ats_dom_deltas) != 3341:
        errors.append("ats_deltas.json domain_deltas baseline_postings sum != 3341")
    if sum(j["baseline_postings"] for j in ats_jf_deltas) != 3341:
        errors.append("ats_deltas.json job_family_deltas baseline_postings sum != 3341")
    for ad in ats_dom_deltas:
        did = ad["domain_id"]
        if did in cw_dom_map and ad["baseline_postings"] != cw_dom_map[did]["primary_postings_count"]:
            errors.append(f"ats_deltas.json domain {did} baseline_postings mismatch crosswalk")
    for aj in ats_jf_deltas:
        fid = aj["family_id"]
        if fid in rm_jf_map and aj["baseline_postings"] != rm_jf_map[fid]["total_postings"]:
            errors.append(f"ats_deltas.json job_family {fid} baseline_postings mismatch role_matrix")
    if (
        sum(d["polled_ok_baseline_postings"] for d in ats_dom_deltas)
        != ats_poll.get("polled_ok_baseline_postings")
        or sum(j["polled_ok_baseline_postings"] for j in ats_jf_deltas)
        != ats_poll.get("polled_ok_baseline_postings")
    ):
        errors.append("ats_deltas.json polled_ok_baseline_postings sum mismatch poll_summary")
    if (
        sum(d["net_delta"] for d in ats_dom_deltas) != ats_poll.get("net_delta")
        or sum(j["net_delta"] for j in ats_jf_deltas) != ats_poll.get("net_delta")
    ):
        errors.append("ats_deltas.json net_delta sum mismatch poll_summary")

    # Flagship Telemetry 31-repo parity (Wave 5)
    if flagship_telemetry.get("wave") != "wave-5":
        errors.append(f"flagship_telemetry.json wave expected 'wave-5', got {flagship_telemetry.get('wave')!r}")
    ft_repos = flagship_telemetry.get("flagship_repos", [])
    ft_by_slug = {r["repo_slug"]: r for r in ft_repos}
    if set(ft_by_slug.keys()) != EXPECTED_FLAGSHIP_REPOS:
        errors.append(
            f"flagship_telemetry.json flagship_repos mismatch EXPECTED_FLAGSHIP_REPOS: "
            f"missing={sorted(EXPECTED_FLAGSHIP_REPOS - set(ft_by_slug))}"
        )
    for slug, rec in ft_by_slug.items():
        if not re.match(r"^[0-9a-fA-F]{64}$", str(rec.get("artifact_sha256", ""))):
            errors.append(f"flagship_telemetry.json {slug}: invalid artifact_sha256")
        if int(rec.get("ci_workflow_count", 0)) < 1 and not rec.get("verified_capabilities"):
            errors.append(f"flagship_telemetry.json {slug}: missing CI workflow or verified_capabilities")

    # Synthesis FK traceability, rubric math, flagship_receipt parity & deterministic ranking
    if synthesis.get("wave") != "wave-5":
        errors.append(f"synthesis.json wave expected 'wave-5', got {synthesis.get('wave')!r}")
    weights = synthesis.get("rubric", {}).get("weights", {})
    if weights != EXPECTED_RUBRIC_WEIGHTS:
        errors.append(f"synthesis.json rubric.weights mismatch: {weights} != {EXPECTED_RUBRIC_WEIGHTS}")

    domain_scores = synthesis.get("domain_scores", [])
    if [ds["domain_id"] for ds in domain_scores] != list(ALL_DOMAINS):
        errors.append("synthesis.json domain_scores must cover D1..D20 in order")

    opps = synthesis.get("opportunities", [])
    if len(opps) != 40:
        errors.append(f"synthesis.json expected 40 opportunities, got {len(opps)}")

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
        expected_dom_receipts = [
            {
                "repo_slug": r,
                "git_head_sha": ft_by_slug[r].get("git_head_sha"),
                "artifact_path": ft_by_slug[r]["artifact_path"],
                "artifact_sha256": ft_by_slug[r]["artifact_sha256"],
                "ci_workflow_count": ft_by_slug[r]["ci_workflow_count"],
            }
            for r in ds.get("flagship_repos", [])
            if r in ft_by_slug
        ]
        if ds.get("flagship_receipts") != expected_dom_receipts:
            errors.append(f"synthesis.json domain_scores[{did}]: flagship_receipts mismatch flagship_telemetry.json")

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
        elif o["flagship_repo"] in ft_by_slug:
            rec = ft_by_slug[o["flagship_repo"]]
            expected_opp_receipt = {
                "repo_slug": rec["repo_slug"],
                "git_head_sha": rec.get("git_head_sha"),
                "artifact_path": rec["artifact_path"],
                "artifact_sha256": rec["artifact_sha256"],
                "ci_workflow_count": rec["ci_workflow_count"],
            }
            if o.get("flagship_receipt") != expected_opp_receipt:
                errors.append(f"synthesis.json {oid}: flagship_receipt mismatch flagship_telemetry.json")

    # Longitudinal deltas & T08/T04 supply-chain reconciliation (Wave 1-5)
    if longitudinal.get("wave") != "wave-5":
        errors.append(f"longitudinal.json wave expected 'wave-5', got {longitudinal.get('wave')!r}")
    if longitudinal.get("hook_id") != "w5-flagship-ci-benchmarks":
        errors.append(f"longitudinal.json hook_id expected 'w5-flagship-ci-benchmarks', got {longitudinal.get('hook_id')!r}")

    snaps = longitudinal.get("snapshot_summaries", [])
    if [s["wave"] for s in snaps] != ["wave-1", "wave-2", "wave-3", "wave-4", "wave-5"]:
        errors.append("longitudinal.json snapshot_summaries must cover wave-1..wave-5 in order")
    elif len(snaps) == 5:
        w1_base = baseline.get("wave_1", {})
        w2_base = baseline.get("wave_2", {})
        w3_base = baseline.get("wave_3", {})
        w4_base = baseline.get("wave_4", {})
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
            if snaps[2].get(key) != w3_base.get(key):
                errors.append(f"longitudinal.json wave-3 {key}={snaps[2].get(key)} != baseline {w3_base.get(key)}")
            if snaps[3].get(key) != w4_base.get(key):
                errors.append(f"longitudinal.json wave-4 {key}={snaps[3].get(key)} != baseline {w4_base.get(key)}")

        w5_ver = sum(1 for p in patent_entries if p["status"] == "verified_filing")
        w5_neg = sum(1 for p in patent_entries if p["status"] == "negative_evidence")
        expected_w5_snap = {
            "domains_count": len(crosswalk.get("domains", [])),
            "total_postings": crosswalk.get("totals", {}).get("unique_postings"),
            "total_companies": crosswalk.get("totals", {}).get("unique_companies"),
            "dossiers_count": len(dossier_items),
            "patent_entries_count": len(patent_entries),
            "verified_patents_count": w5_ver,
            "negative_evidence_count": w5_neg,
            "literature_papers_count": len(papers),
            "opportunities_count": len(opps),
        }
        for key, exp_val in expected_w5_snap.items():
            if snaps[4].get(key) != exp_val:
                errors.append(f"longitudinal.json wave-5 {key}={snaps[4].get(key)} != {exp_val}")

    dom_deltas = longitudinal.get("domain_deltas", [])
    if [d["domain_id"] for d in dom_deltas] != list(ALL_DOMAINS):
        errors.append("longitudinal.json domain_deltas must cover D1..D20 in order")
    else:
        syn_dom_map = {d["domain_id"]: d for d in domain_scores}
        ats_dom_map = {d["domain_id"]: d for d in ats_dom_deltas}
        w1_posts_map = baseline.get("wave_1", {}).get("postings_by_domain", {})
        w2_dom_map = baseline.get("wave_2", {}).get("domains", {})
        w3_dom_map = baseline.get("wave_3", {}).get("domains", {})
        w4_dom_map = baseline.get("wave_4", {}).get("domains", {})
        for w_field in ("postings_w1", "postings_w2", "postings_w3", "postings_w4", "postings_w5"):
            if sum(d[w_field] for d in dom_deltas) != 3341:
                errors.append(f"longitudinal.json domain_deltas {w_field} sum != 3341")
        for dd in dom_deltas:
            did = dd["domain_id"]
            if dd["postings_w1"] != w1_posts_map.get(did, 0):
                errors.append(f"longitudinal.json domain_deltas[{did}] postings_w1 mismatch")
            exp_w2_posts = w2_dom_map.get(did, {}).get("postings_w2", 0)
            if dd["postings_w2"] != exp_w2_posts:
                errors.append(f"longitudinal.json domain_deltas[{did}] postings_w2 mismatch")
            exp_w3_posts = w3_dom_map.get(did, {}).get("postings_w3", 0)
            if dd["postings_w3"] != exp_w3_posts:
                errors.append(f"longitudinal.json domain_deltas[{did}] postings_w3 mismatch")
            exp_w4_posts = w4_dom_map.get(did, {}).get("postings_w4", 0)
            if dd["postings_w4"] != exp_w4_posts:
                errors.append(f"longitudinal.json domain_deltas[{did}] postings_w4 mismatch baseline")
            if dd["postings_w5"] != cw_dom_map[did]["primary_postings_count"]:
                errors.append(f"longitudinal.json domain_deltas[{did}] postings_w5 mismatch crosswalk")
            if dd["live_ats_net_delta_w5"] != ats_dom_map[did]["net_delta"]:
                errors.append(f"longitudinal.json domain_deltas[{did}] live_ats_net_delta_w5 mismatch ats_deltas")
            if abs(dd["live_ats_churn_pct_w5"] - ats_dom_map[did]["churn_rate_pct"]) > 0.01:
                errors.append(f"longitudinal.json domain_deltas[{did}] live_ats_churn_pct_w5 mismatch ats_deltas")
            if dd["dossiers_w5"] != doss_dom_counts[did]:
                errors.append(f"longitudinal.json domain_deltas[{did}] dossiers_w5 mismatch dossiers")
            if dd["posting_delta_w1_w2"] != dd["postings_w2"] - dd["postings_w1"]:
                errors.append(f"longitudinal.json domain_deltas[{did}] posting_delta_w1_w2 math mismatch")
            if dd["posting_delta_w2_w3"] != dd["postings_w3"] - dd["postings_w2"]:
                errors.append(f"longitudinal.json domain_deltas[{did}] posting_delta_w2_w3 math mismatch")
            if dd["posting_delta_w3_w4"] != dd["postings_w4"] - dd["postings_w3"]:
                errors.append(f"longitudinal.json domain_deltas[{did}] posting_delta_w3_w4 math mismatch")
            if dd["verified_patents_w4"] != w4_dom_map.get(did, {}).get("verified_patents_w4"):
                errors.append(f"longitudinal.json domain_deltas[{did}] verified_patents_w4 mismatch baseline")
            if dd["verified_patents_w5"] != syn_dom_map[did]["verified_patents_count"]:
                errors.append(f"longitudinal.json domain_deltas[{did}] verified_patents_w5 mismatch synthesis")
            if dd["negative_evidence_w5"] != syn_dom_map[did]["negative_evidence_count"]:
                errors.append(f"longitudinal.json domain_deltas[{did}] negative_evidence_w5 mismatch synthesis")
            if dd["patent_delta_w3_w4"] != dd["verified_patents_w4"] - dd["verified_patents_w3"]:
                errors.append(f"longitudinal.json domain_deltas[{did}] patent_delta_w3_w4 math mismatch")
            if abs(dd["composite_score_w4"] - w4_dom_map.get(did, {}).get("composite_score_w4", 0.0)) > 0.01:
                errors.append(f"longitudinal.json domain_deltas[{did}] composite_score_w4 mismatch baseline")
            if abs(dd["composite_score_w5"] - syn_dom_map[did]["composite_score"]) > 0.01:
                errors.append(f"longitudinal.json domain_deltas[{did}] composite_score_w5 mismatch synthesis")
            if dd["composite_score_w3"] is not None:
                exp_sd34 = round(dd["composite_score_w4"] - dd["composite_score_w3"], 2)
                if abs((dd["score_delta_w3_w4"] or 0.0) - exp_sd34) > 0.02:
                    errors.append(f"longitudinal.json domain_deltas[{did}] score_delta_w3_w4 mismatch")
            exp_sd45 = round(dd["composite_score_w5"] - dd["composite_score_w4"], 2)
            if abs(dd["score_delta_w4_w5"] - exp_sd45) > 0.02:
                errors.append(f"longitudinal.json domain_deltas[{did}] score_delta_w4_w5 mismatch")

    opp_deltas = longitudinal.get("opportunity_deltas", [])
    syn_opp_map = {o["opportunity_id"]: o for o in opps}
    w2_opp_map = {o["opportunity_id"]: o for o in baseline.get("wave_2", {}).get("opportunities", [])}
    w3_opp_map = {o["opportunity_id"]: o for o in baseline.get("wave_3", {}).get("opportunities", [])}
    w4_opp_map = {o["opportunity_id"]: o for o in baseline.get("wave_4", {}).get("opportunities", [])}
    if {o["opportunity_id"] for o in opp_deltas} != set(syn_opp_map.keys()):
        errors.append("longitudinal.json opportunity_deltas IDs mismatch synthesis.json opportunities")
    for od in opp_deltas:
        oid = od["opportunity_id"]
        if oid in syn_opp_map:
            if od["rank_w5"] != syn_opp_map[oid]["rank"]:
                errors.append(f"longitudinal.json opportunity_deltas[{oid}] rank_w5 mismatch")
            if abs(od["score_w5"] - syn_opp_map[oid]["composite_score"]) > 0.01:
                errors.append(f"longitudinal.json opportunity_deltas[{oid}] score_w5 mismatch")
        if oid in w2_opp_map:
            w2o = w2_opp_map[oid]
            if od["rank_w2"] != w2o["rank_w2"]:
                errors.append(f"longitudinal.json opportunity_deltas[{oid}] rank_w2 mismatch")
        if oid in w3_opp_map:
            w3o = w3_opp_map[oid]
            if od["rank_w3"] != w3o["rank_w3"] or od["rank_delta_w3_w4"] != w3o["rank_w3"] - od["rank_w4"]:
                errors.append(f"longitudinal.json opportunity_deltas[{oid}] rank_delta_w3_w4 mismatch")
            if abs((od["score_delta_w3_w4"] or 0.0) - round(od["score_w4"] - w3o["score_w3"], 2)) > 0.02:
                errors.append(f"longitudinal.json opportunity_deltas[{oid}] score_delta_w3_w4 mismatch")
        if oid in w4_opp_map:
            w4o = w4_opp_map[oid]
            if od["rank_w4"] != w4o["rank_w4"] or od["rank_delta_w4_w5"] != w4o["rank_w4"] - od["rank_w5"]:
                errors.append(f"longitudinal.json opportunity_deltas[{oid}] rank_delta_w4_w5 mismatch")
            if abs(od["score_w4"] - w4o["score_w4"]) > 0.01:
                errors.append(f"longitudinal.json opportunity_deltas[{oid}] score_w4 mismatch baseline")
            if abs(od["score_delta_w4_w5"] - round(od["score_w5"] - w4o["score_w4"], 2)) > 0.02:
                errors.append(f"longitudinal.json opportunity_deltas[{oid}] score_delta_w4_w5 mismatch")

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

    # STATE.json metrics & wave-5 completion parity
    if state.get("current_wave") != "wave-5":
        errors.append(f"STATE.json current_wave expected 'wave-5', got {state.get('current_wave')!r}")
    if state.get("wave_status", {}).get("wave-5") != "completed":
        errors.append("STATE.json wave_status.wave-5 must be 'completed'")
    if set(state.get("completed_domains", [])) != set(ALL_DOMAINS):
        errors.append("STATE.json completed_domains must cover D1..D20")
    w3_hooks = state.get("wave_3_continuation_hooks", [])
    if len(w3_hooks) != 5 or any(h.get("status") != "completed" for h in w3_hooks):
        errors.append("STATE.json wave_3_continuation_hooks must have 5 hooks all with status='completed'")
    w4_hooks = state.get("wave_4_continuation_hooks", [])
    if len(w4_hooks) < 5 or any(h.get("status") != "completed" for h in w4_hooks):
        errors.append("STATE.json wave_4_continuation_hooks must have >= 5 hooks all with status='completed'")
    w5_hooks = state.get("wave_5_continuation_hooks", [])
    if len(w5_hooks) != 5 or any(h.get("status") != "completed" for h in w5_hooks):
        errors.append("STATE.json wave_5_continuation_hooks must have 5 hooks all with status='completed'")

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
    if metrics.get("role_matrix_postings_count") != role_matrix.get("total_postings"):
        errors.append("STATE.json metrics.role_matrix_postings_count mismatch")
    if metrics.get("startup_universe_count") != len(su_startups):
        errors.append("STATE.json metrics.startup_universe_count mismatch")

    # Plain-language sentence length (<= 25 words) and zero unexplained acronym checks across R2-R4, R3-R4 matrix/universe, synthesis & longitudinal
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
        trans = p.get("commercialization_transition", {})
        if isinstance(trans, dict) and trans.get("transition_note_plain"):
            full_plain_texts.append(
                (f"literature[{lid}].commercialization_transition.transition_note_plain", trans["transition_note_plain"])
            )

    for jf in rm_families:
        fid = jf["family_id"]
        full_plain_texts.append((f"role_matrix.job_families[{fid}].plain_name", jf["plain_name"]))
        full_plain_texts.append((f"role_matrix.job_families[{fid}].skill_gaps_plain", jf["skill_gaps_plain"]))
    for rmd in rm_domains:
        full_plain_texts.append((f"role_matrix.domains[{rmd['domain_id']}].plain_name", rmd["plain_name"]))
    full_plain_texts.append(("role_matrix.what_this_does_not_show", role_matrix.get("what_this_does_not_show", "")))

    for su_row in su_startups:
        cid = su_row["company_id"]
        full_plain_texts.append((f"startup_universe[{cid}].north_star_plain", su_row["north_star_plain"]))
        full_plain_texts.append((f"startup_universe[{cid}].problem_summary", su_row["problem_summary"]))
        full_plain_texts.append((f"startup_universe[{cid}].uvp_summary", su_row["uvp_summary"]))
        full_plain_texts.append((f"startup_universe[{cid}].what_this_does_not_show", su_row["what_this_does_not_show"]))
    full_plain_texts.append(("startup_universe.what_this_does_not_show", startup_universe.get("what_this_does_not_show", "")))

    full_plain_texts.append(("ats_deltas.summary_plain", ats_deltas.get("summary_plain", "")))
    full_plain_texts.append(("ats_deltas.what_this_does_not_show", ats_deltas.get("what_this_does_not_show", "")))
    full_plain_texts.append(("flagship_telemetry.summary_plain", flagship_telemetry.get("summary_plain", "")))
    full_plain_texts.append(("flagship_telemetry.what_this_does_not_show", flagship_telemetry.get("what_this_does_not_show", "")))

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
    ):
        errors.extend(scan_unexplained_acronyms(doc, label))
    for label, doc in (
        ("role_matrix.json", role_matrix),
        ("startup_universe.json", startup_universe),
        ("ats_deltas.json", ats_deltas),
        ("flagship_telemetry.json", flagship_telemetry),
        ("synthesis.json", synthesis),
        ("longitudinal.json", longitudinal),
    ):
        errors.extend(scan_unexplained_acronyms(doc, label, extra_keys={"what_this_does_not_show"}))

    # Cliché scan on R2-R4, matrix, universe, ats_deltas, flagship_telemetry, synthesis, longitudinal, STATE, GOAL, HANDOFF, README
    errors.extend(scan_banned_cliches(dossiers, "dossiers.json"))
    errors.extend(scan_banned_cliches(patents, "patents.json"))
    errors.extend(scan_banned_cliches(literature, "literature.json"))
    errors.extend(scan_banned_cliches(role_matrix, "role_matrix.json"))
    errors.extend(scan_banned_cliches(startup_universe, "startup_universe.json"))
    errors.extend(scan_banned_cliches(ats_deltas, "ats_deltas.json"))
    errors.extend(scan_banned_cliches(flagship_telemetry, "flagship_telemetry.json"))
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
        description="Offline corpus validator for Wave 1-5 AI Market Intelligence Atlas"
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

    offline_ci = bool(args.offline_ci)
    external_present = args.db_path.exists() and args.sl_root.exists() and args.packages_dir.exists()
    skip_external = bool(offline_ci and not external_present)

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
        + len(manifest.get("wave4_entities", []))
        + len(manifest.get("wave5_entities", []))
    )
    print(
        f"VALIDATION PASSED (stage={args.stage}, offline_ci={offline_ci}, skip_external={skip_external}) "
        f"| sqlite_sha256={post_sha} "
        f"| entities={total_entities} "
        f"| postings={crosswalk.get('totals', {}).get('unique_postings')} "
        f"| companies={crosswalk.get('totals', {}).get('unique_companies')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
