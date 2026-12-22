import React, { useMemo, useState } from 'react';
import { StatusTag } from '@mehtama1234/signal-desk-ui';
import { BarChart } from '@mehtama1234/signal-desk-ui/charts';
import { atsDeltas, DOMAIN_SPECS, flagshipTelemetry, longitudinal } from '../data';
import type { DomainId } from '../types';

export type DeltaDomainFilter =
  | 'ALL'
  | 'compute_supply'
  | 'wave3_breakouts'
  | 'wave4_breakouts';
export type DeltaChartMode =
  | 'postings_w5'
  | 'postings_w4'
  | 'postings_w3'
  | 'postings_w2'
  | 'score_w5'
  | 'score_w4'
  | 'score_w3'
  | 'score_w2'
  | 'ats_net_delta_w5';

interface LongitudinalViewProps {
  onInspectDomain: (domainId: DomainId) => void;
  onOpenSynthesis: (domainId?: DomainId) => void;
  onOpenDossiers: (domainId: DomainId) => void;
  techMode: boolean;
}

function formatSignedNumber(value: number | null, decimals = 0): string {
  if (value === null) return '—';
  const rounded = decimals > 0 ? value.toFixed(decimals) : String(value);
  if (value > 0) return `+${rounded}`;
  return rounded;
}

export const LongitudinalView: React.FC<LongitudinalViewProps> = ({
  onInspectDomain,
  onOpenSynthesis,
  onOpenDossiers,
  techMode,
}) => {
  const [deltaFilter, setDeltaFilter] = useState<DeltaDomainFilter>('ALL');
  const [chartMode, setChartMode] = useState<DeltaChartMode>('postings_w5');

  const snapshots = longitudinal.snapshot_summaries;
  const w1 = snapshots.find((s) => s.wave === 'wave-1') ?? snapshots[0];
  const w2 = snapshots.find((s) => s.wave === 'wave-2') ?? snapshots[1];
  const w3 = snapshots.find((s) => s.wave === 'wave-3') ?? snapshots[2];
  const w4 = snapshots.find((s) => s.wave === 'wave-4') ?? snapshots[3] ?? w3;
  const w5 = snapshots.find((s) => s.wave === 'wave-5') ?? snapshots[4] ?? w4;
  const supply = longitudinal.supply_chain_signals;

  const filteredDomainDeltas = useMemo(() => {
    return longitudinal.domain_deltas.filter((d) => {
      if (deltaFilter === 'compute_supply') {
        return d.domain_id === 'D3' || d.domain_id === 'D8' || d.domain_id === 'D19';
      }
      if (deltaFilter === 'wave3_breakouts') {
        return d.wave === 'wave-3';
      }
      if (deltaFilter === 'wave4_breakouts') {
        return d.wave === 'wave-4';
      }
      return true;
    });
  }, [deltaFilter]);

  const filteredOpportunityDeltas = useMemo(() => {
    return longitudinal.opportunity_deltas.filter((opp) => {
      if (deltaFilter === 'compute_supply') {
        return opp.domain_id === 'D3' || opp.domain_id === 'D8' || opp.domain_id === 'D19';
      }
      if (deltaFilter === 'wave3_breakouts') {
        return opp.wave === 'wave-3';
      }
      if (deltaFilter === 'wave4_breakouts') {
        return opp.wave === 'wave-4';
      }
      return true;
    });
  }, [deltaFilter]);

  const chartBars = useMemo(() => {
    return filteredDomainDeltas.map((d) => {
      const label = techMode ? `${d.domain_id} · ${d.domain_name}` : d.domain_plain_name;
      if (chartMode === 'postings_w5') {
        return { label, value: d.postings_w5, status: 'reading' as const };
      }
      if (chartMode === 'postings_w3') {
        return { label, value: d.postings_w3, status: 'reading' as const };
      }
      if (chartMode === 'postings_w2') {
        return { label, value: d.postings_w2, status: 'reading' as const };
      }
      if (chartMode === 'score_w5') {
        return { label, value: Number(d.composite_score_w5.toFixed(2)), status: 'reading' as const };
      }
      if (chartMode === 'score_w4') {
        return { label, value: Number(d.composite_score_w4.toFixed(2)), status: 'reading' as const };
      }
      if (chartMode === 'score_w3') {
        return {
          label,
          value: d.composite_score_w3 !== null ? Number(d.composite_score_w3.toFixed(2)) : null,
          status: 'reading' as const,
        };
      }
      if (chartMode === 'score_w2') {
        return {
          label,
          value: d.composite_score_w2 !== null ? Number(d.composite_score_w2.toFixed(2)) : null,
          status: 'reading' as const,
        };
      }
      if (chartMode === 'ats_net_delta_w5') {
        return { label, value: Math.max(0, d.live_ats_net_delta_w5), status: 'reading' as const };
      }
      return { label, value: d.postings_w4, status: 'reading' as const };
    });
  }, [filteredDomainDeltas, chartMode, techMode]);

  const supplyHooks = useMemo(() => {
    const hooks = new Set<string>(supply.chokepoint_counts.map((c) => c.flagship_hook));
    hooks.add('ai-hardware-analysis');
    hooks.add('inferlens-bench');
    hooks.add('llm-training-inference');
    hooks.add('inference-north-star');
    hooks.add('gridcompute-os');
    hooks.add('agentic-commerce-os');
    return Array.from(hooks);
  }, [supply.chokepoint_counts]);

  const isScoreChart =
    chartMode === 'score_w5' ||
    chartMode === 'score_w4' ||
    chartMode === 'score_w3' ||
    chartMode === 'score_w2';

  return (
    <section aria-labelledby="longitudinal-heading">
      <div className="plate__head">
        <div>
          <p className="hero-kicker" data-testid="longitudinal-kicker">
            {techMode
              ? `WAVE 1–5 LONGITUDINAL DELTAS & T08/T04 SUPPLY CHAIN · ${longitudinal.hook_id}`
              : 'HOW THE ATLAS GREW ACROSS FIVE WAVES AND WHERE CHIP BOTTLENECKS SIT'}
          </p>
          <h1
            id="longitudinal-heading"
            className="hero-title"
            data-testid="longitudinal-headline"
          >
            {techMode ? (
              <>
                Wave 1→5 snapshot deltas, live ATS refresh, and <em>compute supply chain (T08 + T04)</em>
              </>
            ) : (
              <>
                How coverage grew across five waves, plus <em>live job shifts and chip bottlenecks</em>
              </>
            )}
          </h1>
        </div>
        <button
          type="button"
          className="btn-rust"
          data-testid="longitudinal-primary-cta"
          onClick={() => onInspectDomain('D19')}
        >
          {techMode ? 'Inspect D19 Kernels & Training →' : 'Inspect Chip Kernels Area →'}
        </button>
      </div>

      {/* 4 Reconciliation & Expansion KPI Cards */}
      <div className="kpi-strip" aria-label="Longitudinal expansion and supply chain totals">
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'BASELINE & LIVE ATS DELTA' : 'Job Postings & Live Shift'}
          </span>
          <span className="kpi-card__val">{w5.total_postings.toLocaleString()}</span>
          <span className="kpi-card__sub">
            {techMode
              ? `${w5.total_companies} cos · live ATS ${atsDeltas.poll_summary.net_delta >= 0 ? `+${atsDeltas.poll_summary.net_delta.toLocaleString()}` : atsDeltas.poll_summary.net_delta.toLocaleString()} net`
              : `${w5.total_companies} companies · ${atsDeltas.poll_summary.live_postings_observed.toLocaleString()} live openings`}
          </span>
        </div>

        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'WAVE 1→5 DOSSIER GROWTH' : 'Startup Profiles (Wave 1 to 5)'}
          </span>
          <span className="kpi-card__val">
            {w1.dossiers_count} → {w4.dossiers_count} → {w5.dossiers_count}
          </span>
          <span className="kpi-card__sub">
            {techMode
              ? `${w5.domains_count} domains · ${w5.opportunities_count} pockets · ${flagshipTelemetry.totals.flagship_repos_count} receipts`
              : `20 areas · ${w5.opportunities_count} pockets · ${flagshipTelemetry.totals.flagship_repos_count} tool receipts`}
          </span>
        </div>

        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'COMPUTE SUPPLY CHAIN (T08+T04)' : 'Chips & Server Supply Pool'}
          </span>
          <span className="kpi-card__val">{supply.total_postings}</span>
          <span className="kpi-card__sub">
            {techMode
              ? `T08 ${supply.t08_postings} (${supply.t08_companies} cos) + T04 ${supply.t04_postings} (${supply.t04_companies} cos)`
              : `${supply.t08_postings} chip jobs + ${supply.t04_postings} serving jobs`}
          </span>
        </div>

        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'PATENT LEDGER EXPANSION' : 'Patent Checks Growth'}
          </span>
          <span className="kpi-card__val">
            {w1.patent_entries_count} → {w4.patent_entries_count} → {w5.patent_entries_count}
          </span>
          <span className="kpi-card__sub">
            {techMode
              ? `${w5.verified_patents_count} verified / ${w5.negative_evidence_count} negative evidence`
              : `${w5.verified_patents_count} filings found · ${w5.negative_evidence_count} empty searches`}
          </span>
        </div>
      </div>

      {/* Wave 1 -> Wave 2 -> Wave 3 -> Wave 4 Snapshot Progression */}
      <div className="plate" data-testid="longitudinal-snapshots">
        <div className="plate__head">
          <div>
            <h2 className="plate__title">
              {techMode
                ? 'Wave 1 → Wave 2 → Wave 3 → Wave 4 → Wave 5 Snapshot Progression'
                : 'How the Atlas Expanded Across Five Waves'}
            </h2>
            <p className="plate__sub">
              {techMode
                ? 'Every wave preserves the 3,341-posting disjoint partition while breaking out specialized technical and operational cohorts.'
                : 'Each wave split broad buckets into clearer areas without counting any job ad twice.'}
            </p>
          </div>
          <StatusTag kind="public">
            {techMode ? 'SQLITE SHA-256 VERIFIED' : 'Zero double-counting verified'}
          </StatusTag>
        </div>

        <div className="snapshot-grid">
          {snapshots.map((snap) => (
            <article key={snap.wave} className="ledger-card state-verified">
              <div className="ledger-card__head">
                <span className="code-pill">
                  {techMode ? `${snap.wave} · ${snap.snapshot_date}` : snap.wave.replace('-', ' ').toUpperCase()}
                </span>
                <span className="status-chip state-verified">
                  {snap.domains_count} {techMode ? 'domains' : 'areas'}
                </span>
              </div>
              <p className="q-card__body">
                {techMode ? snap.summary_technical : snap.summary_plain}
              </p>
              <div className="meta-row">
                <span>
                  {snap.dossiers_count} {techMode ? 'dossiers' : 'profiles'}
                </span>
                <span>
                  {snap.patent_entries_count} {techMode ? 'patents' : 'patent checks'}
                </span>
                <span>
                  {snap.literature_papers_count} papers
                </span>
                <span>
                  {snap.opportunities_count} {techMode ? 'pockets' : 'opportunities'}
                </span>
              </div>
            </article>
          ))}
        </div>
      </div>

      {/* Wave 5 Live ATS Delta & Flagship Telemetry Summary */}
      <div className="split-grid wipe-section" data-testid="longitudinal-wave5-telemetry">
        <div className="plate">
          <div className="plate__head">
            <div>
              <h2 className="plate__title">
                {techMode ? 'Wave 5 Live ATS Snapshot Summary' : 'Wave 5 Live Job-Board Summary'}
              </h2>
              <p className="plate__sub">
                {techMode ? atsDeltas.summary_technical : atsDeltas.summary_plain}
              </p>
            </div>
            <StatusTag kind="public">
              {techMode
                ? `${atsDeltas.poll_summary.boards_succeeded}/${atsDeltas.poll_summary.boards_attempted} BOARDS`
                : `${atsDeltas.poll_summary.boards_succeeded} boards checked`}
            </StatusTag>
          </div>
          <div className="meta-row">
            <span className="code-pill">
              {techMode
                ? `net_delta=${atsDeltas.poll_summary.net_delta >= 0 ? `+${atsDeltas.poll_summary.net_delta}` : atsDeltas.poll_summary.net_delta}`
                : `Net change: +${atsDeltas.poll_summary.net_delta.toLocaleString()}`}
            </span>
            <span className="code-pill">
              {techMode
                ? `churn=${atsDeltas.poll_summary.churn_rate_pct.toFixed(1)}%`
                : `Churn rate: ${atsDeltas.poll_summary.churn_rate_pct.toFixed(1)}%`}
            </span>
            <span className="code-pill">
              {techMode
                ? `custom_skipped=${atsDeltas.poll_summary.custom_portals_skipped}`
                : `${atsDeltas.poll_summary.custom_portals_skipped} custom sites skipped`}
            </span>
          </div>
        </div>

        <div className="plate plate--sand">
          <div className="plate__head">
            <div>
              <h2 className="plate__title">
                {techMode ? 'Wave 5 Flagship Telemetry Summary' : 'Wave 5 Tool Receipts Summary'}
              </h2>
              <p className="plate__sub">
                {techMode ? flagshipTelemetry.summary_technical : flagshipTelemetry.summary_plain}
              </p>
            </div>
            <StatusTag kind="public">
              {techMode
                ? `${flagshipTelemetry.totals.flagship_repos_count} FLAGSHIP · ${flagshipTelemetry.totals.total_ci_workflows} CI`
                : `${flagshipTelemetry.totals.flagship_repos_count} tools verified`}
            </StatusTag>
          </div>
          <div className="meta-row">
            <span className="code-pill">
              {techMode
                ? `git_head_sha=${flagshipTelemetry.totals.repos_with_git_head_sha}/${flagshipTelemetry.totals.total_repos_count}`
                : `${flagshipTelemetry.totals.repos_with_git_head_sha} code version stamps`}
            </span>
            <span className="code-pill">
              {techMode
                ? `artifact_sha256=${flagshipTelemetry.totals.repos_with_verified_artifact}/${flagshipTelemetry.totals.total_repos_count}`
                : `${flagshipTelemetry.totals.repos_with_verified_artifact} file fingerprints`}
            </span>
          </div>
        </div>
      </div>

      {/* Interactive Filter + Wave 2/3/4/5 Comparison BarChart */}
      <div className="filter-bar wipe-section" role="group" aria-label="Filter longitudinal deltas by domain group">
        <button
          type="button"
          className={`btn-ink ${deltaFilter === 'ALL' ? 'is-selected' : ''}`}
          data-testid="longitudinal-filter-ALL"
          onClick={() => setDeltaFilter('ALL')}
        >
          {techMode ? 'All Domains (D1–D20)' : 'All 20 Areas'}
        </button>
        <button
          type="button"
          className={`btn-ink ${deltaFilter === 'compute_supply' ? 'is-selected' : ''}`}
          data-testid="longitudinal-filter-supply"
          onClick={() => setDeltaFilter('compute_supply')}
        >
          {techMode ? 'Compute Supply (D3, D8, D19)' : 'Chips, Kernels & Serving (3 areas)'}
        </button>
        <button
          type="button"
          className={`btn-ink ${deltaFilter === 'wave3_breakouts' ? 'is-selected' : ''}`}
          data-testid="longitudinal-filter-wave3"
          onClick={() => setDeltaFilter('wave3_breakouts')}
        >
          {techMode ? 'Wave 3 Breakouts (D12–D15)' : 'Wave 3 Areas (4 areas)'}
        </button>
        <button
          type="button"
          className={`btn-ink ${deltaFilter === 'wave4_breakouts' ? 'is-selected' : ''}`}
          data-testid="longitudinal-filter-wave4"
          onClick={() => setDeltaFilter('wave4_breakouts')}
        >
          {techMode ? 'Wave 4 Breakouts (D16–D20)' : 'New Wave 4 Areas (5 areas)'}
        </button>

        <button
          type="button"
          className={`btn-ink ${chartMode === 'postings_w5' ? 'is-selected' : ''}`}
          data-testid="longitudinal-chart-postings-w5"
          onClick={() => setChartMode('postings_w5')}
        >
          {techMode ? 'Chart: W5 Baseline' : 'Chart: Wave 5 Baseline'}
        </button>
        <button
          type="button"
          className={`btn-ink ${chartMode === 'postings_w4' ? 'is-selected' : ''}`}
          data-testid="longitudinal-chart-postings-w4"
          onClick={() => setChartMode('postings_w4')}
        >
          {techMode ? 'Chart: W4 Postings' : 'Chart: Wave 4 Jobs'}
        </button>
        <button
          type="button"
          className={`btn-ink ${chartMode === 'postings_w3' ? 'is-selected' : ''}`}
          data-testid="longitudinal-chart-postings-w3"
          onClick={() => setChartMode('postings_w3')}
        >
          {techMode ? 'Chart: W3 Postings' : 'Chart: Wave 3 Jobs'}
        </button>
        <button
          type="button"
          className={`btn-ink ${chartMode === 'postings_w2' ? 'is-selected' : ''}`}
          data-testid="longitudinal-chart-postings-w2"
          onClick={() => setChartMode('postings_w2')}
        >
          {techMode ? 'Chart: W2 Postings' : 'Chart: Wave 2 Jobs'}
        </button>
        <button
          type="button"
          className={`btn-ink ${chartMode === 'score_w5' ? 'is-selected' : ''}`}
          data-testid="longitudinal-chart-score-w5"
          onClick={() => setChartMode('score_w5')}
        >
          {techMode ? 'Chart: W5 Score' : 'Chart: Wave 5 Score'}
        </button>
        <button
          type="button"
          className={`btn-ink ${chartMode === 'score_w4' ? 'is-selected' : ''}`}
          data-testid="longitudinal-chart-score-w4"
          onClick={() => setChartMode('score_w4')}
        >
          {techMode ? 'Chart: W4 Score' : 'Chart: Wave 4 Score'}
        </button>
        <button
          type="button"
          className={`btn-ink ${chartMode === 'score_w3' ? 'is-selected' : ''}`}
          data-testid="longitudinal-chart-score-w3"
          onClick={() => setChartMode('score_w3')}
        >
          {techMode ? 'Chart: W3 Score' : 'Chart: Wave 3 Score'}
        </button>
        <button
          type="button"
          className={`btn-ink ${chartMode === 'score_w2' ? 'is-selected' : ''}`}
          data-testid="longitudinal-chart-score-w2"
          onClick={() => setChartMode('score_w2')}
        >
          {techMode ? 'Chart: W2 Score' : 'Chart: Wave 2 Score'}
        </button>
        <button
          type="button"
          className={`btn-ink ${chartMode === 'ats_net_delta_w5' ? 'is-selected' : ''}`}
          data-testid="longitudinal-chart-ats-delta-w5"
          onClick={() => setChartMode('ats_net_delta_w5')}
        >
          {techMode ? 'Chart: W5 Live ATS Δ' : 'Chart: Live ATS Shift'}
        </button>
      </div>

      <div className="plate" data-testid="longitudinal-barchart">
        <BarChart
          title={
            chartMode === 'postings_w5'
              ? techMode
                ? 'Wave 5 Baseline Postings by Domain (D1–D20, Sum = 3,341)'
                : 'Wave 5 Baseline Job Postings by Area'
              : chartMode === 'postings_w4'
              ? techMode
                ? 'Wave 4 Primary Postings by Domain (D1–D20)'
                : 'Wave 4 Job Postings by Area'
              : chartMode === 'postings_w3'
              ? techMode
                ? 'Wave 3 Baseline Postings by Domain'
                : 'Wave 3 Job Postings Before Wave 4 Split'
              : chartMode === 'postings_w2'
              ? techMode
                ? 'Wave 2 Baseline Postings by Domain'
                : 'Wave 2 Job Postings Before Wave 3 Split'
              : chartMode === 'score_w5'
              ? techMode
                ? 'Wave 5 Composite White-Space Score (0–100, Receipt-Backed)'
                : 'Wave 5 Opportunity Score by Area'
              : chartMode === 'score_w4'
              ? techMode
                ? 'Wave 4 Composite White-Space Score (0–100)'
                : 'Wave 4 Opportunity Score by Area'
              : chartMode === 'score_w3'
              ? techMode
                ? 'Wave 3 Composite White-Space Score (D1–D15)'
                : 'Wave 3 Opportunity Score Before Wave 4'
              : chartMode === 'ats_net_delta_w5'
              ? techMode
                ? 'Wave 5 Live ATS Net Posting Delta by Domain (Polled Boards)'
                : 'Live Job-Board Net Change by Area'
              : techMode
              ? 'Wave 2 Composite White-Space Score (D1–D11 Baseline)'
              : 'Wave 2 Opportunity Score Before Wave 3'
          }
          subtitle={
            techMode
              ? 'Toggle between Wave 2–5 baseline counts, composite scores, and Wave 5 live ATS net deltas.'
              : 'Switch buttons above to compare Waves 2–5 counts, scores, and live job-board shifts.'
          }
          status="reading"
          max={isScoreChart ? 100 : undefined}
          unit={
            isScoreChart
              ? 'pts'
              : chartMode === 'ats_net_delta_w5'
              ? 'net jobs'
              : 'postings'
          }
          unitSingular={
            isScoreChart
              ? 'pt'
              : chartMode === 'ats_net_delta_w5'
              ? 'net job'
              : 'posting'
          }
          axisTitle={
            isScoreChart
              ? techMode
                ? 'Composite score (0–100)'
                : 'Score out of 100'
              : chartMode === 'ats_net_delta_w5'
              ? techMode
                ? 'Live ATS net delta (n)'
                : 'Live job-board net change'
              : techMode
              ? 'Primary postings (n)'
              : 'Job postings'
          }
          source={
            techMode
              ? 'data/longitudinal.json (Wave 1 → Wave 5)'
              : 'Wave 1 to Wave 5 snapshot records'
          }
          bars={chartBars}
        />
      </div>

      {/* Domain Deltas Table + Opportunity Rank Deltas */}
      <div className="plate wipe-section">
        <div className="plate__head">
          <div>
            <h2 className="plate__title">
              {techMode
                ? `Domain Snapshot Deltas (${filteredDomainDeltas.length})`
                : `Area Changes Across Waves (${filteredDomainDeltas.length})`}
            </h2>
            <p className="plate__sub">
              {techMode
                ? 'Exact Wave 1 → Wave 5 baseline partition (3,341), live ATS W5 net delta, patent additions, and composite score shifts.'
                : 'How baseline job counts, live job-board shifts, patent checks, and scores changed through Wave 5.'}
            </p>
          </div>
          <StatusTag kind="reading">
            {techMode ? 'W4→W5 BASELINE PARTITION = 3,341' : 'Exact baseline + live ATS delta'}
          </StatusTag>
        </div>

        <div className="atlas-table-wrap">
          <table className="atlas-table" data-testid="longitudinal-domain-deltas-table">
            <thead>
              <tr>
                <th>{techMode ? 'Domain / Wave' : 'Area'}</th>
                <th>{techMode ? 'W1 → W4 → W5 Baseline' : 'Baseline Jobs (W1 → W4 → W5)'}</th>
                <th>{techMode ? 'W5 Live ATS Δ' : 'Live ATS Shift'}</th>
                <th>{techMode ? 'Patents W4→W5' : 'Patents (W4→W5)'}</th>
                <th>{techMode ? 'Score W4→W5' : 'Score (W4→W5)'}</th>
                <th>{techMode ? 'Delta Summary' : 'What Changed'}</th>
              </tr>
            </thead>
            <tbody>
              {filteredDomainDeltas.map((d) => (
                <tr key={d.domain_id}>
                  <td>
                    <strong>{techMode ? `${d.domain_id} · ${d.domain_name}` : d.domain_plain_name}</strong>
                    <div className="muted-note">
                      {d.wave} · {d.dossiers_w5} dossiers
                    </div>
                  </td>
                  <td>
                    {d.postings_w1} → {d.postings_w4} → <strong>{d.postings_w5}</strong>
                  </td>
                  <td>
                    <span className="code-pill">
                      {formatSignedNumber(d.live_ats_net_delta_w5)} ({d.live_ats_churn_pct_w5.toFixed(0)}%)
                    </span>
                  </td>
                  <td>
                    {d.verified_patents_w4} → {d.verified_patents_w5} (
                    {formatSignedNumber(d.verified_patents_w5 - d.verified_patents_w4)})
                  </td>
                  <td>
                    {d.composite_score_w4.toFixed(2)} →{' '}
                    <strong>{d.composite_score_w5.toFixed(2)}</strong> (
                    {formatSignedNumber(d.score_delta_w4_w5, 2)})
                  </td>
                  <td>{techMode ? d.delta_note_technical : d.delta_note_plain}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Cross-Border Compute Supply Chain Panel (T08 + T04) */}
      <div className="plate plate--sand wipe-section" data-testid="longitudinal-supply-chain">
        <div className="plate__head">
          <div>
            <p className="hero-kicker">
              {techMode
                ? `CROSS-BORDER COMPUTE SUPPLY CHAIN · ${supply.target_themes.join(' + ')} (${supply.total_postings} POSTINGS)`
                : 'CHIPS, SERVERS, AND CROSS-BORDER SUPPLY BOTTLENECKS'}
            </p>
            <h2 className="plate__title">
              {techMode
                ? 'Hardware & Inference Supply-Chain Chokepoints (T08 + T04)'
                : 'Where Chip and Server Hiring Faces Real-World Bottlenecks'}
            </h2>
            <p className="plate__sub">
              {techMode ? supply.supply_chain_summary_technical : supply.supply_chain_summary_plain}
            </p>
          </div>
          <StatusTag kind="public">
            {techMode
              ? `${supply.capture_window.first_seen_min}..${supply.capture_window.last_seen_max} · ${supply.capture_window.multi_cycle_postings} multi-cycle`
              : `${supply.capture_window.multi_cycle_postings} repeat listings`}
          </StatusTag>
        </div>

        <h3 className="q-card__kicker">
          {techMode ? '5 Supply-Chain Chokepoints' : 'Five Supply Bottlenecks Tracked'}
        </h3>
        <div className="supply-grid" data-testid="supply-chokepoint-grid">
          {supply.chokepoint_counts.map((cp) => (
            <article
              key={cp.chokepoint_id}
              className="ledger-card state-verified"
              data-testid={`supply-chokepoint-${cp.chokepoint_id}`}
            >
              <div className="ledger-card__head">
                <span className="code-pill">
                  {techMode ? cp.chokepoint_id : cp.flagship_hook}
                </span>
                <span className="status-chip state-verified">
                  {cp.posting_mentions} {techMode ? 'mentions' : 'job mentions'}
                </span>
              </div>
              <h4 className="ledger-card__title">
                {techMode ? cp.label_technical : cp.label_plain}
              </h4>
              <div className="meta-row">
                <span>
                  {cp.company_count} {techMode ? 'companies' : 'companies hiring'}
                </span>
                <span>
                  {techMode ? `hook: ${cp.flagship_hook}` : `Tool: ${cp.flagship_hook}`}
                </span>
              </div>
            </article>
          ))}
        </div>

        <div className="split-grid wipe-section">
          <div className="plate">
            <h3 className="plate__title">
              {techMode ? 'Regional Hiring Footprints (3 Hubs)' : 'Where These Roles Are Located'}
            </h3>
            <p className="plate__sub">
              {techMode
                ? 'Explicit city/region hub mentions observed inside T08 and T04 postings.'
                : 'Cities and regions named directly inside public hardware and server job ads.'}
            </p>
            <div className="card-stack wipe-section" data-testid="supply-regional-footprints">
              {supply.regional_footprints.map((reg) => (
                <div key={reg.region_id} className="ledger-card state-waiting">
                  <div className="ledger-card__head">
                    <strong>{techMode ? reg.label_technical : reg.label_plain}</strong>
                    <span className="code-pill">
                      {reg.posting_mentions} {techMode ? 'mentions' : 'ads'}
                    </span>
                  </div>
                  <p className="muted-note">
                    {techMode
                      ? `Companies: ${reg.example_companies.join(', ')}`
                      : `Example companies: ${reg.example_companies.join(', ')}`}
                  </p>
                </div>
              ))}
            </div>
          </div>

          <div className="plate">
            <h3 className="plate__title">
              {techMode
                ? 'Patent Jurisdiction Mix & Supply-Chain Flagship Hooks'
                : 'Where Patents Are Filed and Ready Software Hooks'}
            </h3>
            <p className="plate__sub">
              {techMode
                ? 'Verified filing registry distribution across the corpus and linked sibling tools.'
                : 'Breakdown of public patent offices across verified filings and connected tools.'}
            </p>

            <div className="jurisdiction-grid wipe-section" data-testid="supply-jurisdiction-mix">
              <div className="subscore-cell">
                <span className="q-card__kicker">USPTO</span>
                <span className="kpi-card__val">{supply.patent_jurisdiction_mix.USPTO}</span>
              </div>
              <div className="subscore-cell">
                <span className="q-card__kicker">EPO</span>
                <span className="kpi-card__val">{supply.patent_jurisdiction_mix.EPO}</span>
              </div>
              <div className="subscore-cell">
                <span className="q-card__kicker">WIPO</span>
                <span className="kpi-card__val">{supply.patent_jurisdiction_mix.WIPO}</span>
              </div>
              <div className="subscore-cell">
                <span className="q-card__kicker">Google Patents</span>
                <span className="kpi-card__val">{supply.patent_jurisdiction_mix.Google_Patents}</span>
              </div>
            </div>

            <ul className="pill-list wipe-section" data-testid="supply-flagship-hooks">
              {supplyHooks.map((hook) => (
                <li key={hook} className="code-pill">
                  {hook}
                </li>
              ))}
            </ul>

            <div className="radar-actions wipe-section">
              <button
                type="button"
                className="btn-ink"
                data-testid="longitudinal-open-d8-dossiers"
                onClick={() => onOpenDossiers('D8')}
              >
                {techMode ? 'Open D8 Silicon Dossiers →' : 'Read Chip Startup Profiles →'}
              </button>
              <button
                type="button"
                className="btn-ink"
                data-testid="longitudinal-open-d19-dossiers"
                onClick={() => onOpenDossiers('D19')}
              >
                {techMode ? 'Open D19 Kernel Dossiers →' : 'Read Kernel Startup Profiles →'}
              </button>
              <button
                type="button"
                className="btn-ink"
                data-testid="longitudinal-open-d3-synthesis"
                onClick={() => onOpenSynthesis('D3')}
              >
                {techMode ? 'Open D3 in Radar →' : 'See Server Gaps in Radar →'}
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Opportunity Rank Deltas List */}
      <div className="plate wipe-section">
        <div className="plate__head">
          <div>
            <h2 className="plate__title">
              {techMode
                ? `Opportunity Rank Deltas (${filteredOpportunityDeltas.length})`
                : `How Ranked Opportunities Shifted (${filteredOpportunityDeltas.length})`}
            </h2>
            <p className="plate__sub">
              {techMode
                ? 'Wave 4 vs. Wave 5 global rank and composite score shifts under the receipt-backed 0.30/0.30/0.25/0.15 rubric.'
                : 'Positive rank change means an opportunity moved higher in Wave 5 under verified tool receipts.'}
            </p>
          </div>
        </div>

        <div className="delta-grid" data-testid="longitudinal-opportunity-deltas">
          {filteredOpportunityDeltas.map((opp) => (
            <article key={opp.opportunity_id} className="ledger-card state-verified">
              <div className="ledger-card__head">
                <span className="code-pill">
                  {techMode
                    ? `#${opp.rank_w5} (W4: #${opp.rank_w4}) · ${opp.opportunity_id} · ${opp.domain_id}`
                    : `Rank #${opp.rank_w5} (was #${opp.rank_w4}) · ${DOMAIN_SPECS[opp.domain_id].plainTitle}`}
                </span>
                <span className="status-chip state-verified">
                  {techMode
                    ? `Δ rank W4→W5 ${formatSignedNumber(opp.rank_delta_w4_w5)}`
                    : `Rank shift ${formatSignedNumber(opp.rank_delta_w4_w5)}`}
                </span>
              </div>
              <h3 className="ledger-card__title">
                {techMode ? opp.title_technical : opp.title_plain}
              </h3>
              <div className="meta-row">
                <span>
                  {techMode ? 'W5 score:' : 'Wave 5 score:'} <strong>{opp.score_w5.toFixed(2)}</strong>
                </span>
                <span>
                  {techMode ? 'W4 score:' : 'Wave 4 score:'} {opp.score_w4.toFixed(2)}
                </span>
                <span>
                  {techMode ? 'W4→W5 delta:' : 'Change:'}{' '}
                  {formatSignedNumber(opp.score_delta_w4_w5, 2)}
                </span>
              </div>
            </article>
          ))}
        </div>
      </div>

      {/* Explicit Scope Boundary */}
      <div className="boundary-box" data-testid="longitudinal-what-this-does-not-show">
        <h3 className="boundary-box__title">What this does not show</h3>
        <p>{longitudinal.what_this_does_not_show}</p>
      </div>
    </section>
  );
};
