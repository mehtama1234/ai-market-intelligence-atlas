# AI Market Intelligence Atlas (Wave 1–5)

Source-backed research corpus (R1–R4), Wave 5 live ATS delta & flagship telemetry (`data/ats_deltas.json`, `data/flagship_telemetry.json`), 12 × 20 Role-Function Matrix (`data/role_matrix.json`), 670/670 Startup Universe Index (`data/startup_universe.json`), Cross-Wave White-Space Synthesis (`data/synthesis.json`), Longitudinal & Compute Supply-Chain Ledger (`data/longitudinal.json`), persistent multi-wave state (`STATE.json`, `GOAL.md`, `HANDOFF.md`), and 10-view Signal Desk v0.5.0 Visual Atlas web application covering all 20 domains (`D1`–`D20`).

---

## Unified 3-Census & 9-Proof-Repo Ecosystem

As of **2027-01-02**, this Startup ATS Universe (`21,328` live ATS openings across `343` polled-ok public boards, `670` startups, `140` Tier-A dossiers, `180` patents, `120` anchor papers) connects into a **23,893-posting verified 3-census** and **9 standalone public proof repos**:

- **Total Verified Census (2027-01-02):** `23,893` live AI postings = `21,328` Startup ATS (this atlas) + `1,203` Fortune 1000 (`1,043` full JDs, `307` salaries) + `1,362` All-Market (`1,355` full JDs, `364` USD salaries).
- **Explicit Boundary:** Cross-census totals sum three independently collected public snapshots and do not deduplicate overlapping employer boards or capture private/unlisted roles; live ATS deltas (`21,328` openings) never alter this atlas's fixed `3,341`-posting baseline partition.

### Live Hubs

| Hub | Live Surface | Scope & Receipts (2027-01-02) |
| --- | --- | --- |
| **Startup ATS Universe & 20-Domain Atlas (This Repo)** | [mehtama1234.github.io/ai-market-intelligence-atlas/](https://mehtama1234.github.io/ai-market-intelligence-atlas/) | `21,328` live ATS postings, `670` startups (`140` dossiers + `530` Tier-B), `180` patents, `120` papers, `20` domains (`D1`–`D20`) |
| **Fortune 1000 Live AI Jobs Census** | [mehtama1234.github.io/fortune-1000-ai-jobs/](https://mehtama1234.github.io/fortune-1000-ai-jobs/) | `1,203` live AI postings (`1,043` full JDs, `307` salaries), 21-sector scorecard, Atom RSS + CSV/JSON feeds |
| **All-Market Open Census Atlas** | [mehtama1234.github.io/all-market-ai-jobs/](https://mehtama1234.github.io/all-market-ai-jobs/) | `1,362` live AI postings (`1,355` full JDs, `364` USD salaries), Skill Matcher, Track Comparator, Atom RSS + CSV/JSON feeds |
| **Unified Portfolio Hub** | [mehtama1234.github.io/ai-engineering-portfolio/docs/index.html](https://mehtama1234.github.io/ai-engineering-portfolio/docs/index.html) | Central command center linking all 3 live censuses, role playbooks, and verification proofs |
| **9-Repo Proofs Showcase** | [mehtama1234.github.io/ai-engineering-portfolio/docs/proofs.html](https://mehtama1234.github.io/ai-engineering-portfolio/docs/proofs.html) | Interactive track-mapped showcase of all 9 standalone public proof repos and receipts |

### 9 Standalone Public Proof Repos

| # | Repository | Domain Focus | Live Demo |
| --- | --- | --- | --- |
| 01 | [ai-platform-mesh](https://github.com/mehtama1234/ai-platform-mesh) | Multi-Tenant Control Plane & Agentic Runtime | [Live Demo](https://mehtama1234.github.io/ai-platform-mesh/) |
| 02 | [trustplane-firewall](https://github.com/mehtama1234/trustplane-firewall) | Runtime Prompt-Injection & Policy Shield | [Live Demo](https://mehtama1234.github.io/trustplane-firewall/) |
| 03 | [inferlens-bench](https://github.com/mehtama1234/inferlens-bench) | Inference Roofline, KV-Cache & Failover Economics | [Live Demo](https://mehtama1234.github.io/inferlens-bench/) |
| 04 | [vericite-rag](https://github.com/mehtama1234/vericite-rag) | Citation-Verified Retrieval & Abstention | [Live Demo](https://mehtama1234.github.io/vericite-rag/) |
| 05 | [clinical-audit-workbench](https://github.com/mehtama1234/clinical-audit-workbench) | HIPAA Safe Harbor & 21 CFR Part 11 | [Live Demo](https://mehtama1234.github.io/clinical-audit-workbench/) |
| 06 | [dataforge-align](https://github.com/mehtama1234/dataforge-align) | Preference Data Curation & Controlled DPO Sweep | [Live Demo](https://mehtama1234.github.io/dataforge-align/) |
| 07 | [triton-kernel-lab](https://github.com/mehtama1234/triton-kernel-lab) | Fused GPU Kernels & H100/B200 Roofline | [Live Demo](https://mehtama1234.github.io/triton-kernel-lab/) |
| 08 | [silicon-roofline-rtl](https://github.com/mehtama1234/silicon-roofline-rtl) | Synthesizable SystemVerilog Systolic Array & 7nm Energy | [Live Demo](https://mehtama1234.github.io/silicon-roofline-rtl/) |
| 09 | [physai-safety-sim](https://github.com/mehtama1234/physai-safety-sim) | Control Barrier Function Shield & ROS2 Telemetry | [Live Demo](https://mehtama1234.github.io/physai-safety-sim/) |

---

## Corpus Provenance & Scope

Every metric, dossier, patent entry, anchor paper, role-matrix cell, startup profile, white-space score, and longitudinal delta traces directly to verified local datasets or cached public registry lookups:

- **Hiring Demand (`expansion.sqlite`, strictly read-only)**: `3,341` deduplicated AI job postings across `389` companies, `15` controlled themes (`T01`–`T15`), `10` portfolio tracks (`TR01`–`TR10`), and `50` zero-dependency packages from `ai-engineering-portfolio` (SHA-256 `8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B`).
- **Startup Supply (`startups-landscape`)**: `670` startup `spec.json` profiles, `670` `VISION.md` files, `670` `CANVAS.md`/`canvas.json` canvases, `18` problem-type briefs, and `145` subtheme briefs across `24` themes.
- **20 Covered Domains (`D1`–`D20`, 100% Disjoint Partition = `3,341` Postings)**:
  - **Wave 1 (`D1`–`D6`)**:
    - `D1` AI Security & Firewalls (`T06` excl. `D12`, `D18`, `D20`, `347` postings / `87` companies): `trustplane-firewall` — OpenAI-compatible AI security proxy, obfuscation normalizer, reversible PII vault, MCP capability firewall, SHA-256 audit log.
    - `D2` Grounded RAG & Knowledge (`T02` excl. `D13`, `D20`, `91` postings / `39` companies): `vericite-rag` — Heading-aware chunker, SQLite FTS5 BM25 + SVD dense RRF index, sub-span `CitationVerifier`, threshold abstention, CI eval gate.
    - `D3` Inference & Serving (`T04` excl. `D19`, `276` postings / `71` companies): `inferlens-bench` — EWMA multi-upstream router, 3-state circuit breaker, async SSE TTFT/ITL profiler, KV-cache and GPU roofline planner.
    - `D4` Post-Training & Alignment (`T05`, `T01` excl. `D18`, `D20`, `154` postings / `61` companies): `dataforge-align` — Exact + MinHash/LSH deduplication, 8/13-gram holdout contamination audit, preference-pair bias checks, DPO beta sweep + LoRA configs, hash-chained ablation ledger.
    - `D5` Clinical & Regulated AI (`T10`, with `T09` moved to `D17`, `60` postings / `18` companies): `clinical-audit-workbench` — HIPAA Safe Harbor PHI de-identifier, calibrated triage abstention, durable 21 CFR Part 11 HITL sign-off queue, immutable Merkle-root audit vault.
    - `D6` Multi-Agent Systems (`T03`, `T11`, `T15` excl. `D12`–`D14`, `D16`, `D18`, `D20`, `578` postings / `104` companies): `atlas-mep`, `agentic-enterprise-platform`, `ai-platform-mesh` — Deterministic 8-agent MEPF compiler, federated enterprise OS with `L0_SHADOW`/`L1_ASSIST`/`L2_GUARDED_AUTO` tiers, and 6-hop multi-tenant AI control plane.
  - **Wave 2 (`D7`–`D11`)**:
    - `D7` Robotics, Humanoids & Sim-to-Real (`T07` excl. `World Labs` -> `D18`, `390` postings / `39` companies): `sim2real-envelope`, `gauntlet-sim2real`, `atlas-mep` — Contact-rich policy envelope checks, sensor-fault abort gates, and fleet telemetry packs.
    - `D8` AI Hardware, Custom Silicon & Optical Fabrics (`T08` excl. `D19`, `260` postings / `27` companies): the flagship project — Accelerator roofline modeling, SRAM/HBM memory bandwidth analysis, and optical interconnect thermal budgets.
    - `D9` Energy, Grid Dispatch & Industrial Automation (`T13` excl. `D15`, `129` postings / `41` companies): `grid-forecast-dispatch`, `gridcompute-os`, `voltdispatch` — Battery and grid-load dispatch forecasting, industrial telemetry, and outage-safe control loops.
    - `D10` Real-Time Voice & Multimodal Turn Control (`T12` excl. `D18`, `67` postings / `31` companies): `auralis-voice-os`, `voice-turn-latency` — Full-duplex streaming turn-control relays, voice consent grants, and sub-300ms acoustic latency profiling.
    - `D11` Aerospace, Contested Autonomy & Mission Assurance (`T14`, `32` postings / `10` companies): `silentgrid-c2`, `agentic-enterprise-platform`, `ai-platform-mesh` — Contested autonomy safety cases, USASpending/DoD procurement provenance, and bounded command policies.
  - **Wave 3 (`D12`–`D15`)**:
    - `D12` Financial Services, Risk Underwriting & Fraud Audit Trails (`T15`, `T06` sub-cohort, `93` postings / `18` companies): `gpuspv-credit`, `agentic-commerce-os`, `semantic-trust-plane`, `trustplane-firewall`, `dataforge-align` — GPU-SPV covenant checks, Ed25519 mandate ledgers, and SEC/FINRA audit trails.
    - `D13` Legal Workflows, E-Discovery & Regulatory Citation Provenance (`T15`, `T02` sub-cohort, `44` postings / `14` companies): `vericite-rag`, `semantic-trust-plane`, `si-rmf-2-pac` — Sub-span legal citation verification, OKF-Exchange proof packets, and automated 52/20 compliance control gates.
    - `D14` Adaptive Education, Creative Tooling & Content Provenance (`T15`, `T11` sub-cohort excl. `World Labs`, `47` postings / `16` companies): `auralis-voice-os`, `voice-turn-latency`, `dataforge-align`, `vericite-rag` — Textbook-grounded tutoring checks, C2PA watermarking, and synthetic voice consent relays.
    - `D15` Precision Agriculture, Water Infrastructure & Earth Observation (`T13`, `T15` sub-cohort, `23` postings / `6` companies): `fleetcarbon-dmrv`, `sim2real-envelope`, `gauntlet-sim2real`, `grid-forecast-dispatch` — Anti-double-counting dMRV ledgers, field-robot sim-to-real bounds, and sensor-fault abort telemetry.
  - **Wave 4 (`D16`–`D20`)**:
    - `D16` Autonomous Coding Agents, DevTools & Formal Verification (`T03`, `T11`, `T15` coding/devtools/formal-verif split, `63` postings / `16` companies): `meridian`, `ai-platform-mesh`, `agentic-enterprise-platform` — Sandboxed coding harnesses, Lean 4 formal patch verification, and repo-scale contamination gates.
    - `D17` Biotech, Drug Discovery, Genomics & Wet-Lab AI (`T09` breakout, `107` postings / `21` companies): `ai-for-sciences`, `neuro-foundation-platform` — Closed-loop wet-lab assay feedback, generative protein provenance, and federated bio-data governance.
    - `D18` Frontier Pre-Training, World Models & Mechanistic Interpretability (`T05`/`T01`/`T06`/`T11`/`T12`/`T15` + `World Labs` + `d18-goodfire` addendum, `73` postings / `23` companies): `mech-trust-os`, `continual-rl-os`, `worldaction-os` — Sparse-autoencoder feature receipts, circuit breakers, mixture ablation ledgers, and 3D world-model safety envelopes.
    - `D19` GPU Kernels, Compilers & Distributed Training Systems (`T04`/`T08` kernel/compiler/comms split, `136` postings / `32` companies): `llm-training-inference`, `inference-north-star`, `inferlens-bench` — Cross-accelerator Triton/CUDA/MLIR lowering verification and NCCL/RDMA collective straggler diagnostics.
    - `D20` Forward-Deployed AI, AI Product/GTM & Governance/Trust-Safety Ops (non-core-SWE customer/GTM/policy split, `371` postings / `120` companies): `ai-platform-mesh`, `agentic-enterprise-platform`, `verifiable-rules-platform` — Rollout gatekeepers, agent UX rework ROI ledgers, and deterministic policy-as-code trust packs.
- **Role-Function Matrix (`data/role_matrix.json` & View 4 `Matrix`)**: Partitions all `3,341` postings across `12` canonical AI job families (`JF01`–`JF12`) × `20` domains (`240` cells) with skill gaps and flagship repo links.
- **670/670 Startup Universe Index (`data/startup_universe.json` & View 5 `Startups`)**: Indexes all `670` `startups-landscape` companies (`140` Tier-A + `530` Tier-B across `24` themes and `18` problem types; `137` non-null `tier_a_dossier_id` FKs + `3` SQLite-overlapped Tier-A profiles + `530` normalized Tier-B profiles).
- **Live ATS Delta Attribution (`data/ats_deltas.json` & Views 3/4)**: Polls `346` public Ashby/Greenhouse/Lever boards (`343` HTTP 200 ok, `3` failed, `39` custom portals skipped), observing `21,328` live openings (`+18,572` net delta over `2,756` polled-ok baseline postings) without altering the fixed `3,341`-posting baseline partition.
- **Sibling Flagship CI & Benchmark Telemetry (`data/flagship_telemetry.json` & Views 2/9)**: Collects real git HEAD SHAs, artifact SHA-256 hashes, and `88` GitHub Actions workflows across all `31` canonical flagship repos and `3` ecosystem hubs.
- **Cross-Wave White-Space Synthesis (`data/synthesis.json` & View 9 `Radar`)**: Joins `crosswalk.json`, `dossiers.json`, `patents.json`, `literature.json`, and `flagship_telemetry.json` across `D1`–`D20` to rank `40` white-space pockets (`ws-d1-01`..`ws-d20-02`) under a transparent weighted rubric (`0.30` hiring demand + `0.30` patent white space + `0.25` literature bottleneck + `0.15` receipt-backed flagship readiness).
- **Longitudinal & Compute Supply-Chain Ledger (`data/longitudinal.json` & View 10 `Deltas`)**: Tracks Wave 1 -> Wave 2 -> Wave 3 -> Wave 4 -> Wave 5 snapshot progression (`6 -> 11 -> 15 -> 20 -> 20` domains, `48 -> 88 -> 120 -> 160 -> 180` patents, `36 -> 66 -> 90 -> 120 -> 140` dossiers, `0 -> 22 -> 30 -> 40 -> 40` pockets) and `T08`/`T04` compute supply-chain telemetry (`673` postings, `222` multi-cycle postings, 5 chokepoints, 3 regional footprints, and `135`-filing patent jurisdiction mix).
- **Visual Design System (`@mehtama1234/signal-desk-ui` v0.5.0)**: Local zero-CDN Ink-and-Paper Signal Desk tokens (`#f3ede2` paper light / `#191614` dark, `#9a4a22` single rust accent per view, zero green, `>= 14px` text floor across HTML and SVG, `>= 44px` tap targets, `<= 52px` single-line desktop topbar, live `Plain words <-> Technical codes` toggle, and explicit `"What this does not show"` boundaries).

---

## Architecture

```text
ai-market-intelligence-atlas/
├── .github/workflows/ci.yml        # Python 3.11 + Node 20 GitHub Pages & Playwright CI
├── GOAL.md                         # Multi-wave mission, invariants & Wave 5 completion
├── STATE.json                      # Persistent Wave 1-5 state & completed hooks
├── HANDOFF.md                      # Operator/agent checkpoint & rebuild guide
├── README.md                       # Architecture, provenance, CI & quickstart
├── public/.nojekyll                # Copied to dist/.nojekyll for GitHub Pages static serving
├── schemas/                        # 13 Draft 2020-12 JSON Schemas (cohort, domains, R1-R4, matrix, universe, ats_deltas, flagship_telemetry, synthesis, longitudinal, state)
├── data/
│   ├── cohort_manifest.json        # Locked 140 entities (36 W1 + 30 W2 + 24 W3 + 30 W4 + 20 W5), 60 clusters, 40 incumbents
│   ├── domains.json                # Canonical D1-D20 domain index & disjoint split rules
│   ├── crosswalk.json              # R1: 3,341 postings, 389 companies, 15 themes, 50 packages -> D1-D20
│   ├── dossiers.json               # R2: 140 7-question layman & technical dossiers
│   ├── patents.json                # R3: 180 source-backed patent & negative-evidence entries
│   ├── literature.json             # R4: 120 anchor papers mapped to 7-Q lens, velocity & translation lag
│   ├── ats_deltas.json             # Wave 5: Live Ashby/Greenhouse/Lever ATS snapshot & churn attribution
│   ├── flagship_telemetry.json     # Wave 5: 31 flagship + 3 ecosystem sibling repository CI/artifact receipts
│   ├── role_matrix.json            # R3: 12 job families x 20 domains (240 cells, 3,341 postings)
│   ├── startup_universe.json       # R4: 670/670 Startup Universe Index (140 Tier-A + 530 Tier-B)
│   ├── synthesis.json              # Cross-wave white-space rubric, 20 domain scores & 40 ranked pockets
│   ├── longitudinal.json           # Wave 1->5 deltas + T08/T04 compute supply-chain ledger
│   └── cache/                      # Offline baselines, ATS delta snapshot, OpenAlex & patent search snapshots
├── scripts/                        # Crosswalk, ATS delta, flagship telemetry, patent/lit fetchers, role matrix, startup universe, synthesis, longitudinal, validator & UI audit
├── src/                            # Vite + React 18 + TS 5 10-view Signal Desk v0.5.0 Visual Atlas (R5)
└── tests/                          # Corpus integrity, determinism & 10-view Playwright UI tests
```

---

## Quickstart & Local Verification

Run all commands from `C:\Users\mehta\.gemini\antigravity\scratch\ai-market-intelligence-atlas`:

```powershell
# 1. Rebuild deterministic corpus artifacts offline (R1-R4, ATS Deltas, Flagship Telemetry, Matrix, Universe, Synthesis & Longitudinal)
python scripts/build_crosswalk.py
python scripts/collect_ats_delta.py --offline
python scripts/fetch_patents.py --offline
python scripts/fetch_literature.py --offline
python scripts/build_role_matrix.py
python scripts/build_startup_universe.py
python scripts/collect_flagship_telemetry.py --offline
python scripts/build_synthesis.py
python scripts/build_longitudinal.py

# 2. Validate all 13 JSON schemas, foreign keys, accounting sums, rubric math, deltas, clichés & SQLite SHA-256
python scripts/validate_corpus.py --stage full
python scripts/validate_corpus.py --stage full --offline-ci

# 3. Typecheck and build the zero-CDN Signal Desk v0.5.0 Visual Atlas (GitHub Pages ready)
npm install
npm run typecheck
npm run build

# 4. Run Python lint, tests & 10-view Playwright Playbook DOM/CSS verification over dist/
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

---

## House-Style Figures

Each of the three most-read views carries one drawn figure, with a FIG number, one evidence label and a plain caption:

- **View 1 `Overview`** — FIG 1, `Illustrative`: an isometric drawing of the pipeline (sources → data files → ten views). It carries no numbers. Generated at build time by `scripts/build_figures.py` from the vendored house kit (`house-kit/drawkit`, MIT) into `src/figures/system-iso.svg` and `src/figures/system-iso.css`.
- **View 2 `Domains`** — FIG 2, `Measured`: primary postings per domain, read from `data/crosswalk.json`.
- **View 9 `Radar`** — FIG 3, `Planning estimate`: the top ten composite scores split into their four weighted parts, read from `data/synthesis.json`.

Figure labels come only from: `Measured`, `Simulated`, `Planning estimate`, `Assumed`, `Not known`, `Illustrative`. Figures add no rust, so each view keeps its single rust mark. Dark mode follows the reader's system setting until the theme button is pressed.

```bash
python scripts/build_figures.py          # regenerate the Overview drawing
python scripts/build_figures.py --check  # CI: fail if the committed drawing is stale
```
