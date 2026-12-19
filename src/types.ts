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
  | 'D15';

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
  | 'fleetcarbon-dmrv';

export interface ThemeMapping {
  theme_id: string;
  slug: string;
  label: string;
  unique_postings: number;
  unique_companies: number;
  primary_domain_id: DomainId;
  secondary_domain_ids: DomainId[];
  wave_scope: 'wave_1_core' | 'wave_2_core' | 'wave_2_overflow_mapped_to_wave_1';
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
  wave: 'wave-1' | 'wave-2' | 'wave-3';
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
    total_domains?: number;
  };
  theme_to_domain_map: ThemeMapping[];
  domains: CrosswalkDomain[];
  company_index: CompanyIndexEntry[];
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
  entity_kind: 'startup' | 'cluster' | 'acquired_startup';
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
  entity_kind: 'startup' | 'cluster' | 'acquired_startup' | 'incumbent';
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
}

export interface NegativeEvidencePatentEntry {
  entry_id: string;
  entity_id: string;
  entity_name: string;
  entity_kind: 'startup' | 'cluster' | 'acquired_startup' | 'incumbent';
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
}

export type PatentEntry = VerifiedPatentEntry | NegativeEvidencePatentEntry;

export interface PatentsData {
  schema_version: string;
  generated_at: string;
  wave: string;
  entries: PatentEntry[];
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
  papers: LiteraturePaper[];
}

export interface StateData {
  project: string;
  current_wave: 'wave-1' | 'wave-2' | 'wave-3';
  wave_status: {
    'wave-1': 'pending' | 'in_progress' | 'completed';
    'wave-2': 'queued' | 'in_progress' | 'completed';
    'wave-3': 'queued' | 'in_progress' | 'completed';
  };
  completed_domains: DomainId[];
  metrics: {
    postings_accounted: number;
    companies_accounted: number;
    dossiers_count: number;
    patent_entries_count: number;
    literature_papers_count: number;
    synthesis_opportunities_count: number;
  };
  reference_integrity: {
    expansion_sqlite_sha256: string;
    last_verified_utc: string;
  };
  wave_2_continuation_hooks: Array<{
    hook_id: string;
    domain_scope: string;
    target_themes: string[];
    dependencies: string[];
    parallel_safe: boolean;
    owner_role: string;
    acceptance_gate: string;
    status?: 'completed' | 'queued';
  }>;
  wave_3_continuation_hooks?: Array<{
    hook_id: string;
    domain_scope: string;
    target_themes: string[];
    dependencies: string[];
    parallel_safe: boolean;
    owner_role: string;
    acceptance_gate: string;
    status?: 'completed' | 'queued';
  }>;
}

export interface SynthesisSubScores {
  hiring_demand_score: number;
  patent_white_space_score: number;
  literature_bottleneck_score: number;
  flagship_readiness_score: number;
}

export interface SynthesisDomainScore {
  domain_id: DomainId;
  wave: 'wave-1' | 'wave-2' | 'wave-3';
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
  sub_scores: SynthesisSubScores;
  composite_score: number;
  opportunity_count: number;
}

export interface SynthesisOpportunity {
  opportunity_id: string;
  rank: number;
  domain_id: DomainId;
  wave: 'wave-1' | 'wave-2' | 'wave-3';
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
  concrete_hook: string;
  gap_summary_plain: string;
  gap_summary_technical: string;
  what_this_does_not_show: string;
}

export interface SynthesisData {
  schema_version: string;
  generated_at: string;
  wave: 'wave-1' | 'wave-2' | 'wave-3';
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
  wave: 'wave-1' | 'wave-2' | 'wave-3';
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
  wave: 'wave-1' | 'wave-2' | 'wave-3';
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
  wave: 'wave-1' | 'wave-2' | 'wave-3';
  domain_name: string;
  domain_plain_name: string;
  postings_w1: number;
  postings_w2: number;
  postings_w3: number;
  posting_delta_w1_w2: number;
  posting_delta_w2_w3: number;
  verified_patents_w2: number;
  verified_patents_w3: number;
  patent_delta_w2_w3: number;
  negative_evidence_w2: number;
  negative_evidence_w3: number;
  composite_score_w2: number | null;
  composite_score_w3: number;
  score_delta_w2_w3: number | null;
  delta_note_plain: string;
  delta_note_technical: string;
}

export interface OpportunityDelta {
  opportunity_id: string;
  domain_id: DomainId;
  wave: 'wave-1' | 'wave-2' | 'wave-3';
  title_plain: string;
  title_technical: string;
  rank_w2: number | null;
  rank_w3: number;
  rank_delta_w2_w3: number | null;
  score_w2: number | null;
  score_w3: number;
  score_delta_w2_w3: number | null;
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
  wave: 'wave-3';
  hook_id: string;
  sqlite_sha256: string;
  snapshot_summaries: SnapshotSummary[];
  domain_deltas: DomainDelta[];
  opportunity_deltas: OpportunityDelta[];
  supply_chain_signals: SupplyChainSignals;
  what_this_does_not_show: string;
}
