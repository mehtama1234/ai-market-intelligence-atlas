from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from validate_corpus import (  # noqa: E402
    ALL_DOMAINS,
    EXPECTED_FLAGSHIP_REPOS,
    compute_sha256,
    scan_banned_cliches,
    scan_unexplained_acronyms,
    validate_plain_copy,
)

DEFAULT_SCRATCH_ROOT = Path(r"C:\Users\mehta\.gemini\antigravity\scratch")
DEFAULT_DOMAINS_PATH = ROOT_DIR / "data" / "domains.json"
DEFAULT_SCHEMA_PATH = ROOT_DIR / "schemas" / "flagship_telemetry.schema.json"
DEFAULT_OUTPUT_PATH = ROOT_DIR / "data" / "flagship_telemetry.json"

PORTFOLIO_REPO_SLUG = "ai-engineering-portfolio"
PORTFOLIO_PACKAGES: tuple[str, ...] = (
    "sim2real-envelope",
    "grid-forecast-dispatch",
    "voice-turn-latency",
)
WORKSPACE_RECEIPT_REPOS: dict[str, str | None] = {
    "meridian": None,
    "ai-for-sciences": "ai-for-sciences-gh",
}
ECOSYSTEM_REPOS: tuple[str, ...] = (
    "ai-engineering-portfolio",
    "startups-landscape",
    "house-ui",
)

# Folder names on disk, where they differ from the slug. Set HOUSE_UI_DIR to the UI package's folder name.
ECOSYSTEM_DIRS: dict[str, str] = {"house-ui": os.environ.get("HOUSE_UI_DIR", "house-ui")}

PREFERRED_RECEIPTS: tuple[tuple[str, str], ...] = (
    ("PROOF_PASSPORT.json", "passport_bundle"),
    ("artifacts/certified_passport_bundle.json", "passport_bundle"),
    ("benchmarks/receipt.json", "benchmark_receipt"),
    ("benchmarks/latest_benchmark_report.json", "benchmark_receipt"),
    ("benchmarks/results/bench_summary.json", "benchmark_receipt"),
    ("dashboard/real_flow2_benchmark.json", "benchmark_receipt"),
    ("data/exports/lab-verification-results.json", "benchmark_receipt"),
    ("data/atlas-benchmark-register.json", "benchmark_receipt"),
    ("reports/mesh_e2e_receipt.json", "ci_receipt"),
    ("reports/v2_production_receipt.json", "ci_receipt"),
    ("reports/v1_production_receipt.json", "ci_receipt"),
    ("reports/custom_paper_radar.json", "ci_receipt"),
    ("reports/status.json", "ci_receipt"),
    ("evidence/umbrella-checkpoint-wave3.json", "ci_receipt"),
    ("evidence/afd_kernel_verification_receipt.json", "ci_receipt"),
    ("experiments/ablation_ledger.json", "benchmark_receipt"),
)

CLICHE_SANITIZERS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bmission-critical\b", re.I), "core operations"),
    (re.compile(r"\bseamless synergy\b", re.I), "smooth coordination"),
    (re.compile(r"\bseamlessly\b", re.I), "smoothly"),
    (re.compile(r"\bseamless\b", re.I), "smooth"),
    (re.compile(r"\bbreakthrough\b", re.I), "major advance"),
    (re.compile(r"\bgame-changing\b", re.I), "major"),
    (re.compile(r"\bgame-changer\b", re.I), "major advance"),
    (re.compile(r"\bgame changer\b", re.I), "major advance"),
    (re.compile(r"\brevolutionary\b", re.I), "major"),
    (re.compile(r"\bunleash the power\b", re.I), "use"),
    (re.compile(r"\bunlock the power\b", re.I), "use"),
    (re.compile(r"\bsupercharge your\b", re.I), "speed up your"),
    (re.compile(r"\bsupercharge\b", re.I), "speed up"),
    (re.compile(r"\bcutting-edge\b", re.I), "modern"),
    (re.compile(r"\bworld-class\b", re.I), "leading"),
    (re.compile(r"\bparadigm shift\b", re.I), "major shift"),
    (re.compile(r"\bleverage synergies\b", re.I), "combine strengths"),
    (re.compile(r"\bunprecedented\b", re.I), "rare"),
    (re.compile(r"\bbest-in-class\b", re.I), "top"),
    (re.compile(r"\bstate-of-the-art\b", re.I), "modern"),
    (re.compile(r"\bnext-generation\b", re.I), "newer"),
    (re.compile(r"\beffortless\b", re.I), "simple"),
    (re.compile(r"\bturbocharge\b", re.I), "speed up"),
    (re.compile(r"\benterprise-grade\b", re.I), "production"),
    (re.compile(r"\bmilitary-grade\b", re.I), "defense"),
    (re.compile(r"\bbank-grade\b", re.I), "regulated"),
)

HOSTED_URL_RE = re.compile(
    r"https://[a-zA-Z0-9.-]+\.(?:github\.io|fly\.dev|vercel\.app|netlify\.app|onrender\.com|pages\.dev)[a-zA-Z0-9./_-]*"
)


def sanitize_text(value: str) -> str:
    out = re.sub(r"\s+", " ", value).strip()
    for pat, repl in CLICHE_SANITIZERS:
        out = pat.sub(repl, out)
    return out


def run_git_head(repo_dir: Path) -> str | None:
    if not (repo_dir / ".git").exists():
        return None
    proc = subprocess.run(
        ["git", "-C", str(repo_dir), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    sha = proc.stdout.strip().lower()
    if re.fullmatch(r"[0-9a-f]{40}", sha):
        return sha
    return None


def collect_workflows(repo_dir: Path) -> list[str]:
    wf_dir = repo_dir / ".github" / "workflows"
    if not wf_dir.is_dir():
        return []
    files = [
        p for p in sorted(wf_dir.iterdir(), key=lambda x: x.name)
        if p.is_file() and p.suffix.lower() in {".yml", ".yaml"}
    ]
    return [f".github/workflows/{p.name}" for p in files]


def select_primary_artifact(repo_dir: Path, workflows: list[str]) -> tuple[str, str]:
    for rel_path, kind in PREFERRED_RECEIPTS:
        if (repo_dir / rel_path).is_file():
            return rel_path, kind

    for folder, kind in (
        ("evidence", "ci_receipt"),
        ("reports", "ci_receipt"),
        ("benchmarks", "benchmark_receipt"),
        ("artifacts", "passport_bundle"),
    ):
        fdir = repo_dir / folder
        if fdir.is_dir():
            for cand in sorted(fdir.glob("*.json"), key=lambda p: p.name):
                low = cand.name.lower()
                if any(
                    tok in low
                    for tok in ("receipt", "replay", "passport", "report", "benchmark", "audit", "scorecard")
                ):
                    return cand.relative_to(repo_dir).as_posix(), kind

    if (repo_dir / "pyproject.toml").is_file():
        kind = "workspace_manifest" if (repo_dir / "uv.lock").is_file() else "package_manifest"
        return "pyproject.toml", kind
    if (repo_dir / "package.json").is_file():
        return "package.json", "package_manifest"
    if workflows:
        return workflows[0], "ci_workflow"
    if (repo_dir / "README.md").is_file():
        return "README.md", "workspace_manifest"
    raise FileNotFoundError(f"No verifiable artifact found inside {repo_dir}")


def collect_additional_artifacts(
    repo_dir: Path,
    primary_path: str,
    workflows: list[str],
) -> list[dict[str, str]]:
    candidates: list[tuple[str, str]] = [
        ("pyproject.toml", "package_manifest"),
        ("package.json", "package_manifest"),
        ("reports/status.json", "ci_receipt"),
        ("reports/v1_production_receipt.json", "ci_receipt"),
        ("README.md", "documentation"),
    ]
    for wf in workflows[:2]:
        candidates.append((wf, "ci_workflow"))

    src_dir = repo_dir / "src"
    if src_dir.is_dir():
        py_mods = sorted(
            (p for p in src_dir.rglob("*.py") if p.name != "__init__.py"),
            key=lambda p: p.as_posix(),
        )
        if py_mods:
            candidates.append((py_mods[0].relative_to(repo_dir).as_posix(), "source_module"))

    seen: set[str] = {primary_path}
    results: list[dict[str, str]] = []
    for rel_path, kind in candidates:
        if rel_path in seen:
            continue
        fp = repo_dir / rel_path
        if fp.is_file():
            seen.add(rel_path)
            results.append(
                {
                    "path": rel_path,
                    "sha256": compute_sha256(fp),
                    "kind": kind,
                }
            )
        if len(results) >= 4:
            break
    return results


def extract_live_url(repo_dir: Path, slug: str) -> str | None:
    pyp = repo_dir / "pyproject.toml"
    if pyp.is_file():
        try:
            data = tomllib.loads(pyp.read_text(encoding="utf-8", errors="ignore"))
            urls = data.get("project", {}).get("urls", {})
            for url in urls.values():
                if isinstance(url, str) and HOSTED_URL_RE.fullmatch(url.strip()):
                    return url.strip()
        except Exception:
            pass

    pkg = repo_dir / "package.json"
    if pkg.is_file():
        try:
            pj = json.loads(pkg.read_text(encoding="utf-8", errors="ignore"))
            hp = pj.get("homepage")
            if isinstance(hp, str) and HOSTED_URL_RE.fullmatch(hp.strip()):
                return hp.strip()
        except Exception:
            pass

    readme = repo_dir / "README.md"
    if readme.is_file():
        txt = readme.read_text(encoding="utf-8", errors="ignore")
        for m in HOSTED_URL_RE.finditer(txt):
            url = m.group(0).rstrip(".,;:")
            if slug in url or slug.replace("-", "") in url:
                return url
    return None


def extract_repo_name(repo_dir: Path, slug: str) -> str:
    readme = repo_dir / "README.md"
    if readme.is_file():
        for line in readme.read_text(encoding="utf-8", errors="ignore").splitlines():
            stripped = line.strip()
            if stripped.startswith("# "):
                title = stripped[2:].strip()
                title = re.sub(r"\s*\(`?v[0-9][^)]*\)?", "", title)
                title = re.split(r"\s+[—:-]\s+", title, maxsplit=1)[0].strip()
                title = re.sub(r"`([^`]+)`", r"\1", title).strip()
                if title:
                    return sanitize_text(title)
    return slug


def extract_receipt_highlights(artifact_file: Path) -> list[str]:
    if artifact_file.suffix.lower() != ".json":
        return []
    try:
        payload = json.loads(artifact_file.read_text(encoding="utf-8", errors="ignore"))
    except Exception:
        return []
    if not isinstance(payload, dict):
        return []

    highlights: list[str] = []
    for key in ("overall_status", "verdict", "benchmark_type", "benchmark_name", "contract"):
        val = payload.get(key)
        if isinstance(val, str) and val.strip():
            highlights.append(f"{key}: {val.strip()}")
    for key in ("all_tests_passed", "all_gates_passed", "audit_chain_verified"):
        val = payload.get(key)
        if isinstance(val, bool):
            highlights.append(f"{key}: {str(val).lower()}")
    claims = payload.get("claims")
    if isinstance(claims, dict):
        labs_v = claims.get("labs_verified")
        pkgs_b = claims.get("packages_benchmarked")
        if isinstance(labs_v, int) and isinstance(pkgs_b, int):
            highlights.append(f"Passport claims: {labs_v} labs verified, {pkgs_b} packages benchmarked")
    return [sanitize_text(h) for h in highlights[:2]]


def extract_capabilities(
    repo_dir: Path,
    primary_artifact: Path,
    workflows: list[str],
) -> list[str]:
    caps: list[str] = []

    def add_cap(raw: str) -> None:
        cleaned = sanitize_text(raw)
        if cleaned and cleaned not in caps:
            caps.append(cleaned)

    pyp = repo_dir / "pyproject.toml"
    if pyp.is_file():
        try:
            data = tomllib.loads(pyp.read_text(encoding="utf-8", errors="ignore"))
            proj = data.get("project", {})
            desc = proj.get("description")
            if isinstance(desc, str) and desc.strip():
                add_cap(desc[:160])
            scripts = list((proj.get("scripts") or {}).keys())
            if scripts:
                add_cap(f"CLI entrypoints: {', '.join(scripts[:5])}")
        except Exception:
            pass

    pkg = repo_dir / "package.json"
    if pkg.is_file():
        try:
            pj = json.loads(pkg.read_text(encoding="utf-8", errors="ignore"))
            desc = pj.get("description")
            if isinstance(desc, str) and desc.strip():
                add_cap(desc[:160])
            scripts = list((pj.get("scripts") or {}).keys())
            if scripts:
                add_cap(f"Package scripts: {', '.join(scripts[:5])}")
        except Exception:
            pass

    for h in extract_receipt_highlights(primary_artifact):
        add_cap(h)

    readme = repo_dir / "README.md"
    if readme.is_file():
        txt = readme.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"^\s*[-*]\s+\*\*([^*]{4,80})\*\*", txt, re.M):
            item = m.group(1).strip().rstrip(":.")
            if item.startswith("[") or item.lower().startswith(("option ", "note", "warning", "live ")):
                continue
            add_cap(item)
            if len(caps) >= 5:
                break
        if not caps:
            for line in txt.splitlines():
                s = line.strip()
                if s and not s.startswith(("#", "!", "[", "<", "|", ">", "-", "*", "`")):
                    add_cap(s[:160])
                    break

    if workflows:
        wf_stems = [Path(w).stem for w in workflows[:5]]
        add_cap(f"CI workflows: {', '.join(wf_stems)}")

    if not caps:
        add_cap(f"Repository artifact verified at {primary_artifact.name}")

    return caps[:6]


def load_domain_mappings(domains_path: Path) -> dict[str, list[str]]:
    domains_doc = json.loads(domains_path.read_text(encoding="utf-8"))
    mapping: dict[str, list[str]] = {}
    domain_order = {did: idx for idx, did in enumerate(ALL_DOMAINS)}
    for dom in domains_doc.get("domains", []):
        did = dom["domain_id"]
        for repo in dom.get("flagship_repos", []):
            mapping.setdefault(repo, []).append(did)
    for repo in mapping:
        mapping[repo] = sorted(set(mapping[repo]), key=lambda d: domain_order[d])
    return mapping


def inspect_repo(
    slug: str,
    role: str,
    scratch_root: Path,
    mapped_domains: list[str],
    collected_at: str,
) -> dict[str, Any]:
    if slug in PORTFOLIO_PACKAGES:
        repo_dir = scratch_root / PORTFOLIO_REPO_SLUG / "packages" / slug
        rel_repo_path = f"{PORTFOLIO_REPO_SLUG}/packages/{slug}"
        receipt_kind = "portfolio_package"
        git_head_sha = run_git_head(scratch_root / PORTFOLIO_REPO_SLUG)
        git_head_source = PORTFOLIO_REPO_SLUG if git_head_sha else None
    elif slug in WORKSPACE_RECEIPT_REPOS:
        repo_dir = scratch_root / slug
        rel_repo_path = slug
        receipt_kind = "workspace_artifact_receipt"
        linked_sibling = WORKSPACE_RECEIPT_REPOS[slug]
        if linked_sibling and (scratch_root / linked_sibling).is_dir():
            git_head_sha = run_git_head(scratch_root / linked_sibling)
            git_head_source = linked_sibling if git_head_sha else None
        else:
            git_head_sha = None
            git_head_source = None
    else:
        repo_dir = scratch_root / ECOSYSTEM_DIRS.get(slug, slug)
        rel_repo_path = slug
        receipt_kind = "ecosystem_git" if role == "ecosystem" else "standalone_git"
        git_head_sha = run_git_head(repo_dir)
        git_head_source = "self" if git_head_sha else None

    if not repo_dir.is_dir():
        raise FileNotFoundError(f"Expected local sibling repository directory missing: {repo_dir}")

    workflows = collect_workflows(repo_dir)
    primary_rel, primary_kind = select_primary_artifact(repo_dir, workflows)
    primary_abs = repo_dir / primary_rel
    primary_sha = compute_sha256(primary_abs)
    additional = collect_additional_artifacts(repo_dir, primary_rel, workflows)
    capabilities = extract_capabilities(repo_dir, primary_abs, workflows)
    live_url = extract_live_url(repo_dir, slug)
    repo_name = extract_repo_name(repo_dir, slug)

    return {
        "repo_slug": slug,
        "repo_name": repo_name,
        "repo_role": role,
        "repo_path": rel_repo_path,
        "receipt_kind": receipt_kind,
        "git_head_sha": git_head_sha,
        "git_head_source": git_head_source,
        "artifact_path": primary_rel,
        "artifact_kind": primary_kind,
        "artifact_sha256": primary_sha,
        "additional_artifacts": additional,
        "ci_workflows": workflows,
        "ci_workflow_count": len(workflows),
        "verified_capabilities": capabilities,
        "live_url": live_url,
        "mapped_domains": mapped_domains,
        "collected_at_utc": collected_at,
    }


def validate_telemetry_payload(
    payload: dict[str, Any],
    schema_path: Path,
    domains_path: Path,
) -> list[str]:
    errors: list[str] = []
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    for err in sorted(validator.iter_errors(payload), key=lambda e: list(e.absolute_path))[:15]:
        loc = ".".join(str(p) for p in err.absolute_path) or "<root>"
        errors.append(f"schema error at {loc}: {err.message}")

    flagship_items = payload.get("flagship_repos", [])
    eco_items = payload.get("ecosystem_repos", [])
    flagship_slugs = {item["repo_slug"] for item in flagship_items}
    eco_slugs = {item["repo_slug"] for item in eco_items}

    if flagship_slugs != set(EXPECTED_FLAGSHIP_REPOS):
        errors.append(
            f"flagship_repos slug mismatch: missing={sorted(set(EXPECTED_FLAGSHIP_REPOS) - flagship_slugs)}"
        )
    if eco_slugs != set(ECOSYSTEM_REPOS):
        errors.append(f"ecosystem_repos slug mismatch: missing={sorted(set(ECOSYSTEM_REPOS) - eco_slugs)}")

    if domains_path.is_file():
        domain_map = load_domain_mappings(domains_path)
        for item in flagship_items:
            slug = item["repo_slug"]
            if item.get("mapped_domains") != domain_map.get(slug, []):
                errors.append(f"mapped_domains mismatch for {slug}")

    for item in flagship_items + eco_items:
        if len(item.get("ci_workflows", [])) != item.get("ci_workflow_count"):
            errors.append(f"ci_workflow_count mismatch for {item.get('repo_slug')}")
        if not item.get("git_head_sha") and item.get("receipt_kind") not in {
            "workspace_artifact_receipt",
            "portfolio_package",
        }:
            errors.append(
                f"{item.get('repo_slug')}: missing git_head_sha with receipt_kind={item.get('receipt_kind')!r}"
            )

    all_items = flagship_items + eco_items
    totals = payload.get("totals", {})
    expected_totals = {
        "flagship_repos_count": len(flagship_items),
        "ecosystem_repos_count": len(eco_items),
        "total_repos_count": len(all_items),
        "standalone_git_count": sum(1 for r in flagship_items if r.get("receipt_kind") == "standalone_git"),
        "portfolio_package_count": sum(1 for r in flagship_items if r.get("receipt_kind") == "portfolio_package"),
        "workspace_receipt_count": sum(
            1 for r in flagship_items if r.get("receipt_kind") == "workspace_artifact_receipt"
        ),
        "repos_with_git_head_sha": sum(1 for r in all_items if r.get("git_head_sha") is not None),
        "repos_with_verified_artifact": sum(1 for r in all_items if bool(r.get("artifact_sha256"))),
        "total_ci_workflows": sum(int(r.get("ci_workflow_count", 0)) for r in all_items),
        "repos_with_live_url": sum(1 for r in all_items if r.get("live_url") is not None),
    }
    for k, exp_v in expected_totals.items():
        if totals.get(k) != exp_v:
            errors.append(f"totals.{k}={totals.get(k)} != {exp_v}")

    plain_checks = [
        ("flagship_telemetry.summary_plain", payload.get("summary_plain", "")),
        ("flagship_telemetry.what_this_does_not_show", payload.get("what_this_does_not_show", "")),
    ]
    errors.extend(validate_plain_copy(plain_checks))
    errors.extend(
        scan_unexplained_acronyms(
            payload,
            "flagship_telemetry.json",
            extra_keys={"what_this_does_not_show"},
        )
    )
    errors.extend(scan_banned_cliches(payload, "flagship_telemetry.json"))
    return errors


def refresh_telemetry(
    scratch_root: Path,
    domains_path: Path,
    schema_path: Path,
    output_path: Path,
) -> dict[str, Any]:
    now_utc = datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    domain_map = load_domain_mappings(domains_path)

    ordered_flagships = sorted(EXPECTED_FLAGSHIP_REPOS)
    flagship_entries = [
        inspect_repo(
            slug=slug,
            role="flagship",
            scratch_root=scratch_root,
            mapped_domains=domain_map.get(slug, []),
            collected_at=now_utc,
        )
        for slug in ordered_flagships
    ]
    ecosystem_entries = [
        inspect_repo(
            slug=slug,
            role="ecosystem",
            scratch_root=scratch_root,
            mapped_domains=[],
            collected_at=now_utc,
        )
        for slug in ECOSYSTEM_REPOS
    ]

    all_entries = flagship_entries + ecosystem_entries
    standalone_count = sum(1 for r in flagship_entries if r["receipt_kind"] == "standalone_git")
    pkg_count = sum(1 for r in flagship_entries if r["receipt_kind"] == "portfolio_package")
    ws_count = sum(1 for r in flagship_entries if r["receipt_kind"] == "workspace_artifact_receipt")
    with_git = sum(1 for r in all_entries if r["git_head_sha"] is not None)
    with_live_url = sum(1 for r in all_entries if r["live_url"] is not None)
    total_wfs = sum(r["ci_workflow_count"] for r in all_entries)

    payload: dict[str, Any] = {
        "schema_version": "1.0.0",
        "generated_at": now_utc,
        "wave": "wave-5",
        "hook_id": "w5-flagship-ci-benchmarks",
        "totals": {
            "flagship_repos_count": len(flagship_entries),
            "ecosystem_repos_count": len(ecosystem_entries),
            "total_repos_count": len(all_entries),
            "standalone_git_count": standalone_count,
            "portfolio_package_count": pkg_count,
            "workspace_receipt_count": ws_count,
            "repos_with_git_head_sha": with_git,
            "repos_with_verified_artifact": len(all_entries),
            "total_ci_workflows": total_wfs,
            "repos_with_live_url": with_live_url,
        },
        "flagship_repos": flagship_entries,
        "ecosystem_repos": ecosystem_entries,
        "summary_plain": (
            f"All {len(flagship_entries)} flagship software projects and {len(ecosystem_entries)} ecosystem hubs "
            f"carry local file fingerprints. Of these, {with_git} projects also link tracked code version stamps "
            f"across {total_wfs} test workflows."
        ),
        "summary_technical": (
            f"Collected {len(flagship_entries)} flagship and {len(ecosystem_entries)} ecosystem receipts: "
            f"{standalone_count} standalone git HEADs, {pkg_count} portfolio package receipts, "
            f"{ws_count} workspace artifact receipts, {with_git}/{len(all_entries)} git HEAD SHAs, "
            f"{total_wfs} GitHub Actions workflows, and {with_live_url} declared live URLs."
        ),
        "what_this_does_not_show": (
            "Shows local repository snapshots, test workflow files, and saved result files on disk. "
            "Does not prove live hosted uptime or run external test suites remotely."
        ),
    }

    errors = validate_telemetry_payload(payload, schema_path=schema_path, domains_path=domains_path)
    if errors:
        raise ValueError("Generated flagship telemetry failed validation:\n" + "\n".join(errors))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Wave 5 sibling flagship CI and benchmark receipt collector"
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--refresh",
        action="store_true",
        help="Inspect live sibling repositories on disk and regenerate data/flagship_telemetry.json.",
    )
    mode_group.add_argument(
        "--offline",
        action="store_true",
        help="Validate existing data/flagship_telemetry.json without inspecting sibling directories.",
    )
    parser.add_argument(
        "--offline-ci",
        action="store_true",
        help="CI-safe offline validation flag (no sibling disk access required).",
    )
    parser.add_argument("--scratch-root", type=Path, default=DEFAULT_SCRATCH_ROOT)
    parser.add_argument("--domains-path", type=Path, default=DEFAULT_DOMAINS_PATH)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    args = parser.parse_args()

    if args.refresh and args.offline_ci:
        print("FAIL: --refresh cannot be combined with --offline-ci")
        return 1

    if args.refresh:
        payload = refresh_telemetry(
            scratch_root=args.scratch_root,
            domains_path=args.domains_path,
            schema_path=args.schema,
            output_path=args.output,
        )
        totals = payload["totals"]
        print(
            f"REFRESH OK: flagships={totals['flagship_repos_count']} "
            f"ecosystem={totals['ecosystem_repos_count']} "
            f"git_shas={totals['repos_with_git_head_sha']}/{totals['total_repos_count']} "
            f"workflows={totals['total_ci_workflows']} "
            f"output={args.output}"
        )
        return 0

    if not args.output.is_file():
        print(f"FAIL: Missing telemetry file in offline mode: {args.output}")
        return 1

    payload = json.loads(args.output.read_text(encoding="utf-8"))
    errors = validate_telemetry_payload(
        payload,
        schema_path=args.schema,
        domains_path=args.domains_path,
    )
    if errors:
        print(f"OFFLINE VALIDATION FAILED ({len(errors)} error(s)):")
        for err in errors:
            print(f"  - {err}")
        return 1

    totals = payload["totals"]
    print(
        f"OFFLINE OK (offline_ci={bool(args.offline_ci)}): "
        f"flagships={totals['flagship_repos_count']} "
        f"ecosystem={totals['ecosystem_repos_count']} "
        f"verified_artifacts={totals['repos_with_verified_artifact']}/{totals['total_repos_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
