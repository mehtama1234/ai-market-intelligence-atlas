# Goal — AI Market Intelligence Atlas (Multi-Wave Mission)

## Mission

Build and maintain a source-backed, deterministic AI market intelligence corpus and Playbook Ink-and-Paper Signal Desk v0.5.0 Visual Atlas joining:

1. **Hiring Demand (`expansion.sqlite`, strictly read-only)**: 3,341 deduplicated AI job postings across 389 companies, 15 controlled themes (`T01`–`T15`), 10 portfolio tracks (`TR01`–`TR10`), and 50 zero-dependency packages.
2. **Startup Supply (`startups-landscape`, read-only)**: 670 startup visions, 670 business-model canvases, 18 problem-type briefs, and 145 subtheme briefs across 30 themes.
3. **Intellectual Property & Academic Research**: Source-backed USPTO, EPO, WIPO, and Google Patents records (plus structured negative evidence when public searches yield zero filings) and OpenAlex, arXiv, Europe PMC, and peer-reviewed conference anchor literature.
4. **Cross-Wave White-Space Synthesis (`data/synthesis.json`)**: Deterministic ranking across all 11 domains joining job demand, patent gaps, unsolved literature bottlenecks, and flagship engineering hooks.
5. **Flagship Engineering Integration**: Grounded product fit across Wave 1 (`trustplane-firewall`, `vericite-rag`, `inferlens-bench`, `dataforge-align`, `clinical-audit-workbench`, `atlas-mep`, `agentic-enterprise-platform`, `ai-platform-mesh`) and Wave 2 (`sim2real-envelope`, `gauntlet-sim2real`, `ai-hardware-analysis`, `grid-forecast-dispatch`, `gridcompute-os`, `voltdispatch`, `auralis-voice-os`, `voice-turn-latency`, `silentgrid-c2`).

---

## Wave 1 + Wave 2 Definition of Done (`D1`–`D11`)

Wave 1 (`D1`–`D6`) covers the 6 core `ai-platform-mesh` domains, and Wave 2 (`D7`–`D11`) breaks out the 5 parallel-safe specialized domains without double-counting the 3,341 postings or 389 companies:

- **Wave 1 (`D1`–`D6`)**: `D1` AI Security & Firewalls (`T06`, 477 postings), `D2` Grounded RAG & Knowledge (`T02`, 102 postings), `D3` Inference & Serving (`T04`, 325 postings), `D4` Post-Training & Alignment (`T05`, `T01`, 213 postings), `D5` Clinical & Regulated AI (`T10`, `T09`, 167 postings), and `D6` Multi-Agent Systems (`T03`, `T11`, `T15`, 1,060 postings).
- **Wave 2 (`D7`–`D11`)**: `D7` Robotics, Humanoids & Sim-to-Real (`T07`, 393 postings / 40 companies), `D8` AI Hardware, Custom Silicon & Optical Cluster Fabrics (`T08`, 348 postings / 35 companies), `D9` Energy, Grid Dispatch & Industrial Automation (`T13`, 152 postings / 47 companies), `D10` Real-Time Voice & Multimodal Turn Control (`T12`, 72 postings / 33 companies), and `D11` Aerospace, Contested Autonomy & Mission Assurance (`T14`, 32 postings / 10 companies).
- **R1 (`data/cohort_manifest.json`, `data/crosswalk.json`)**: Reconciles all 3,341 postings, 389 companies, 15 themes, 10 tracks, and 50 packages across `D1`–`D11` with 33 under-explored role clusters (`3` per domain), 33 skill demand gaps, 66 entities (`36` Wave 1 + `30` Wave 2), and 22 incumbents (`2` per domain).
- **R2 (`data/dossiers.json`)**: Complete 7-question layman and technical dossiers for all 66 entities (`6` per domain), including `q7_flagship_fit` concrete hooks, USASpending/DoD procurement receipts for `D11`, and `"what_this_does_not_show"` disclosures.
- **R3 (`data/patents.json`)**: 88 source-backed patent and explicit negative-evidence entries (`66` entities + `22` incumbents), backed by `data/cache/patent_search_snapshots.json` with zero `fetch_error` masking.
- **R4 (`data/literature.json`)**: 66 anchor papers (`6` per domain across `D1`–`D11`) from top venues (including ISSCC/ISCA/HotChips/MICRO, CoRL/RSS/ICRA, Interspeech/ICASSP, IEEE Power/Energy, AIAA/IEEE Aerospace) mapped to the 7-question lens, commercialization status, unsolved bottlenecks, downstream `cluster_id`s, and downstream `patent_entry_id`s.
- **Synthesis (`data/synthesis.json`)**: 22 ranked cross-wave white-space opportunities (`ws-d1-01`..`ws-d11-02`) scored via a deterministic 0–100 rubric (`0.30` hiring demand + `0.30` patent white space + `0.25` literature bottleneck + `0.15` flagship readiness), with traceable foreign keys across `crosswalk.json`, `cohort_manifest.json`, `patents.json`, and `literature.json`.
- **R5 (`src/`, `dist/`)**: Zero-CDN Vite + React 18 + TypeScript SPA built on `@mehtama1234/signal-desk-ui` v0.5.0 with `#f3ede2` paper background, `#9a4a22` single rust accent per view, zero green hues, `>= 14px` text (including SVG), `>= 44px` tap targets, `<= 52px` single-line desktop topbar, live `Plain words <-> Technical codes` morphing across all 7 views (including `White-Space Radar`), and GitHub Pages static build readiness (`public/.nojekyll` -> `dist/.nojekyll`, `./` or `VITE_BASE_PATH` base path).
- **Persistent State & CI (`STATE.json`, `GOAL.md`, `HANDOFF.md`, `README.md`, `.github/workflows/ci.yml`)**: Validated multi-wave state recording Wave 1 and Wave 2 completion, queued Wave 3 continuation hooks, and automated Python + Playwright + GitHub Pages CI.

---

## Non-Negotiable Invariants

1. **Read-Only Reference Database**: `C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite` MUST only be opened via `sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)`. Pre- and post-run SHA-256 MUST equal `8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B`.
2. **100% Accounting Reconciliation**: Every theme (`T01`–`T15`), posting (`3,341`), company (`389`), track (`10`), and package (`50`) remains accounted for across the disjoint `D1`–`D11` primary partition with zero silent drops or double-counting.
3. **Strict Provenance & Negative-Evidence Honesty**: Every quantitative figure traces to a verified local dataset, public registry, or repository receipt. HTTP `4xx`/`5xx` or network timeouts never become `negative_evidence`.
4. **Signal Desk v0.5.0 Playbook Rules**: Warm archival paper (`#f3ede2` light / `#191614` dark), single rust accent (`#9a4a22` light / `#d9895b` dark), zero green anywhere, `>= 14px` text floor, `>= 44px` tap targets, zero inline `style=` in JSX, `<= 25` words per sentence and zero unexplained uppercase acronyms in plain prose, and zero banned marketing clichés.

---

## Wave 2 Status & Wave 3 Roadmap

- **Wave 2 (Completed across `D7`–`D11`)**:
  - `w2-robotics-physical-ai` (`D7`, `T07`: 393 postings, 40 companies) — completed
  - `w2-ai-hardware-silicon` (`D8`, `T08`: 348 postings, 35 companies) — completed
  - `w2-energy-climate-industrial` (`D9`, `T13`: 152 postings, 47 companies) — completed
  - `w2-voice-realtime-multimodal` (`D10`, `T12`: 72 postings, 33 companies) — completed
  - `w2-aerospace-defense-autonomy` (`D11`, `T14`: 32 postings, 10 companies) — completed
- **Wave 3 (Queued)**: Expand remaining `startups-landscape` vertical themes and longitudinal tracking via 5 queued hooks in `STATE.json`:
  - `w3-finance-risk-underwriting` (`T15`, `T06`): Financial services, risk underwriting, and fraud audit trails.
  - `w3-legal-regulatory-compliance` (`T15`, `T02`): Legal workflows, e-discovery, and regulatory citation provenance.
  - `w3-education-interactive-media` (`T15`, `T11`): Adaptive education, creative tooling, and content provenance.
  - `w3-agriculture-water-earth-systems` (`T13`, `T15`): Precision agriculture, water infrastructure, and earth observation.
  - `w3-compute-supply-chain-longitudinal-deltas` (`T08`, `T04`): Cross-border compute supply chains and multi-snapshot hiring, patent, and synthesis rank deltas.
