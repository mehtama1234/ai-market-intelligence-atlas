from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator, FormatChecker

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT_DIR / "scripts"
SCHEMAS_DIR = ROOT_DIR / "schemas"
DATA_DIR = ROOT_DIR / "data"

SQLITE_PATH = Path(
    r"C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite"
)
SL_ROOT = Path(r"C:\Users\mehta\.gemini\antigravity\scratch\startups-landscape")
PORTFOLIO_PACKAGES_DIR = Path(
    r"C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\packages"
)
EXPECTED_SQLITE_SHA256 = "8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B"
EXPECTED_DOMAIN_POSTINGS: dict[str, int] = {
    "D1": 477,
    "D2": 102,
    "D3": 325,
    "D4": 213,
    "D5": 167,
    "D6": 1060,
    "D7": 393,
    "D8": 348,
    "D9": 152,
    "D10": 72,
    "D11": 32,
}


def _should_skip_external(paths: tuple[Path, ...]) -> bool:
    return os.environ.get("CI") == "true" and any(not p.exists() for p in paths)


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def test_crosswalk_d1_to_d11_primary_partition_totals() -> None:
    committed = json.loads((DATA_DIR / "crosswalk.json").read_text(encoding="utf-8"))
    schema = json.loads((SCHEMAS_DIR / "crosswalk.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(committed)

    totals = committed["totals"]
    assert totals["unique_postings"] == 3341
    assert totals["unique_companies"] == 389
    assert totals["wave1_domains"] == 6
    assert totals["wave2_domains"] == 5
    assert totals["total_domains"] == 11

    by_domain = {d["domain_id"]: d["primary_postings_count"] for d in committed["domains"]}
    assert list(by_domain.keys()) == list(EXPECTED_DOMAIN_POSTINGS.keys())
    assert by_domain == EXPECTED_DOMAIN_POSTINGS
    assert sum(by_domain.values()) == 3341

    assert len(committed["company_index"]) == 389
    assert sum(c["posting_count"] for c in committed["company_index"]) == 3341


def test_build_crosswalk_deterministic_and_preserves_sqlite_sha256(tmp_path: Path) -> None:
    if _should_skip_external((SQLITE_PATH, SL_ROOT, PORTFOLIO_PACKAGES_DIR)):
        pytest.skip("CI=true and external corpus paths are absent on runner")

    assert SQLITE_PATH.exists(), f"Missing canonical SQLite database: {SQLITE_PATH}"
    pre_sha = compute_sha256(SQLITE_PATH)
    pre_stat = SQLITE_PATH.stat()
    assert pre_sha == EXPECTED_SQLITE_SHA256

    out1 = tmp_path / "crosswalk_run1.json"
    out2 = tmp_path / "crosswalk_run2.json"

    for out_path in (out1, out2):
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "build_crosswalk.py"),
                "--output",
                str(out_path),
            ],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"build_crosswalk.py failed:\n{proc.stdout}\n{proc.stderr}"

    raw1 = out1.read_text(encoding="utf-8")
    raw2 = out2.read_text(encoding="utf-8")
    assert raw1 == raw2, "build_crosswalk.py output is not deterministic across consecutive runs"

    built = json.loads(raw1)
    schema = json.loads((SCHEMAS_DIR / "crosswalk.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(built)

    committed = json.loads((DATA_DIR / "crosswalk.json").read_text(encoding="utf-8"))
    built_cmp = dict(built)
    committed_cmp = dict(committed)
    built_cmp.pop("generated_at", None)
    committed_cmp.pop("generated_at", None)
    assert built_cmp == committed_cmp, "Committed data/crosswalk.json differs from deterministic rebuild"
    assert {d["domain_id"]: d["primary_postings_count"] for d in built["domains"]} == EXPECTED_DOMAIN_POSTINGS

    post_sha = compute_sha256(SQLITE_PATH)
    post_stat = SQLITE_PATH.stat()
    assert post_sha == EXPECTED_SQLITE_SHA256
    assert post_stat.st_mtime_ns == pre_stat.st_mtime_ns
    assert post_stat.st_size == pre_stat.st_size


def test_build_crosswalk_enforces_readonly_sqlite_uri(monkeypatch: Any) -> None:
    if _should_skip_external((SQLITE_PATH, SL_ROOT, PORTFOLIO_PACKAGES_DIR)):
        pytest.skip("CI=true and external corpus paths are absent on runner")

    import build_crosswalk

    assert SQLITE_PATH.exists(), f"Missing canonical SQLite database: {SQLITE_PATH}"
    pre_sha = compute_sha256(SQLITE_PATH)
    assert pre_sha == EXPECTED_SQLITE_SHA256

    observed_calls: list[tuple[str, bool]] = []
    real_connect = sqlite3.connect

    def _checked_connect(database: Any, *args: Any, **kwargs: Any) -> sqlite3.Connection:
        db_str = str(database)
        uri_flag = bool(kwargs.get("uri", False))
        observed_calls.append((db_str, uri_flag))
        assert uri_flag is True, f"SQLite connection must use uri=True, got uri={uri_flag}"
        assert "mode=ro" in db_str, f"SQLite connection must enforce mode=ro, got {db_str!r}"
        return real_connect(database, *args, **kwargs)

    monkeypatch.setattr(build_crosswalk.sqlite3, "connect", _checked_connect)
    payload = build_crosswalk.build_crosswalk()

    assert observed_calls, "Expected build_crosswalk() to connect to expansion.sqlite"
    assert payload["totals"]["unique_postings"] == 3341
    assert payload["totals"]["unique_companies"] == 389
    assert {d["domain_id"]: d["primary_postings_count"] for d in payload["domains"]} == EXPECTED_DOMAIN_POSTINGS
    assert compute_sha256(SQLITE_PATH) == EXPECTED_SQLITE_SHA256


def test_validate_corpus_exits_zero_offline() -> None:
    offline_ci = _should_skip_external((SQLITE_PATH, SL_ROOT, PORTFOLIO_PACKAGES_DIR))
    if not offline_ci:
        assert SQLITE_PATH.exists(), f"Missing canonical SQLite database: {SQLITE_PATH}"
        pre_sha = compute_sha256(SQLITE_PATH)
        assert pre_sha == EXPECTED_SQLITE_SHA256

    validate_script = SCRIPTS_DIR / "validate_corpus.py"
    argv = [str(validate_script), "--stage", "full"]
    if offline_ci:
        argv.append("--offline-ci")

    driver = f"""
import runpy
import socket
import sys
import urllib.request

def _blocked(*_a, **_kw):
    raise AssertionError("Outbound network call is forbidden in validate_corpus.py")

socket.create_connection = _blocked
urllib.request.urlopen = _blocked

sys.argv = {argv!r}
runpy.run_path({str(validate_script)!r}, run_name="__main__")
"""
    proc = subprocess.run(
        [sys.executable, "-c", driver],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"validate_corpus.py failed:\n{proc.stdout}\n{proc.stderr}"
    assert "VALIDATION PASSED" in proc.stdout
    if not offline_ci:
        assert compute_sha256(SQLITE_PATH) == EXPECTED_SQLITE_SHA256
