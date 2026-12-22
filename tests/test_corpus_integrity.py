from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import socket
import sqlite3
import subprocess
import sys
import urllib.error
import urllib.request
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator, FormatChecker

ROOT_DIR = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = ROOT_DIR / "schemas"
DATA_DIR = ROOT_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"
SCRIPTS_DIR = ROOT_DIR / "scripts"

SQLITE_PATH = Path(
    r"C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite"
)
SL_ROOT = Path(r"C:\Users\mehta\.gemini\antigravity\scratch\startups-landscape")
PORTFOLIO_PACKAGES_DIR = Path(
    r"C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\packages"
)
EXPECTED_SQLITE_SHA256 = "8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B"

WAVE1_DOMAINS: tuple[str, ...] = ("D1", "D2", "D3", "D4", "D5", "D6")
WAVE2_DOMAINS: tuple[str, ...] = ("D7", "D8", "D9", "D10", "D11")
WAVE3_DOMAINS: tuple[str, ...] = ("D12", "D13", "D14", "D15")
WAVE4_DOMAINS: tuple[str, ...] = ("D16", "D17", "D18", "D19", "D20")
EXPECTED_DOMAINS: tuple[str, ...] = WAVE1_DOMAINS + WAVE2_DOMAINS + WAVE3_DOMAINS + WAVE4_DOMAINS
EXPECTED_EVIDENCE_TAGS = {
    "Public evidence",
    "Company report",
    "Our reading",
    "Our proposal",
    "Illustrative",
}
EXPECTED_FLAGSHIP_REPOS = {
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
EXPECTED_RUBRIC_WEIGHTS: dict[str, float] = {
    "hiring_demand_score": 0.30,
    "patent_white_space_score": 0.30,
    "literature_bottleneck_score": 0.25,
    "flagship_readiness_score": 0.15,
}
EXPECTED_INTEGRATION_MODES = {"complement", "compete", "upstream_gate", "downstream_audit"}
PATENT_ID_RE = re.compile(r"^(US|EP|WO|CN|JP|KR|GB|DE)[A-Z0-9-]+$")
PATENT_TOKEN_RE = re.compile(r"^(?:US|EP|WO|CN|JP|KR|GB|DE)[0-9]{4,}[A-Z0-9-]*$")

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


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def load_json(path: Path) -> Any:
    assert path.exists(), f"Missing expected JSON file: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def split_sentences(text: str) -> list[str]:
    normalized = text.strip()
    if not normalized:
        return []
    # Protect common abbreviations and numeric decimals from false splits
    protected = normalized
    for abbr in ("e.g.", "i.e.", "U.S.", "vs.", "Dr.", "No.", "Inc.", "Co.", "Ltd.", "et al."):
        protected = protected.replace(abbr, abbr.replace(".", "<DOT>"))
    parts = re.split(r"[.!?]+(?:\s+|$)", protected)
    return [p.replace("<DOT>", ".").strip() for p in parts if p.strip()]


def assert_max_sentence_words(text: str, max_words: int, context: str) -> None:
    sentences = split_sentences(text)
    assert sentences, f"{context}: expected at least one non-empty sentence"
    for idx, sent in enumerate(sentences):
        word_count = len(sent.split())
        assert word_count <= max_words, (
            f"{context} sentence {idx + 1} has {word_count} words (> {max_words}): {sent!r}"
        )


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


@contextlib.contextmanager
def block_network() -> Iterator[None]:
    orig_create_conn = socket.create_connection
    orig_urlopen = urllib.request.urlopen

    def _blocked(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("Outbound network call is forbidden in offline validation")

    socket.create_connection = _blocked  # type: ignore[assignment]
    urllib.request.urlopen = _blocked  # type: ignore[assignment]
    try:
        yield
    finally:
        socket.create_connection = orig_create_conn
        urllib.request.urlopen = orig_urlopen


def _should_skip_external(path: Path) -> bool:
    return os.environ.get("CI") == "true" and not path.exists()


def query_sqlite_ground_truth() -> tuple[dict[str, int], dict[str, int], set[str]]:
    pre_sha = compute_sha256(SQLITE_PATH)
    assert pre_sha == EXPECTED_SQLITE_SHA256, f"SQLite SHA-256 mismatch before read: {pre_sha}"

    conn = sqlite3.connect(f"file:{SQLITE_PATH}?mode=ro", uri=True)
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

    post_sha = compute_sha256(SQLITE_PATH)
    assert post_sha == EXPECTED_SQLITE_SHA256, f"SQLite SHA-256 changed after read: {post_sha}"
    return theme_counts, company_counts, theme_ids


def test_expansion_sqlite_immutable_baseline_and_readonly_enforced() -> None:
    if _should_skip_external(SQLITE_PATH):
        pytest.skip(f"CI=true and external expansion.sqlite is absent: {SQLITE_PATH}")
    assert SQLITE_PATH.exists(), f"Reference database not found: {SQLITE_PATH}"
    assert compute_sha256(SQLITE_PATH) == EXPECTED_SQLITE_SHA256

    conn = sqlite3.connect(f"file:{SQLITE_PATH}?mode=ro", uri=True)
    try:
        with pytest.raises(sqlite3.OperationalError):
            conn.execute("CREATE TABLE IF NOT EXISTS _should_fail (id INTEGER)")
    finally:
        conn.close()

    theme_counts, company_counts, theme_ids = query_sqlite_ground_truth()
    assert len(theme_ids) == 15
    assert sum(theme_counts.values()) == 3341
    assert len(company_counts) == 389
    assert compute_sha256(SQLITE_PATH) == EXPECTED_SQLITE_SHA256


@pytest.mark.parametrize(
    ("schema_filename", "artifact_relpath"),
    [
        ("cohort_manifest.schema.json", "data/cohort_manifest.json"),
        ("crosswalk.schema.json", "data/crosswalk.json"),
        ("domains.schema.json", "data/domains.json"),
        ("dossiers.schema.json", "data/dossiers.json"),
        ("patents.schema.json", "data/patents.json"),
        ("literature.schema.json", "data/literature.json"),
        ("role_matrix.schema.json", "data/role_matrix.json"),
        ("startup_universe.schema.json", "data/startup_universe.json"),
        ("ats_deltas.schema.json", "data/ats_deltas.json"),
        ("flagship_telemetry.schema.json", "data/flagship_telemetry.json"),
        ("synthesis.schema.json", "data/synthesis.json"),
        ("longitudinal.schema.json", "data/longitudinal.json"),
        ("state.schema.json", "STATE.json"),
    ],
)
def test_all_thirteen_json_schemas_validate_offline(schema_filename: str, artifact_relpath: str) -> None:
    schema_path = SCHEMAS_DIR / schema_filename
    artifact_path = ROOT_DIR / artifact_relpath
    schema = load_json(schema_path)
    artifact = load_json(artifact_path)

    with block_network():
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        errors = sorted(validator.iter_errors(artifact), key=lambda e: list(e.absolute_path))

    assert not errors, (
        f"{artifact_relpath} failed {schema_filename}: "
        + "; ".join(f"{'.'.join(str(p) for p in e.absolute_path)}: {e.message}" for e in errors[:10])
    )


def test_r1_crosswalk_accounting_invariants() -> None:
    manifest = load_json(DATA_DIR / "cohort_manifest.json")
    crosswalk = load_json(DATA_DIR / "crosswalk.json")

    sqlite_available = not _should_skip_external(SQLITE_PATH)
    if sqlite_available:
        assert SQLITE_PATH.exists(), f"Reference database not found: {SQLITE_PATH}"
        theme_counts, company_counts, sqlite_theme_ids = query_sqlite_ground_truth()
    else:
        theme_counts = {}
        company_counts = {
            c["company"]: int(c["posting_count"]) for c in crosswalk["company_index"]
        }
        sqlite_theme_ids = {f"T{i:02d}" for i in range(1, 16)}

    assert crosswalk["provenance"]["expansion_sqlite_sha256"] == EXPECTED_SQLITE_SHA256
    totals = crosswalk["totals"]
    assert totals["unique_postings"] == 3341
    assert totals["unique_companies"] == 389
    assert totals["controlled_themes"] == 15
    assert totals["portfolio_tracks"] == 10
    assert totals["portfolio_packages"] == 50
    assert totals["company_exact_overlaps"] >= 65
    assert totals["wave1_domains"] == 6
    assert totals["wave2_domains"] == 5
    assert totals["wave3_domains"] == 4
    assert totals["wave4_domains"] == 5
    assert totals["total_domains"] == 20

    # All 15 themes (T01-T15) reconciled to SQLite
    tmap = crosswalk["theme_to_domain_map"]
    assert len(tmap) == 15
    expected_tids = {f"T{i:02d}" for i in range(1, 16)}
    assert {t["theme_id"] for t in tmap} == expected_tids == sqlite_theme_ids
    assert sum(t["unique_postings"] for t in tmap) == 3341
    if sqlite_available:
        for t in tmap:
            assert t["unique_postings"] == theme_counts[t["theme_id"]]

    # 10 tracks & 50 packages represented
    tracks = {tr for t in tmap for tr in t["portfolio_track_ids"]}
    packages = {pkg for t in tmap for pkg in t["portfolio_packages"]}
    assert len(tracks) == 10
    assert len(packages) == 50
    if not _should_skip_external(PORTFOLIO_PACKAGES_DIR):
        assert PORTFOLIO_PACKAGES_DIR.is_dir(), f"Missing packages dir: {PORTFOLIO_PACKAGES_DIR}"
        disk_packages = {p.name for p in PORTFOLIO_PACKAGES_DIR.iterdir() if p.is_dir()}
        assert packages == disk_packages

    # 389 unique companies in company_index summing to 3341 postings
    cidx = crosswalk["company_index"]
    assert len(cidx) == 389
    assert sum(c["posting_count"] for c in cidx) == 3341
    if sqlite_available:
        assert {c["company"]: c["posting_count"] for c in cidx} == company_counts
    overlap_count = sum(1 for c in cidx if c["matched_sl_company_id"] is not None)
    assert overlap_count == totals["company_exact_overlaps"] >= 65

    # All 20 domains sum to 3341 primary postings and map all 140 entities + 60 role clusters
    domains = crosswalk["domains"]
    assert tuple(d["domain_id"] for d in domains) == EXPECTED_DOMAINS
    assert sum(d["primary_postings_count"] for d in domains) == 3341

    domains_doc = load_json(DATA_DIR / "domains.json")
    assert domains_doc["wave"] == "wave-5"
    assert domains_doc["total_domains"] == 20
    assert domains_doc["total_postings"] == 3341
    assert domains_doc["total_companies"] == 389
    dom_idx_entries = domains_doc["domains"]
    assert tuple(d["domain_id"] for d in dom_idx_entries) == EXPECTED_DOMAINS
    assert sum(d["primary_postings_count"] for d in dom_idx_entries) == 3341
    assert sum(d["primary_companies_count"] for d in dom_idx_entries) == 389
    cw_by_dom = {d["domain_id"]: d for d in domains}
    for d_entry in dom_idx_entries:
        did = d_entry["domain_id"]
        assert d_entry["primary_postings_count"] == cw_by_dom[did]["primary_postings_count"]
        assert d_entry["unique_companies_count"] == cw_by_dom[did]["unique_companies_count"]
        assert_max_sentence_words(
            d_entry["disjoint_split_rule_plain"], 25, f"domains[{did}].disjoint_split_rule_plain"
        )

    w1_entities = manifest["wave1_entities"]
    w2_entities = manifest["wave2_entities"]
    w3_entities = manifest["wave3_entities"]
    w4_entities = manifest["wave4_entities"]
    w5_entities = manifest["wave5_entities"]
    assert len(w1_entities) == 36
    assert len(w2_entities) == 30
    assert len(w3_entities) == 24
    assert len(w4_entities) == 30
    assert len(w5_entities) == 20
    w1_counts = Counter(e["domain_id"] for e in w1_entities)
    w2_counts = Counter(e["domain_id"] for e in w2_entities)
    w3_counts = Counter(e["domain_id"] for e in w3_entities)
    w4_counts = Counter(e["domain_id"] for e in w4_entities)
    w5_counts = Counter(e["domain_id"] for e in w5_entities)
    for dom in WAVE1_DOMAINS:
        assert w1_counts[dom] == 6
    for dom in WAVE2_DOMAINS:
        assert w2_counts[dom] == 6
    for dom in WAVE3_DOMAINS:
        assert w3_counts[dom] == 6
    for dom in WAVE4_DOMAINS:
        assert w4_counts[dom] == 6
    for dom in EXPECTED_DOMAINS:
        assert w5_counts[dom] == 1

    all_entities = w1_entities + w2_entities + w3_entities + w4_entities + w5_entities
    manifest_entities = {e["entity_id"]: e for e in all_entities}
    manifest_rcs = {r["cluster_id"]: r for r in manifest["role_clusters"]}
    assert len(manifest_entities) == 140
    assert len(manifest_rcs) == 60
    rc_counts = Counter(r["domain_id"] for r in manifest["role_clusters"])
    for dom in EXPECTED_DOMAINS:
        assert rc_counts[dom] == 3

    mapped_entities: set[str] = set()
    mapped_rcs: set[str] = set()
    for dom in domains:
        assert len(dom["under_explored_role_clusters"]) >= 3
        assert len(dom["skill_demand_gaps"]) >= 3
        assert len(dom["startup_hiring_mappings"]) == 7
        for rc in dom["under_explored_role_clusters"]:
            mapped_rcs.add(rc["cluster_id"])
            assert manifest_rcs[rc["cluster_id"]]["domain_id"] == dom["domain_id"]
        for sm in dom["startup_hiring_mappings"]:
            mapped_entities.add(sm["entity_id"])
            assert manifest_entities[sm["entity_id"]]["domain_id"] == dom["domain_id"]
            for rc_id in sm["hired_role_clusters"]:
                assert rc_id in manifest_rcs

    assert mapped_entities == set(manifest_entities.keys())
    assert mapped_rcs == set(manifest_rcs.keys())


def test_r2_dossiers_completeness_plain_language_and_flagship_fit() -> None:
    manifest = load_json(DATA_DIR / "cohort_manifest.json")
    dossiers_doc = load_json(DATA_DIR / "dossiers.json")
    crosswalk = load_json(DATA_DIR / "crosswalk.json")
    if not _should_skip_external(SQLITE_PATH):
        _, company_counts, _ = query_sqlite_ground_truth()
    else:
        company_counts = {
            c["company"]: int(c["posting_count"]) for c in crosswalk["company_index"]
        }

    assert dossiers_doc["wave"] == "wave-5"
    dossiers = dossiers_doc["dossiers"]
    dom_counts = Counter(d["domain_id"] for d in dossiers)
    for dom in EXPECTED_DOMAINS:
        assert dom_counts[dom] == 7, f"Domain {dom} has {dom_counts[dom]} dossiers (expected 7)"
    assert len(dossiers) == 140

    all_entities = (
        manifest["wave1_entities"]
        + manifest["wave2_entities"]
        + manifest["wave3_entities"]
        + manifest["wave4_entities"]
        + manifest["wave5_entities"]
    )
    manifest_entities = {e["entity_id"]: e for e in all_entities}
    assert {d["entity_id"] for d in dossiers} == set(manifest_entities.keys())

    # Verify d18-goodfire external_startup incorporation from wave4_mechanistic_interpretability_addendum.json
    addendum = load_json(DATA_DIR / "wave4_mechanistic_interpretability_addendum.json")
    addendum_goodfire = addendum["dossiers"][0]
    goodfire = next(d for d in dossiers if d["entity_id"] == "d18-goodfire")
    assert goodfire["entity_kind"] == "external_startup"
    assert goodfire["domain_id"] == "D18"
    assert goodfire["sqlite_footprint"] == {"in_db": False, "posting_count": 0, "themes": []}
    assert goodfire["questions"]["q7_flagship_fit"]["flagship_repo"] == "mech-trust-os"
    for qkey, qobj in addendum_goodfire["questions"].items():
        for src in qobj["sources"]:
            assert src in goodfire["questions"][qkey]["sources"]

    req_questions = (
        "q1_problem",
        "q2_why_hard",
        "q3_uvp_mechanism",
        "q4_why_care",
        "q5_business_model",
        "q6_distribution_wedges",
        "q7_flagship_fit",
    )

    for d in dossiers:
        eid = d["entity_id"]
        ent = manifest_entities[eid]
        assert d["domain_id"] == ent["domain_id"]
        assert d["evidence_status"] in EXPECTED_EVIDENCE_TAGS
        assert d["what_this_does_not_show"].strip(), f"{eid}: empty what_this_does_not_show"

        sq_name = ent["sqlite_company_name"]
        expected_posts = company_counts.get(sq_name, 0) if sq_name else 0
        assert d["sqlite_footprint"]["posting_count"] == expected_posts
        assert d["sqlite_footprint"]["in_db"] is (expected_posts > 0)

        assert_max_sentence_words(d["layman_summary_plain"], 25, f"dossier {eid} layman_summary_plain")

        questions = d["questions"]
        assert set(questions.keys()) == set(req_questions)
        for qkey in req_questions:
            qobj = questions[qkey]
            assert qobj["plain"].strip(), f"{eid}.{qkey}.plain empty"
            assert qobj["technical"].strip(), f"{eid}.{qkey}.technical empty"
            assert qobj["evidence_tag"] in EXPECTED_EVIDENCE_TAGS
            assert len(qobj["sources"]) >= 1
            assert_max_sentence_words(qobj["plain"], 25, f"dossier {eid} {qkey}.plain")

        q7 = questions["q7_flagship_fit"]
        assert q7["flagship_repo"] in EXPECTED_FLAGSHIP_REPOS
        assert q7["integration_mode"] in EXPECTED_INTEGRATION_MODES
        assert q7["concrete_hook"].strip(), f"{eid}.q7_flagship_fit.concrete_hook empty"


def test_r3_patents_coverage_provenance_and_negative_evidence() -> None:
    manifest = load_json(DATA_DIR / "cohort_manifest.json")
    patents_path = DATA_DIR / "patents.json"
    patents_raw = patents_path.read_text(encoding="utf-8")
    assert "fetch_error" not in patents_raw, "patents.json must not contain fetch_error"

    patents_doc = json.loads(patents_raw)
    assert patents_doc["wave"] == "wave-5"
    entries = patents_doc["entries"]
    assert len(entries) == 180

    all_entities = (
        manifest["wave1_entities"]
        + manifest["wave2_entities"]
        + manifest["wave3_entities"]
        + manifest["wave4_entities"]
        + manifest["wave5_entities"]
    )
    manifest_entity_ids = {e["entity_id"] for e in all_entities}
    incumbents_by_dom = Counter(i["domain_id"] for i in manifest["incumbents"])
    for dom in EXPECTED_DOMAINS:
        assert incumbents_by_dom[dom] == 2
    manifest_incumbent_ids = {i["entity_id"] for i in manifest["incumbents"]}
    assert len(manifest_incumbent_ids) == 40

    covered_ids = {e["entity_id"] for e in entries}
    missing_entities = (manifest_entity_ids | manifest_incumbent_ids) - covered_ids
    assert not missing_entities, f"patents.json missing entities/incumbents: {sorted(missing_entities)}"

    cache_path = CACHE_DIR / "patent_search_snapshots.json"
    cache_data = load_json(cache_path)
    cache_raw = json.dumps(cache_data)

    for entry in entries:
        eid = entry["entry_id"]
        status = entry["status"]
        assert status in {"verified_filing", "negative_evidence"}
        if status == "verified_filing":
            assert PATENT_ID_RE.match(entry["patent_id"]), f"{eid}: invalid patent_id {entry['patent_id']!r}"
            assert entry["source_url"].startswith("https://")
            assert entry["patent_id"] in cache_raw, (
                f"{eid}: patent_id {entry['patent_id']} missing from patent_search_snapshots.json"
            )
            assert_max_sentence_words(
                entry["claim_mechanism_plain"], 25, f"patent {eid} claim_mechanism_plain"
            )
        else:
            assert entry["patent_id"] is None
            assert entry["source_url"] is None
            assert len(entry["queries_run"]) >= 1
            assert len(set(entry["sources_checked"])) >= 2
            assert set(entry["sources_checked"]).issubset({"USPTO", "EPO", "WIPO", "Google Patents"})
            assert entry["findings_count"] == 0
            assert_max_sentence_words(entry["notes"], 25, f"patent {eid} notes")
            assert entry["entity_id"] in cache_raw or entry["entity_name"] in cache_raw, (
                f"{eid}: negative_evidence missing cache backing in patent_search_snapshots.json"
            )


@pytest.mark.parametrize("status_code", [403, 503])
def test_fetch_patents_never_converts_http_errors_to_negative_evidence(
    status_code: int, tmp_path: Path
) -> None:
    fetch_script = SCRIPTS_DIR / "fetch_patents.py"
    assert fetch_script.exists(), f"Missing {fetch_script}"

    help_proc = subprocess.run(
        [sys.executable, str(fetch_script), "--help"],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert help_proc.returncode == 0, f"fetch_patents.py --help failed: {help_proc.stderr}"

    tmp_output = tmp_path / "patents_refresh_attempt.json"
    tmp_cache = tmp_path / "patent_cache.json"
    tmp_cache.write_text("{}", encoding="utf-8")

    # Pass --output / --cache if accepted by CLI; also guard real data/patents.json against mutation
    argv = [str(fetch_script), "--refresh"]
    if "--output" in help_proc.stdout:
        argv.extend(["--output", str(tmp_output)])
    if "--cache" in help_proc.stdout:
        argv.extend(["--cache", str(tmp_cache)])

    patents_before = (DATA_DIR / "patents.json").read_bytes() if (DATA_DIR / "patents.json").exists() else None

    driver = f"""
import io
import json
import pathlib
import runpy
import sys
import time
import urllib.error
import urllib.request

time.sleep = lambda *_a, **_kw: None

STATUS = {status_code}
REAL_PATENTS = pathlib.Path({str(DATA_DIR / "patents.json")!r}).resolve()
TMP_OUTPUT = pathlib.Path({str(tmp_output)!r}).resolve()
REAL_CACHE = pathlib.Path({str(CACHE_DIR / "patent_search_snapshots.json")!r}).resolve()
TMP_CACHE = pathlib.Path({str(tmp_cache)!r}).resolve()

def _http_err(url, *_a, **_kw):
    raise urllib.error.HTTPError(str(url), STATUS, f"Simulated HTTP {{STATUS}}", {{}}, io.BytesIO(b"blocked"))

urllib.request.urlopen = _http_err
urllib.request.OpenerDirector.open = lambda self, req, *a, **kw: _http_err(getattr(req, "full_url", req))

try:
    import httpx
    class _MockResp:
        status_code = STATUS
        text = "blocked"
        content = b"blocked"
        def raise_for_status(self):
            raise httpx.HTTPStatusError("blocked", request=None, response=self)
        def json(self):
            return {{}}
    httpx.get = lambda *a, **kw: _MockResp()
    httpx.Client.get = lambda self, *a, **kw: _MockResp()
    httpx.Client.request = lambda self, *a, **kw: _MockResp()
except ImportError:
    pass

try:
    import requests
    class _ReqResp:
        status_code = STATUS
        text = "blocked"
        def raise_for_status(self):
            raise requests.HTTPError(f"HTTP {{STATUS}}")
        def json(self):
            return {{}}
    requests.get = lambda *a, **kw: _ReqResp()
    requests.Session.request = lambda self, *a, **kw: _ReqResp()
except ImportError:
    pass

orig_write_text = pathlib.Path.write_text
orig_open = pathlib.Path.open

def _redirect_path(p: pathlib.Path) -> pathlib.Path:
    rp = p.resolve()
    if rp == REAL_PATENTS:
        return TMP_OUTPUT
    if rp == REAL_CACHE:
        return TMP_CACHE
    return p

def _safe_write_text(self, data, *args, **kwargs):
    return orig_write_text(_redirect_path(self), data, *args, **kwargs)

def _safe_open(self, mode="r", *args, **kwargs):
    if any(m in mode for m in ("w", "a", "x", "+")):
        return orig_open(_redirect_path(self), mode, *args, **kwargs)
    return orig_open(self, mode, *args, **kwargs)

pathlib.Path.write_text = _safe_write_text
pathlib.Path.open = _safe_open

sys.argv = {argv!r}
runpy.run_path({str(fetch_script)!r}, run_name="__main__")
"""
    proc = subprocess.run(
        [sys.executable, "-c", driver],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=False,
    )

    if patents_before is not None:
        assert (DATA_DIR / "patents.json").read_bytes() == patents_before, (
            "Test must never mutate real data/patents.json"
        )

    if proc.returncode == 0 and tmp_output.exists():
        out_doc = json.loads(tmp_output.read_text(encoding="utf-8"))
        entries = out_doc.get("entries", [])
        neg_entries = [e for e in entries if e.get("status") == "negative_evidence"]
        assert not neg_entries, (
            f"fetch_patents.py --refresh converted HTTP {status_code} into negative_evidence: {neg_entries[:2]}"
        )
    else:
        assert proc.returncode != 0


def test_fetch_patents_offline_mode_succeeds_without_network(tmp_path: Path) -> None:
    fetch_script = SCRIPTS_DIR / "fetch_patents.py"
    assert fetch_script.exists(), f"Missing {fetch_script}"

    help_proc = subprocess.run(
        [sys.executable, str(fetch_script), "--help"],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert help_proc.returncode == 0

    tmp_output = tmp_path / "patents_offline.json"
    argv = [str(fetch_script), "--offline"]
    if "--output" in help_proc.stdout:
        argv.extend(["--output", str(tmp_output)])

    driver = f"""
import pathlib
import runpy
import socket
import sys
import urllib.request

REAL_PATENTS = pathlib.Path({str(DATA_DIR / "patents.json")!r}).resolve()
TMP_OUTPUT = pathlib.Path({str(tmp_output)!r}).resolve()

def _blocked(*_a, **_kw):
    raise AssertionError("Outbound network call is forbidden in --offline mode")

socket.create_connection = _blocked
urllib.request.urlopen = _blocked

orig_write_text = pathlib.Path.write_text
orig_open = pathlib.Path.open

def _safe_write_text(self, data, *args, **kwargs):
    target = TMP_OUTPUT if self.resolve() == REAL_PATENTS else self
    return orig_write_text(target, data, *args, **kwargs)

def _safe_open(self, mode="r", *args, **kwargs):
    if any(m in mode for m in ("w", "a", "x", "+")) and self.resolve() == REAL_PATENTS:
        return orig_open(TMP_OUTPUT, mode, *args, **kwargs)
    return orig_open(self, mode, *args, **kwargs)

pathlib.Path.write_text = _safe_write_text
pathlib.Path.open = _safe_open

sys.argv = {argv!r}
runpy.run_path({str(fetch_script)!r}, run_name="__main__")
"""
    proc = subprocess.run(
        [sys.executable, "-c", driver],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"fetch_patents.py --offline failed:\n{proc.stdout}\n{proc.stderr}"


def test_r4_literature_coverage_fks_and_cache_backing() -> None:
    literature_doc = load_json(DATA_DIR / "literature.json")
    crosswalk = load_json(DATA_DIR / "crosswalk.json")
    patents_doc = load_json(DATA_DIR / "patents.json")

    papers = literature_doc["papers"]
    assert literature_doc["wave"] == "wave-5"
    dom_counts = Counter(p["domain_id"] for p in papers)
    for dom in EXPECTED_DOMAINS:
        assert dom_counts[dom] == 6, f"Literature domain {dom} has {dom_counts[dom]} papers (expected 6)"
    assert len(papers) == 120

    vel = literature_doc["velocity_summary"]
    ref_year = vel["reference_year"]
    assert ref_year == 2026
    assert vel["total_citations"] == sum(p["cited_by_count"] for p in papers)
    assert abs(vel["mean_citations_per_year"] - round(sum(p["citations_per_year"] for p in papers) / len(papers), 2)) <= 0.02
    assert vel["status_transitions_count"] == sum(1 for p in papers if p["commercialization_transition"]["changed"])
    assert [x["domain_id"] for x in vel["fastest_accelerating_by_domain"]] == list(EXPECTED_DOMAINS)
    assert len(vel["top_accelerating_bottlenecks"]) == 10
    expected_top_ids = [
        p["paper_id"]
        for p in sorted(papers, key=lambda item: (-item["citations_per_year"], item["paper_id"]))[:10]
    ]
    assert [x["paper_id"] for x in vel["top_accelerating_bottlenecks"]] == expected_top_ids

    valid_cluster_ids = {
        rc["cluster_id"] for dom in crosswalk["domains"] for rc in dom["under_explored_role_clusters"]
    }
    valid_patent_entry_ids = {entry["entry_id"] for entry in patents_doc["entries"]}

    openalex_cache = CACHE_DIR / "openalex_papers.json"
    extra_cache = CACHE_DIR / "literature_extra_records.json"
    cache_text = ""
    if openalex_cache.exists():
        cache_text += openalex_cache.read_text(encoding="utf-8")
    if extra_cache.exists():
        cache_text += extra_cache.read_text(encoding="utf-8")
    assert cache_text.strip(), "Expected non-empty literature cache in data/cache/"

    req_lens_keys = (
        "q1_problem",
        "q2_why_hard",
        "q3_mechanism",
        "q4_why_care",
        "q5_commercialization_economics",
        "q6_adoption_channel",
        "q7_flagship_fit",
    )

    for paper in papers:
        pid = paper["paper_id"]
        assert paper["source_url"].startswith("https://")
        ids = paper["identifiers"]
        id_vals = [v for v in ids.values() if isinstance(v, str) and v.strip()]
        assert id_vals, f"{pid}: at least one verifiable identifier must be non-null"
        assert any(val in cache_text for val in id_vals), (
            f"{pid}: none of identifiers {id_vals} found in data/cache/ literature snapshots"
        )

        lens = paper["lens_7q"]
        assert set(lens.keys()) == set(req_lens_keys)
        for qkey in req_lens_keys:
            qobj = lens[qkey]
            assert qobj["plain"].strip()
            assert qobj["technical"].strip()
            assert qobj["evidence_tag"] in EXPECTED_EVIDENCE_TAGS
            assert len(qobj["sources"]) >= 1
            assert_max_sentence_words(qobj["plain"], 25, f"literature {pid} {qkey}.plain")

        assert paper["commercialization_status"] in {
            "academic_only",
            "open_source_library",
            "startup_productized",
            "incumbent_deployed",
        }
        assert abs(
            paper["citations_per_year"]
            - round(paper["cited_by_count"] / max(1, ref_year - paper["year"] + 1), 2)
        ) <= 0.01
        if paper["commercialization_status"] == "academic_only":
            assert paper["commercialization_year"] is None
            assert paper["translation_lag_years"] is None
        else:
            assert isinstance(paper["commercialization_year"], int)
            assert paper["translation_lag_years"] == max(0, paper["commercialization_year"] - paper["year"])
        trans = paper["commercialization_transition"]
        assert trans["from_status"] == paper["commercialization_status_prev"]
        assert trans["to_status"] == paper["commercialization_status"]
        assert trans["changed"] is (trans["from_status"] != trans["to_status"])
        assert_max_sentence_words(
            trans["transition_note_plain"], 25, f"literature {pid} transition_note_plain"
        )
        assert len(paper["unsolved_bottlenecks"]) >= 1
        assert len(paper["downstream_job_roles"]) >= 1
        for rc_id in paper["downstream_job_roles"]:
            assert rc_id in valid_cluster_ids, f"{pid}: unknown downstream role cluster {rc_id!r}"

        assert len(paper["downstream_patent_opportunities"]) >= 1
        for opp in paper["downstream_patent_opportunities"]:
            assert opp["patent_entry_id"] in valid_patent_entry_ids, (
                f"{pid}: unknown downstream patent_entry_id {opp['patent_entry_id']!r}"
            )


def test_r5_synthesis_rubric_fks_plain_copy_and_determinism() -> None:
    import build_synthesis

    manifest = load_json(DATA_DIR / "cohort_manifest.json")
    crosswalk = load_json(DATA_DIR / "crosswalk.json")
    patents_doc = load_json(DATA_DIR / "patents.json")
    literature_doc = load_json(DATA_DIR / "literature.json")
    synthesis = load_json(DATA_DIR / "synthesis.json")

    assert synthesis["wave"] == "wave-5"
    flagship_tel = load_json(DATA_DIR / "flagship_telemetry.json")
    tel_by_slug = {r["repo_slug"]: r for r in flagship_tel["flagship_repos"]}
    assert synthesis["rubric"]["weights"] == EXPECTED_RUBRIC_WEIGHTS
    assert_max_sentence_words(
        synthesis["rubric"]["methodology_plain"], 25, "synthesis rubric.methodology_plain"
    )
    assert_max_sentence_words(
        synthesis["what_this_does_not_show"], 25, "synthesis what_this_does_not_show"
    )

    domain_scores = synthesis["domain_scores"]
    assert [ds["domain_id"] for ds in domain_scores] == list(EXPECTED_DOMAINS)

    opps = synthesis["opportunities"]
    assert len(opps) == 40

    opp_dom_counts = Counter(o["domain_id"] for o in opps)
    for dom in EXPECTED_DOMAINS:
        assert opp_dom_counts[dom] >= 1, f"synthesis.json missing opportunity for {dom}"

    for ds in domain_scores:
        did = ds["domain_id"]
        sub = ds["sub_scores"]
        for val in sub.values():
            assert 0.0 <= val <= 100.0
        expected_comp = round(
            sum(EXPECTED_RUBRIC_WEIGHTS[k] * sub[k] for k in EXPECTED_RUBRIC_WEIGHTS), 2
        )
        assert abs(ds["composite_score"] - expected_comp) <= 0.02, (
            f"domain_scores[{did}] composite_score={ds['composite_score']} != {expected_comp}"
        )
        assert ds["opportunity_count"] == opp_dom_counts[did]
        for repo in ds["flagship_repos"]:
            assert repo in EXPECTED_FLAGSHIP_REPOS
        assert len(ds["flagship_receipts"]) >= 1
        for rec in ds["flagship_receipts"]:
            t_repo = tel_by_slug[rec["repo_slug"]]
            assert rec["git_head_sha"] == t_repo["git_head_sha"]
            assert rec["artifact_sha256"] == t_repo["artifact_sha256"]
            assert rec["artifact_path"] == t_repo["artifact_path"]
            assert rec["ci_workflow_count"] == t_repo["ci_workflow_count"]
        assert_max_sentence_words(
            ds["domain_plain_name"], 25, f"synthesis domain_scores[{did}].domain_plain_name"
        )

    assert [o["rank"] for o in opps] == list(range(1, len(opps) + 1))
    expected_order = sorted(
        opps,
        key=lambda item: (-item["composite_score"], item["domain_id"], item["opportunity_id"]),
    )
    assert [o["opportunity_id"] for o in opps] == [o["opportunity_id"] for o in expected_order]

    valid_cluster_ids = {
        rc["cluster_id"] for dom in crosswalk["domains"] for rc in dom["under_explored_role_clusters"]
    }
    valid_entity_ids = {
        e["entity_id"]
        for e in (
            manifest["wave1_entities"]
            + manifest["wave2_entities"]
            + manifest["wave3_entities"]
            + manifest["wave4_entities"]
            + manifest["wave5_entities"]
        )
    }
    valid_patent_ids = {p["entry_id"] for p in patents_doc["entries"]}
    valid_paper_ids = {p["paper_id"] for p in literature_doc["papers"]}

    for opp in opps:
        oid = opp["opportunity_id"]
        sub = opp["sub_scores"]
        for val in sub.values():
            assert 0.0 <= val <= 100.0
        expected_comp = round(
            sum(EXPECTED_RUBRIC_WEIGHTS[k] * sub[k] for k in EXPECTED_RUBRIC_WEIGHTS), 2
        )
        assert abs(opp["composite_score"] - expected_comp) <= 0.02, (
            f"{oid}: composite_score={opp['composite_score']} != {expected_comp}"
        )
        assert opp["evidence_tag"] in EXPECTED_EVIDENCE_TAGS
        assert len(opp["cluster_ids"]) >= 1
        assert set(opp["cluster_ids"]).issubset(valid_cluster_ids)
        assert len(opp["entity_ids"]) >= 1
        assert set(opp["entity_ids"]).issubset(valid_entity_ids)
        assert len(opp["patent_entry_ids"]) >= 1
        assert set(opp["patent_entry_ids"]).issubset(valid_patent_ids)
        assert len(opp["paper_ids"]) >= 1
        assert set(opp["paper_ids"]).issubset(valid_paper_ids)
        assert opp["flagship_repo"] in EXPECTED_FLAGSHIP_REPOS
        opp_rec = opp["flagship_receipt"]
        assert opp_rec["repo_slug"] == opp["flagship_repo"]
        t_repo = tel_by_slug[opp_rec["repo_slug"]]
        assert opp_rec["git_head_sha"] == t_repo["git_head_sha"]
        assert opp_rec["artifact_sha256"] == t_repo["artifact_sha256"]
        assert opp["concrete_hook"].strip(), f"{oid}: empty concrete_hook"
        assert opp["what_this_does_not_show"].strip(), f"{oid}: empty what_this_does_not_show"

        assert_max_sentence_words(opp["title_plain"], 25, f"synthesis {oid}.title_plain")
        assert_max_sentence_words(opp["gap_summary_plain"], 25, f"synthesis {oid}.gap_summary_plain")
        assert_max_sentence_words(
            opp["what_this_does_not_show"], 25, f"synthesis {oid}.what_this_does_not_show"
        )

    rebuilt = build_synthesis.build_synthesis()
    committed_cmp = dict(synthesis)
    rebuilt_cmp = dict(rebuilt)
    committed_cmp.pop("generated_at", None)
    rebuilt_cmp.pop("generated_at", None)
    assert rebuilt_cmp == committed_cmp, "Committed data/synthesis.json differs from build_synthesis()"


def test_r3_role_function_matrix_accounting_and_determinism(tmp_path: Path) -> None:
    crosswalk = load_json(DATA_DIR / "crosswalk.json")
    role_matrix = load_json(DATA_DIR / "role_matrix.json")

    assert role_matrix["wave"] == "wave-4"
    assert role_matrix["sqlite_sha256"] == EXPECTED_SQLITE_SHA256
    assert role_matrix["total_postings"] == 3341

    job_families = role_matrix["job_families"]
    domains = role_matrix["domains"]
    cells = role_matrix["cells"]
    assert [jf["family_id"] for jf in job_families] == [f"JF{i:02d}" for i in range(1, 13)]
    assert [d["domain_id"] for d in domains] == list(EXPECTED_DOMAINS)
    assert len(cells) == 240
    assert sum(c["posting_count"] for c in cells) == 3341

    cw_dom_map = {d["domain_id"]: d for d in crosswalk["domains"]}
    cw_gap_ids = {
        sg["gap_id"]
        for d in crosswalk["domains"]
        for sg in d["skill_demand_gaps"]
    }

    rm_dom_map = {d["domain_id"]: d for d in domains}
    for did in EXPECTED_DOMAINS:
        col_sum = sum(c["posting_count"] for c in cells if c["domain_id"] == did)
        cw_posts = cw_dom_map[did]["primary_postings_count"]
        assert col_sum == cw_posts
        assert rm_dom_map[did]["total_postings"] == cw_posts
        assert_max_sentence_words(
            rm_dom_map[did]["plain_name"], 25, f"role_matrix domains[{did}].plain_name"
        )

    for jf in job_families:
        fid = jf["family_id"]
        row_sum = sum(c["posting_count"] for c in cells if c["family_id"] == fid)
        assert row_sum == jf["total_postings"]
        assert set(jf["flagship_repos"]).issubset(EXPECTED_FLAGSHIP_REPOS)
        assert_max_sentence_words(jf["plain_name"], 25, f"role_matrix job_families[{fid}].plain_name")
        assert_max_sentence_words(
            jf["skill_gaps_plain"], 25, f"role_matrix job_families[{fid}].skill_gaps_plain"
        )

    for cell in cells:
        assert set(cell["flagship_repos"]).issubset(EXPECTED_FLAGSHIP_REPOS)
        assert set(cell["linked_skill_gaps"]).issubset(cw_gap_ids)

    assert_max_sentence_words(
        role_matrix["what_this_does_not_show"], 25, "role_matrix what_this_does_not_show"
    )

    if not _should_skip_external(SQLITE_PATH):
        assert SQLITE_PATH.exists()
        out_path = tmp_path / "role_matrix_rebuild.json"
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "build_role_matrix.py"), "--output", str(out_path)],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"build_role_matrix.py failed:\n{proc.stdout}\n{proc.stderr}"
        rebuilt = json.loads(out_path.read_text(encoding="utf-8"))
        committed_cmp = dict(role_matrix)
        rebuilt_cmp = dict(rebuilt)
        committed_cmp.pop("generated_at", None)
        rebuilt_cmp.pop("generated_at", None)
        assert rebuilt_cmp == committed_cmp, "Committed data/role_matrix.json differs from rebuild"
        assert compute_sha256(SQLITE_PATH) == EXPECTED_SQLITE_SHA256


def test_r4_startup_universe_partition_fks_and_plain_copy(tmp_path: Path) -> None:
    dossiers_doc = load_json(DATA_DIR / "dossiers.json")
    universe = load_json(DATA_DIR / "startup_universe.json")

    assert universe["wave"] == "wave-5"
    counts = universe["counts"]
    assert counts == {
        "total_startups": 670,
        "tier_a_count": 140,
        "tier_b_count": 530,
        "themes_count": 24,
        "problem_types_count": 18,
    }

    startups = universe["startups"]
    assert len(startups) == 670
    assert len({s["company_id"] for s in startups}) == 670

    valid_problem_types = set(universe["facets"]["problem_types"])
    assert len(valid_problem_types) == 18
    if not _should_skip_external(SL_ROOT):
        pt_briefs = {
            p.stem for p in (SL_ROOT / "products" / "_patterns" / "briefs" / "problem-types").glob("*.md")
        }
        assert valid_problem_types == pt_briefs

    valid_dossier_ids = {d["entity_id"] for d in dossiers_doc["dossiers"]}
    tier_a = [s for s in startups if s["evidence_tier"] == "tier_a"]
    tier_b = [s for s in startups if s["evidence_tier"] == "tier_b"]
    assert len(tier_a) == 140
    assert len(tier_b) == 530

    non_null_tier_a_fks = [s["tier_a_dossier_id"] for s in tier_a if s["tier_a_dossier_id"] is not None]
    null_tier_a_names = {s["name"] for s in tier_a if s["tier_a_dossier_id"] is None}
    assert len(non_null_tier_a_fks) == 137
    assert set(non_null_tier_a_fks).issubset(valid_dossier_ids)
    assert null_tier_a_names == {"Nuro", "Skydio", "Hadrian"}

    lindy = next(s for s in startups if s["company_id"] == "co-wave4-lindy")
    assert lindy["evidence_tier"] == "tier_a"
    assert lindy["tier_a_dossier_id"] == "d20-lindy"
    assert lindy["domain_id"] == "D20"

    for s in tier_a:
        assert isinstance(s["four_pillar_summary"], dict)
    for s in tier_b:
        assert s["tier_a_dossier_id"] is None

    for s in startups:
        cid = s["company_id"]
        assert s["domain_id"] in EXPECTED_DOMAINS
        assert s["problem_type_id"] in valid_problem_types
        assert_max_sentence_words(s["north_star_plain"], 25, f"startup_universe[{cid}].north_star_plain")
        assert_max_sentence_words(s["problem_summary"], 25, f"startup_universe[{cid}].problem_summary")
        assert_max_sentence_words(s["uvp_summary"], 25, f"startup_universe[{cid}].uvp_summary")
        assert_max_sentence_words(
            s["what_this_does_not_show"], 25, f"startup_universe[{cid}].what_this_does_not_show"
        )

    assert_max_sentence_words(
        universe["what_this_does_not_show"], 25, "startup_universe what_this_does_not_show"
    )
    assert not scan_banned_cliches(universe, "startup_universe.json")

    if not _should_skip_external(SL_ROOT) and not _should_skip_external(SQLITE_PATH):
        out_path = tmp_path / "startup_universe_rebuild.json"
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "build_startup_universe.py"), "--output", str(out_path)],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"build_startup_universe.py failed:\n{proc.stdout}\n{proc.stderr}"
        rebuilt = json.loads(out_path.read_text(encoding="utf-8"))
        committed_cmp = dict(universe)
        rebuilt_cmp = dict(rebuilt)
        committed_cmp.pop("generated_at", None)
        rebuilt_cmp.pop("generated_at", None)
        assert rebuilt_cmp == committed_cmp, "Committed data/startup_universe.json differs from rebuild"


def test_persistent_state_files_and_wave4_hooks() -> None:
    state_path = ROOT_DIR / "STATE.json"
    goal_path = ROOT_DIR / "GOAL.md"
    handoff_path = ROOT_DIR / "HANDOFF.md"
    readme_path = ROOT_DIR / "README.md"

    for p in (state_path, goal_path, handoff_path, readme_path):
        assert p.exists(), f"Missing persistent state/doc file: {p}"
        assert p.read_text(encoding="utf-8").strip(), f"Empty persistent state/doc file: {p}"

    state = load_json(state_path)
    dossiers = load_json(DATA_DIR / "dossiers.json")["dossiers"]
    patents = load_json(DATA_DIR / "patents.json")["entries"]
    papers = load_json(DATA_DIR / "literature.json")["papers"]
    synthesis_opps = load_json(DATA_DIR / "synthesis.json")["opportunities"]
    role_matrix = load_json(DATA_DIR / "role_matrix.json")
    startup_universe = load_json(DATA_DIR / "startup_universe.json")

    assert state["current_wave"] == "wave-5"
    assert state["wave_status"]["wave-1"] == "completed"
    assert state["wave_status"]["wave-2"] == "completed"
    assert state["wave_status"]["wave-3"] == "completed"
    assert state["wave_status"]["wave-4"] == "completed"
    assert state["wave_status"]["wave-5"] == "completed"
    assert set(state["completed_domains"]) == set(EXPECTED_DOMAINS)
    assert state["metrics"]["postings_accounted"] == 3341
    assert state["metrics"]["companies_accounted"] == 389
    assert state["metrics"]["dossiers_count"] == len(dossiers) == 140
    assert state["metrics"]["patent_entries_count"] == len(patents) == 180
    assert state["metrics"]["literature_papers_count"] == len(papers) == 120
    assert state["metrics"]["synthesis_opportunities_count"] == len(synthesis_opps) == 40
    assert state["metrics"]["role_matrix_postings_count"] == role_matrix["total_postings"] == 3341
    assert state["metrics"]["startup_universe_count"] == len(startup_universe["startups"]) == 670
    assert state["reference_integrity"]["expansion_sqlite_sha256"] == EXPECTED_SQLITE_SHA256

    hooks = state["wave_2_continuation_hooks"]
    assert len(hooks) >= 5
    hook_themes = {t for h in hooks for t in h["target_themes"]}
    assert {"T07", "T08", "T12", "T13", "T14"}.issubset(hook_themes)
    for hook in hooks:
        assert hook.get("status") == "completed"

    w3_hooks = state.get("wave_3_continuation_hooks", [])
    assert len(w3_hooks) == 5
    for hook in w3_hooks:
        assert hook.get("status") == "completed"

    w4_hooks = state.get("wave_4_continuation_hooks", [])
    assert len(w4_hooks) == 5
    w4_hook_ids = {h["hook_id"] for h in w4_hooks}
    assert w4_hook_ids == {
        "w4-coding-agents-devtools",
        "w4-biotech-wetlab-ai",
        "w4-frontier-world-interpretability",
        "w4-gpu-kernels-compilers",
        "w4-forward-deployed-gtm-governance",
    }
    for hook in w4_hooks:
        assert hook.get("status") == "completed"

    w5_hooks = state.get("wave_5_continuation_hooks", [])
    assert len(w5_hooks) == 5
    for hook in w5_hooks:
        assert hook.get("status") == "completed"

    for name, path in (("GOAL.md", goal_path), ("HANDOFF.md", handoff_path), ("README.md", readme_path)):
        txt = path.read_text(encoding="utf-8").lower()
        assert "wave 1" in txt or "wave-1" in txt, f"{name} must record Wave 1 status"
        assert "wave 2" in txt or "wave-2" in txt, f"{name} must record Wave 2 status"
        assert "wave 3" in txt or "wave-3" in txt, f"{name} must record Wave 3 status"
        assert "wave 4" in txt or "wave-4" in txt, f"{name} must record Wave 4 status"
        assert "wave 5" in txt or "wave-5" in txt, f"{name} must record Wave 5 status"
        assert "role" in txt and "matrix" in txt, f"{name} must document the R3 Role-Function Matrix"
        assert "startup universe" in txt or "670" in txt, f"{name} must document the 670/670 Startup Universe"


def test_zero_banned_cliches_across_corpus_and_state() -> None:
    hits: list[str] = []
    for json_path in sorted(DATA_DIR.glob("*.json")):
        hits.extend(scan_banned_cliches(load_json(json_path), json_path.name))
    hits.extend(scan_banned_cliches(load_json(ROOT_DIR / "STATE.json"), "STATE.json"))
    for doc_name in ("GOAL.md", "HANDOFF.md", "README.md"):
        doc_path = ROOT_DIR / doc_name
        assert doc_path.exists(), f"Missing {doc_path}"
        hits.extend(scan_banned_cliches(doc_path.read_text(encoding="utf-8"), doc_name))

    assert not hits, "Found banned cliches:\n" + "\n".join(hits[:20])


PLAIN_TEXT_KEYS = frozenset(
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
FLAGSHIP_PROPER_NOUNS = (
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
ALLOWED_PLAIN_TOKENS = frozenset(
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


def _scan_unexplained_acronyms(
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
                    if tok not in ALLOWED_PLAIN_TOKENS and not PATENT_TOKEN_RE.match(tok)
                ]
                if bad:
                    hits.append(f"{sub}: unexplained acronym(s) {bad} in {v!r}")
            else:
                hits.extend(_scan_unexplained_acronyms(v, sub, extra_keys=extra_keys))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            hits.extend(_scan_unexplained_acronyms(item, f"{path_prefix}[{idx}]", extra_keys=extra_keys))
    return hits


def test_plain_fields_contain_zero_unexplained_acronyms() -> None:
    hits: list[str] = []
    for filename in (
        "crosswalk.json",
        "domains.json",
        "dossiers.json",
        "patents.json",
        "literature.json",
    ):
        doc = load_json(DATA_DIR / filename)
        hits.extend(_scan_unexplained_acronyms(doc, filename))
    for filename in (
        "role_matrix.json",
        "startup_universe.json",
        "ats_deltas.json",
        "flagship_telemetry.json",
        "synthesis.json",
        "longitudinal.json",
    ):
        doc = load_json(DATA_DIR / filename)
        hits.extend(_scan_unexplained_acronyms(doc, filename, extra_keys={"what_this_does_not_show"}))
    assert not hits, "Found unexplained technical acronyms in plain fields:\n" + "\n".join(hits[:25])


def test_r6_longitudinal_deltas_supply_chain_and_determinism(monkeypatch: Any) -> None:
    import build_longitudinal

    baseline = load_json(CACHE_DIR / "wave_snapshots_baseline.json")
    crosswalk = load_json(DATA_DIR / "crosswalk.json")
    dossiers_doc = load_json(DATA_DIR / "dossiers.json")
    patents_doc = load_json(DATA_DIR / "patents.json")
    literature_doc = load_json(DATA_DIR / "literature.json")
    synthesis = load_json(DATA_DIR / "synthesis.json")
    longitudinal = load_json(DATA_DIR / "longitudinal.json")
    ats_deltas = load_json(DATA_DIR / "ats_deltas.json")

    assert longitudinal["wave"] == "wave-5"
    assert longitudinal["hook_id"] == "w5-flagship-ci-benchmarks"
    assert longitudinal["sqlite_sha256"] == EXPECTED_SQLITE_SHA256
    assert_max_sentence_words(
        longitudinal["what_this_does_not_show"], 25, "longitudinal what_this_does_not_show"
    )

    # 1. Snapshot progression (Wave 1 -> Wave 2 -> Wave 3 -> Wave 4 -> Wave 5)
    snaps = longitudinal["snapshot_summaries"]
    assert [s["wave"] for s in snaps] == ["wave-1", "wave-2", "wave-3", "wave-4", "wave-5"]
    assert snaps[0]["domains_count"] == 6
    assert snaps[1]["domains_count"] == 11
    assert snaps[2]["domains_count"] == 15
    assert snaps[3]["domains_count"] == 20
    assert snaps[4]["domains_count"] == 20

    w1_base = baseline["wave_1"]
    w2_base = baseline["wave_2"]
    w3_base = baseline["wave_3"]
    w4_base = baseline["wave_4"]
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
        assert snaps[0][key] == w1_base[key]
        assert snaps[1][key] == w2_base[key]
        assert snaps[2][key] == w3_base[key]
        assert snaps[3][key] == w4_base[key]

    pat_entries = patents_doc["entries"]
    w5_verified = sum(1 for p in pat_entries if p["status"] == "verified_filing")
    w5_negative = sum(1 for p in pat_entries if p["status"] == "negative_evidence")
    assert snaps[4]["total_postings"] == 3341
    assert snaps[4]["total_companies"] == 389
    assert snaps[4]["dossiers_count"] == len(dossiers_doc["dossiers"]) == 140
    assert snaps[4]["patent_entries_count"] == len(pat_entries) == 180
    assert snaps[4]["verified_patents_count"] == w5_verified
    assert snaps[4]["negative_evidence_count"] == w5_negative
    assert snaps[4]["literature_papers_count"] == len(literature_doc["papers"]) == 120
    assert snaps[4]["opportunities_count"] == len(synthesis["opportunities"]) == 40

    for snap in snaps:
        assert_max_sentence_words(
            snap["summary_plain"], 25, f"longitudinal snapshot {snap['wave']}.summary_plain"
        )

    # 2. Domain deltas across D1..D20
    dom_deltas = longitudinal["domain_deltas"]
    assert [d["domain_id"] for d in dom_deltas] == list(EXPECTED_DOMAINS)
    assert sum(d["postings_w1"] for d in dom_deltas) == 3341
    assert sum(d["postings_w2"] for d in dom_deltas) == 3341
    assert sum(d["postings_w3"] for d in dom_deltas) == 3341
    assert sum(d["postings_w4"] for d in dom_deltas) == 3341
    assert sum(d["postings_w5"] for d in dom_deltas) == 3341
    assert sum(d["posting_delta_w1_w2"] for d in dom_deltas) == 0
    assert sum(d["posting_delta_w2_w3"] for d in dom_deltas) == 0
    assert sum(d["posting_delta_w3_w4"] for d in dom_deltas) == 0

    cw_by_dom = {d["domain_id"]: d for d in crosswalk["domains"]}
    syn_by_dom = {d["domain_id"]: d for d in synthesis["domain_scores"]}
    ats_by_dom = {d["domain_id"]: d for d in ats_deltas["domain_deltas"]}
    for dd in dom_deltas:
        did = dd["domain_id"]
        assert dd["postings_w1"] == w1_base["postings_by_domain"].get(did, 0)
        w2_dom = w2_base["domains"].get(did)
        w3_dom = w3_base["domains"].get(did)
        w4_dom = w4_base["domains"][did]
        assert dd["postings_w2"] == (w2_dom["postings_w2"] if w2_dom else 0)
        assert dd["postings_w3"] == (w3_dom["postings_w3"] if w3_dom else 0)
        assert dd["postings_w4"] == w4_dom["postings_w4"]
        assert dd["postings_w5"] == cw_by_dom[did]["primary_postings_count"]
        assert dd["live_ats_net_delta_w5"] == ats_by_dom[did]["net_delta"]
        assert abs(dd["live_ats_churn_pct_w5"] - ats_by_dom[did]["churn_rate_pct"]) <= 0.01
        assert dd["dossiers_w5"] == 7
        assert dd["posting_delta_w1_w2"] == dd["postings_w2"] - dd["postings_w1"]
        assert dd["posting_delta_w2_w3"] == dd["postings_w3"] - dd["postings_w2"]
        assert dd["posting_delta_w3_w4"] == dd["postings_w4"] - dd["postings_w3"]
        assert dd["verified_patents_w4"] == w4_dom["verified_patents_w4"]
        assert dd["verified_patents_w5"] == syn_by_dom[did]["verified_patents_count"]
        assert dd["negative_evidence_w5"] == syn_by_dom[did]["negative_evidence_count"]
        assert dd["patent_delta_w3_w4"] == dd["verified_patents_w4"] - dd["verified_patents_w3"]
        assert abs(dd["composite_score_w4"] - w4_dom["composite_score_w4"]) <= 0.01
        assert abs(dd["composite_score_w5"] - syn_by_dom[did]["composite_score"]) <= 0.01
        assert abs(dd["score_delta_w4_w5"] - (dd["composite_score_w5"] - dd["composite_score_w4"])) <= 0.02
        if dd["wave"] == "wave-4":
            assert dd["composite_score_w2"] is None
            assert dd["composite_score_w3"] is None
            assert dd["score_delta_w2_w3"] is None
            assert dd["score_delta_w3_w4"] is None
        else:
            assert dd["composite_score_w3"] == w3_dom["composite_score_w3"]
            assert abs((dd["score_delta_w3_w4"] or 0.0) - (dd["composite_score_w4"] - dd["composite_score_w3"])) <= 0.02
        assert_max_sentence_words(
            dd["domain_plain_name"], 25, f"longitudinal domain_deltas[{did}].domain_plain_name"
        )
        assert_max_sentence_words(
            dd["delta_note_plain"], 25, f"longitudinal domain_deltas[{did}].delta_note_plain"
        )

    # 3. Opportunity deltas (40 items)
    opp_deltas = longitudinal["opportunity_deltas"]
    assert len(opp_deltas) == 40
    syn_by_opp = {o["opportunity_id"]: o for o in synthesis["opportunities"]}
    w2_by_opp = {o["opportunity_id"]: o for o in w2_base["opportunities"]}
    w3_by_opp = {o["opportunity_id"]: o for o in w3_base["opportunities"]}
    w4_by_opp = {o["opportunity_id"]: o for o in w4_base["opportunities"]}
    assert {od["opportunity_id"] for od in opp_deltas} == set(syn_by_opp.keys())
    for od in opp_deltas:
        oid = od["opportunity_id"]
        assert od["rank_w4"] == w4_by_opp[oid]["rank_w4"]
        assert od["rank_w5"] == syn_by_opp[oid]["rank"]
        assert od["rank_delta_w4_w5"] == od["rank_w4"] - od["rank_w5"]
        assert abs(od["score_w4"] - w4_by_opp[oid]["score_w4"]) <= 0.01
        assert abs(od["score_w5"] - syn_by_opp[oid]["composite_score"]) <= 0.01
        assert abs(od["score_delta_w4_w5"] - (od["score_w5"] - od["score_w4"])) <= 0.02
        assert_max_sentence_words(od["title_plain"], 25, f"longitudinal opp[{oid}].title_plain")
        if oid in w2_by_opp:
            assert od["rank_w2"] == w2_by_opp[oid]["rank_w2"]
            assert od["score_w2"] == w2_by_opp[oid]["score_w2"]
        else:
            assert od["rank_w2"] is None
            assert od["score_w2"] is None
        if oid in w3_by_opp:
            assert od["rank_w3"] == w3_by_opp[oid]["rank_w3"]
            assert od["rank_delta_w3_w4"] == od["rank_w3"] - od["rank_w4"]
            assert od["score_w3"] == w3_by_opp[oid]["score_w3"]
            assert abs((od["score_delta_w3_w4"] or 0.0) - (od["score_w4"] - od["score_w3"])) <= 0.02
        else:
            assert od["rank_w3"] is None
            assert od["rank_delta_w3_w4"] is None
            assert od["score_w3"] is None
            assert od["score_delta_w3_w4"] is None

    # 4. T08/T04 supply-chain signals & patent jurisdiction mix
    sc = longitudinal["supply_chain_signals"]
    assert sc["target_themes"] == ["T08", "T04"]
    assert sc["total_postings"] == 673
    assert sc["t08_postings"] == 348
    assert sc["t08_companies"] == 35
    assert sc["t04_postings"] == 325
    assert sc["t04_companies"] == 75
    assert len(sc["chokepoint_counts"]) == 5
    assert len(sc["regional_footprints"]) == 3
    for cp in sc["chokepoint_counts"]:
        assert cp["posting_mentions"] > 0
        assert cp["company_count"] > 0
        assert cp["flagship_hook"] in EXPECTED_FLAGSHIP_REPOS
        assert_max_sentence_words(
            cp["label_plain"], 25, f"longitudinal chokepoint[{cp['chokepoint_id']}].label_plain"
        )
    for rf in sc["regional_footprints"]:
        assert rf["posting_mentions"] > 0
        assert len(rf["example_companies"]) >= 1
        assert_max_sentence_words(
            rf["label_plain"], 25, f"longitudinal region[{rf['region_id']}].label_plain"
        )
    assert_max_sentence_words(
        sc["supply_chain_summary_plain"], 25, "longitudinal supply_chain_summary_plain"
    )
    assert sum(sc["patent_jurisdiction_mix"].values()) == w5_verified

    # 5. Deterministic rebuild & read-only SQLite URI verification when SQLite is available
    if not _should_skip_external(SQLITE_PATH):
        observed_calls: list[tuple[str, bool]] = []
        real_connect = sqlite3.connect

        def _checked_connect(database: Any, *args: Any, **kwargs: Any) -> sqlite3.Connection:
            db_str = str(database)
            uri_flag = bool(kwargs.get("uri", False))
            observed_calls.append((db_str, uri_flag))
            assert uri_flag is True
            assert "mode=ro" in db_str
            return real_connect(database, *args, **kwargs)

        monkeypatch.setattr(build_longitudinal.sqlite3, "connect", _checked_connect)
        rebuilt = build_longitudinal.build_longitudinal()
        assert observed_calls

        committed_cmp = dict(longitudinal)
        rebuilt_cmp = dict(rebuilt)
        committed_cmp.pop("generated_at", None)
        rebuilt_cmp.pop("generated_at", None)
        committed_snaps = [dict(s) for s in committed_cmp["snapshot_summaries"]]
        rebuilt_snaps = [dict(s) for s in rebuilt_cmp["snapshot_summaries"]]
        committed_snaps[4].pop("snapshot_date", None)
        rebuilt_snaps[4].pop("snapshot_date", None)
        committed_cmp["snapshot_summaries"] = committed_snaps
        rebuilt_cmp["snapshot_summaries"] = rebuilt_snaps
        assert rebuilt_cmp == committed_cmp, "Committed data/longitudinal.json differs from build_longitudinal()"
        assert compute_sha256(SQLITE_PATH) == EXPECTED_SQLITE_SHA256


@pytest.mark.parametrize(
    ("entry_id", "expected_patent_id"),
    [
        ("pat-d6-cognition", "US20260277668A1"),
        ("pat-d5-ambience-healthcare", "US20260360492A1"),
    ],
)
def test_verified_patents_regression_cognition_and_ambience(
    entry_id: str, expected_patent_id: str
) -> None:
    patents_doc = load_json(DATA_DIR / "patents.json")
    by_id = {e["entry_id"]: e for e in patents_doc["entries"]}
    assert entry_id in by_id, f"Missing patent entry {entry_id!r}"
    entry = by_id[entry_id]
    assert entry["status"] == "verified_filing", (
        f"{entry_id} regressed from verified_filing to {entry['status']!r}"
    )
    assert entry["patent_id"] == expected_patent_id
    assert isinstance(entry["source_url"], str) and entry["source_url"].startswith("https://")
    cache_raw = json.dumps(load_json(CACHE_DIR / "patent_search_snapshots.json"))
    assert expected_patent_id in cache_raw, (
        f"{entry_id}: {expected_patent_id} missing from patent_search_snapshots.json"
    )
