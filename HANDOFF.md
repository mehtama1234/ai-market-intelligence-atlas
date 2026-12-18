# Handoff — Wave 2 Checkpoint & Wave 3 Continuation Guide

## Current Checkpoint

- **Project**: `ai-market-intelligence-atlas`
- **Current Wave**: `wave-2` (`completed` across `D1`–`D11`; `wave-3` `queued`)
- **Reference DB SHA-256**: `8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B`
- **Locked Cohort Manifest (`data/cohort_manifest.json`)**:
  - `66` entities (`36` Wave 1 across `D1`–`D6` + `30` Wave 2 across `D7`–`D11`, `6` per domain)
  - `33` under-explored role clusters (`rc-d1-01`..`rc-d11-03`, `3` per domain)
  - `22` incumbents (`inc-d1-*`..`inc-d11-*`, `2` per domain)
- **Exact Corpus Totals (`STATE.json`)**:
  - `3,341` unique job postings (`15` controlled themes, `10` tracks, `50` portfolio packages, zero double-counting)
  - `389` unique companies
  - `66` 7-question dossiers (`data/dossiers.json`)
  - `88` patent & negative-evidence entries (`data/patents.json`)
  - `66` anchor literature papers (`data/literature.json`)
  - `22` ranked white-space opportunities across `D1`–`D11` (`data/synthesis.json`)
- **Milestone Artifact Status**:
  - **M1 (Foundation & Crosswalk)**: `schemas/*.schema.json` (7 Draft 2020-12 schemas), `data/cohort_manifest.json`, `scripts/build_crosswalk.py`, `data/crosswalk.json` (`D1`–`D11` disjoint partition).
  - **M2-A / M2-B / M2-C (Wave 2 R2–R4 Corpus)**: `data/dossiers.json` (66 dossiers), `scripts/fetch_patents.py` + `data/cache/patent_search_snapshots.json` + `data/patents.json` (88 entries), `scripts/fetch_literature.py` + `data/cache/openalex_papers.json` + `data/cache/literature_extra_records.json` + `data/literature.json` (66 papers).
  - **M3-A (Synthesis, Validator & State)**: `scripts/build_synthesis.py`, `data/synthesis.json` (22 ranked pockets under the `0.30 / 0.30 / 0.25 / 0.15` rubric), `scripts/validate_corpus.py`, `STATE.json`.
  - **M3-B (Visual Atlas R5 & GitHub Pages)**: 7-view Vite + React 18 + TS 5 SPA (`src/`, including `WhiteSpaceRadarView.tsx`), `public/.nojekyll`, `vite.config.ts`, built `dist/` (`dist/.nojekyll`).
  - **M3-C (Docs & CI)**: `GOAL.md`, `HANDOFF.md`, `README.md`, `.github/workflows/ci.yml`.
  - **M4 (Full Verification Gate)**: `scripts/verify_atlas_ui.py` and `tests/test_corpus_integrity.py`, `tests/test_crosswalk_build.py`, `tests/test_visual_atlas.py`.

---

## Core Invariants to Preserve

1. **Never mutate `expansion.sqlite`**: Always open with `file:<path>?mode=ro` (`uri=True`) and verify SHA-256 (`8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B`) before and after runs.
2. **Never break accounting or foreign-key parity**: Disjoint primary theme counts across `D1`–`D11` MUST sum to exact `3,341` postings and `389` companies. `cohort_manifest.json` `entity_id`, `cluster_id`, and `incumbent` IDs are shared foreign keys across `crosswalk.json`, `dossiers.json`, `patents.json`, `literature.json`, and `synthesis.json`.
3. **Never convert HTTP errors to `negative_evidence`**: Only verified zero-result searches cached in `data/cache/patent_search_snapshots.json` (`findings_count: 0`, `>= 2` registries, `>= 1` query) may carry `status: "negative_evidence"`.
4. **Update `STATE.json` counts when adding records**: `validate_corpus.py` asserts exact equality between `STATE.json` `metrics` (`dossiers_count`, `patent_entries_count`, `literature_papers_count`, `synthesis_opportunities_count`) and array lengths in `dossiers.json`, `patents.json`, `literature.json`, and `synthesis.json`.
5. **Enforce plain-English and Playbook 6 Laws**: `<= 25` words per sentence and zero unexplained acronyms in `plain` fields; zero green CSS/SVG values; at most one rust focal element (`#9a4a22` / `#d9895b`) per screen; `>= 14px` text floor (HTML and SVG); `>= 44px` tap targets; `<= 52px` single-line desktop topbar; zero inline `style=` attributes; zero banned marketing clichés.

---

## Exact Rebuild, Validation & Verification Commands

Run from `C:\Users\mehta\.gemini\antigravity\scratch\ai-market-intelligence-atlas`:

### 1. Rebuild Deterministic Corpus Artifacts (Offline-First)

```powershell
python scripts/build_crosswalk.py
python scripts/fetch_patents.py --offline
python scripts/fetch_literature.py --offline
python scripts/build_synthesis.py
```

To refresh live API caches where network policy permits (never masking 4xx/5xx as negative evidence):

```powershell
python scripts/fetch_literature.py --refresh
python scripts/fetch_patents.py --refresh
python scripts/build_synthesis.py
```

### 2. Validate Corpus Schemas, Foreign Keys, Rubric Math, Clichés & SQLite Immutability

```powershell
# Local full check (asserts expansion.sqlite SHA-256, startups-landscape, and packages/ on disk)
python scripts/validate_corpus.py --stage full

# CI runner mode (skips ONLY external Windows paths when absent on Linux runner)
python scripts/validate_corpus.py --stage full --offline-ci
```

Verify SQLite immutability directly:

```powershell
(Get-FileHash C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite -Algorithm SHA256).Hash
# Expected: 8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B
```

### 3. Typecheck, Build, Lint & Test

```powershell
npm run typecheck
npm run build
ruff check scripts tests
pytest -q
```

### 4. Production `dist/` Playbook UI Verification (7-View Playwright Audit)

```powershell
python scripts/verify_atlas_ui.py
```

Asserts zero external CDNs, bundled `.woff2` fonts, `#f3ede2` paper background in light mode (`#191614` in dark mode), zero green computed colors, `<= 1` rust accent per screen, `>= 14px` text across HTML + SVG, `>= 44px` tap targets, `<= 52px` single-line desktop topbar (`<= 52px` across 7 tabs), zero horizontal overflow at `1440x900` and `390x844`, WCAG AA contrast `>= 4.5:1`, zero inline `style=` attributes, zero banned clichés, and live `Plain words <-> Technical codes` morphing across all 7 views (`Overview`, `Domains`, `Job Crosswalk`, `7-Q Dossiers`, `Patent Ledger`, `Literature`, and `White-Space Radar`).

---

## CI & GitHub Pages Build Readiness

- **Local vs. CI `@mehtama1234/signal-desk-ui` Resolution**:
  - Committed `package.json` keeps `"@mehtama1234/signal-desk-ui": "file:../signal-desk-ui"` intact so local offline builds work directly against the sibling checkout.
  - On GitHub Actions runners (`.github/workflows/ci.yml`), when `../signal-desk-ui` is absent, CI configures `.npmrc` with `@mehtama1234:registry=https://npm.pkg.github.com` authenticated via `NODE_AUTH_TOKEN: ${{ secrets.SIGNAL_DESK_TOKEN || github.token }}` (requires `read:packages` scope) and runs `npm pkg set dependencies.@mehtama1234/signal-desk-ui="^0.5.0"` on the runner copy only before `npm install`.
  - Unauthenticated forks lacking `read:packages` access skip the GitHub Packages install, build, and `actions/upload-pages-artifact@v3` gracefully while still executing all Python schema, rubric, lint, and corpus integrity checks.
- **Static GitHub Pages Readiness**:
  - `vite.config.ts` uses `process.env.VITE_BASE_PATH || './'` (default `./`) so `dist/` serves cleanly from root `/`, a `/<repo>/` GitHub Pages subpath, or local static servers.
  - `public/.nojekyll` copies into `dist/.nojekyll` during `npm run build`, preventing Jekyll from ignoring `_` paths or assets on GitHub Pages.

---

## Wave 3 Continuation Protocol

Wave 2 (`D7`–`D11`) and the Cross-Wave `White-Space Radar` synthesis (`data/synthesis.json`) are complete. `STATE.json` defines 5 queued `wave_3_continuation_hooks`:

1. **Select non-overlapping Wave 3 hooks** from `STATE.json` `wave_3_continuation_hooks[]`:
   - `w3-finance-risk-underwriting` (`T15`, `T06`, `parallel_safe: true`)
   - `w3-legal-regulatory-compliance` (`T15`, `T02`, `parallel_safe: true`)
   - `w3-education-interactive-media` (`T15`, `T11`, `parallel_safe: true`)
   - `w3-agriculture-water-earth-systems` (`T13`, `T15`, `parallel_safe: true`)
   - `w3-compute-supply-chain-longitudinal-deltas` (`T08`, `T04`, `parallel_safe: false`, runs after vertical breakouts)
2. **Extend schemas & `data/cohort_manifest.json` first**: Lock `wave3_entities`, `role_clusters`, and `incumbents` foreign keys before running parallel R2/R3/R4 expansion.
3. **Preserve 100% SQLite accounting**: Any Wave 3 sub-cohort splits from `T15`, `T06`, `T02`, `T11`, or `T13` MUST maintain `sum(primary_postings_count) == 3341` and `unique_companies == 389` without double-counting.
4. **Recompute synthesis & update `STATE.json`**: Run `build_crosswalk.py`, `fetch_patents.py`, `fetch_literature.py`, and `build_synthesis.py`, then update `STATE.json` (`current_wave: "wave-3"`, `wave_status.wave-3: "completed"`, updated `metrics`) only after `validate_corpus.py --stage full`, `ruff check`, `pytest -q`, and `verify_atlas_ui.py` pass cleanly.
