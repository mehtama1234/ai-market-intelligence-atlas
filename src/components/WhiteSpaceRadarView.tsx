import React, { useMemo, useState } from 'react';
import { StatusTag } from '@mehtama1234/signal-desk-ui';
import { BarChart } from '@mehtama1234/signal-desk-ui/charts';
import { ScoreCompositionChart } from './figures/ScoreCompositionChart';
import {
  DOMAIN_ORDER,
  DOMAIN_SPECS,
  flagshipTelemetry,
  literature,
  shortHash,
  synthesis,
  toStatusTagKind,
} from '../data';
import type {
  DomainId,
  RepoTelemetryEntry,
  SynthesisDomainScore,
  SynthesisOpportunity,
  SynthesisSubScores,
} from '../types';

export type RadarSortKey = 'composite' | 'hiring' | 'patent_gap' | 'literature';
export type WaveFilter = 'ALL' | 'wave-1' | 'wave-2' | 'wave-3' | 'wave-4';

interface WhiteSpaceRadarViewProps {
  selectedDomain: DomainId | 'ALL';
  onSelectDomain: (domainId: DomainId | 'ALL') => void;
  onOpenDossiers: (domainId: DomainId, entityId?: string) => void;
  onOpenPatents: (domainId: DomainId, entityOrPatentId: string) => void;
  onOpenLiterature: (domainId: DomainId) => void;
  techMode: boolean;
}

function getScoreBySortKey(
  item: { composite_score: number; sub_scores: SynthesisSubScores },
  sortBy: RadarSortKey
): number {
  switch (sortBy) {
    case 'hiring':
      return item.sub_scores.hiring_demand_score;
    case 'patent_gap':
      return item.sub_scores.patent_white_space_score;
    case 'literature':
      return item.sub_scores.literature_bottleneck_score;
    case 'composite':
    default:
      return item.composite_score;
  }
}

function getSortLabel(sortBy: RadarSortKey, techMode: boolean): string {
  switch (sortBy) {
    case 'hiring':
      return techMode ? 'hiring_demand_score (0.30)' : 'Job demand score';
    case 'patent_gap':
      return techMode ? 'patent_white_space_score (0.30)' : 'Open patent space score';
    case 'literature':
      return techMode ? 'literature_bottleneck_score (0.25)' : 'Research bottleneck score';
    case 'composite':
    default:
      return techMode ? 'composite_score (weighted 0–100)' : 'Combined white-space score';
  }
}

const ScoreMeter: React.FC<{ value: number }> = ({ value }) => {
  const clamped = Math.max(0, Math.min(100, Math.round(value)));
  return (
    <svg viewBox="0 0 100 8" className="score-bar-svg" aria-hidden="true">
      <rect x="0" y="0" width="100" height="8" rx="2" className="score-bar-track" />
      <rect x="0" y="0" width={clamped} height="8" rx="2" className="score-bar-fill" />
    </svg>
  );
};

export const WhiteSpaceRadarView: React.FC<WhiteSpaceRadarViewProps> = ({
  selectedDomain,
  onSelectDomain,
  onOpenDossiers,
  onOpenPatents,
  onOpenLiterature,
  techMode,
}) => {
  const [waveFilter, setWaveFilter] = useState<WaveFilter>('ALL');
  const [sortBy, setSortBy] = useState<RadarSortKey>('composite');

  const repoTelemetryMap = useMemo(() => {
    const map = new Map<string, RepoTelemetryEntry>();
    for (const r of flagshipTelemetry.flagship_repos) {
      map.set(r.repo_slug, r);
    }
    return map;
  }, []);

  const sortedDomainScores = useMemo<SynthesisDomainScore[]>(() => {
    const filtered = synthesis.domain_scores.filter((d) => {
      if (waveFilter !== 'ALL' && d.wave !== waveFilter) return false;
      return true;
    });
    return [...filtered].sort((a, b) => {
      const diff = getScoreBySortKey(b, sortBy) - getScoreBySortKey(a, sortBy);
      if (diff !== 0) return diff;
      return a.domain_id.localeCompare(b.domain_id);
    });
  }, [waveFilter, sortBy]);

  const filteredOpportunities = useMemo<SynthesisOpportunity[]>(() => {
    const filtered = synthesis.opportunities.filter((opp) => {
      if (waveFilter !== 'ALL' && opp.wave !== waveFilter) return false;
      if (selectedDomain !== 'ALL' && opp.domain_id !== selectedDomain) return false;
      return true;
    });
    return [...filtered].sort((a, b) => {
      const diff = getScoreBySortKey(b, sortBy) - getScoreBySortKey(a, sortBy);
      if (diff !== 0) return diff;
      return a.rank - b.rank;
    });
  }, [waveFilter, selectedDomain, sortBy]);

  const topOpportunity = filteredOpportunities[0] ?? synthesis.opportunities[0];
  const wave1OppCount = synthesis.opportunities.filter((o) => o.wave === 'wave-1').length;
  const wave2OppCount = synthesis.opportunities.filter((o) => o.wave === 'wave-2').length;
  const wave3OppCount = synthesis.opportunities.filter((o) => o.wave === 'wave-3').length;
  const wave4OppCount = synthesis.opportunities.filter((o) => o.wave === 'wave-4').length;

  return (
    <section aria-labelledby="synthesis-heading">
      <div className="plate__head">
        <div>
          <p className="hero-kicker" data-testid="synthesis-kicker">
            {techMode
              ? `R5 SYNTHESIS · ${synthesis.domain_scores.length} DOMAINS × ${synthesis.opportunities.length} RANKED WHITE-SPACE POCKETS`
              : 'CROSS-WAVE WHITE-SPACE & OPPORTUNITY RADAR'}
          </p>
          <h1
            id="synthesis-heading"
            className="hero-title"
            data-testid="synthesis-headline"
          >
            {techMode ? (
              <>
                Evidence-scored white space joining <em>R1 hiring, R2 dossiers, R3 patents, and R4 papers</em>
              </>
            ) : (
              <>
                Where strong job demand meets <em>open patent space and unsolved research gaps</em>
              </>
            )}
          </h1>
        </div>
        {topOpportunity && (
          <button
            type="button"
            className="btn-rust"
            data-testid="synthesis-primary-cta"
            onClick={() =>
              onOpenDossiers(topOpportunity.domain_id, topOpportunity.entity_ids[0])
            }
          >
            {techMode
              ? `Inspect #1 Pocket (${topOpportunity.opportunity_id}) →`
              : `Inspect Top Opportunity (${DOMAIN_SPECS[topOpportunity.domain_id].plainTitle}) →`}
          </button>
        )}
      </div>

      {/* Rubric Weights Transparency KPI Strip */}
      <div className="kpi-strip" aria-label="White-space rubric weights">
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'HIRING DEMAND (0.30)' : 'Job Demand Weight'}
          </span>
          <span className="kpi-card__val">
            {Math.round(synthesis.rubric.weights.hiring_demand_score * 100)}%
          </span>
          <span className="kpi-card__sub">
            {techMode ? 'crosswalk.json posting & company density' : 'From 3,341 public job postings'}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'PATENT WHITE SPACE (0.30)' : 'Open Patent Weight'}
          </span>
          <span className="kpi-card__val">
            {Math.round(synthesis.rubric.weights.patent_white_space_score * 100)}%
          </span>
          <span className="kpi-card__sub">
            {techMode ? 'negative_evidence + narrow moat share' : 'Empty searches & narrow filings'}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'LITERATURE BOTTLENECK (0.25)' : 'Research Gap Weight'}
          </span>
          <span className="kpi-card__val">
            {Math.round(synthesis.rubric.weights.literature_bottleneck_score * 100)}%
          </span>
          <span className="kpi-card__sub">
            {techMode ? 'academic_only / OSS + open bottlenecks' : `Unsolved limits in ${literature.papers.length} anchor papers`}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'FLAGSHIP READINESS (0.15)' : 'Tool Fit Weight'}
          </span>
          <span className="kpi-card__val">
            {Math.round(synthesis.rubric.weights.flagship_readiness_score * 100)}%
          </span>
          <span className="kpi-card__sub">
            {techMode
              ? `${flagshipTelemetry.totals.flagship_repos_count} sibling receipts + Q7 hooks`
              : `${flagshipTelemetry.totals.flagship_repos_count} verified tool receipts & hooks`}
          </span>
        </div>
      </div>

      {/* Rubric Formula Explanation Plate */}
      <div className="plate plate--sand" data-testid="synthesis-rubric-panel">
        <div className="plate__head">
          <div>
            <h2 className="plate__title">
              {techMode ? 'Deterministic Scoring Rubric (0–100)' : 'How Each Opportunity Is Scored'}
            </h2>
            <p className="plate__sub">
              {techMode ? synthesis.rubric.methodology_technical : synthesis.rubric.methodology_plain}
            </p>
          </div>
          <StatusTag kind="public">
            {techMode
              ? `${wave1OppCount} W1 + ${wave2OppCount} W2 + ${wave3OppCount} W3 + ${wave4OppCount} W4 POCKETS`
              : `${synthesis.opportunities.length} ranked pockets`}
          </StatusTag>
        </div>
      </div>

      <ScoreCompositionChart techMode={techMode} />

      {/* Interactive Wave, Sort Dimension, and Domain Filters */}
      <div className="filter-bar wipe-section" role="group" aria-label="Filter synthesis by wave and sort metric">
        <button
          type="button"
          className={`btn-ink ${waveFilter === 'ALL' ? 'is-selected' : ''}`}
          data-testid="synthesis-wave-ALL"
          onClick={() => setWaveFilter('ALL')}
        >
          {techMode ? 'All Waves (D1–D20)' : 'All 20 Areas'}
        </button>
        <button
          type="button"
          className={`btn-ink ${waveFilter === 'wave-1' ? 'is-selected' : ''}`}
          data-testid="synthesis-wave-wave-1"
          onClick={() => setWaveFilter('wave-1')}
        >
          {techMode ? 'Wave 1 (D1–D6)' : 'Wave 1 (6 areas)'}
        </button>
        <button
          type="button"
          className={`btn-ink ${waveFilter === 'wave-2' ? 'is-selected' : ''}`}
          data-testid="synthesis-wave-wave-2"
          onClick={() => setWaveFilter('wave-2')}
        >
          {techMode ? 'Wave 2 (D7–D11)' : 'Wave 2 (5 areas)'}
        </button>
        <button
          type="button"
          className={`btn-ink ${waveFilter === 'wave-3' ? 'is-selected' : ''}`}
          data-testid="synthesis-wave-wave-3"
          onClick={() => setWaveFilter('wave-3')}
        >
          {techMode ? 'Wave 3 (D12–D15)' : 'Wave 3 (4 areas)'}
        </button>
        <button
          type="button"
          className={`btn-ink ${waveFilter === 'wave-4' ? 'is-selected' : ''}`}
          data-testid="synthesis-wave-wave-4"
          onClick={() => setWaveFilter('wave-4')}
        >
          {techMode ? 'Wave 4 (D16–D20)' : 'Wave 4 (5 new areas)'}
        </button>

        <button
          type="button"
          className={`btn-ink ${sortBy === 'composite' ? 'is-selected' : ''}`}
          data-testid="synthesis-sort-composite"
          onClick={() => setSortBy('composite')}
        >
          {techMode ? 'Sort: Composite' : 'Sort: Overall Score'}
        </button>
        <button
          type="button"
          className={`btn-ink ${sortBy === 'hiring' ? 'is-selected' : ''}`}
          data-testid="synthesis-sort-hiring"
          onClick={() => setSortBy('hiring')}
        >
          {techMode ? 'Sort: Hiring (0.30)' : 'Sort: Job Demand'}
        </button>
        <button
          type="button"
          className={`btn-ink ${sortBy === 'patent_gap' ? 'is-selected' : ''}`}
          data-testid="synthesis-sort-patent_gap"
          onClick={() => setSortBy('patent_gap')}
        >
          {techMode ? 'Sort: Patent Gap (0.30)' : 'Sort: Patent Space'}
        </button>
        <button
          type="button"
          className={`btn-ink ${sortBy === 'literature' ? 'is-selected' : ''}`}
          data-testid="synthesis-sort-literature"
          onClick={() => setSortBy('literature')}
        >
          {techMode ? 'Sort: Literature (0.25)' : 'Sort: Research Gaps'}
        </button>
      </div>

      {/* Domain Drill-Down Filter Bar */}
      <div className="filter-bar" role="group" aria-label="Filter opportunities by domain">
        <button
          type="button"
          className={`btn-ink ${selectedDomain === 'ALL' ? 'is-selected' : ''}`}
          data-testid="synthesis-domain-ALL"
          onClick={() => onSelectDomain('ALL')}
        >
          {techMode ? `All Domains (${synthesis.opportunities.length})` : `All Areas (${synthesis.opportunities.length})`}
        </button>
        {DOMAIN_ORDER.map((domainId) => (
          <button
            key={domainId}
            type="button"
            className={`btn-ink ${selectedDomain === domainId ? 'is-selected' : ''}`}
            data-testid={`synthesis-domain-${domainId}`}
            onClick={() => onSelectDomain(domainId)}
          >
            {techMode ? domainId : DOMAIN_SPECS[domainId].plainTitle}
          </button>
        ))}
      </div>

      {/* Signal Desk BarChart across D1-D20 */}
      <div className="plate" data-testid="synthesis-barchart">
        <BarChart
          title={
            techMode
              ? `Domain Ranking by ${getSortLabel(sortBy, true)}`
              : `20-Area Ranking by ${getSortLabel(sortBy, false)}`
          }
          subtitle={
            techMode
              ? 'Deterministic 0–100 sub-scores joined across crosswalk.json, patents.json, literature.json, dossiers.json, and flagship_telemetry.json.'
              : 'Higher scores mark areas where hiring demand, open patent space, research gaps, and verified tools overlap.'
          }
          status="reading"
          max={100}
          unit="pts"
          unitSingular="pt"
          axisTitle={getSortLabel(sortBy, techMode)}
          source={
            techMode
              ? 'data/synthesis.json + flagship_telemetry.json (Wave 1–5, D1–D20)'
              : 'Cross-Wave White-Space Synthesis (D1–D20)'
          }
          bars={sortedDomainScores.map((d) => ({
            label: techMode ? `${d.domain_id} · ${d.domain_name}` : d.domain_plain_name,
            value: Number(getScoreBySortKey(d, sortBy).toFixed(2)),
            status: 'reading',
          }))}
        />
      </div>

      {/* Ranked White-Space Opportunity Cards */}
      <div className="wipe-section">
        <div className="plate__head">
          <div>
            <h2 className="plate__title">
              {techMode
                ? `Ranked White-Space Opportunity Pockets (${filteredOpportunities.length})`
                : `Ranked Opportunity Pockets (${filteredOpportunities.length})`}
            </h2>
            <p className="plate__sub">
              {techMode
                ? 'Every pocket links directly to rc-d* role clusters, pat-* patent records, lit-* anchor papers, and a flagship repo hook.'
                : 'Each card links public hiring demand, patent search receipts, research papers, and a ready tool hook.'}
            </p>
          </div>
        </div>

        <div className="card-stack" data-testid="synthesis-opportunity-list">
          {filteredOpportunities.length === 0 && (
            <div className="plate plate--sand">
              <h3 className="plate__title">
                {techMode ? '0 opportunities match active wave + domain filter' : 'No opportunities match both filters'}
              </h3>
              <p className="plate__sub">
                {techMode
                  ? `Reset Wave or Domain scope to view all ${synthesis.opportunities.length} ranked pockets.`
                  : 'Switch back to All Waves or All Areas to inspect all opportunities.'}
              </p>
              <div className="hero-actions">
                <button
                  type="button"
                  className="btn-ink"
                  onClick={() => {
                    setWaveFilter('ALL');
                    onSelectDomain('ALL');
                  }}
                >
                  Show all opportunities
                </button>
              </div>
            </div>
          )}

          {filteredOpportunities.map((opp, idx) => {
            const activeScore = getScoreBySortKey(opp, sortBy);
            const telemetry = repoTelemetryMap.get(opp.flagship_repo);
            const receipt = opp.flagship_receipt;
            return (
              <article
                key={opp.opportunity_id}
                className="ledger-card state-verified"
                data-testid={`synthesis-card-${opp.opportunity_id}`}
              >
                <div className="ledger-card__head">
                  <div>
                    <div className="meta-row">
                      <span className="code-pill">
                        {techMode
                          ? `#${idx + 1} (Global #${opp.rank}) · ${opp.opportunity_id} · ${opp.domain_id} · ${opp.wave}`
                          : `Rank #${idx + 1} · ${DOMAIN_SPECS[opp.domain_id].plainTitle} · ${
                              opp.wave === 'wave-1'
                                ? 'Wave 1'
                                : opp.wave === 'wave-2'
                                ? 'Wave 2'
                                : opp.wave === 'wave-3'
                                ? 'Wave 3'
                                : 'Wave 4'
                            }`}
                      </span>
                      <StatusTag kind={toStatusTagKind(opp.evidence_tag)}>
                        {opp.evidence_tag}
                      </StatusTag>
                    </div>
                    <h3 className="ledger-card__title">
                      {techMode ? opp.title_technical : opp.title_plain}
                    </h3>
                  </div>

                  <div className="radar-score-badge" data-testid={`synthesis-score-${opp.opportunity_id}`}>
                    <span>{activeScore.toFixed(1)}</span>
                    <span className="radar-score-badge__unit">/ 100</span>
                  </div>
                </div>

                <p className="q-card__body">
                  {techMode ? opp.gap_summary_technical : opp.gap_summary_plain}
                </p>

                {/* 4 Sub-score Breakdown Bars */}
                <div className="subscore-grid">
                  <div className="subscore-cell">
                    <div className="subscore-cell__head">
                      <span>{techMode ? 'Hiring (0.30)' : 'Job Demand'}</span>
                      <span className="subscore-cell__val">{opp.sub_scores.hiring_demand_score.toFixed(1)}</span>
                    </div>
                    <ScoreMeter value={opp.sub_scores.hiring_demand_score} />
                  </div>
                  <div className="subscore-cell">
                    <div className="subscore-cell__head">
                      <span>{techMode ? 'Patent Gap (0.30)' : 'Open Patent'}</span>
                      <span className="subscore-cell__val">{opp.sub_scores.patent_white_space_score.toFixed(1)}</span>
                    </div>
                    <ScoreMeter value={opp.sub_scores.patent_white_space_score} />
                  </div>
                  <div className="subscore-cell">
                    <div className="subscore-cell__head">
                      <span>{techMode ? 'Literature (0.25)' : 'Research Gap'}</span>
                      <span className="subscore-cell__val">{opp.sub_scores.literature_bottleneck_score.toFixed(1)}</span>
                    </div>
                    <ScoreMeter value={opp.sub_scores.literature_bottleneck_score} />
                  </div>
                  <div className="subscore-cell">
                    <div className="subscore-cell__head">
                      <span>{techMode ? 'Flagship (0.15)' : 'Tool Fit'}</span>
                      <span className="subscore-cell__val">{opp.sub_scores.flagship_readiness_score.toFixed(1)}</span>
                    </div>
                    <ScoreMeter value={opp.sub_scores.flagship_readiness_score} />
                  </div>
                </div>

                {/* Traceable Foreign Keys & Flagship Hook */}
                <div className="radar-fk-grid">
                  <div className="drawer-section">
                    <h4>{techMode ? 'Linked Clusters & Entities' : 'Job Groups & Startups'}</h4>
                    <ul className="pill-list">
                      {opp.cluster_ids.map((cid) => (
                        <li key={cid} className="code-pill">
                          {cid}
                        </li>
                      ))}
                      {opp.entity_ids.map((eid) => (
                        <li key={eid} className="code-pill">
                          {eid}
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="drawer-section">
                    <h4>{techMode ? 'Linked Patents & Papers' : 'Patent Checks & Research Papers'}</h4>
                    <ul className="pill-list">
                      {opp.patent_entry_ids.map((pid) => (
                        <li key={pid} className="code-pill">
                          {pid}
                        </li>
                      ))}
                      {opp.paper_ids.map((litId) => (
                        <li key={litId} className="code-pill">
                          {litId}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>

                <div className="mono-box">
                  {techMode
                    ? `flagship_repo=${opp.flagship_repo} · hook=${opp.concrete_hook}`
                    : `Tool connection (${opp.flagship_repo}): ${opp.concrete_hook}`}
                </div>

                <div className="drawer-section" data-testid={`synthesis-receipt-${opp.opportunity_id}`}>
                  <h4>
                    {techMode
                      ? `Flagship Telemetry Receipt · ${receipt.repo_slug} (Readiness ${opp.sub_scores.flagship_readiness_score.toFixed(1)}/100)`
                      : `Verified Sibling Tool Receipt (${receipt.repo_slug})`}
                  </h4>
                  <p>
                    {techMode
                      ? `HEAD=${shortHash(receipt.git_head_sha)} · artifact=${receipt.artifact_path} (${shortHash(receipt.artifact_sha256)}) · ${receipt.ci_workflow_count} CI workflows${telemetry ? ` · ${telemetry.receipt_kind}` : ''}`
                      : `Code version ${shortHash(receipt.git_head_sha)} · Receipt file ${receipt.artifact_path} (${shortHash(receipt.artifact_sha256)}) · ${receipt.ci_workflow_count} automated test workflows`}
                  </p>
                </div>

                <div className="meta-row">
                  <span>
                    <strong>{techMode ? 'Limit:' : 'Does not show:'}</strong>{' '}
                    {opp.what_this_does_not_show}
                  </span>
                </div>

                <div className="radar-actions">
                  <button
                    type="button"
                    className="btn-ink"
                    data-testid={`synthesis-open-dossiers-${opp.opportunity_id}`}
                    onClick={() => onOpenDossiers(opp.domain_id, opp.entity_ids[0])}
                  >
                    {techMode ? `Open ${opp.domain_id} Dossiers →` : 'Open Startup Profiles →'}
                  </button>
                  <button
                    type="button"
                    className="btn-ink"
                    data-testid={`synthesis-open-patents-${opp.opportunity_id}`}
                    onClick={() => onOpenPatents(opp.domain_id, opp.patent_entry_ids[0])}
                  >
                    {techMode ? `Inspect ${opp.patent_entry_ids[0]} →` : 'Inspect Patent Checks →'}
                  </button>
                  <button
                    type="button"
                    className="btn-ink"
                    data-testid={`synthesis-open-literature-${opp.opportunity_id}`}
                    onClick={() => onOpenLiterature(opp.domain_id)}
                  >
                    {techMode ? `Read ${opp.domain_id} Papers →` : 'Read Anchor Papers →'}
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      </div>

      {/* Explicit Boundary Block */}
      <div className="boundary-box" data-testid="synthesis-what-this-does-not-show">
        <h3 className="boundary-box__title">What this does not show</h3>
        <p>{synthesis.what_this_does_not_show}</p>
      </div>
    </section>
  );
};
