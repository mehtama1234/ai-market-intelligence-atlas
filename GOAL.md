# Goal — AI Market Intelligence Atlas (Wave 1–5 Complete)

## Mission

Build and maintain a source-backed, deterministic AI market intelligence corpus and Playbook Ink-and-Paper Signal Desk v0.5.0 Visual Atlas joining:

1. **Hiring Demand (`expansion.sqlite`, strictly read-only)**: 3,341 deduplicated AI job postings across 389 companies, 15 controlled themes (`T01`–`T15`), 10 portfolio tracks (`TR01`–`TR10`), and 50 zero-dependency packages.
2. **Startup Supply (`startups-landscape`, read-only)**: 670 startup `spec.json` profiles, 670 `VISION.md` files, 670 `CANVAS.md`/`canvas.json` canvases, 18 problem-type briefs, and 145 subtheme briefs across 24 themes.
3. **Intellectual Property & Academic Research**: Source-backed USPTO, EPO, WIPO, and Google Patents records (plus structured negative evidence when public searches yield zero filings) and OpenAlex, arXiv, Europe PMC, and peer-reviewed conference anchor literature.
4. **Role-Function Matrix (`data/role_matrix.json`)**: 12 canonical AI job families (`JF01`–`JF12`) × 20 domains (`D1`–`D20`) partitioning all 3,341 postings across 240 cells with skill gaps and flagship repo links.
5. **670/670 Startup Universe Index (`data/startup_universe.json`)**: Complete directory of all 670 `startups-landscape` companies (`140` Tier-A + `530` Tier-B; `137` linked `tier_a_dossier_id` FKs + `3` SQLite-overlapped Tier-A profiles + `530` normalized Tier-B profiles).
6. **Cross-Wave White-Space Synthesis (`data/synthesis.json`)**: Deterministic ranking across all 20 domains (`D1`–`D20`, 40 white-space opportunities) joining job demand, patent gaps, unsolved literature bottlenecks, and receipt-backed flagship readiness (`flagship_telemetry.json`).
7. **Longitudinal & Compute Supply-Chain Ledger (`data/longitudinal.json`)**: Wave 1 -> Wave 2 -> Wave 3 -> Wave 4 -> Wave 5 snapshot, domain, and opportunity rank deltas plus `T08`/`T04` cross-border compute supply-chain chokepoint and regional footprint tracking (`673` postings) alongside live ATS delta attribution (`data/ats_deltas.json`).
8. **Flagship Engineering Integration**: Grounded product fit across 31 verified sibling flagship repositories spanning Wave 1 (`trustplane-firewall`, `vericite-rag`, `inferlens-bench`, `dataforge-align`, `clinical-audit-workbench`, `atlas-mep`, `agentic-enterprise-platform`, `ai-platform-mesh`), Wave 2 (`sim2real-envelope`, `gauntlet-sim2real`, `ai-hardware-analysis`, `grid-forecast-dispatch`, `gridcompute-os`, `voltdispatch`, `auralis-voice-os`, `voice-turn-latency`, `silentgrid-c2`), Wave 3 (`semantic-trust-plane`, `agentic-commerce-os`, `gpuspv-credit`, `si-rmf-2-pac`, `fleetcarbon-dmrv`), and Wave 4 (`meridian`, `ai-for-sciences`, `neuro-foundation-platform`, `mech-trust-os`, `continual-rl-os`, `worldaction-os`, `llm-training-inference`, `inference-north-star`, `verifiable-rules-platform`).

---

## Wave 1–4 Definition of Done (`D1`–`D20`)

Wave 1 (`D1`–`D6`), Wave 2 (`D7`–`D11`), Wave 3 (`D12`–`D15`), and Wave 4 (`D16`–`D20`) form an exact disjoint partition of all 3,341 postings and 389 companies with zero double-counting:

- **Wave 1 (`D1`–`D6`, post-Wave-4 disjoint totals)**:
  - `D1` AI Security & Firewalls (`T06` excl. `D12`, `D18`, `D20`: `347` postings / `87` unique companies)
  - `D2` Grounded RAG & Knowledge (`T02` excl. `D13`, `D20`: `91` postings / `39` unique companies)
  - `D3` Inference & Serving (`T04` excl. `D19`: `276` postings / `71` unique companies)
  - `D4` Post-Training & Alignment (`T05`, `T01` excl. `D18`, `D20`: `154` postings / `61` unique companies)
  - `D5` Clinical & Regulated AI (`T10`, with `T09` moved to `D17`: `60` postings / `18` unique companies)
  - `D6` Multi-Agent Systems (`T03`, `T11`, `T15` excl. `D12`–`D14`, `D16`, `D18`, `D20`: `578` postings / `104` unique companies)
- **Wave 2 (`D7`–`D11`, post-Wave-4 disjoint totals)**:
  - `D7` Robotics, Humanoids & Sim-to-Real (`T07` excl. `World Labs` -> `D18`: `390` postings / `39` unique companies)
  - `D8` AI Hardware, Custom Silicon & Optical Fabrics (`T08` excl. `D19`: `260` postings / `27` unique companies)
  - `D9` Energy, Grid Dispatch & Industrial Automation (`T13` excl. `D15`: `129` postings / `41` unique companies)
  - `D10` Real-Time Voice & Multimodal Turn Control (`T12` excl. `D18`: `67` postings / `31` unique companies)
  - `D11` Aerospace, Contested Autonomy & Mission Assurance (`T14`: `32` postings / `10` unique companies)
- **Wave 3 (`D12`–`D15`, post-Wave-4 disjoint totals)**:
  - `D12` Financial Services, Risk Underwriting & Fraud Audit Trails (`T15`, `T06` sub-cohort: `93` postings / `18` unique companies)
  - `D13` Legal Workflows, E-Discovery & Regulatory Citation Provenance (`T15`, `T02` sub-cohort: `44` postings / `14` unique companies)
  - `D14` Adaptive Education, Creative Tooling & Content Provenance (`T15`, `T11` sub-cohort excl. `World Labs`: `47` postings / `16` unique companies)
  - `D15` Precision Agriculture, Water Infrastructure & Earth Observation (`T13`, `T15` sub-cohort: `23` postings / `6` unique companies)
- **Wave 4 (`D16`–`D20`, disjoint breakouts)**:
  - `D16` Autonomous Coding Agents, DevTools & Formal Verification (`T03`, `T11`, `T15` sub-cohort: `63` postings / `16` unique companies)
  - `D17` Biotech, Drug Discovery, Genomics & Wet-Lab AI (`T09` full breakout: `107` postings / `21` unique companies)
  - `D18` Frontier Pre-Training, World Models & Mechanistic Interpretability (`T05`/`T01`/`T06`/`T11`/`T12`/`T15` + `World Labs` + `d18-goodfire` addendum: `73` postings / `23` unique companies)
  - `D19` GPU Kernels, Compilers & Distributed Training Systems (`T04`/`T08` kernel/compiler/comms split: `136` postings / `32` unique companies)
  - `D20` Forward-Deployed AI, AI Product/GTM & Governance/Trust-Safety Ops (non-core-SWE customer/GTM/policy roles: `371` postings / `120` unique companies)
- **R1 (`data/cohort_manifest.json`, `data/crosswalk.json`, `data/domains.json`)**: Reconciles all 3,341 postings, 389 companies, 15 themes, 10 tracks, and 50 packages across `D1`–`D20` with 60 under-explored role clusters (`3` per domain), 60 skill demand gaps (`3` per domain), 140 entities (`36` W1 + `30` W2 + `24` W3 + `30` W4 + `20` W5), and 40 incumbents (`2` per domain).
- **R2 (`data/dossiers.json`)**: Complete 7-question layman and technical dossiers for all 140 entities (`7` per domain), including `d18-goodfire` (`external_startup`), 20 Wave 5 promoted Tier-B startups, `q7_flagship_fit` concrete hooks, and `"what_this_does_not_show"` disclosures.
- **R3 Patent Ledger (`data/patents.json`)**: 180 source-backed patent and explicit negative-evidence entries (`140` entities + `40` incumbents; `135` verified filings and `45` negative-evidence checks), re-verified live and backed by `data/cache/patent_search_snapshots.json` with zero `fetch_error` masking.
- **R4 Literature (`data/literature.json`)**: 120 anchor papers (`6` per domain across `D1`–`D20`) mapped to the 7-question lens, OpenAlex citation velocity (`citations_per_year`), paper-to-product translation lag (`translation_lag_years`), `commercialization_transition` notes, unsolved bottlenecks, downstream `cluster_id`s, and downstream `patent_entry_id`s.
- **R3 Role-Function Matrix (`data/role_matrix.json`)**: 12 job families × 20 domains (`240` cells) summing strictly to `3,341` postings and matching `crosswalk.json` domain totals.
- **R4 Startup Universe (`data/startup_universe.json`)**: 670/670 `startups-landscape` startups (`140` Tier-A + `530` Tier-B) across 24 themes and 18 problem types, with normalized plain summaries.
- **Wave 5 Live Telemetry (`data/ats_deltas.json`, `data/flagship_telemetry.json`)**: Live ATS delta attribution (`346` public boards, `343` succeeded, `39` custom portals skipped, `21,328` live postings, `+18,572` net delta over `2,756` polled baseline postings) and verified local sibling repository receipts across all `31` flagship repos and `3` ecosystem hubs (`88` CI workflows).
- **Synthesis (`data/synthesis.json`)**: 20 `domain_scores` and 40 ranked white-space opportunities (`ws-d1-01`..`ws-d20-02`) scored via the deterministic 0–100 rubric (`0.30` hiring demand + `0.30` patent white space + `0.25` literature bottleneck + `0.15` receipt-backed flagship readiness).
- **Longitudinal & Supply Chain (`data/longitudinal.json`)**: Multi-snapshot Wave 1 -> Wave 2 -> Wave 3 -> Wave 4 -> Wave 5 progression, 20 domain deltas (preserving `3,341` `postings_w5` alongside live ATS deltas), 40 opportunity rank deltas, and `T08`/`T04` compute supply-chain telemetry (`673` postings, `222` multi-cycle postings, 5 chokepoints, 3 regional footprints, patent jurisdiction mix summing to `135` verified filings).
- **R5 (`src/`, `dist/`)**: Zero-CDN Vite + React 18 + TypeScript SPA built on `@mehtama1234/signal-desk-ui` v0.5.0 with `#f3ede2` paper background, `#9a4a22` single rust accent per view, zero green hues, `>= 14px` text (including SVG), `>= 44px` tap targets, `<= 52px` single-line desktop topbar across all 10 views (`Overview`, `Domains`, `Jobs`, `Matrix`, `Startups`, `Dossiers`, `Patents`, `Papers`, `Radar`, `Deltas`), live `Plain words <-> Technical codes` morphing, and GitHub Pages static build readiness (`public/.nojekyll` -> `dist/.nojekyll`).
- **Persistent State & CI (`STATE.json`, `GOAL.md`, `HANDOFF.md`, `README.md`, `.github/workflows/ci.yml`)**: Validated multi-wave state recording Wave 1–5 completion (`wave_5_continuation_hooks` completed) and automated Python + Playwright + GitHub Pages CI.

---

## Non-Negotiable Invariants

1. **Read-Only Reference Database**: `C:\Users\mehta\.gemini\antigravity\scratch\ai-engineering-portfolio\data\canonical\expansion.sqlite` MUST only be opened via `sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)`. Pre- and post-run SHA-256 MUST equal `8A7F48965217673224AEAE78CCDD8FCE76746F4A915D877748116C3655BC095B`.
2. **100% Accounting Reconciliation**: Every theme (`T01`–`T15`), posting (`3,341`), company (`389`), track (`10`), and package (`50`) remains accounted for across the disjoint `D1`–`D20` primary partition and `12 × 20` Role-Function Matrix with zero silent drops or double-counting.
3. **Strict Provenance & Negative-Evidence Honesty**: Every quantitative figure traces to a verified local dataset, public registry, or repository receipt. HTTP `4xx`/`5xx` or network timeouts never become `negative_evidence`.
4. **Signal Desk v0.5.0 Playbook Rules**: Warm archival paper (`#f3ede2` light / `#191614` dark), single rust accent (`#9a4a22` light / `#d9895b` dark), zero green anywhere, `>= 14px` text floor, `>= 44px` tap targets, zero inline `style=` in JSX, `<= 25` words per sentence and zero unexplained uppercase acronyms in plain prose, and zero banned marketing clichés.

---

## Completed Wave 4 & Wave 5 Hooks (`STATE.json`)

- **Wave 4 (`completed`)**:
  - `w4-coding-agents-devtools` (`D16`, `T03`/`T11`/`T15`: 63 postings, 16 companies) — `completed`
  - `w4-biotech-wetlab-ai` (`D17`, `T09`: 107 postings, 21 companies) — `completed`
  - `w4-frontier-world-interpretability` (`D18`, `T05`/`T01`/`T06`/`T11`/`T12`/`T15`: 73 postings, 23 companies) — `completed`
  - `w4-gpu-kernels-compilers` (`D19`, `T04`/`T08`: 136 postings, 32 companies + Wave 1->4 deltas) — `completed`
  - `w4-forward-deployed-gtm-governance` (`D20`, non-core-SWE roles: 371 postings, 120 companies + `12 × 20` Matrix + `670/670` Universe) — `completed`
- **Wave 5 (`completed`)**:
  - `w5-live-ats-delta-refresh` (`data/ats_deltas.json`: 346 boards, 343 succeeded, +18,572 live net delta) — `completed`
  - `w5-patent-registry-live-sync` (`data/patents.json`: 180 entries re-verified, zero `fetch_error`) — `completed`
  - `w5-openalex-citation-velocity` (`data/literature.json`: 120 papers with `citations_per_year` & `translation_lag_years`) — `completed`
  - `w5-startup-telemetry-ingestion` (`data/dossiers.json`: 140 dossiers, `data/startup_universe.json`: 140 Tier-A / 530 Tier-B = 670/670) — `completed`
  - `w5-flagship-ci-benchmarks` (`data/flagship_telemetry.json`, `data/synthesis.json`, `data/longitudinal.json` Wave 1–5) — `completed`
