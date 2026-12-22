from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator, FormatChecker

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
SCHEMAS_DIR = ROOT_DIR / "schemas"
DATA_DIR = ROOT_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"

SQLITE_PATH = Path(
    r"C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite"
)
EXPECTED_SQLITE_SHA256 = "8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B"
EXPECTED_DOMAINS: tuple[str, ...] = tuple(f"D{i}" for i in range(1, 21))
EXPECTED_JOB_FAMILIES: tuple[str, ...] = tuple(f"JF{i:02d}" for i in range(1, 13))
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
EXPECTED_ECOSYSTEM_REPOS: frozenset[str] = frozenset(
    {"ai-engineering-portfolio", "startups-landscape", "signal-desk-ui"}
)


def _compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def _should_skip_external(path: Path) -> bool:
    return os.environ.get("CI") == "true" and not path.exists()


def _split_sentences(text: str) -> list[str]:
    protected = text.strip()
    for abbr in ("e.g.", "i.e.", "U.S.", "vs.", "Dr.", "No.", "Inc.", "Co.", "Ltd.", "et al."):
        protected = protected.replace(abbr, abbr.replace(".", "<DOT>"))
    parts = re.split(r"[.!?]+(?:\s+|$)", protected)
    return [p.replace("<DOT>", ".").strip() for p in parts if p.strip()]


def _assert_max_sentence_words(text: str, max_words: int, ctx: str) -> None:
    sents = _split_sentences(text)
    assert sents, f"{ctx}: expected non-empty sentence"
    for idx, sent in enumerate(sents):
        wc = len(sent.split())
        assert wc <= max_words, f"{ctx} sentence {idx + 1} has {wc} words (> {max_words}): {sent!r}"


# ---------------------------------------------------------------------------
# R1: Live ATS Snapshot & Churn Attribution
# ---------------------------------------------------------------------------


def test_r1_ats_deltas_invariants_undiluted_denominators_and_zero_masking() -> None:
    ats_path = DATA_DIR / "ats_deltas.json"
    cache_path = CACHE_DIR / "ats_delta_snapshot.json"
    raw_ats = ats_path.read_text(encoding="utf-8")
    raw_cache = cache_path.read_text(encoding="utf-8")

    assert "fetch_error" not in raw_ats, "data/ats_deltas.json must never contain fetch_error"
    assert "fetch_error" not in raw_cache, "ats_delta_snapshot.json must never contain fetch_error"
    assert "%2520" not in raw_ats, "Double-encoded %2520 found in data/ats_deltas.json"
    assert "%2520" not in raw_cache, "Double-encoded %2520 found in ats_delta_snapshot.json"

    ats = json.loads(raw_ats)
    assert ats["wave"] == "wave-5"
    assert ats["hook_id"] == "w5-live-ats-delta-refresh"
    assert ats["sqlite_sha256"] == EXPECTED_SQLITE_SHA256

    bt = ats["baseline_totals"]
    assert bt["postings"] == 3341
    assert bt["companies"] == 389
    assert bt["public_ats_baseline_postings"] + bt["custom_portal_postings"] == 3341

    ps = ats["poll_summary"]
    dom_deltas = ats["domain_deltas"]
    jf_deltas = ats["job_family_deltas"]
    receipts = ats["board_receipts"]

    assert [d["domain_id"] for d in dom_deltas] == list(EXPECTED_DOMAINS)
    assert [j["family_id"] for j in jf_deltas] == list(EXPECTED_JOB_FAMILIES)

    assert sum(d["baseline_postings"] for d in dom_deltas) == 3341
    assert sum(j["baseline_postings"] for j in jf_deltas) == 3341
    assert sum(d["polled_ok_baseline_postings"] for d in dom_deltas) == ps["polled_ok_baseline_postings"]
    assert sum(j["polled_ok_baseline_postings"] for j in jf_deltas) == ps["polled_ok_baseline_postings"]
    assert sum(d["net_delta"] for d in dom_deltas) == ps["net_delta"]
    assert sum(j["net_delta"] for j in jf_deltas) == ps["net_delta"]
    assert sum(d["custom_portal_postings"] for d in dom_deltas) == bt["custom_portal_postings"]
    assert sum(j["custom_portal_postings"] for j in jf_deltas) == bt["custom_portal_postings"]

    # Un-diluted denominator check: churn & velocity use polled_ok_baseline_postings, never 3341
    for group in dom_deltas + jf_deltas:
        denom = max(1, group["polled_ok_baseline_postings"])
        exp_churn = round((group["added_postings"] + group["removed_postings"]) / denom * 100.0, 2)
        exp_vel = round(group["net_delta"] / denom * 100.0, 2)
        assert abs(group["churn_rate_pct"] - exp_churn) <= 0.02
        assert abs(group["velocity_pct"] - exp_vel) <= 0.02

    # Zero-error-masking & board deduplication checks
    ok_receipts = [r for r in receipts if r["board_status"] == "ok"]
    failed_receipts = [r for r in receipts if r["board_status"] in {"http_error", "network_error"}]
    skipped_receipts = [r for r in receipts if r["board_status"] == "custom_portal_skipped"]

    assert len(ok_receipts) == ps["boards_succeeded"]
    assert len(failed_receipts) == ps["boards_failed"]
    assert len(ok_receipts) + len(failed_receipts) == ps["boards_attempted"]
    assert len(skipped_receipts) == ps["custom_portals_skipped"]
    assert sum(r["baseline_count"] for r in ok_receipts) == ps["polled_ok_baseline_postings"]

    for r in failed_receipts + skipped_receipts:
        assert r["live_count"] is None
        assert r["added_count"] is None
        assert r["removed_count"] is None
        assert r["retained_count"] is None
        assert r["net_delta"] is None

    # Deduplicated normalized board keys (e.g. "Hippocratic AI" once, not duplicated with "%20")
    board_keys = [(r["provider"], r["board"].strip().lower()) for r in ok_receipts + failed_receipts]
    assert len(board_keys) == len(set(board_keys)), "Duplicate ATS board receipts detected"
    ok_ashby_boards = {r["board"] for r in ok_receipts if r["provider"] == "ashby"}
    assert "Hippocratic AI" in ok_ashby_boards

    _assert_max_sentence_words(ats["summary_plain"], 25, "ats_deltas.summary_plain")
    _assert_max_sentence_words(ats["what_this_does_not_show"], 25, "ats_deltas.what_this_does_not_show")


@pytest.mark.parametrize("use_offline_ci", [False, True])
def test_r1_collect_ats_delta_offline_deterministic(use_offline_ci: bool, tmp_path: Path) -> None:
    if not use_offline_ci and _should_skip_external(SQLITE_PATH):
        pytest.skip("CI=true and external expansion.sqlite is absent")

    pre_sha = _compute_sha256(SQLITE_PATH) if SQLITE_PATH.exists() else None
    script = SCRIPTS_DIR / "collect_ats_delta.py"
    out1 = tmp_path / "ats_run1.json"
    out2 = tmp_path / "ats_run2.json"

    for out_path in (out1, out2):
        argv = [str(script), "--offline", "--output", str(out_path)]
        if use_offline_ci:
            argv.append("--offline-ci")
        driver = f"""
import runpy
import socket
import sys
import urllib.request

def _blocked(*_a, **_kw):
    raise AssertionError("Outbound network forbidden in --offline mode")

socket.create_connection = _blocked
urllib.request.urlopen = _blocked
sys.argv = {argv!r}
runpy.run_path({str(script)!r}, run_name="__main__")
"""
        proc = subprocess.run(
            [sys.executable, "-c", driver],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"collect_ats_delta.py failed:\n{proc.stdout}\n{proc.stderr}"

    d1 = json.loads(out1.read_text(encoding="utf-8"))
    d2 = json.loads(out2.read_text(encoding="utf-8"))
    committed = json.loads((DATA_DIR / "ats_deltas.json").read_text(encoding="utf-8"))

    for doc in (d1, d2, committed):
        doc.pop("generated_at", None)

    assert d1 == d2 == committed
    if pre_sha is not None:
        assert _compute_sha256(SQLITE_PATH) == pre_sha == EXPECTED_SQLITE_SHA256


def test_r1_collect_ats_delta_refresh_dedup_single_encoding_and_failed_board_isolation(
    tmp_path: Path,
) -> None:
    if _should_skip_external(SQLITE_PATH):
        pytest.skip("CI=true and external expansion.sqlite is absent")

    pre_sha = _compute_sha256(SQLITE_PATH)
    assert pre_sha == EXPECTED_SQLITE_SHA256

    cache_path = tmp_path / "ats_cache.json"
    out_path = tmp_path / "ats_out.json"
    script = SCRIPTS_DIR / "collect_ats_delta.py"
    urls_log = tmp_path / "urls.json"

    argv = [
        str(script),
        "--refresh",
        "--cache",
        str(cache_path),
        "--output",
        str(out_path),
        "--workers",
        "4",
    ]
    driver = f"""
import io
import json
import pathlib
import runpy
import sys
import threading
import time
import urllib.error
import urllib.request

time.sleep = lambda *_a, **_kw: None
URLS = []
LOCK = threading.Lock()

class _Resp:
    def __init__(self, status: int, body: bytes):
        self.status = status
        self._body = body
        self.headers = {{"Content-Type": "application/json"}}
    def read(self):
        return self._body
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False

def _mock_urlopen(req, timeout=15):
    url = getattr(req, "full_url", str(req))
    with LOCK:
        URLS.append(url)
    if url.endswith("/Hippocratic%20AI"):
        payload = {{
            "jobs": [
                {{"jobUrl": "https://jobs.ashbyhq.com/Hippocratic%20AI/job-1", "title": "AI Safety Engineer"}},
                {{"jobUrl": "https://jobs.ashbyhq.com/Hippocratic%20AI/job-new", "title": "ML Guardrails Lead"}},
            ]
        }}
        return _Resp(200, json.dumps(payload).encode("utf-8"))
    if url.endswith("/bio"):
        raise urllib.error.HTTPError(url, 404, "Not Found", {{}}, io.BytesIO(b"not found"))
    if "boards-api.greenhouse.io" in url or "api.ashbyhq.com" in url:
        return _Resp(200, b'{{"jobs": []}}')
    return _Resp(200, b"[]")

urllib.request.urlopen = _mock_urlopen
sys.argv = {argv!r}
try:
    runpy.run_path({str(script)!r}, run_name="__main__")
finally:
    pathlib.Path({str(urls_log)!r}).write_text(json.dumps(URLS), encoding="utf-8")
"""
    proc = subprocess.run(
        [sys.executable, "-c", driver],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"collect_ats_delta --refresh failed:\n{proc.stdout}\n{proc.stderr}"
    assert _compute_sha256(SQLITE_PATH) == EXPECTED_SQLITE_SHA256

    requested_urls = json.loads(urls_log.read_text(encoding="utf-8"))
    hipp_urls = [u for u in requested_urls if "hippocratic" in u.lower()]
    assert len(hipp_urls) == 1, f"Expected deduplicated single Hippocratic AI request, got {hipp_urls}"
    assert hipp_urls[0].endswith("/Hippocratic%20AI")
    assert not any("%2520" in u for u in requested_urls), f"Double encoding detected: {requested_urls[:5]}"

    out_doc = json.loads(out_path.read_text(encoding="utf-8"))
    assert out_doc["baseline_totals"]["postings"] == 3341
    assert out_doc["baseline_totals"]["companies"] == 389
    assert out_doc["poll_summary"]["boards_failed"] == 1
    assert out_doc["poll_summary"]["boards_succeeded"] == out_doc["poll_summary"]["boards_attempted"] - 1

    by_board = {(r["provider"], r["board"]): r for r in out_doc["board_receipts"]}
    bio_rec = by_board[("ashby", "bio")]
    assert bio_rec["board_status"] == "http_error"
    assert bio_rec["http_status"] == 404
    assert bio_rec["live_count"] is None
    assert bio_rec["added_count"] is None
    assert bio_rec["removed_count"] is None
    assert bio_rec["retained_count"] is None
    assert bio_rec["net_delta"] is None

    hipp_rec = by_board[("ashby", "Hippocratic AI")]
    assert hipp_rec["board_status"] == "ok"
    assert hipp_rec["live_count"] == 2
    assert (
        sum(r["baseline_count"] for r in out_doc["board_receipts"] if r["board_status"] == "ok")
        == out_doc["poll_summary"]["polled_ok_baseline_postings"]
    )


# ---------------------------------------------------------------------------
# R2: Patent Registry Re-Verification & HTML Shell Rejection
# ---------------------------------------------------------------------------


def test_r2_patent_reverification_promoted_filings_and_min_two_registries() -> None:
    patents_doc = json.loads((DATA_DIR / "patents.json").read_text(encoding="utf-8"))
    cache_doc = json.loads((CACHE_DIR / "patent_search_snapshots.json").read_text(encoding="utf-8"))

    assert patents_doc["wave"] == "wave-5"
    entries = patents_doc["entries"]
    assert len(entries) == 180

    by_entity = {e["entity_id"]: e for e in entries}
    promoted_expected = {
        "d18-perplexity": "US12730849B2",
        "d7-skild-ai": "US12810463B2",
        "d1-bishop-fox": "US11218496B2",
        "d4-mostly-ai": "EP4033411A1",
        "d5-karius": "US12753448B2",
        "d6-navvis": "US12718468B2",
        "d7-bright-machines": "US12782920B2",
        "d8-ouster": "US12638561B2",
        "d11-varda": "US12779361B2",
        "d15-biome-makers": "US12247968B2",
        "d16-tabnine": "US10210211B2",
        "d17-neko-health": "US12555237B2",
        "d18-quantinuum": "US12831190B2",
        "d19-rambus": "US12832750B2",
    }
    for eid, expected_pid in promoted_expected.items():
        ent = by_entity[eid]
        assert ent["status"] == "verified_filing", f"{eid} must be promoted to verified_filing"
        assert ent["patent_id"] == expected_pid
        assert ent.get("reverified_at") == "2026-12-22"

    # Verify negative_evidence entries have updated Wave 5 verification dates & >= 2 verified registries
    log_by_entity: dict[str, list[dict[str, Any]]] = {}
    for item in cache_doc.get("live_verification_log", []):
        log_by_entity.setdefault(item["entity_id"], []).append(item)

    neg_entries = [e for e in entries if e["status"] == "negative_evidence"]
    assert len(neg_entries) == 45
    for ent in neg_entries:
        assert ent["checked_at"] == "2026-12-22" or ent.get("reverified_at") == "2026-12-22"
        assert len(set(ent["sources_checked"])) >= 2
        if ent["entity_id"] in log_by_entity:
            verified_regs = {
                row["registry"] for row in log_by_entity[ent["entity_id"]] if row.get("verified_ok") is True
            }
            assert len(verified_regs) >= 2, (
                f"{ent['entity_id']} negative_evidence has <2 verified_ok registries: {verified_regs}"
            )


@pytest.mark.parametrize(
    ("body", "content_type"),
    [
        (b"<!doctype html><html><body>Google Patents SPA</body></html>", "application/json"),
        (b"<html><head><title>Sorry</title></head></html>", "text/plain"),
        (b"<script>window.__cf_chl = 1;</script>", "application/json"),
        (b'{"results": {"total_num_results": 0}}', "text/html; charset=utf-8"),
    ],
)
def test_r2_parse_structured_response_rejects_html_spa_shells(
    body: bytes, content_type: str
) -> None:
    import fetch_patents

    with pytest.raises(ValueError):
        fetch_patents.parse_structured_response(body, content_type, expected_format="json")


def test_r2_fetch_patents_rejects_http200_html_shell_and_preserves_cache(tmp_path: Path) -> None:
    fetch_script = SCRIPTS_DIR / "fetch_patents.py"
    seeded_cache = tmp_path / "patent_cache.json"
    sentinel = {
        "schema_version": "1.0.0",
        "captured_at": "2026-12-22",
        "snapshots": {
            "d1-chainguard": {
                "entity_id": "d1-chainguard",
                "status": "negative_evidence",
                "checked_at": "2026-12-22",
                "sources_checked": ["USPTO", "EPO"],
            }
        },
        "live_verification_log": [],
    }
    seeded_bytes = json.dumps(sentinel, indent=2).encode("utf-8")
    seeded_cache.write_bytes(seeded_bytes)
    tmp_output = tmp_path / "patents_out.json"

    argv = [
        str(fetch_script),
        "--refresh",
        "--cache",
        str(seeded_cache),
        "--output",
        str(tmp_output),
    ]
    driver = f"""
import runpy
import sys
import time
import urllib.request

time.sleep = lambda *_a, **_kw: None

class _Html200:
    status = 200
    headers = {{"Content-Type": "text/html; charset=utf-8"}}
    def read(self, *_a):
        return b"<!doctype html><html><body>SPA challenge shell</body></html>"
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False

urllib.request.urlopen = lambda *_a, **_kw: _Html200()
urllib.request.OpenerDirector.open = lambda self, *_a, **_kw: _Html200()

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
    assert proc.returncode != 0, "Expected --refresh to fail explicitly when registries return HTML shells"
    assert seeded_cache.read_bytes() == seeded_bytes, (
        "Failed --refresh must preserve prior verified patent cache receipts"
    )
    assert not tmp_output.exists()


def test_r2_fetch_patents_offline_deterministic(tmp_path: Path) -> None:
    fetch_script = SCRIPTS_DIR / "fetch_patents.py"
    out1 = tmp_path / "patents_run1.json"
    out2 = tmp_path / "patents_run2.json"

    for out_path in (out1, out2):
        argv = [str(fetch_script), "--offline", "--output", str(out_path)]
        driver = f"""
import runpy
import socket
import sys
import urllib.request

def _blocked(*_a, **_kw):
    raise AssertionError("Outbound network forbidden in --offline mode")

socket.create_connection = _blocked
urllib.request.urlopen = _blocked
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
        assert proc.returncode == 0, f"fetch_patents --offline failed:\n{proc.stdout}\n{proc.stderr}"

    p1 = json.loads(out1.read_text(encoding="utf-8"))
    p2 = json.loads(out2.read_text(encoding="utf-8"))
    committed = json.loads((DATA_DIR / "patents.json").read_text(encoding="utf-8"))
    for doc in (p1, p2, committed):
        doc.pop("generated_at", None)
    assert p1 == p2 == committed


# ---------------------------------------------------------------------------
# R3: Literature Citation Velocity & Translation Lag
# ---------------------------------------------------------------------------


def test_r3_fetch_literature_offline_deterministic_and_baseline_immutable(tmp_path: Path) -> None:
    oa_cache_orig = json.loads((CACHE_DIR / "openalex_papers.json").read_text(encoding="utf-8"))
    assert oa_cache_orig["reference_year"] == 2026
    assert len(oa_cache_orig["works"]) == 120
    baseline_by_pid = {w["paper_id"]: w["baseline_w4_cited_by_count"] for w in oa_cache_orig["works"]}
    assert all(isinstance(v, int) and v >= 0 for v in baseline_by_pid.values())

    fetch_script = SCRIPTS_DIR / "fetch_literature.py"
    out1 = tmp_path / "lit_run1.json"
    out2 = tmp_path / "lit_run2.json"

    for out_path in (out1, out2):
        argv = [str(fetch_script), "--offline", "--output", str(out_path)]
        driver = f"""
import runpy
import socket
import sys
import urllib.request

def _blocked(*_a, **_kw):
    raise AssertionError("Outbound network forbidden in --offline mode")

socket.create_connection = _blocked
urllib.request.urlopen = _blocked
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
        assert proc.returncode == 0, f"fetch_literature --offline failed:\n{proc.stdout}\n{proc.stderr}"

    l1 = json.loads(out1.read_text(encoding="utf-8"))
    l2 = json.loads(out2.read_text(encoding="utf-8"))
    committed = json.loads((DATA_DIR / "literature.json").read_text(encoding="utf-8"))
    for doc in (l1, l2, committed):
        doc.pop("generated_at", None)
    assert l1 == l2 == committed

    # Test --refresh preserves immutable baseline_w4_cited_by_count while updating cited_by_count
    tmp_oa_cache = tmp_path / "openalex_copy.json"
    tmp_oa_cache.write_text(json.dumps(oa_cache_orig, indent=2), encoding="utf-8")
    tmp_lit_out = tmp_path / "lit_refreshed.json"

    argv_refresh = [
        str(fetch_script),
        "--refresh",
        "--openalex-cache",
        str(tmp_oa_cache),
        "--output",
        str(tmp_lit_out),
    ]
    refresh_driver = f"""
import json
import pathlib
import runpy
import sys
import time
import urllib.request

time.sleep = lambda *_a, **_kw: None
CACHE = json.loads(pathlib.Path({str(tmp_oa_cache)!r}).read_text(encoding="utf-8"))
BY_OA_ID = {{}}
for w in CACHE["works"]:
    oid = str(w.get("id") or "").rsplit("/", 1)[-1]
    if oid:
        BY_OA_ID[oid] = w
    if w.get("doi"):
        BY_OA_ID[str(w["doi"]).replace("https://doi.org/", "")] = w

class _Resp:
    status = 200
    headers = {{"Content-Type": "application/json"}}
    def __init__(self, payload):
        self._raw = json.dumps(payload).encode("utf-8")
    def read(self):
        return self._raw
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False

def _mock_urlopen(req, timeout=20):
    url = getattr(req, "full_url", str(req))
    key = url.split("https://api.openalex.org/works/")[-1].replace("https://doi.org/", "")
    work = BY_OA_ID[key]
    updated = dict(work)
    updated["cited_by_count"] = int(work["cited_by_count"]) + 10
    return _Resp(updated)

urllib.request.urlopen = _mock_urlopen
sys.argv = {argv_refresh!r}
runpy.run_path({str(fetch_script)!r}, run_name="__main__")
"""
    proc_ref = subprocess.run(
        [sys.executable, "-c", refresh_driver],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_ref.returncode == 0, f"fetch_literature --refresh failed:\n{proc_ref.stdout}\n{proc_ref.stderr}"

    updated_cache = json.loads(tmp_oa_cache.read_text(encoding="utf-8"))
    for w in updated_cache["works"]:
        pid = w["paper_id"]
        assert w["baseline_w4_cited_by_count"] == baseline_by_pid[pid], (
            f"{pid}: baseline_w4_cited_by_count mutated on --refresh"
        )
        orig_w = next(x for x in oa_cache_orig["works"] if x["paper_id"] == pid)
        assert w["cited_by_count"] == orig_w["cited_by_count"] + 10


# ---------------------------------------------------------------------------
# R5: Sibling Flagship Telemetry Receipts & Offline-CI Portability
# ---------------------------------------------------------------------------


def test_r5_flagship_telemetry_receipts_and_offline_ci_portability(tmp_path: Path) -> None:
    tel = json.loads((DATA_DIR / "flagship_telemetry.json").read_text(encoding="utf-8"))
    assert tel["wave"] == "wave-5"
    assert tel["hook_id"] == "w5-flagship-ci-benchmarks"

    flagships = tel["flagship_repos"]
    ecos = tel["ecosystem_repos"]
    assert {r["repo_slug"] for r in flagships} == EXPECTED_FLAGSHIP_REPOS
    assert {r["repo_slug"] for r in ecos} == EXPECTED_ECOSYSTEM_REPOS

    for repo in flagships + ecos:
        assert re.match(r"^[0-9a-fA-F]{64}$", repo["artifact_sha256"])
        if repo["git_head_sha"] is not None:
            assert re.match(r"^[0-9a-f]{40}$", repo["git_head_sha"])

    meridian = next(r for r in flagships if r["repo_slug"] == "meridian")
    assert meridian["git_head_sha"] is None
    assert meridian["receipt_kind"] == "workspace_artifact_receipt"
    assert meridian["ci_workflow_count"] >= 1

    _assert_max_sentence_words(tel["summary_plain"], 25, "flagship_telemetry.summary_plain")
    _assert_max_sentence_words(tel["what_this_does_not_show"], 25, "flagship_telemetry.what_this_does_not_show")

    # Verify synthesis.json does not penalize meridian (git_head_sha: null) when artifact receipt exists
    synthesis = json.loads((DATA_DIR / "synthesis.json").read_text(encoding="utf-8"))
    d16_score = next(d for d in synthesis["domain_scores"] if d["domain_id"] == "D16")
    assert d16_score["sub_scores"]["flagship_readiness_score"] >= 60.0

    # Verify collect_flagship_telemetry.py --offline --offline-ci succeeds with empty scratch root & no network
    collect_script = SCRIPTS_DIR / "collect_flagship_telemetry.py"
    empty_scratch = tmp_path / "no_siblings_here"
    empty_scratch.mkdir()
    argv_offline = [
        str(collect_script),
        "--offline",
        "--offline-ci",
        "--scratch-root",
        str(empty_scratch),
    ]
    driver = f"""
import runpy
import socket
import sys
import urllib.request

def _blocked(*_a, **_kw):
    raise AssertionError("Outbound network forbidden in --offline mode")

socket.create_connection = _blocked
urllib.request.urlopen = _blocked
sys.argv = {argv_offline!r}
runpy.run_path({str(collect_script)!r}, run_name="__main__")
"""
    proc_off = subprocess.run(
        [sys.executable, "-c", driver],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_off.returncode == 0, f"collect_flagship_telemetry --offline --offline-ci failed:\n{proc_off.stdout}\n{proc_off.stderr}"

    # When local sibling workspace exists, --refresh is schema-valid and deterministic across consecutive runs
    scratch_root = ROOT_DIR.parent
    if (scratch_root / "trustplane-firewall").exists() and os.environ.get("CI") != "true":
        schema = json.loads((SCHEMAS_DIR / "flagship_telemetry.schema.json").read_text(encoding="utf-8"))
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        out_ref1 = tmp_path / "flagship_refresh1.json"
        out_ref2 = tmp_path / "flagship_refresh2.json"
        for out_refresh in (out_ref1, out_ref2):
            proc_ref = subprocess.run(
                [
                    sys.executable,
                    str(collect_script),
                    "--refresh",
                    "--scratch-root",
                    str(scratch_root),
                    "--output",
                    str(out_refresh),
                ],
                cwd=str(ROOT_DIR),
                capture_output=True,
                text=True,
                check=False,
            )
            assert proc_ref.returncode == 0, f"collect_flagship_telemetry --refresh failed:\n{proc_ref.stdout}\n{proc_ref.stderr}"

        r1 = json.loads(out_ref1.read_text(encoding="utf-8"))
        r2 = json.loads(out_ref2.read_text(encoding="utf-8"))
        validator.validate(r1)
        assert Counter(r["repo_slug"] for r in r1["flagship_repos"]) == Counter(EXPECTED_FLAGSHIP_REPOS)
        assert Counter(r["repo_slug"] for r in r1["ecosystem_repos"]) == Counter(EXPECTED_ECOSYSTEM_REPOS)
        r1.pop("generated_at", None)
        r2.pop("generated_at", None)
        for repo in r1["flagship_repos"] + r1["ecosystem_repos"]:
            repo.pop("collected_at_utc", None)
        for repo in r2["flagship_repos"] + r2["ecosystem_repos"]:
            repo.pop("collected_at_utc", None)
        assert r1 == r2, "collect_flagship_telemetry --refresh is not deterministic across consecutive runs"
