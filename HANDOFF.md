# Handoff — Wave 4 Complete Checkpoint & Operations Guide

## Current Checkpoint

- **Project**: `ai-market-intelligence-atlas`
- **Current Wave**: `wave-4` (`completed` across `D1`–`D20`; all 5 `wave_4_continuation_hooks` `completed`; 5 `wave_5_continuation_hooks` `queued`)
- **Reference DB SHA-256**: `8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B`
- **Locked Cohort Manifest (`data/cohort_manifest.json`)**:
  - `120` entities (`36` Wave 1 across `D1`–`D6` + `30` Wave 2 across `D7`–`D11` + `24` Wave 3 across `D12`–`D15` + `30` Wave 4 across `D16`–`D20`, `6` per domain; includes `d18-goodfire` as `external_startup`)
  - `60` under-explored role clusters (`rc-d1-01`..`rc-d20-03`, `3` per domain)
  - `40` incumbents (`inc-d1-*`..`inc-d20-*`, `2` per domain)
- **Exact Corpus Totals (`STATE.json`)**:
  - `3,341` unique job postings (`15` controlled themes, `10` tracks, `50` portfolio packages, zero double-counting across `D1`–`D20`)
  - `389` unique companies
  - `120` 7-question dossiers (`data/dossiers.json`)
  - `160` patent & negative-evidence entries (`data/patents.json`: `121` verified filings / `39` negative evidence)
  - `120` anchor literature papers (`data/literature.json`: `6` per domain across `D1`–`D20`)
  - `240` matrix cells (`12` job families × `20` domains = `3,341` postings in `data/role_matrix.json`)
  - `670` indexed startups (`120` Tier-A + `550` Tier-B across `24` themes and `18` problem types in `data/startup_universe.json`; `117` non-null `tier_a_dossier_id` FKs + `3` null `tier_a`)
  - `40` ranked white-space opportunities across `D1`–`D20` (`data/synthesis.json`)
  - `4` wave snapshots, `20` domain deltas, `40` opportunity deltas, and `673` `T08`/`T04` supply-chain postings (`data/longitudinal.json`)
- **Milestone Artifact Status**:
  - **M1 (Foundation & `D1`–`D20` Partition)**: `data/cache/wave_snapshots_baseline.json` (with frozen `wave_3` baseline), `schemas/*.schema.json` (11 Draft 2020-12 schemas including `domains.schema.json`, `role_matrix.schema.json`, `startup_universe.schema.json`), `data/cohort_manifest.json`, `scripts/build_crosswalk.py`, `data/domains.json`, `data/crosswalk.json`.
  - **M2-A / M2-B / M2-C (Wave 4 Corpus)**: `data/dossiers.json` (120 dossiers), `scripts/fetch_patents.py` + `data/cache/patent_search_snapshots.json` + `data/patents.json` (160 entries), `scripts/fetch_literature.py` + `data/cache/openalex_papers.json` + `data/cache/literature_extra_records.json` + `data/literature.json` (120 papers).
  - **M3-A (Role Matrix & Startup Universe)**: `scripts/build_role_matrix.py`, `data/role_matrix.json` (`12 × 20`), `scripts/build_startup_universe.py`, `data/startup_universe.json` (`670/670`).
  - **M3-B (Synthesis, Longitudinal, Validator & State)**: `scripts/build_synthesis.py`, `data/synthesis.json` (20 domain scores, 40 ranked pockets under the `0.30 / 0.30 / 0.25 / 0.15` rubric), `scripts/build_longitudinal.py`, `data/longitudinal.json` (Wave 1->4 deltas), `scripts/validate_corpus.py`, `STATE.json`, `GOAL.md`, `HANDOFF.md`, `README.md`.
  - **M4-UI (Visual Atlas R5 & GitHub Pages)**: 10-view Vite + React 18 + TS 5 SPA (`src/`, adding `RoleMatrixView.tsx` and `StartupUniverseView.tsx`, 4-row `D1`–`D20` cutaway), `public/.nojekyll`, `vite.config.ts`, built `dist/` (`dist/.nojekyll`).
  - **M4-TEST (Full Verification Gate)**: `scripts/verify_atlas_ui.py` and `tests/test_corpus_integrity.py`, `tests/test_crosswalk_build.py`, `tests/test_visual_atlas.py`.

---

## Core Invariants to Preserve

1. **Never mutate `expansion.sqlite`**: Always open with `file:<path>?mode=ro` (`uri=True`) and verify SHA-256 (`8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B`) before and after runs.
2. **Never break accounting or foreign-key parity**: Disjoint primary domain counts across `D1`–`D20` and `12 × 20` `role_matrix.json` cells MUST sum to exact `3,341` postings and `389` companies. `cohort_manifest.json` `entity_id`, `cluster_id`, and `incumbent` IDs are shared foreign keys across `crosswalk.json`, `domains.json`, `dossiers.json`, `patents.json`, `literature.json`, `role_matrix.json`, `startup_universe.json`, `synthesis.json`, and `longitudinal.json`.
3. **Never convert HTTP errors to `negative_evidence`**: Only verified zero-result searches cached in `data/cache/patent_search_snapshots.json` (`findings_count: 0`, `>= 2` registries, `>= 1` query) may carry `status: "negative_evidence"`.
4. **Update `STATE.json` counts when adding records**: `validate_corpus.py` asserts exact equality between `STATE.json` `metrics` (`dossiers_count`, `patent_entries_count`, `literature_papers_count`, `synthesis_opportunities_count`, `role_matrix_postings_count`, `startup_universe_count`) and the built JSON artifacts.
5. **Enforce plain-English and Playbook 6 Laws**: `<= 25` words per sentence and zero unexplained acronyms in `plain` fields; zero green CSS/SVG values; at most one rust focal element (`#9a4a22` / `#d9895b`) per screen; `>= 14px` text floor (HTML and SVG); `>= 44px` tap targets; `<= 52px` single-line desktop topbar; zero inline `style=` attributes; zero banned marketing clichés.

---

## Exact Rebuild, Validation & Verification Commands

Run from `C:\Users\mehta\.gemini\antigravity\scratch\ai-market-intelligence-atlas`:

### 1. Rebuild Deterministic Corpus Artifacts (Offline-First)

```powershell
python scripts/build_crosswalk.py
python scripts/fetch_patents.py --offline
python scripts/fetch_literature.py --offline
python scripts/build_role_matrix.py
python scripts/build_startup_universe.py
python scripts/build_synthesis.py
python scripts/build_longitudinal.py
```

To refresh live API caches where network policy permits (never masking 4xx/5xx as negative evidence):

```powershell
python scripts/fetch_literature.py --refresh
python scripts/fetch_patents.py --refresh
python scripts/build_synthesis.py
python scripts/build_longitudinal.py
```

### 2. Validate Corpus Schemas, Foreign Keys, Rubric Math, Longitudinal Deltas & SQLite Immutability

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

### 4. Production `dist/` Playbook UI Verification (10-View Playwright Audit)

```powershell
python scripts/verify_atlas_ui.py
```

Asserts zero external CDNs, bundled `.woff2` fonts, `#f3ede2` paper background in light mode (`#191614` in dark mode), zero green computed colors, `<= 1` rust accent per screen, `>= 14px` text across HTML + SVG, `>= 44px` tap targets, `<= 52px` single-line desktop topbar (`<= 52px` across 10 tabs at `1440x900` and `1200x800`), zero horizontal overflow at `1440x900`, `1200x800`, and `390x844`, WCAG AA contrast `>= 4.5:1`, zero inline `style=` attributes, zero banned clichés, and live `Plain words <-> Technical codes` morphing across all 10 views (`Overview`, `Domains`, `Jobs`, `Matrix`, `Startups`, `Dossiers`, `Patents`, `Papers`, `Radar`, and `Deltas`).

---

## CI & GitHub Pages Build Readiness

- **Local vs. CI `@mehtama1234/signal-desk-ui` Resolution**:
  - Committed `package.json` keeps `"@mehtama1234/signal-desk-ui": "file:../signal-desk-ui"` intact so local offline builds work directly against the sibling checkout.
  - On GitHub Actions runners (`.github/workflows/ci.yml`), when `../signal-desk-ui` is absent, CI configures `.npmrc` with `@mehtama1234:registry=https://npm.pkg.github.com` authenticated via `NODE_AUTH_TOKEN: ${{ secrets.SIGNAL_DESK_TOKEN || github.token }}` (requires `read:packages` scope) and runs `npm pkg set dependencies.@mehtama1234/signal-desk-ui="^0.5.0"` on the runner copy only before `npm install`.
  - Unauthenticated forks lacking `read:packages` access skip the GitHub Packages install, build, and `actions/upload-pages-artifact@v3` gracefully while still executing all Python schema, rubric, lint, and corpus integrity checks.
- **Static GitHub Pages Readiness**:
  - `vite.config.ts` uses `process.env.VITE_BASE_PATH || './'` (default `./`), and `public/.nojekyll` copies into `dist/.nojekyll` during `npm run build`, preventing Jekyll from ignoring `_` paths or assets on GitHub Pages.
