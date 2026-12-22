import crosswalkRaw from '../data/crosswalk.json';
import domainsRaw from '../data/domains.json';
import dossiersRaw from '../data/dossiers.json';
import patentsRaw from '../data/patents.json';
import literatureRaw from '../data/literature.json';
import roleMatrixRaw from '../data/role_matrix.json';
import startupUniverseRaw from '../data/startup_universe.json';
import synthesisRaw from '../data/synthesis.json';
import longitudinalRaw from '../data/longitudinal.json';
import atsDeltasRaw from '../data/ats_deltas.json';
import flagshipTelemetryRaw from '../data/flagship_telemetry.json';
import cohortManifestRaw from '../data/cohort_manifest.json';
import patentSnapshotsRaw from '../data/cache/patent_search_snapshots.json';
import stateRaw from '../STATE.json';
import type {
  AtsDeltasData,
  CohortManifestData,
  CrosswalkData,
  DomainId,
  DomainsCatalogData,
  DomainSpecMeta,
  DossiersData,
  EvidenceTag,
  FlagshipTelemetryData,
  LiteratureData,
  LongitudinalData,
  PatentsData,
  PatentSearchSnapshotsData,
  RoleMatrixData,
  SignalDeskStatusKind,
  StartupUniverseData,
  StateData,
  SynthesisData,
} from './types';

export const crosswalk = crosswalkRaw as unknown as CrosswalkData;
export const domainsCatalog = domainsRaw as unknown as DomainsCatalogData;
export const dossiers = dossiersRaw as unknown as DossiersData;
export const patents = patentsRaw as unknown as PatentsData;
export const literature = literatureRaw as unknown as LiteratureData;
export const roleMatrix = roleMatrixRaw as unknown as RoleMatrixData;
export const startupUniverse = startupUniverseRaw as unknown as StartupUniverseData;
export const synthesis = synthesisRaw as unknown as SynthesisData;
export const longitudinal = longitudinalRaw as unknown as LongitudinalData;
export const atsDeltas = atsDeltasRaw as unknown as AtsDeltasData;
export const flagshipTelemetry = flagshipTelemetryRaw as unknown as FlagshipTelemetryData;
export const cohortManifest = cohortManifestRaw as unknown as CohortManifestData;
export const patentSnapshots = patentSnapshotsRaw as unknown as PatentSearchSnapshotsData;
export const atlasState = stateRaw as unknown as StateData;

export const WAVE5_ENTITY_IDS = new Set<string>(
  (cohortManifest.wave5_entities ?? []).map((e) => e.entity_id)
);

export function shortHash(value: string | null | undefined, length = 8): string {
  if (!value) return 'workspace-only';
  return value.slice(0, length);
}

export const DOMAIN_ORDER: DomainId[] = [
  'D1',
  'D2',
  'D3',
  'D4',
  'D5',
  'D6',
  'D7',
  'D8',
  'D9',
  'D10',
  'D11',
  'D12',
  'D13',
  'D14',
  'D15',
  'D16',
  'D17',
  'D18',
  'D19',
  'D20',
];

export const DOMAIN_SPECS: Record<DomainId, DomainSpecMeta> = {
  D1: {
    domainId: 'D1',
    wave: 'wave-1',
    plainTitle: 'Safety Door & Guardrails',
    techTitle: 'AI Security & Firewalls',
    meshHopLabelPlain: 'Station 1 · Front Door Check',
    meshHopLabelTech: 'Hop 1 · trustplane-firewall',
    flagshipSummaryPlain:
      'TrustPlane Firewall inspects every message before it reaches a model. It strips hidden characters, masks personal details, and checks tool permissions.',
    flagshipSummaryTech:
      'TrustPlane Firewall: OpenAI-compatible reverse proxy (POST /v1/chat/completions, POST /v1/mcp/authorize) with NFKC/homoglyph/Base64 decoding, Luhn PII vault (<TP_EMAIL_1>), HMAC-SHA256 MCP policy firewall, and SHA-256 hash-chained SQLite audit log.',
    verifiedMetricPlain: '41 of 42 attack tests stopped · 0 false blocks on clean notes',
    verifiedMetricTech: '41/42 blocked · ASR 100% -> 2.38% · FPR 0.00% · p50 47.09 ms',
    integrationHook: 'POST /v1/chat/completions & POST /v1/mcp/authorize',
    humanBoundaryNote:
      'Automated filters catch known tricks and private IDs, not every novel social-engineering plot or legal privacy ruling.',
  },
  D2: {
    domainId: 'D2',
    wave: 'wave-1',
    plainTitle: 'Source-Checked Answers',
    techTitle: 'Grounded RAG & Knowledge',
    meshHopLabelPlain: 'Station 3 · Source Proof Check',
    meshHopLabelTech: 'Hop 3 · vericite-rag',
    flagshipSummaryPlain:
      'VeriCite RAG splits documents cleanly, searches by meaning and exact words, and checks every sentence against the source before answering.',
    flagshipSummaryTech:
      'VeriCite RAG: Heading-aware chunker (source[start:end] == chunk.text + SHA-256), SQLite FTS5 BM25 + 256-dim signed-hashing/SVD hybrid index + RRF (k=60), and sentence-level CitationVerifier with sub-span offsets and threshold abstention.',
    verifiedMetricPlain: '95% exact source match · 100% honest refusal when facts are missing',
    verifiedMetricTech:
      'Recall@5 0.9722 · MRR 1.0000 · nDCG@5 0.9785 · Citation Precision 0.9537 · Abstention Accuracy 1.0000',
    integrationHook: 'CitationVerifier & SQLite FTS5 + RRF (k=60) hybrid retriever',
    humanBoundaryNote:
      'Citation matching checks whether text appears in the library, not whether the original library file is accurate.',
  },
  D3: {
    domainId: 'D3',
    wave: 'wave-1',
    plainTitle: 'Speed & Reliability Router',
    techTitle: 'Inference & Serving',
    meshHopLabelPlain: 'Station 2 · Traffic Router',
    meshHopLabelTech: 'Hop 2 · inferlens-bench',
    flagshipSummaryPlain:
      'InferLens Bench watches server speed and switches traffic to a healthy backup server if the main one fails or slows down.',
    flagshipSummaryTech:
      'InferLens Bench: EWMA latency-aware router (fast/balanced/quality tiers, 3-state circuit breaker closed/open/half_open, token-bucket rate limiter, 429/5xx failover), async SSE TTFT/ITL profiler, and KV-cache GPU roofline planner.',
    verifiedMetricPlain: '10 of 10 requests served · 0 dropped when primary server failed',
    verifiedMetricTech:
      '10/10 served · 0 dropped on simulated HTTP 503 outage · MHA/GQA/MQA/MLA + FP16/FP8/INT4 KV roofline',
    integrationHook: 'EWMA multi-upstream router + 3-state circuit breaker failover',
    humanBoundaryNote:
      'Failover keeps answers flowing during a single server fault, not during a full region network outage.',
  },
  D4: {
    domainId: 'D4',
    wave: 'wave-1',
    plainTitle: 'Training Data Hygiene & Tuning',
    techTitle: 'Post-Training & Alignment',
    meshHopLabelPlain: 'Station 5 · Clean Learning Loop',
    meshHopLabelTech: 'Hop 5 · dataforge-align',
    flagshipSummaryPlain:
      'DataForge Align removes duplicate examples, checks for test-set leaks, and audits tuning runs so corrections improve future answers cleanly.',
    flagshipSummaryTech:
      'DataForge Align: SHA-256 + banded MinHash/LSH dedup, 8/13-gram & fuzzy Jaccard contamination audit, Bradley-Terry DPO beta sweep (cpu_preference_smoke), QLoRA/LoRA configs (Qwen2.5-7B, Llama-3.1-8B), and hash-chained ablation_ledger.json.',
    verifiedMetricPlain: 'Win rate lifted from 81% to 100% on small tuning check',
    verifiedMetricTech:
      'cpu_preference_smoke holdout win-rate 81.25% -> 100.0% at beta=0.50 (KL 0.4701) · hash-chained ablation_ledger.json',
    integrationHook: 'MinHash/LSH dedup + contamination audit + ablation_ledger.json',
    humanBoundaryNote:
      'Small preference-tuning checks verify data hygiene on a CPU, not full frontier-scale model training.',
  },
  D5: {
    domainId: 'D5',
    wave: 'wave-1',
    plainTitle: 'Medical Safety & Human Sign-Off',
    techTitle: 'Clinical & Regulated AI',
    meshHopLabelPlain: 'Station 4 · Clinical Review Vault',
    meshHopLabelTech: 'Hop 4 · clinical-audit-workbench',
    flagshipSummaryPlain:
      'Clinical Audit Workbench hides patient identifiers, holds urgent cases for doctors, and locks every record in an unchangeable audit vault.',
    flagshipSummaryTech:
      'Clinical Audit Workbench: HIPAA Safe Harbor (45 CFR 164.514(b)(2)) PHI scrubber across 8 categories + 17 restricted 3-digit ZIPs, calibrated triage (LOW >= 0.75, MODERATE >= 0.85, HIGH escalation, autonomous_order_finalized=False), 21 CFR Part 11 HITL e-signatures, immutable SQLite + Merkle vault.',
    verifiedMetricPlain: '0 private patient leaks · 0 auto-finalized medical orders',
    verifiedMetricTech:
      '0 raw PHI leaks · autonomous_order_finalized=False · BEFORE UPDATE/DELETE SQLite trigger + Merkle-root ZIP export',
    integrationHook: 'HIPAA Safe Harbor scrubber + 21 CFR Part 11 HITL Merkle vault',
    humanBoundaryNote:
      'Software triage routing assists review queues and never replaces a licensed clinician or hospital safety board.',
  },
  D6: {
    domainId: 'D6',
    wave: 'wave-1',
    plainTitle: 'Multi-Step Work & Control Plane',
    techTitle: 'Multi-Agent Systems',
    meshHopLabelPlain: 'Control Plane · Multi-Step Oversight',
    meshHopLabelTech: 'Control Plane · AtlasMEP + Agentic Enterprise + AI Platform Mesh',
    flagshipSummaryPlain:
      'AtlasMEP, Agentic Enterprise Platform, and AI Platform Mesh coordinate multi-step tools under strict budgets, versioned rules, and human sign-off.',
    flagshipSummaryTech:
      'AtlasMEP (4,268 -> 0 hard clashes in 6 iterations, 8/8 code gates, 0 of 5 PE seals) + Agentic Enterprise Platform (L0_SHADOW/L1_ASSIST/L2_GUARDED_AUTO, Postgres 17 RLS, AutonomyController kill switch) + AI Platform Mesh (W3C traceparent, 24/24 release gate, replay_runs, FinOps caps).',
    verifiedMetricPlain: '4,268 building clashes cut to 0 · 24 of 24 release probes passed · 0 of 5 engineer seals signed',
    verifiedMetricTech:
      'AtlasMEP 4,268 -> 0 clashes (6 iters, 8/8 code gates, 0/5 PE seals) · AI Platform Mesh PASS_RELEASE 24/24 · L0/L1/L2 tiers',
    integrationHook: 'W3C traceparent 6-hop mesh + L0/L1/L2 AutonomyController + policy_versions',
    humanBoundaryNote:
      'Automated clash and workflow checks prepare clean drafts; licensed engineers and executives still hold final sign-off.',
  },
  D7: {
    domainId: 'D7',
    wave: 'wave-2',
    plainTitle: 'Physical Robots & Safety Limits',
    techTitle: 'Robotics, Humanoids & Sim-to-Real',
    meshHopLabelPlain: 'Station 7 · Robot Safety Envelope',
    meshHopLabelTech: 'W2-D7 · sim2real-envelope + gauntlet-sim2real',
    flagshipSummaryPlain:
      'Sim2Real Envelope and Gauntlet Sim2Real stress-test robot control rules in simulation, flag unsafe joint forces, and log every pass before factory deployment.',
    flagshipSummaryTech:
      'Sim2Real Envelope (fit_mahalanobis_detector, build_failure_boundary_grid across friction/mass/latency_ms) + Gauntlet Sim2Real (evaluate_gauntlet T4 perturbation pass >= 95%, human_zone_m >= 1.0m, peak_torque_nm <= 45 Nm, ISO 10218 hold) + AtlasMEP facility geometry.',
    verifiedMetricPlain: '95%+ stress-test pass target · 45 Nm peak torque safety hold',
    verifiedMetricTech:
      'T4 perturbation pass >= 95% · human_zone >= 1.0m · peak_torque <= 45 Nm · Mahalanobis DR shift envelope',
    integrationHook: 'sim2real-envelope CLI & gauntlet_sim2real.evaluate_gauntlet() ISO 10218 hold',
    humanBoundaryNote:
      'Simulation gauntlets catch shift and torque violations before hardware tests, not physical factory commissioning or on-site safety sign-off.',
  },
  D8: {
    domainId: 'D8',
    wave: 'wave-2',
    plainTitle: 'Custom Chips & Light Links',
    techTitle: 'AI Hardware, Custom Silicon & Optical Fabrics',
    meshHopLabelPlain: 'Station 8 · Chip Speed & Heat Check',
    meshHopLabelTech: 'W2-D8 · ai-hardware-analysis + accel-roofline-calc',
    flagshipSummaryPlain:
      'AI Hardware Analysis models chip memory ceilings, heat limits, and multi-chiplet links so teams compare custom accelerators before buying racks.',
    flagshipSummaryTech:
      'AI Hardware Analysis (s2s_api POST /v1/profiler/analyze, /v1/spice-pvt 27-corner check, /v1/platform/readiness-gate with eligible_for_measured=false pre-tapeout boundary) + accel-roofline-calc + edge-thermal-budget RCThermalNetwork.',
    verifiedMetricPlain: '27 analog operating corners checked · Pre-tapeout estimates marked clearly',
    verifiedMetricTech:
      '27-corner SPICE PVT + HBM/SRAM roofline + 4-to-256 chiplet scale-out · pre-tapeout eligible_for_measured=false',
    integrationHook: 's2s_api /v1/profiler/analyze, /v1/spice-pvt & accel-roofline-calc',
    humanBoundaryNote:
      'Roofline and thermal models estimate capacity and heat budgets; they do not replace foundry silicon tapeout or physical lab qualification.',
  },
  D9: {
    domainId: 'D9',
    wave: 'wave-2',
    plainTitle: 'Power Grids & Factory Control',
    techTitle: 'Energy, Grid Dispatch & Industrial Automation',
    meshHopLabelPlain: 'Station 9 · Grid & Battery Dispatch',
    meshHopLabelTech: 'W2-D9 · grid-forecast-dispatch + gridcompute-os',
    flagshipSummaryPlain:
      'Grid Forecast Dispatch, GridCompute OS, and VoltDispatch turn weather-aware power forecasts into safe battery and factory load schedules with signed carbon logs.',
    flagshipSummaryTech:
      'Grid Forecast Dispatch (RecedingHorizonScheduler + CycleDegradationModel P10/P50/P90) + GridCompute OS (orchestrate_aidc_flex 60s SLA + FERC 2222 CSV) + VoltDispatch (yard_coupling_ready gladhand gate + Scope 3 CO2/LCFS ledger).',
    verifiedMetricPlain: '60-second power shift check · Signed battery wear & carbon log',
    verifiedMetricTech:
      'P10/P50/P90 BESS receding-horizon dispatch · 60s flex SLA + FERC 2222 CSV · Scope 3 CO2/LCFS audit ledger',
    integrationHook: 'RecedingHorizonScheduler, POST /api/v1/flex & POST /api/v1/dispatch',
    humanBoundaryNote:
      'Dispatch planners optimize simulated schedules and carbon logs; utility interconnection approvals and electrical permits stay with grid operators.',
  },
  D10: {
    domainId: 'D10',
    wave: 'wave-2',
    plainTitle: 'Live Voice & Turn Timing',
    techTitle: 'Real-Time Voice & Multimodal Turn Control',
    meshHopLabelPlain: 'Station 10 · Live Voice Turn Timing',
    meshHopLabelTech: 'W2-D10 · auralis-voice-os + voice-turn-latency',
    flagshipSummaryPlain:
      'Auralis Voice OS and Voice Turn Latency measure live speech turnaround delays, handle speaker interruptions cleanly, and record voice consent before synthesis.',
    flagshipSummaryTech:
      'Auralis Voice OS (FullDuplexLiveRelay, ConsentGrantCreate local synthesis provenance, 9 Zero-GPU speech labs) + Voice Turn Latency (EoS-to-FAB p95 jitter attribution across streaming ASR, LLM TTFT, TTS, and <=200ms VAD barge-in).',
    verifiedMetricPlain: 'Under-200ms interruption cutoff · 9 zero-chip speech checks',
    verifiedMetricTech:
      'VAD barge-in <= 200ms · sub-800ms call-turn SLA · 9 Zero-GPU speech labs + ConsentGrant provenance ledger',
    integrationHook: 'FullDuplexLiveRelay, ConsentGrantCreate & voice-turn-latency jitter CLI',
    humanBoundaryNote:
      'Turn simulators track streaming timing and consent records; they do not measure live cellular carrier drops or private user voice quality ratings.',
  },
  D11: {
    domainId: 'D11',
    wave: 'wave-2',
    plainTitle: 'Defense Autonomy & Flight Checks',
    techTitle: 'Aerospace, Contested Autonomy & Mission Assurance',
    meshHopLabelPlain: 'Station 11 · Blackout Autonomy Checks',
    meshHopLabelTech: 'W2-D11 · silentgrid-c2 + policy rollback',
    flagshipSummaryPlain:
      'SilentGrid C2 checks power and signal limits during radio blackouts and requires explicit human watch-officer sign-off before autonomous steps run.',
    flagshipSummaryTech:
      'SilentGrid C2 (evaluate_silentgrid DDIL power/signature budgets, 55 kW reserve floor & Watch Officer sign-off ledger) + Agentic Enterprise Platform (AutonomyController kill switch, external_writes=0) + AI Platform Mesh (3-role circular signoff rollback).',
    verifiedMetricPlain: 'Zero unapproved external writes · Watch-officer sign-off required',
    verifiedMetricTech:
      'DDIL 55 kW surge reserve floor · external_writes=0 kill switch · 3-role circular signoff + /v1/mesh/policy/rollback',
    integrationHook: 'evaluate_silentgrid() DDIL budget + AutonomyController kill switch',
    humanBoundaryNote:
      'Software policy and budget checks assist human watch officers; they never replace operational command authority or flight certification.',
  },
  D12: {
    domainId: 'D12',
    wave: 'wave-3',
    plainTitle: 'Finance Risk & Fraud Audits',
    techTitle: 'Financial Services, Risk Underwriting & Fraud Audit Trails',
    meshHopLabelPlain: 'Station 12 · Finance & Fraud Audits',
    meshHopLabelTech: 'W3-D12 · semantic-trust-plane + gpuspv-credit + agentic-commerce-os',
    flagshipSummaryPlain:
      'Semantic Trust Plane, Agentic Commerce OS, and GPU-SPV Credit check loan rules, sign spending limits, and record every payment check.',
    flagshipSummaryTech:
      'Semantic Trust Plane (OKF-Exchange v1 proof packets) + Agentic Commerce OS (Ed25519 AP2 mandate ledger + FX/HS-code compliance) + GPU-SPV Credit (covenant underwriting with physical_execution_authorized=false).',
    verifiedMetricPlain: 'Signed spending limits · Tamper-proof loan and fraud logs',
    verifiedMetricTech:
      'Ed25519 AP2 mandate ledger · SEC/FINRA covenant audit trails · physical_execution_authorized=false',
    integrationHook: 'Ed25519 AP2 mandate ledger + OKF-Exchange v1 proof packets',
    humanBoundaryNote:
      'Audit logs and underwriting checks support human finance officers; credit approvals and regulatory filings stay with licensed institutions.',
  },
  D13: {
    domainId: 'D13',
    wave: 'wave-3',
    plainTitle: 'Legal Contracts & Rule Proof',
    techTitle: 'Legal Workflows, E-Discovery & Regulatory Citation Provenance',
    meshHopLabelPlain: 'Station 13 · Legal Quote Checks',
    meshHopLabelTech: 'W3-D13 · vericite-rag + semantic-trust-plane + si-rmf-2-pac',
    flagshipSummaryPlain:
      'VeriCite RAG, Semantic Trust Plane, and Si-RMF-2 PAC verify exact contract quotes, track rule checks, and seal audit bundles.',
    flagshipSummaryTech:
      'VeriCite RAG (sub-span CitationVerifier + abstention gates) + Semantic Trust Plane (compliance_engine.py certification) + Si-RMF-2 PAC (Aegis-2400 NIST SP 2400-101 52 auto / 20 human controls + SQLite ZIP).',
    verifiedMetricPlain: 'Exact contract quote checks · 72 security and rule controls tracked',
    verifiedMetricTech:
      'Sub-span citation offsets + NIST SP 2400-101 (52 auto / 20 human controls) + tamper-evident SQLite ZIP',
    integrationHook: 'CitationVerifier sub-span grounding + Aegis-2400 SQLite audit bundle',
    humanBoundaryNote:
      'Software checks verify quoted clauses and control logs; they do not offer legal advice or replace licensed attorneys.',
  },
  D14: {
    domainId: 'D14',
    wave: 'wave-3',
    plainTitle: 'Learning Tools & Media Proof',
    techTitle: 'Adaptive Education, Creative Tooling & Content Provenance',
    meshHopLabelPlain: 'Station 14 · Learning & Media Proof',
    meshHopLabelTech: 'W3-D14 · auralis-voice-os + voice-turn-latency + vericite-rag',
    flagshipSummaryPlain:
      'Auralis Voice OS, Voice Turn Latency, and VeriCite RAG record voice consent, ground tutoring answers in textbooks, and audit test scoring.',
    flagshipSummaryTech:
      'Auralis Voice OS (ConsentGrantCreate synthetic voice provenance) + Voice Turn Latency (EoS-to-FAB jitter bounds) + VeriCite RAG (textbook sub-span grounding) + DataForge Align (psychometric fairness audit).',
    verifiedMetricPlain: 'Signed speaker consent · Textbook-grounded tutoring checks',
    verifiedMetricTech:
      'ConsentGrantCreate voice provenance · C2PA content tags · textbook sub-span grounding + fairness audit',
    integrationHook: 'ConsentGrantCreate provenance + textbook CitationVerifier + fairness ledger',
    humanBoundaryNote:
      'Consent logs and textbook checks support teachers and creators; grading decisions and copyright ownership require human review.',
  },
  D15: {
    domainId: 'D15',
    wave: 'wave-3',
    plainTitle: 'Farms, Water & Earth Sensors',
    techTitle: 'Precision Agriculture, Water Infrastructure & Earth Observation',
    meshHopLabelPlain: 'Station 15 · Farm & Water Telemetry',
    meshHopLabelTech: 'W3-D15 · fleetcarbon-dmrv + gauntlet-sim2real + sim2real-envelope',
    flagshipSummaryPlain:
      'FleetCarbon dMRV, Gauntlet Sim2Real, and Grid Forecast Dispatch track field water and carbon logs and stop farm robots when sensors fail.',
    flagshipSummaryTech:
      'FleetCarbon dMRV (CARB LCFS / anti-double-counting field telemetry ledger) + Gauntlet Sim2Real & Sim2Real Envelope (sensor-fault abort provenance) + Grid Forecast Dispatch (weather-driven water/energy schedules).',
    verifiedMetricPlain: 'Anti-double-counting field logs · Safe stops on muddy sensors',
    verifiedMetricTech:
      'CARB LCFS dMRV anti-double-counting ledger + field-robot T4 fault-abort envelope',
    integrationHook: 'FleetCarbon dMRV telemetry ledger + gauntlet_sim2real sensor-fault abort',
    humanBoundaryNote:
      'Field telemetry and simulation checks assist agronomists and operators; water rights and physical field safety remain on-site duties.',
  },
  D16: {
    domainId: 'D16',
    wave: 'wave-4',
    plainTitle: 'Coding Agents & Proof Checks',
    techTitle: 'Autonomous Coding Agents, DevTools & Formal Verification',
    meshHopLabelPlain: 'Station 16 · Coding & Proof Gate',
    meshHopLabelTech: 'W4-D16 · meridian + ai-platform-mesh + agentic-enterprise-platform',
    flagshipSummaryPlain:
      'Meridian, AI Platform Mesh, and Agentic Enterprise Platform isolate coding agents inside tested sandboxes, enforce proof checks, and require review before merging.',
    flagshipSummaryTech:
      'Meridian (sandboxed patch-verification & Lean/SMT proof harness) + AI Platform Mesh (W3C traceparent release gate) + Agentic Enterprise Platform (L0/L1/L2 pull-request merge controls).',
    verifiedMetricPlain: 'Isolated patch sandboxes · Automated test and proof gates before merge',
    verifiedMetricTech:
      'Meridian sandboxed PR verification + deterministic eval-gate + L0/L1/L2 merge policy',
    integrationHook: 'Meridian PR verification harness + AI Platform Mesh release gate',
    humanBoundaryNote:
      'Sandboxes and proof checks verify automated edits against test suites; repository owners still approve production merges and security releases.',
  },
  D17: {
    domainId: 'D17',
    wave: 'wave-4',
    plainTitle: 'Biotech & Automated Lab AI',
    techTitle: 'Biotech, Drug Discovery, Genomics & Wet-Lab AI',
    meshHopLabelPlain: 'Station 17 · Wet-Lab & Assay Loop',
    meshHopLabelTech: 'W4-D17 · ai-for-sciences + neuro-foundation-platform',
    flagshipSummaryPlain:
      'AI for Sciences and NeuroFlow Platform record wet-lab protocol runs, track assay measurements, and flag safety limits before compounds move forward.',
    flagshipSummaryTech:
      'AI for Sciences / SDL-OS (closed-loop wet-lab protocol scheduler + assay provenance ledger) + NeuroFlow Platform (multi-omics & neural assay reproducible pipeline + QC abstention gates).',
    verifiedMetricPlain: 'Signed assay receipts · Lab protocol safety limits checked before runs',
    verifiedMetricTech:
      'SDL-OS assay provenance ledger + NeuroFlow multi-omics QC gates + wet-lab biosafety holds',
    integrationHook: 'SDL-OS assay ledger + NeuroFlow reproducible multi-omics pipeline',
    humanBoundaryNote:
      'Lab software logs experimental runs and assay checks; wet-lab biologists, biosafety officers, and regulators govern physical testing and clinical trials.',
  },
  D18: {
    domainId: 'D18',
    wave: 'wave-4',
    plainTitle: 'Frontier Models & Glass-Box Checks',
    techTitle: 'Frontier Pre-Training, World Models & Mechanistic Interpretability',
    meshHopLabelPlain: 'Station 18 · Glass-Box Model Checks',
    meshHopLabelTech: 'W4-D18 · mech-trust-os + continual-rl-os + worldaction-os',
    flagshipSummaryPlain:
      'MechTrust OS, ContinualRL OS, and WorldAction OS inspect internal model concepts, test world-model rollouts, and catch hidden shortcuts before release.',
    flagshipSummaryTech:
      'MechTrust OS (sparse autoencoder concept probes & activation steering audit) + ContinualRL OS (non-forgetting policy checkpoints) + WorldAction OS (spatial rollout consistency & physics grounding checks).',
    verifiedMetricPlain: 'Internal concept probes · Spatial rollout checks on world models',
    verifiedMetricTech:
      'SAE feature-audit probes + ContinualRL OS stability gates + WorldAction OS spatial consistency checks',
    integrationHook: 'MechTrust OS SAE probe pipeline + WorldAction OS rollout verifier',
    humanBoundaryNote:
      'Interpretability probes surface internal feature activations; they do not prove full safety across every unseen prompt or physical environment.',
  },
  D19: {
    domainId: 'D19',
    wave: 'wave-4',
    plainTitle: 'Chip Kernels & Cluster Training',
    techTitle: 'GPU Kernels, Compilers & Distributed Training Systems',
    meshHopLabelPlain: 'Station 19 · Chip Kernel & Cluster Tuning',
    meshHopLabelTech: 'W4-D19 · llm-training-inference + inference-north-star + inferlens-bench',
    flagshipSummaryPlain:
      'LLM Training & Inference, Inference North Star, and InferLens Bench measure GPU kernel speed, compiler memory layouts, and multi-chip cluster links.',
    flagshipSummaryTech:
      'LLM Training & Inference (Triton/CUDA fused kernel profiler & NCCL/RDMA collective planner) + Inference North Star (MLIR/XLA lowering benchmarks) + InferLens Bench (KV-cache & roofline utilization telemetry).',
    verifiedMetricPlain: 'Kernel roofline checks · Multi-chip cluster communication profiles',
    verifiedMetricTech:
      'Triton/CUDA kernel occupancy + NCCL/RDMA all-reduce telemetry + HBM bandwidth roofline',
    integrationHook: 'LLM Training & Inference kernel profiler + Inference North Star compiler bench',
    humanBoundaryNote:
      'Kernel and cluster profilers benchmark compute utilization and memory bandwidth; they do not guarantee driver stability on unverified hardware.',
  },
  D20: {
    domainId: 'D20',
    wave: 'wave-4',
    plainTitle: 'Field Engineers, Product & Policy Ops',
    techTitle: 'Forward-Deployed AI, AI Product/GTM & Governance/Trust-Safety Ops',
    meshHopLabelPlain: 'Station 20 · Field & Policy Operations',
    meshHopLabelTech: 'W4-D20 · ai-platform-mesh + agentic-enterprise-platform + verifiable-rules-platform',
    flagshipSummaryPlain:
      'AI Platform Mesh, Agentic Enterprise Platform, and Verifiable Rules Platform give field engineers, product managers, and policy teams clear rollout rules and audit trails.',
    flagshipSummaryTech:
      'AI Platform Mesh (tenant rollout governance & FinOps caps) + Agentic Enterprise Platform (FDE deployment playbooks & L0/L1/L2 approval gates) + Verifiable Rules Platform (deterministic policy-as-code compliance checks).',
    verifiedMetricPlain: 'Versioned rollout rules · Customer deployment and policy audit trails',
    verifiedMetricTech:
      'Verifiable Rules Platform policy-as-code + L0/L1/L2 customer rollout ledger + FinOps tenant caps',
    integrationHook: 'Verifiable Rules Platform policy gate + AI Platform Mesh tenant governance',
    humanBoundaryNote:
      'Rollout controls and policy logs support customer engineers and governance leads; commercial contracts and trust rulings stay human-owned.',
  },
};

export function toStatusTagKind(tag: EvidenceTag): SignalDeskStatusKind {
  switch (tag) {
    case 'Public evidence':
      return 'public';
    case 'Company report':
      return 'company';
    case 'Our reading':
      return 'reading';
    case 'Our proposal':
      return 'proposal';
    case 'Illustrative':
    default:
      return 'illustrative';
  }
}

export function formatCommercializationStatus(
  status: 'academic_only' | 'open_source_library' | 'startup_productized' | 'incumbent_deployed',
  techMode: boolean
): string {
  if (techMode) return status;
  switch (status) {
    case 'academic_only':
      return 'Research paper only';
    case 'open_source_library':
      return 'Open-source tool';
    case 'startup_productized':
      return 'Sold by startups';
    case 'incumbent_deployed':
      return 'Used by large vendors';
  }
}

export function formatHiringStatus(
  status: 'direct_ats_match' | 'adjacent_cluster_proxy' | 'thin_ats_coverage' | 'unmatched_in_sqlite',
  techMode: boolean
): string {
  if (techMode) return status;
  switch (status) {
    case 'direct_ats_match':
      return 'Direct job postings found';
    case 'adjacent_cluster_proxy':
      return 'Tracked via nearby roles';
    case 'thin_ats_coverage':
      return 'Few public postings seen';
    case 'unmatched_in_sqlite':
      return 'No public postings in archive';
  }
}
