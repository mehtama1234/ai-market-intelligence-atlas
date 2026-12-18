import crosswalkRaw from '../data/crosswalk.json';
import dossiersRaw from '../data/dossiers.json';
import patentsRaw from '../data/patents.json';
import literatureRaw from '../data/literature.json';
import synthesisRaw from '../data/synthesis.json';
import stateRaw from '../STATE.json';
import type {
  CrosswalkData,
  DomainId,
  DomainSpecMeta,
  DossiersData,
  EvidenceTag,
  LiteratureData,
  PatentsData,
  SignalDeskStatusKind,
  StateData,
  SynthesisData,
} from './types';

export const crosswalk = crosswalkRaw as unknown as CrosswalkData;
export const dossiers = dossiersRaw as unknown as DossiersData;
export const patents = patentsRaw as unknown as PatentsData;
export const literature = literatureRaw as unknown as LiteratureData;
export const synthesis = synthesisRaw as unknown as SynthesisData;
export const atlasState = stateRaw as unknown as StateData;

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
