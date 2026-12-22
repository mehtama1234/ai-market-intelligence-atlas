export type DomainId =
  | 'D1'
  | 'D2'
  | 'D3'
  | 'D4'
  | 'D5'
  | 'D6'
  | 'D7'
  | 'D8'
  | 'D9'
  | 'D10'
  | 'D11'
  | 'D12'
  | 'D13'
  | 'D14'
  | 'D15'
  | 'D16'
  | 'D17'
  | 'D18'
  | 'D19'
  | 'D20';

export type WaveId = 'wave-1' | 'wave-2' | 'wave-3' | 'wave-4' | 'wave-5';

export type EvidenceTag =
  | 'Public evidence'
  | 'Company report'
  | 'Our reading'
  | 'Our proposal'
  | 'Illustrative';

export type SignalDeskStatusKind =
  | 'public'
  | 'company'
  | 'reading'
  | 'proposal'
  | 'illustrative';

export type ViewId =
  | 'overview'
  | 'domains'
  | 'crosswalk'
  | 'matrix'
  | 'universe'
  | 'dossiers'
  | 'patents'
  | 'literature'
  | 'synthesis'
  | 'longitudinal';

export type FlagshipRepo =
  | 'trustplane-firewall'
  | 'vericite-rag'
  | 'inferlens-bench'
  | 'dataforge-align'
  | 'clinical-audit-workbench'
  | 'atlas-mep'
  | 'agentic-enterprise-platform'
  | 'ai-platform-mesh'
  | 'sim2real-envelope'
  | 'gauntlet-sim2real'
  | 'ai-hardware-analysis'
  | 'grid-forecast-dispatch'
  | 'gridcompute-os'
  | 'voltdispatch'
  | 'auralis-voice-os'
  | 'voice-turn-latency'
  | 'silentgrid-c2'
  | 'semantic-trust-plane'
  | 'agentic-commerce-os'
  | 'gpuspv-credit'
  | 'si-rmf-2-pac'
  | 'fleetcarbon-dmrv'
  | 'meridian'
  | 'ai-for-sciences'
  | 'neuro-foundation-platform'
  | 'mech-trust-os'
  | 'continual-rl-os'
  | 'worldaction-os'
  | 'llm-training-inference'
  | 'inference-north-star'
  | 'verifiable-rules-platform';

export interface DomainCatalogEntry {
  domain_id: DomainId;
  wave: WaveId;
  name: string;
  plain_name: string;
  flagship_repos: FlagshipRepo[];
  primary_theme_ids: string[];
  secondary_theme_ids: string[];
  disjoint_split_rule_plain: string;
  disjoint_split_rule_technical: string;
  primary_postings_count: number;
  unique_companies_count: number;
  primary_companies_count: number;
  startups_landscape_themes: string[];
  human_boundary_note: string;
}

export interface DomainsCatalogData {
  schema_version: string;
  generated_at: string;
  wave: WaveId;
  total_domains: number;
  total_postings: number;
  total_companies: number;
  domains: DomainCatalogEntry[];
}

export interface ThemeMapping {
  theme_id: string;
  slug: string;
  label: string;
  unique_postings: number;
  unique_companies: number;
  primary_domain_id: DomainId;
  secondary_domain_ids: DomainId[];
  wave_scope:
    | 'wave_1_core'
    | 'wave_2_core'
    | 'wave_2_overflow_mapped_to_wave_1'
    | 'wave_4_core';
  portfolio_track_ids: string[];
  portfolio_packages: string[];
}

export interface RoleCluster {
  cluster_id: string;
  title_plain: string;
  title_technical: string;
  posting_count: number;
  company_count: number;
  sample_companies: string[];
  sample_titles: string[];
  why_under_explored: string;
  startup_gap_note: string;
  status_tag: EvidenceTag;
}

export interface SkillDemandGap {
  gap_id: string;
  skill_plain: string;
  skill_technical: string;
  demand_signals: string;
  supply_bottleneck: string;
  linked_packages: string[];
  evidence_span_examples: string[];
}

export type HiringSignalStatus =
  | 'direct_ats_match'
  | 'adjacent_cluster_proxy'
  | 'thin_ats_coverage'
  | 'unmatched_in_sqlite';

export interface StartupHiringMapping {
  entity_id: string;
  name: string;
  sl_slug: string | null;
  sl_theme: string;
  in_expansion_sqlite: boolean;
  sqlite_company_name: string | null;
  sqlite_posting_count: number;
  sqlite_themes: string[];
  hired_role_clusters: string[];
  hiring_signal_status: HiringSignalStatus;
}

export interface CrosswalkDomain {
  domain_id: DomainId;
  wave: WaveId;
  name: string;
  plain_name: string;
  flagship_products: string[];
  primary_theme_ids: string[];
  secondary_theme_ids: string[];
  primary_postings_count: number;
  including_secondary_postings_count: number;
  unique_companies_count: number;
  startups_landscape_themes: string[];
  problem_type_briefs: string[];
  subtheme_ids: string[];
  under_explored_role_clusters: RoleCluster[];
  skill_demand_gaps: SkillDemandGap[];
  startup_hiring_mappings: StartupHiringMapping[];
}

export interface CompanyIndexEntry {
  company: string;
  primary_domain_id: DomainId;
  posting_count: number;
  theme_ids: string[];
  matched_sl_company_id: string | null;
}

export interface CrosswalkData {
  schema_version: string;
  generated_at: string;
  provenance: {
    expansion_sqlite_path: string;
    expansion_sqlite_sha256: string;
    startups_landscape_counts: {
      visions: number;
      canvases: number;
      problem_type_briefs: number;
      subtheme_briefs: number;
    };
  };
  totals: {
    unique_postings: number;
    unique_companies: number;
    controlled_themes: number;
    portfolio_tracks: number;
    portfolio_packages: number;
    company_exact_overlaps: number;
    wave1_domains: number;
    wave2_domains?: number;
    wave3_domains?: number;
    wave4_domains?: number;
    total_domains?: number;
  };
  theme_to_domain_map: ThemeMapping[];
  domains: CrosswalkDomain[];
  company_index: CompanyIndexEntry[];
}

export interface RoleMatrixJobFamily {
  family_id: string;
  name: string;
  plain_name: string;
  total_postings: number;
  unique_companies: number;
  top_domains: DomainId[];
  flagship_repos: FlagshipRepo[];
  skill_gaps_plain: string;
  skill_gaps_technical: string;
}

export interface RoleMatrixDomainSummary {
  domain_id: DomainId;
  name: string;
  plain_name: string;
  total_postings: number;
  unique_companies: number;
  top_job_families: string[];
}

export interface RoleMatrixCell {
  family_id: string;
  domain_id: DomainId;
  posting_count: number;
  company_count: number;
  share_of_domain_pct: number;
  sample_titles: string[];
  sample_companies: string[];
  linked_skill_gaps: string[];
  flagship_repos: FlagshipRepo[];
}

export interface RoleMatrixData {
  schema_version: string;
  generated_at: string;
  wave: WaveId;
  sqlite_sha256: string;
  total_postings: number;
  job_families: RoleMatrixJobFamily[];
  domains: RoleMatrixDomainSummary[];
  cells: RoleMatrixCell[];
  what_this_does_not_show: string;
}

export interface StartupUniverseFourPillar {
  problem: string;
  mechanism: string;
  business_model: string;
  evidence_boundary: string;
}

export interface StartupUniverseEntry {
  company_id: string;
  slug: string;
  name: string;
  evidence_tier: 'tier_a' | 'tier_b';
  tier_a_dossier_id: string | null;
  domain_id: DomainId;
  sl_theme: string;
  sl_subtheme: string;
  problem_type_id: string;
  entity_kind: string;
  evidence_strength: 'strong' | 'moderate' | 'thin';
  sources_count: number;
  sqlite_posting_count: number;
  north_star_plain: string;
  problem_summary: string;
  uvp_summary: string;
  four_pillar_summary: StartupUniverseFourPillar | null;
  what_this_does_not_show: string;
}

export interface StartupUniverseData {
  schema_version: string;
  generated_at: string;
  wave: WaveId;
  counts: {
    total_startups: number;
    tier_a_count: number;
    tier_b_count: number;
    themes_count: number;
    problem_types_count: number;
  };
  facets: {
    domains: DomainId[];
    themes: string[];
    problem_types: string[];
    evidence_tiers: Array<'tier_a' | 'tier_b'>;
  };
  startups: StartupUniverseEntry[];
  what_this_does_not_show: string;
}

export interface QuestionAnswer {
  plain: string;
  technical: string;
  evidence_tag: EvidenceTag;
  sources: string[];
}

export interface FlagshipQuestionAnswer extends QuestionAnswer {
  flagship_repo: FlagshipRepo;
  integration_mode: 'complement' | 'compete' | 'upstream_gate' | 'downstream_audit';
  concrete_hook: string;
}

export interface DossierEntry {
  entity_id: string;
  name: string;
  domain_id: DomainId;
  entity_kind: 'startup' | 'cluster' | 'acquired_startup' | 'external_startup';
  sl_company_id: string | null;
  sl_theme: string;
  sl_subtheme: string;
  problem_type_id: string;
  evidence_status: EvidenceTag;
  sqlite_footprint: {
    in_db: boolean;
    posting_count: number;
    themes: string[];
  };
  layman_summary_plain: string;
  technical_summary_code: string;
  questions: {
    q1_problem: QuestionAnswer;
    q2_why_hard: QuestionAnswer;
    q3_uvp_mechanism: QuestionAnswer;
    q4_why_care: QuestionAnswer;
    q5_business_model: QuestionAnswer;
    q6_distribution_wedges: QuestionAnswer;
    q7_flagship_fit: FlagshipQuestionAnswer;
  };
  what_this_does_not_show: string;
}

export interface DossiersData {
  schema_version: string;
  generated_at: string;
  wave: string;
  dossiers: DossierEntry[];
}

export type PatentJurisdiction = 'USPTO' | 'EPO' | 'WIPO' | 'Google Patents';

export interface VerifiedPatentEntry {
  entry_id: string;
  entity_id: string;
  entity_name: string;
  entity_kind: 'startup' | 'cluster' | 'acquired_startup' | 'external_startup' | 'incumbent';
  domain_id: DomainId;
  status: 'verified_filing';
  patent_id: string;
  jurisdiction: PatentJurisdiction;
  title: string;
  assignee: string;
  filing_or_pub_date: string;
  source_url: string;
  claim_mechanism_plain: string;
  claim_mechanism_technical: string;
  moat_strength: 'strong' | 'moderate' | 'narrow';
  moat_vs_workaround: string;
  white_space_gap: string;
  checked_at?: string;
  reverified_at?: string;
}

export interface NegativeEvidencePatentEntry {
  entry_id: string;
  entity_id: string;
  entity_name: string;
  entity_kind: 'startup' | 'cluster' | 'acquired_startup' | 'external_startup' | 'incumbent';
  domain_id: DomainId;
  status: 'negative_evidence';
  patent_id: null;
  source_url: null;
  queries_run: string[];
  sources_checked: PatentJurisdiction[];
  checked_at: string;
  findings_count: 0;
  notes: string;
  white_space_gap: string;
  reverified_at?: string;
}

export type PatentEntry = VerifiedPatentEntry | NegativeEvidencePatentEntry;

export interface PatentReverificationSummary {
  checked_at: string;
  verified_at_utc?: string;
  registries_verified: PatentJurisdiction[];
  entities_checked: number;
  promoted_to_verified: number;
  promoted_entity_ids?: string[];
  confirmed_negative_evidence: number;
}

export interface PatentLiveVerificationLogEntry {
  entity_id: string;
  entity_name: string;
  registry: PatentJurisdiction;
  endpoint_url: string;
  query: string;
  http_status: number | null;
  content_type: string | null;
  checked_at_utc: string;
  raw_result_count: number | null;
  matched_result_count: number | null;
  result_count: number | null;
  verified_ok: boolean;
  error_reason: string | null;
}

export interface PatentSearchSnapshotsData {
  schema_version: string;
  captured_at: string;
  generated_at_utc?: string;
  capture_method?: string;
  reverification_summary?: PatentReverificationSummary;
  live_verification_log?: PatentLiveVerificationLogEntry[];
}

export interface PatentsData {
  schema_version: string;
  generated_at: string;
  wave: string;
  reverification_summary?: PatentReverificationSummary;
  entries: PatentEntry[];
}

export interface CommercializationTransition {
  changed: boolean;
  from_status:
    | 'academic_only'
    | 'open_source_library'
    | 'startup_productized'
    | 'incumbent_deployed';
  to_status:
    | 'academic_only'
    | 'open_source_library'
    | 'startup_productized'
    | 'incumbent_deployed';
  transition_note_plain: string;
  transition_note_technical: string;
}

export interface VelocityPaperHighlight {
  domain_id: DomainId;
  paper_id: string;
  title: string;
  citations_per_year: number;
  cited_by_count: number;
  translation_lag_years: number | null;
  commercialization_status:
    | 'academic_only'
    | 'open_source_library'
    | 'startup_productized'
    | 'incumbent_deployed';
  top_bottleneck: string;
}

export interface LiteratureVelocitySummary {
  reference_year: number;
  total_citations: number;
  mean_citations_per_year: number;
  status_transitions_count: number;
  fastest_accelerating_by_domain: VelocityPaperHighlight[];
  top_accelerating_bottlenecks: VelocityPaperHighlight[];
}

export interface LiteraturePaper {
  paper_id: string;
  domain_id: DomainId;
  title: string;
  authors: string[];
  year: number;
  venue: string;
  identifiers: {
    openalex_id: string | null;
    arxiv_id: string | null;
    doi: string | null;
    pmcid: string | null;
  };
  source_url: string;
  lens_7q: {
    q1_problem: QuestionAnswer;
    q2_why_hard: QuestionAnswer;
    q3_mechanism: QuestionAnswer;
    q4_why_care: QuestionAnswer;
    q5_commercialization_economics: QuestionAnswer;
    q6_adoption_channel: QuestionAnswer;
    q7_flagship_fit: QuestionAnswer;
  };
  commercialization_status:
    | 'academic_only'
    | 'open_source_library'
    | 'startup_productized'
    | 'incumbent_deployed';
  commercialization_status_prev:
    | 'academic_only'
    | 'open_source_library'
    | 'startup_productized'
    | 'incumbent_deployed';
  commercialization_year: number | null;
  translation_lag_years: number | null;
  cited_by_count: number;
  citations_per_year: number;
  commercialization_transition: CommercializationTransition;
  unsolved_bottlenecks: string[];
  downstream_job_roles: string[];
  downstream_patent_opportunities: Array<{
    patent_entry_id: string;
    opportunity_summary: string;
  }>;
}

export interface LiteratureData {
  schema_version: string;
  generated_at: string;
  wave: string;
  velocity_summary: LiteratureVelocitySummary;
  papers: LiteraturePaper[];
}

export interface ContinuationHook {
  hook_id: string;
  domain_scope: string;
  target_themes: string[];
  dependencies: string[];
  parallel_safe: boolean;
  owner_role: string;
  acceptance_gate: string;
  status?: 'completed' | 'queued';
}

export interface StateData {
  project: string;
  current_wave: WaveId;
  wave_status: {
    'wave-1': 'pending' | 'in_progress' | 'completed';
    'wave-2': 'queued' | 'in_progress' | 'completed';
    'wave-3': 'queued' | 'in_progress' | 'completed';
    'wave-4': 'queued' | 'in_progress' | 'completed';
    'wave-5'?: 'queued' | 'in_progress' | 'completed';
  };
  completed_domains: DomainId[];
  metrics: {
    postings_accounted: number;
    companies_accounted: number;
    dossiers_count: number;
    patent_entries_count: number;
    literature_papers_count: number;
    synthesis_opportunities_count: number;
    role_matrix_postings_count: number;
    startup_universe_count: number;
  };
  reference_integrity: {
    expansion_sqlite_sha256: string;
    last_verified_utc: string;
  };
  wave_2_continuation_hooks: ContinuationHook[];
  wave_3_continuation_hooks?: ContinuationHook[];
  wave_4_continuation_hooks?: ContinuationHook[];
  wave_5_continuation_hooks?: ContinuationHook[];
}

export interface SynthesisSubScores {
  hiring_demand_score: number;
  patent_white_space_score: number;
  literature_bottleneck_score: number;
  flagship_readiness_score: number;
}

export interface FlagshipReceipt {
  repo_slug: FlagshipRepo;
  git_head_sha: string | null;
  artifact_path: string;
  artifact_sha256: string;
  ci_workflow_count: number;
}

export interface SynthesisDomainScore {
  domain_id: DomainId;
  wave: WaveId;
  domain_name: string;
  domain_plain_name: string;
  primary_postings_count: number;
  unique_companies_count: number;
  verified_patents_count: number;
  negative_evidence_count: number;
  narrow_moat_count: number;
  papers_count: number;
  open_bottlenecks_count: number;
  flagship_repos: FlagshipRepo[];
  flagship_receipts: FlagshipReceipt[];
  sub_scores: SynthesisSubScores;
  composite_score: number;
  opportunity_count: number;
}

export interface SynthesisOpportunity {
  opportunity_id: string;
  rank: number;
  domain_id: DomainId;
  wave: WaveId;
  title_plain: string;
  title_technical: string;
  composite_score: number;
  sub_scores: SynthesisSubScores;
  evidence_tag: EvidenceTag;
  cluster_ids: string[];
  entity_ids: string[];
  patent_entry_ids: string[];
  paper_ids: string[];
  flagship_repo: FlagshipRepo;
  flagship_receipt: FlagshipReceipt;
  concrete_hook: string;
  gap_summary_plain: string;
  gap_summary_technical: string;
  what_this_does_not_show: string;
}

export interface SynthesisData {
  schema_version: string;
  generated_at: string;
  wave: WaveId;
  rubric: {
    weights: SynthesisSubScores;
    methodology_plain: string;
    methodology_technical: string;
  };
  domain_scores: SynthesisDomainScore[];
  opportunities: SynthesisOpportunity[];
  what_this_does_not_show: string;
}

export interface DomainSpecMeta {
  domainId: DomainId;
  wave: WaveId;
  plainTitle: string;
  techTitle: string;
  meshHopLabelPlain: string;
  meshHopLabelTech: string;
  flagshipSummaryPlain: string;
  flagshipSummaryTech: string;
  verifiedMetricPlain: string;
  verifiedMetricTech: string;
  integrationHook: string;
  humanBoundaryNote: string;
}

export interface SnapshotSummary {
  wave: WaveId;
  snapshot_date: string;
  domains_count: number;
  total_postings: number;
  total_companies: number;
  dossiers_count: number;
  patent_entries_count: number;
  verified_patents_count: number;
  negative_evidence_count: number;
  literature_papers_count: number;
  opportunities_count: number;
  summary_plain: string;
  summary_technical: string;
}

export interface DomainDelta {
  domain_id: DomainId;
  wave: WaveId;
  domain_name: string;
  domain_plain_name: string;
  postings_w1: number;
  postings_w2: number;
  postings_w3: number;
  postings_w4: number;
  postings_w5: number;
  live_ats_net_delta_w5: number;
  live_ats_churn_pct_w5: number;
  posting_delta_w1_w2: number;
  posting_delta_w2_w3: number;
  posting_delta_w3_w4: number;
  dossiers_w5: number;
  verified_patents_w2: number;
  verified_patents_w3: number;
  verified_patents_w4: number;
  verified_patents_w5: number;
  patent_delta_w2_w3: number;
  patent_delta_w3_w4: number;
  negative_evidence_w2: number;
  negative_evidence_w3: number;
  negative_evidence_w4: number;
  negative_evidence_w5: number;
  composite_score_w2: number | null;
  composite_score_w3: number | null;
  composite_score_w4: number;
  composite_score_w5: number;
  score_delta_w2_w3: number | null;
  score_delta_w3_w4: number | null;
  score_delta_w4_w5: number;
  delta_note_plain: string;
  delta_note_technical: string;
}

export interface OpportunityDelta {
  opportunity_id: string;
  domain_id: DomainId;
  wave: WaveId;
  title_plain: string;
  title_technical: string;
  rank_w2: number | null;
  rank_w3: number | null;
  rank_w4: number;
  rank_w5: number;
  rank_delta_w2_w3: number | null;
  rank_delta_w3_w4: number | null;
  rank_delta_w4_w5: number;
  score_w2: number | null;
  score_w3: number | null;
  score_w4: number;
  score_w5: number;
  score_delta_w2_w3: number | null;
  score_delta_w3_w4: number | null;
  score_delta_w4_w5: number;
}

export interface ChokepointCount {
  chokepoint_id: string;
  label_plain: string;
  label_technical: string;
  posting_mentions: number;
  company_count: number;
  flagship_hook: FlagshipRepo;
}

export interface RegionalFootprint {
  region_id: string;
  label_plain: string;
  label_technical: string;
  posting_mentions: number;
  example_companies: string[];
}

export interface SupplyChainSignals {
  target_themes: Array<'T08' | 'T04'>;
  total_postings: number;
  t08_postings: number;
  t08_companies: number;
  t04_postings: number;
  t04_companies: number;
  capture_window: {
    first_seen_min: string;
    last_seen_max: string;
    multi_cycle_postings: number;
  };
  chokepoint_counts: ChokepointCount[];
  regional_footprints: RegionalFootprint[];
  patent_jurisdiction_mix: {
    USPTO: number;
    EPO: number;
    WIPO: number;
    Google_Patents: number;
  };
  supply_chain_summary_plain: string;
  supply_chain_summary_technical: string;
}

export interface LongitudinalData {
  schema_version: string;
  generated_at: string;
  wave: 'wave-5';
  hook_id: string;
  sqlite_sha256: string;
  snapshot_summaries: SnapshotSummary[];
  domain_deltas: DomainDelta[];
  opportunity_deltas: OpportunityDelta[];
  supply_chain_signals: SupplyChainSignals;
  what_this_does_not_show: string;
}

export interface AtsDomainDelta {
  domain_id: DomainId;
  domain_name: string;
  domain_plain_name: string;
  baseline_postings: number;
  polled_ok_baseline_postings: number;
  custom_portal_postings: number;
  failed_board_postings: number;
  live_postings_observed: number;
  added_postings: number;
  removed_postings: number;
  retained_postings: number;
  net_delta: number;
  churn_rate_pct: number;
  velocity_pct: number;
}

export interface AtsJobFamilyDelta {
  family_id: string;
  family_name: string;
  family_plain_name: string;
  baseline_postings: number;
  polled_ok_baseline_postings: number;
  custom_portal_postings: number;
  failed_board_postings: number;
  live_postings_observed: number;
  added_postings: number;
  removed_postings: number;
  retained_postings: number;
  net_delta: number;
  churn_rate_pct: number;
  velocity_pct: number;
}

export interface AtsBoardReceipt {
  provider: 'ashby' | 'greenhouse' | 'lever' | 'custom';
  board: string;
  company: string;
  board_status: 'ok' | 'http_error' | 'network_error' | 'custom_portal_skipped';
  http_status: number | null;
  baseline_count: number;
  live_count: number | null;
  added_count: number | null;
  removed_count: number | null;
  retained_count: number | null;
  net_delta: number | null;
  fetched_at_utc: string | null;
}

export interface AtsDeltasData {
  schema_version: string;
  generated_at: string;
  wave: 'wave-5';
  hook_id: string;
  sqlite_sha256: string;
  baseline_totals: {
    postings: number;
    companies: number;
    public_ats_boards: number;
    public_ats_companies: number;
    public_ats_baseline_postings: number;
    custom_portal_companies: number;
    custom_portal_postings: number;
  };
  poll_summary: {
    boards_attempted: number;
    boards_succeeded: number;
    boards_failed: number;
    custom_portals_skipped: number;
    live_postings_observed: number;
    polled_ok_baseline_postings: number;
    added_postings: number;
    removed_postings: number;
    retained_postings: number;
    net_delta: number;
    churn_rate_pct: number;
  };
  domain_deltas: AtsDomainDelta[];
  job_family_deltas: AtsJobFamilyDelta[];
  board_receipts: AtsBoardReceipt[];
  summary_plain: string;
  summary_technical: string;
  what_this_does_not_show: string;
}

export interface RepoTelemetryArtifact {
  path: string;
  sha256: string;
  kind: string;
}

export interface RepoTelemetryEntry {
  repo_slug: string;
  repo_name: string;
  repo_role: 'flagship' | 'ecosystem';
  repo_path: string;
  receipt_kind:
    | 'standalone_git'
    | 'portfolio_package'
    | 'workspace_artifact_receipt'
    | 'ecosystem_git';
  git_head_sha: string | null;
  git_head_source: string | null;
  artifact_path: string;
  artifact_kind:
    | 'benchmark_receipt'
    | 'ci_receipt'
    | 'passport_bundle'
    | 'ci_workflow'
    | 'package_manifest'
    | 'workspace_manifest';
  artifact_sha256: string;
  additional_artifacts: RepoTelemetryArtifact[];
  ci_workflows: string[];
  ci_workflow_count: number;
  verified_capabilities: string[];
  live_url: string | null;
  mapped_domains: DomainId[];
  collected_at_utc: string;
}

export interface FlagshipTelemetryData {
  schema_version: string;
  generated_at: string;
  wave: 'wave-5';
  hook_id: string;
  totals: {
    flagship_repos_count: number;
    ecosystem_repos_count: number;
    total_repos_count: number;
    standalone_git_count: number;
    portfolio_package_count: number;
    workspace_receipt_count: number;
    repos_with_git_head_sha: number;
    repos_with_verified_artifact: number;
    total_ci_workflows: number;
    repos_with_live_url: number;
  };
  flagship_repos: RepoTelemetryEntry[];
  ecosystem_repos: RepoTelemetryEntry[];
  summary_plain: string;
  summary_technical: string;
  what_this_does_not_show: string;
}

export interface CohortManifestEntity {
  entity_id: string;
  name: string;
  domain_id: DomainId;
  entity_kind: 'startup' | 'cluster' | 'acquired_startup' | 'external_startup';
  sl_company_id: string | null;
  sl_slug: string | null;
  sl_theme: string;
  sl_subtheme: string;
  problem_type_id: string;
  sqlite_company_name: string | null;
  flagship_repo: FlagshipRepo;
  cluster_members: string[];
}

export interface CohortManifestData {
  schema_version: string;
  generated_at: string;
  wave: WaveId;
  wave1_entities: CohortManifestEntity[];
  wave2_entities?: CohortManifestEntity[];
  wave3_entities?: CohortManifestEntity[];
  wave4_entities?: CohortManifestEntity[];
  wave5_entities?: CohortManifestEntity[];
}
