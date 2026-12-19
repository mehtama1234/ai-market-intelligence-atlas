# AI Market Intelligence Atlas (Wave 1–3)

Source-backed research corpus (R1–R4), Cross-Wave White-Space Synthesis (`data/synthesis.json`), Longitudinal & Compute Supply-Chain Ledger (`data/longitudinal.json`), persistent multi-wave state (`STATE.json`, `GOAL.md`, `HANDOFF.md`), and 8-view Signal Desk v0.5.0 Visual Atlas web application (R5) covering all 15 domains (`D1`–`D15`).

---

## Corpus Provenance & Scope

Every metric, dossier, patent entry, anchor paper, white-space score, and longitudinal delta traces directly to verified local datasets or cached public registry lookups:

- **Hiring Demand (`expansion.sqlite`, strictly read-only)**: `3,341` deduplicated AI job postings across `389` companies, `15` controlled themes (`T01`–`T15`), `10` portfolio tracks (`TR01`–`TR10`), and `50` zero-dependency packages from `ai-engineering-portfolio` (SHA-256 `8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B`).
- **Startup Supply (`startups-landscape`)**: `670` startup visions, `670` business-model canvases, `18` problem-type briefs, and `145` subtheme briefs.
- **15 Covered Domains (`D1`–`D15`, 100% Disjoint Partition = `3,341` Postings)**:
  - **Wave 1 (`D1`–`D6`)**:
    - `D1` AI Security & Firewalls (`T06` excl. `D12` fintech risk, `419` postings): `trustplane-firewall` — OpenAI-compatible AI security proxy, obfuscation normalizer, reversible PII vault, MCP capability firewall, SHA-256 audit log.
    - `D2` Grounded RAG & Knowledge (`T02` excl. `D13` legal/compliance, `100` postings): `vericite-rag` — Heading-aware chunker, SQLite FTS5 BM25 + SVD dense RRF index, sub-span `CitationVerifier`, threshold abstention, CI eval gate.
    - `D3` Inference & Serving (`T04`, `325` postings): `inferlens-bench` — EWMA multi-upstream router, 3-state circuit breaker, async SSE TTFT/ITL profiler, KV-cache and GPU roofline planner.
    - `D4` Post-Training & Alignment (`T05`, `T01`, `213` postings): `dataforge-align` — Exact + MinHash/LSH deduplication, 8/13-gram holdout contamination audit, preference-pair bias checks, DPO beta sweep + LoRA configs, hash-chained ablation ledger.
    - `D5` Clinical & Regulated AI (`T10`, `T09`, `167` postings): `clinical-audit-workbench` — HIPAA Safe Harbor PHI de-identifier, calibrated triage abstention, durable 21 CFR Part 11 HITL sign-off queue, immutable Merkle-root audit vault.
    - `D6` Multi-Agent Systems (`T03`, `T11`, `T15` excl. `D12`–`D14`, `934` postings): `atlas-mep`, `agentic-enterprise-platform`, `ai-platform-mesh` — Deterministic 8-agent MEPF compiler, 3-repo federated enterprise OS with `L0_SHADOW`/`L1_ASSIST`/`L2_GUARDED_AUTO` tiers, and 6-hop multi-tenant AI control plane.
  - **Wave 2 (`D7`–`D11`)**:
    - `D7` Robotics, Humanoids & Sim-to-Real (`T07`, `393` postings / `40` companies): `sim2real-envelope`, `gauntlet-sim2real`, `atlas-mep` — Contact-rich policy envelope checks, sensor-fault abort gates, and fleet telemetry packs.
    - `D8` AI Hardware, Custom Silicon & Optical Cluster Fabrics (`T08`, `348` postings / `35` companies): `ai-hardware-analysis`, `accel-roofline-calc`, `edge-thermal-budget` — Accelerator roofline modeling, SRAM/HBM memory bandwidth analysis, and optical interconnect thermal budgets.
    - `D9` Energy, Grid Dispatch & Industrial Automation (`T13` excl. `D15` ag/water/earth, `129` postings / `41` companies): `grid-forecast-dispatch`, `gridcompute-os`, `voltdispatch` — Battery and grid-load dispatch forecasting, industrial telemetry, and outage-safe control loops.
    - `D10` Real-Time Voice & Multimodal Turn Control (`T12`, `72` postings / `33` companies): `auralis-voice-os`, `voice-turn-latency` — Full-duplex streaming turn-control relays, voice consent grants, and sub-300ms acoustic latency profiling.
    - `D11` Aerospace, Contested Autonomy & Mission Assurance (`T14`, `32` postings / `10` companies): `silentgrid-c2`, `agentic-enterprise-platform`, `ai-platform-mesh` — Contested autonomy safety cases, USASpending/DoD procurement provenance, and bounded command policies.
  - **Wave 3 (`D12`–`D15`)**:
    - `D12` Financial Services, Risk Underwriting & Fraud Audit Trails (`T15`, `T06` sub-cohort, `93` postings / `18` companies): `gpuspv-credit`, `agentic-commerce-os`, `semantic-trust-plane`, `trustplane-firewall`, `dataforge-align` — GPU-SPV covenant checks, Ed25519 mandate ledgers, and SEC/FINRA audit trails.
    - `D13` Legal Workflows, E-Discovery & Regulatory Citation Provenance (`T15`, `T02` sub-cohort, `44` postings / `14` companies): `vericite-rag`, `semantic-trust-plane`, `si-rmf-2-pac` — Sub-span legal citation verification, OKF-Exchange proof packets, and automated 52/20 compliance control gates.
    - `D14` Adaptive Education, Creative Tooling & Content Provenance (`T15`, `T11` sub-cohort, `49` postings / `17` companies): `auralis-voice-os`, `voice-turn-latency`, `dataforge-align`, `vericite-rag` — Textbook-grounded tutoring checks, C2PA watermarking, and synthetic voice consent relays.
    - `D15` Precision Agriculture, Water Infrastructure & Earth Observation (`T13`, `T15` sub-cohort, `23` postings / `6` companies): `fleetcarbon-dmrv`, `sim2real-envelope`, `gauntlet-sim2real`, `grid-forecast-dispatch` — Anti-double-counting dMRV ledgers, field-robot sim-to-real bounds, and sensor-fault abort telemetry.
- **Cross-Wave White-Space Synthesis (`data/synthesis.json` & `White-Space Radar`)**: Joins `crosswalk.json`, `dossiers.json`, `patents.json`, and `literature.json` across `D1`–`D15` to rank `30` white-space pockets (`ws-d1-01`..`ws-d15-02`) under a transparent weighted rubric (`0.30` hiring demand + `0.30` patent white space + `0.25` literature bottleneck + `0.15` flagship readiness), surfaced in View 7 (`White-Space Radar`).
- **Longitudinal & Compute Supply-Chain Ledger (`data/longitudinal.json` & View 8 `Deltas / Supply`)**: Tracks Wave 1 -> Wave 2 -> Wave 3 snapshot progression (`6 -> 11 -> 15` domains, `48 -> 88 -> 120` patents, `0 -> 22 -> 30` pockets) and `T08`/`T04` compute supply-chain telemetry (`673` postings, `222` multi-cycle postings, 5 chokepoints, 3 regional footprints, and patent jurisdiction mix).
- **Visual Design System (`@mehtama1234/signal-desk-ui` v0.5.0)**: Local zero-CDN Ink-and-Paper Signal Desk tokens (`#f3ede2` paper light / `#191614` dark, `#9a4a22` single rust accent per view, zero green, `>= 14px` text floor across HTML and SVG, `>= 44px` tap targets, `<= 52px` single-line desktop topbar, live `Plain words <-> Technical codes` toggle, and explicit `"What this does not show"` boundaries).

---

## Architecture

```text
ai-market-intelligence-atlas/
├── .github/workflows/ci.yml        # Python 3.11 + Node 20 GitHub Pages & Playwright CI
├── GOAL.md                         # Multi-wave mission, invariants & Wave 3 completion
├── STATE.json                      # Persistent Wave 1-3 state & completed continuation hooks
├── HANDOFF.md                      # Operator/agent checkpoint & rebuild guide
├── README.md                       # Architecture, provenance, CI & quickstart
├── public/.nojekyll                # Copied to dist/.nojekyll for GitHub Pages static serving
├── schemas/                        # 8 Draft 2020-12 JSON Schemas (cohort, R1-R4, synthesis, longitudinal, state)
├── data/
│   ├── cohort_manifest.json        # Locked 90 entities (36 W1 + 30 W2 + 24 W3), 45 clusters, 30 incumbents
│   ├── crosswalk.json              # R1: 3,341 postings, 389 companies, 15 themes, 50 packages -> D1-D15
│   ├── dossiers.json               # R2: 90 7-question layman & technical dossiers
│   ├── patents.json                # R3: 120 source-backed patent & negative-evidence entries
│   ├── literature.json             # R4: 90 anchor papers mapped to 7-Q lens, roles & patent gaps
│   ├── synthesis.json              # Cross-wave white-space rubric, 15 domain scores & 30 ranked pockets
│   ├── longitudinal.json           # Wave 1->2->3 deltas + T08/T04 compute supply-chain ledger
│   └── cache/                      # Offline baseline, OpenAlex / arXiv / EPMC / venue / patent snapshots
├── scripts/                        # Crosswalk, patent/lit fetchers, synthesis, longitudinal, validator & UI audit
├── src/                            # Vite + React 18 + TS 5 8-view Signal Desk v0.5.0 Visual Atlas (R5)
└── tests/                          # Corpus integrity, determinism & 8-view Playwright UI tests
```

---

## Quickstart & Local Verification

Run all commands from `C:\Users\mehta\.gemini\antigravity\scratch\ai-market-intelligence-atlas`:

```powershell
# 1. Rebuild deterministic corpus artifacts offline (R1, R3, R4, Synthesis & Longitudinal)
python scripts/build_crosswalk.py
python scripts/fetch_patents.py --offline
python scripts/fetch_literature.py --offline
python scripts/build_synthesis.py
python scripts/build_longitudinal.py

# 2. Validate all 8 JSON schemas, foreign keys, accounting sums, rubric math, deltas, clichés & SQLite SHA-256
python scripts/validate_corpus.py --stage full
python scripts/validate_corpus.py --stage full --offline-ci

# 3. Typecheck and build the zero-CDN Signal Desk v0.5.0 Visual Atlas (GitHub Pages ready)
npm install
npm run typecheck
npm run build

# 4. Run Python lint, tests & 8-view Playwright Playbook DOM/CSS verification over dist/
ruff check scripts tests
pytest -q
python scripts/verify_atlas_ui.py

# 5. Verify expansion.sqlite read-only immutability
(Get-FileHash C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite -Algorithm SHA256).Hash
# Must equal: 8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B
```

---

## CI & GitHub Pages Build Readiness

- **Local Package Resolution (`package.json`)**: `package.json` intentionally pins `"@mehtama1234/signal-desk-ui": "file:../signal-desk-ui"` on disk so local offline builds run completely offline without registry credentials.
- **GitHub Actions CI Resolution (`.github/workflows/ci.yml`)**:
  - **Python 3.11 job**: Installs `.[dev]`, runs `ruff check scripts tests`, executes `python scripts/validate_corpus.py --stage full --offline-ci` (which skips only missing external Windows paths while checking all schemas, foreign keys, rubric math, longitudinal deltas, plain copy, and clichés), and runs `CI=true pytest -q`.
  - **Node 20 & GitHub Pages job**: Checks whether `../signal-desk-ui` exists on the runner. When absent, CI configures `.npmrc` with `@mehtama1234:registry=https://npm.pkg.github.com` (using `NODE_AUTH_TOKEN` from `secrets.SIGNAL_DESK_TOKEN` or `secrets.GITHUB_TOKEN` with `read:packages`), updates the CI copy to `@mehtama1234/signal-desk-ui@^0.5.0` via `npm pkg set`, runs `npm install && npm run typecheck && npm run build`, installs Playwright Chromium, runs `python scripts/verify_atlas_ui.py` and `pytest -q tests/test_visual_atlas.py`, and uploads `dist/` via `actions/upload-pages-artifact@v3`.
  - **Unauthenticated Fork Handling**: If an external fork PR lacks `read:packages` access to GitHub Packages, the frontend build, Playwright audit, and Pages upload steps skip with a warning rather than failing the Python corpus gate.
- **Relative Base Path & `.nojekyll`**: `vite.config.ts` reads `process.env.VITE_BASE_PATH || './'` (default `./`), and `public/.nojekyll` emits `dist/.nojekyll` so static GitHub Pages deployments work identically at root `/` or under `/<repo>/`.
