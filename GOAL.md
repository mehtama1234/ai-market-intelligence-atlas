# Goal — AI Market Intelligence Atlas (Wave 1–3 Complete)

## Mission

Build and maintain a source-backed, deterministic AI market intelligence corpus and Playbook Ink-and-Paper Signal Desk v0.5.0 Visual Atlas joining:

1. **Hiring Demand (`expansion.sqlite`, strictly read-only)**: 3,341 deduplicated AI job postings across 389 companies, 15 controlled themes (`T01`–`T15`), 10 portfolio tracks (`TR01`–`TR10`), and 50 zero-dependency packages.
2. **Startup Supply (`startups-landscape`, read-only)**: 670 startup visions, 670 business-model canvases, 18 problem-type briefs, and 145 subtheme briefs across 30 themes.
3. **Intellectual Property & Academic Research**: Source-backed USPTO, EPO, WIPO, and Google Patents records (plus structured negative evidence when public searches yield zero filings) and OpenAlex, arXiv, Europe PMC, and peer-reviewed conference anchor literature.
4. **Cross-Wave White-Space Synthesis (`data/synthesis.json`)**: Deterministic ranking across all 15 domains (`D1`–`D15`, 30 white-space opportunities) joining job demand, patent gaps, unsolved literature bottlenecks, and flagship engineering hooks.
5. **Longitudinal & Compute Supply-Chain Ledger (`data/longitudinal.json`)**: Wave 1 -> Wave 2 -> Wave 3 snapshot, domain, and opportunity rank deltas plus `T08`/`T04` cross-border compute supply-chain chokepoint and regional footprint tracking (`673` postings).
6. **Flagship Engineering Integration**: Grounded product fit across 22 verified sibling flagship repositories spanning Wave 1 (`trustplane-firewall`, `vericite-rag`, `inferlens-bench`, `dataforge-align`, `clinical-audit-workbench`, `atlas-mep`, `agentic-enterprise-platform`, `ai-platform-mesh`), Wave 2 (`sim2real-envelope`, `gauntlet-sim2real`, `ai-hardware-analysis`, `grid-forecast-dispatch`, `gridcompute-os`, `voltdispatch`, `auralis-voice-os`, `voice-turn-latency`, `silentgrid-c2`), and Wave 3 (`semantic-trust-plane`, `agentic-commerce-os`, `gpuspv-credit`, `si-rmf-2-pac`, `fleetcarbon-dmrv`).

---

## Wave 1–3 Definition of Done (`D1`–`D15`)

Wave 1 (`D1`–`D6`), Wave 2 (`D7`–`D11`), and Wave 3 (`D12`–`D15`) form an exact disjoint partition of all 3,341 postings and 389 companies with zero double-counting:

- **Wave 1 (`D1`–`D6`, post-Wave-3 disjoint totals)**:
  - `D1` AI Security & Firewalls (`T06` excl. `D12` fintech risk, `419` postings)
  - `D2` Grounded RAG & Knowledge (`T02` excl. `D13` legal/compliance, `100` postings)
  - `D3` Inference & Serving (`T04`, `325` postings)
  - `D4` Post-Training & Alignment (`T05`, `T01`, `213` postings)
  - `D5` Clinical & Regulated AI (`T10`, `T09`, `167` postings)
  - `D6` Multi-Agent Systems (`T03`, `T11`, `T15` excl. `D12`–`D14`, `934` postings)
- **Wave 2 (`D7`–`D11`, post-Wave-3 disjoint totals)**:
  - `D7` Robotics, Humanoids & Sim-to-Real (`T07`, `393` postings / `40` companies)
  - `D8` AI Hardware, Custom Silicon & Optical Cluster Fabrics (`T08`, `348` postings / `35` companies)
  - `D9` Energy, Grid Dispatch & Industrial Automation (`T13` excl. `D15` ag/water/earth, `129` postings / `41` companies)
  - `D10` Real-Time Voice & Multimodal Turn Control (`T12`, `72` postings / `33` companies)
  - `D11` Aerospace, Contested Autonomy & Mission Assurance (`T14`, `32` postings / `10` companies)
- **Wave 3 (`D12`–`D15`, vertical breakouts + longitudinal deltas)**:
  - `D12` Financial Services, Risk Underwriting & Fraud Audit Trails (`T15`, `T06` sub-cohort, `93` postings / `18` companies)
  - `D13` Legal Workflows, E-Discovery & Regulatory Citation Provenance (`T15`, `T02` sub-cohort, `44` postings / `14` companies)
  - `D14` Adaptive Education, Creative Tooling & Content Provenance (`T15`, `T11` sub-cohort, `49` postings / `17` companies)
  - `D15` Precision Agriculture, Water Infrastructure & Earth Observation (`T13`, `T15` sub-cohort, `23` postings / `6` companies)
- **R1 (`data/cohort_manifest.json`, `data/crosswalk.json`)**: Reconciles all 3,341 postings, 389 companies, 15 themes, 10 tracks, and 50 packages across `D1`–`D15` with 45 under-explored role clusters (`3` per domain), 45 skill demand gaps (`3` per domain), 90 entities (`36` Wave 1 + `30` Wave 2 + `24` Wave 3), and 30 incumbents (`2` per domain).
- **R2 (`data/dossiers.json`)**: Complete 7-question layman and technical dossiers for all 90 entities (`6` per domain), including `q7_flagship_fit` concrete hooks, USASpending/DoD procurement receipts for `D11`, and `"what_this_does_not_show"` disclosures.
- **R3 (`data/patents.json`)**: 120 source-backed patent and explicit negative-evidence entries (`90` entities + `30` incumbents; `93` verified filings and `27` negative-evidence checks), backed by `data/cache/patent_search_snapshots.json` with zero `fetch_error` masking.
- **R4 (`data/literature.json`)**: 90 anchor papers (`6` per domain across `D1`–`D15`) mapped to the 7-question lens, commercialization status, unsolved bottlenecks, downstream `cluster_id`s, and downstream `patent_entry_id`s.
- **Synthesis (`data/synthesis.json`)**: 15 `domain_scores` and 30 ranked white-space opportunities (`ws-d1-01`..`ws-d15-02`) scored via a deterministic 0–100 rubric (`0.30` hiring demand + `0.30` patent white space + `0.25` literature bottleneck + `0.15` flagship readiness).
- **Longitudinal & Supply Chain (`data/longitudinal.json`)**: Multi-snapshot Wave 1 -> Wave 2 -> Wave 3 progression, 15 domain deltas, 30 opportunity rank deltas, and `T08`/`T04` compute supply-chain telemetry (`673` postings, `222` multi-cycle postings, 5 chokepoints, 3 regional footprints, patent jurisdiction mix).
- **R5 (`src/`, `dist/`)**: Zero-CDN Vite + React 18 + TypeScript SPA built on `@mehtama1234/signal-desk-ui` v0.5.0 with `#f3ede2` paper background, `#9a4a22` single rust accent per view, zero green hues, `>= 14px` text (including SVG), `>= 44px` tap targets, `<= 52px` single-line desktop topbar across all 8 views (including `White-Space Radar` and `Deltas / Supply`), live `Plain words <-> Technical codes` morphing, and GitHub Pages static build readiness (`public/.nojekyll` -> `dist/.nojekyll`).
- **Persistent State & CI (`STATE.json`, `GOAL.md`, `HANDOFF.md`, `README.md`, `.github/workflows/ci.yml`)**: Validated multi-wave state recording Wave 1, Wave 2, and Wave 3 completion across all 5 `wave_3_continuation_hooks` and automated Python + Playwright + GitHub Pages CI.

---

## Non-Negotiable Invariants

1. **Read-Only Reference Database**: `C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite` MUST only be opened via `sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)`. Pre- and post-run SHA-256 MUST equal `8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B`.
2. **100% Accounting Reconciliation**: Every theme (`T01`–`T15`), posting (`3,341`), company (`389`), track (`10`), and package (`50`) remains accounted for across the disjoint `D1`–`D15` primary partition with zero silent drops or double-counting.
3. **Strict Provenance & Negative-Evidence Honesty**: Every quantitative figure traces to a verified local dataset, public registry, or repository receipt. HTTP `4xx`/`5xx` or network timeouts never become `negative_evidence`.
4. **Signal Desk v0.5.0 Playbook Rules**: Warm archival paper (`#f3ede2` light / `#191614` dark), single rust accent (`#9a4a22` light / `#d9895b` dark), zero green anywhere, `>= 14px` text floor, `>= 44px` tap targets, zero inline `style=` in JSX, `<= 25` words per sentence and zero unexplained uppercase acronyms in plain prose, and zero banned marketing clichés.

---

## Completed Wave 3 Continuation Hooks (`STATE.json`)

- `w3-finance-risk-underwriting` (`D12`, `T15`/`T06`: 93 postings, 18 companies) — `completed`
- `w3-legal-regulatory-compliance` (`D13`, `T15`/`T02`: 44 postings, 14 companies) — `completed`
- `w3-education-interactive-media` (`D14`, `T15`/`T11`: 49 postings, 17 companies) — `completed`
- `w3-agriculture-water-earth-systems` (`D15`, `T13`/`T15`: 23 postings, 6 companies) — `completed`
- `w3-compute-supply-chain-longitudinal-deltas` (`T08`/`T04`: 673 supply-chain postings + Wave 1->2->3 deltas) — `completed`
