# AI Market Intelligence Atlas (Wave 1 + Wave 2)

Source-backed research corpus (R1–R4), Cross-Wave White-Space Synthesis (`data/synthesis.json`), persistent multi-wave state (`STATE.json`, `GOAL.md`, `HANDOFF.md`), and 7-view Signal Desk v0.5.0 Visual Atlas web application (R5) covering all 11 domains (`D1`–`D11`).

---

## Corpus Provenance & Scope

Every metric, dossier, patent entry, anchor paper, and white-space score traces directly to verified local datasets or cached public registry lookups:

- **Hiring Demand (`expansion.sqlite`, strictly read-only)**: `3,341` deduplicated AI job postings across `389` companies, `15` controlled themes (`T01`–`T15`), `10` portfolio tracks (`TR01`–`TR10`), and `50` zero-dependency packages from `ai-engineering-portfolio` (SHA-256 `8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B`).
- **Startup Supply (`startups-landscape`)**: `670` startup visions, `670` business-model canvases, `18` problem-type briefs, and `145` subtheme briefs.
- **11 Covered Domains (`D1`–`D11`, 100% Partition = `3,341` Postings)**:
  - **Wave 1 (`D1`–`D6`)**:
    - `D1` AI Security & Firewalls (`T06`, `477` postings): `trustplane-firewall` — OpenAI-compatible AI security proxy, obfuscation normalizer, reversible PII vault, MCP capability firewall, SHA-256 audit log.
    - `D2` Grounded RAG & Knowledge (`T02`, `102` postings): `vericite-rag` — Heading-aware chunker, SQLite FTS5 BM25 + SVD dense RRF index, sub-span `CitationVerifier`, threshold abstention, CI eval gate.
    - `D3` Inference & Serving (`T04`, `325` postings): `inferlens-bench` — EWMA multi-upstream router, 3-state circuit breaker, async SSE TTFT/ITL profiler, KV-cache and GPU roofline planner.
    - `D4` Post-Training & Alignment (`T05`, `T01`, `213` postings): `dataforge-align` — Exact + MinHash/LSH deduplication, 8/13-gram holdout contamination audit, preference-pair bias checks, DPO beta sweep + LoRA configs, hash-chained ablation ledger.
    - `D5` Clinical & Regulated AI (`T10`, `T09`, `167` postings): `clinical-audit-workbench` — HIPAA Safe Harbor PHI de-identifier, calibrated triage abstention, durable 21 CFR Part 11 HITL sign-off queue, immutable Merkle-root audit vault.
    - `D6` Multi-Agent Systems (`T03`, `T11`, `T15`, `1,060` postings): `atlas-mep`, `agentic-enterprise-platform`, `ai-platform-mesh` — Deterministic 8-agent MEPF compiler, 3-repo federated enterprise OS with `L0_SHADOW`/`L1_ASSIST`/`L2_GUARDED_AUTO` tiers, and 6-hop multi-tenant AI control plane.
  - **Wave 2 (`D7`–`D11`)**:
    - `D7` Robotics, Humanoids & Sim-to-Real (`T07`, `393` postings / `40` companies): `sim2real-envelope`, `gauntlet-sim2real`, `atlas-mep` — Contact-rich policy envelope checks, sensor-fault abort gates, and fleet telemetry packs.
    - `D8` AI Hardware, Custom Silicon & Optical Cluster Fabrics (`T08`, `348` postings / `35` companies): `ai-hardware-analysis`, `accel-roofline-calc`, `edge-thermal-budget` — Accelerator roofline modeling, SRAM/HBM memory bandwidth analysis, and optical interconnect thermal budgets.
    - `D9` Energy, Grid Dispatch & Industrial Automation (`T13`, `152` postings / `47` companies): `grid-forecast-dispatch`, `gridcompute-os`, `voltdispatch` — Battery and grid-load dispatch forecasting, industrial telemetry, and outage-safe control loops.
    - `D10` Real-Time Voice & Multimodal Turn Control (`T12`, `72` postings / `33` companies): `auralis-voice-os`, `voice-turn-latency` — Full-duplex streaming turn-control relays, voice consent grants, and sub-300ms acoustic latency profiling.
    - `D11` Aerospace, Contested Autonomy & Mission Assurance (`T14`, `32` postings / `10` companies): `silentgrid-c2`, `agentic-enterprise-platform`, `ai-platform-mesh` — Contested autonomy safety cases, USASpending/DoD procurement provenance, and bounded command policies.
- **Cross-Wave White-Space Synthesis (`data/synthesis.json` & `White-Space Radar`)**: Joins `crosswalk.json`, `dossiers.json`, `patents.json`, and `literature.json` across `D1`–`D11` to rank `22` white-space pockets (`ws-d1-01`..`ws-d11-02`) under a transparent weighted rubric (`0.30` hiring demand + `0.30` patent white space + `0.25` literature bottleneck + `0.15` flagship readiness), surfaced in View 7 (`White-Space Radar`).
- **Visual Design System (`@mehtama1234/signal-desk-ui` v0.5.0)**: Local zero-CDN Ink-and-Paper Signal Desk tokens (`#f3ede2` paper light / `#191614` dark, `#9a4a22` single rust accent per view, zero green, `>= 14px` text floor across HTML and SVG, `>= 44px` tap targets, `<= 52px` single-line desktop topbar, live `Plain words <-> Technical codes` toggle, and explicit `"What this does not show"` boundaries).

---

## Architecture

```text
ai-market-intelligence-atlas/
├── .github/workflows/ci.yml        # Python 3.11 + Node 20 GitHub Pages & Playwright CI
├── GOAL.md                         # Multi-wave mission, invariants & Wave 3 roadmap
├── STATE.json                      # Persistent Wave 2 state & Wave 3 continuation hooks
├── HANDOFF.md                      # Operator/agent checkpoint & Wave 3 guide
├── README.md                       # Architecture, provenance, CI & quickstart
├── public/.nojekyll                # Copied to dist/.nojekyll for GitHub Pages static serving
├── schemas/                        # 7 Draft 2020-12 JSON Schemas (cohort, R1-R4, synthesis, state)
├── data/
│   ├── cohort_manifest.json        # Locked 66 entities (36 W1 + 30 W2), 33 clusters, 22 incumbents
│   ├── crosswalk.json              # R1: 3,341 postings, 389 companies, 15 themes, 50 packages -> D1-D11
│   ├── dossiers.json               # R2: 66 7-question layman & technical dossiers
│   ├── patents.json                # R3: 88 source-backed patent & negative-evidence entries
│   ├── literature.json             # R4: 66 anchor papers mapped to 7-Q lens, roles & patent gaps
│   ├── synthesis.json              # Cross-wave white-space rubric, domain scores & 22 ranked pockets
│   └── cache/                      # Offline OpenAlex / arXiv / EPMC / venue / patent snapshots
├── scripts/                        # Crosswalk, patent/lit fetchers, synthesis builder, validator & UI audit
├── src/                            # Vite + React 18 + TS 5 7-view Signal Desk v0.5.0 Visual Atlas (R5)
└── tests/                          # Corpus integrity, determinism & 7-view Playwright UI tests
```

---

## Quickstart & Local Verification

Run all commands from `C:\Users\mehta\.gemini\antigravity\scratch\ai-market-intelligence-atlas`:

```powershell
# 1. Rebuild deterministic corpus artifacts offline (R1, R3, R4 & Synthesis)
python scripts/build_crosswalk.py
python scripts/fetch_patents.py --offline
python scripts/fetch_literature.py --offline
python scripts/build_synthesis.py

# 2. Validate all JSON schemas, foreign keys, accounting sums, rubric math, clichés & SQLite SHA-256
python scripts/validate_corpus.py --stage full

# 3. Typecheck and build the zero-CDN Signal Desk v0.5.0 Visual Atlas (GitHub Pages ready)
npm install
npm run typecheck
npm run build

# 4. Run Python lint, tests & 7-view Playwright Playbook DOM/CSS verification over dist/
ruff check scripts tests
pytest -q
python scripts/verify_atlas_ui.py

# 5. Verify expansion.sqlite read-only immutability
(Get-FileHash C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite -Algorithm SHA256).Hash
# Must equal: 8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B
```

---

## CI & GitHub Pages Build Readiness

- **Local Package Resolution (`package.json`)**: `package.json` intentionally pins `"@mehtama1234/signal-desk-ui": "file:../signal-desk-ui"` on disk so local builds run completely offline without registry credentials.
- **GitHub Actions CI Resolution (`.github/workflows/ci.yml`)**:
  - **Python 3.11 job**: Installs `.[dev]`, runs `ruff check scripts tests`, executes `python scripts/validate_corpus.py --stage full --offline-ci` (which skips only missing external Windows paths while checking all schemas, foreign keys, rubric math, plain copy, and clichés), and runs `CI=true pytest -q`.
  - **Node 20 & GitHub Pages job**: Checks whether `../signal-desk-ui` exists on the runner. When absent, CI configures `.npmrc` with `@mehtama1234:registry=https://npm.pkg.github.com` (using `NODE_AUTH_TOKEN` from `secrets.SIGNAL_DESK_TOKEN` or `secrets.GITHUB_TOKEN` with `read:packages`), updates the CI copy to `@mehtama1234/signal-desk-ui@^0.5.0` via `npm pkg set`, runs `npm install && npm run typecheck && npm run build`, installs Playwright Chromium, runs `python scripts/verify_atlas_ui.py` and `pytest -q tests/test_visual_atlas.py`, and uploads `dist/` via `actions/upload-pages-artifact@v3`.
  - **Unauthenticated Fork Handling**: If an external fork PR lacks `read:packages` access to GitHub Packages, the frontend build, Playwright audit, and Pages upload steps skip with a warning rather than failing the Python corpus gate.
- **Relative Base Path & `.nojekyll`**: `vite.config.ts` reads `process.env.VITE_BASE_PATH || './'` (default `./`), and `public/.nojekyll` emits `dist/.nojekyll` so static GitHub Pages deployments work identically at root `/` or under `/<repo>/`.
