import React, { useMemo, useState } from 'react';
import { StatusTag } from '@mehtama1234/signal-desk-ui';
import { BarChart } from '@mehtama1234/signal-desk-ui/charts';
import { DOMAIN_SPECS, longitudinal } from '../data';
import type { DomainId } from '../types';

export type DeltaDomainFilter = 'ALL' | 'compute_supply' | 'wave3_breakouts';
export type DeltaChartMode = 'postings_w3' | 'postings_w2' | 'score_w3' | 'score_w2';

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
  const [chartMode, setChartMode] = useState<DeltaChartMode>('postings_w3');

  const snapshots = longitudinal.snapshot_summaries;
  const w1 = snapshots.find((s) => s.wave === 'wave-1') ?? snapshots[0];
  const w2 = snapshots.find((s) => s.wave === 'wave-2') ?? snapshots[1];
  const w3 = snapshots.find((s) => s.wave === 'wave-3') ?? snapshots[2];
  const supply = longitudinal.supply_chain_signals;

  const filteredDomainDeltas = useMemo(() => {
    return longitudinal.domain_deltas.filter((d) => {
      if (deltaFilter === 'compute_supply') {
        return d.domain_id === 'D3' || d.domain_id === 'D8';
      }
      if (deltaFilter === 'wave3_breakouts') {
        return d.wave === 'wave-3';
      }
      return true;
    });
  }, [deltaFilter]);

  const filteredOpportunityDeltas = useMemo(() => {
    return longitudinal.opportunity_deltas.filter((opp) => {
      if (deltaFilter === 'compute_supply') {
        return opp.domain_id === 'D3' || opp.domain_id === 'D8';
      }
      if (deltaFilter === 'wave3_breakouts') {
        return opp.wave === 'wave-3';
      }
      return true;
    });
  }, [deltaFilter]);

  const chartBars = useMemo(() => {
    return filteredDomainDeltas.map((d) => {
      const label = techMode ? `${d.domain_id} · ${d.domain_name}` : d.domain_plain_name;
      if (chartMode === 'postings_w2') {
        return { label, value: d.postings_w2, status: 'reading' as const };
      }
      if (chartMode === 'score_w3') {
        return { label, value: Number(d.composite_score_w3.toFixed(2)), status: 'reading' as const };
      }
      if (chartMode === 'score_w2') {
        return {
          label,
          value: d.composite_score_w2 !== null ? Number(d.composite_score_w2.toFixed(2)) : null,
          status: 'reading' as const,
        };
      }
      return { label, value: d.postings_w3, status: 'reading' as const };
    });
  }, [filteredDomainDeltas, chartMode, techMode]);

  const supplyHooks = useMemo(() => {
    const hooks = new Set<string>(supply.chokepoint_counts.map((c) => c.flagship_hook));
    hooks.add('ai-hardware-analysis');
    hooks.add('inferlens-bench');
    hooks.add('gridcompute-os');
    hooks.add('agentic-commerce-os');
    return Array.from(hooks);
  }, [supply.chokepoint_counts]);

  return (
    <section aria-labelledby="longitudinal-heading">
      <div className="plate__head">
        <div>
          <p className="hero-kicker" data-testid="longitudinal-kicker">
            {techMode
              ? `WAVE 1–3 LONGITUDINAL DELTAS & T08/T04 SUPPLY CHAIN · ${longitudinal.hook_id}`
              : 'HOW THE ATLAS GREW AND WHERE CHIP SUPPLY BOTTLENECKS SIT'}
          </p>
          <h1
            id="longitudinal-heading"
            className="hero-title"
            data-testid="longitudinal-headline"
          >
            {techMode ? (
              <>
                Wave 1→3 snapshot deltas and <em>cross-border compute supply chain (T08 + T04)</em>
              </>
            ) : (
              <>
                How coverage expanded from 6 to 15 areas, plus <em>chip and server supply bottlenecks</em>
              </>
            )}
          </h1>
        </div>
        <button
          type="button"
          className="btn-rust"
          data-testid="longitudinal-primary-cta"
          onClick={() => onInspectDomain('D8')}
        >
          {techMode ? 'Inspect D8 Hardware Domain →' : 'Inspect Custom Chips Area →'}
        </button>
      </div>

      {/* 4 Reconciliation & Expansion KPI Cards */}
      <div className="kpi-strip" aria-label="Longitudinal expansion and supply chain totals">
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'POSTINGS RECONCILIATION' : 'Job Postings Reconciled'}
          </span>
          <span className="kpi-card__val">{w3.total_postings.toLocaleString()}</span>
          <span className="kpi-card__sub">
            {techMode
              ? `${w3.total_companies} companies · 0 double-counting across W1→W3`
              : `${w3.total_companies} companies · zero double-counting`}
          </span>
        </div>

        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'WAVE 1→3 DOMAIN GROWTH' : 'Areas Covered (Wave 1 to 3)'}
          </span>
          <span className="kpi-card__val">
            {w1.domains_count} → {w2.domains_count} → {w3.domains_count}
          </span>
          <span className="kpi-card__sub">
            {techMode
              ? `D1–D6 → D1–D11 → D1–D15 (${w3.opportunities_count} pockets)`
              : `Reached 15 areas and ${w3.opportunities_count} ranked gaps`}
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
            {w1.patent_entries_count} → {w2.patent_entries_count} → {w3.patent_entries_count}
          </span>
          <span className="kpi-card__sub">
            {techMode
              ? `${w3.verified_patents_count} verified / ${w3.negative_evidence_count} negative evidence`
              : `${w3.verified_patents_count} filings found · ${w3.negative_evidence_count} empty searches`}
          </span>
        </div>
      </div>

      {/* Wave 1 -> Wave 2 -> Wave 3 Snapshot Progression */}
      <div className="plate" data-testid="longitudinal-snapshots">
        <div className="plate__head">
          <div>
            <h2 className="plate__title">
              {techMode
                ? 'Wave 1 → Wave 2 → Wave 3 Snapshot Progression'
                : 'How the Atlas Expanded Across Three Waves'}
            </h2>
            <p className="plate__sub">
              {techMode
                ? 'Every wave preserves the 3,341-posting disjoint partition while breaking out specialized vertical cohorts.'
                : 'Each wave split broad buckets into clearer areas without counting any job ad twice.'}
            </p>
          </div>
          <StatusTag kind="public">
            {techMode ? `SQLITE SHA-256 VERIFIED` : 'Zero double-counting verified'}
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
                  {snap.literature_papers_count} {techMode ? 'papers' : 'papers'}
                </span>
                <span>
                  {snap.opportunities_count} {techMode ? 'pockets' : 'opportunities'}
                </span>
              </div>
            </article>
          ))}
        </div>
      </div>

      {/* Interactive Filter + Wave 2 vs Wave 3 Comparison BarChart */}
      <div className="filter-bar wipe-section" role="group" aria-label="Filter longitudinal deltas by domain group">
        <button
          type="button"
          className={`btn-ink ${deltaFilter === 'ALL' ? 'is-selected' : ''}`}
          data-testid="longitudinal-filter-ALL"
          onClick={() => setDeltaFilter('ALL')}
        >
          {techMode ? 'All Domains (D1–D15)' : 'All 15 Areas'}
        </button>
        <button
          type="button"
          className={`btn-ink ${deltaFilter === 'compute_supply' ? 'is-selected' : ''}`}
          data-testid="longitudinal-filter-supply"
          onClick={() => setDeltaFilter('compute_supply')}
        >
          {techMode ? 'Compute Supply (D3, D8)' : 'Chips & Serving (2 areas)'}
        </button>
        <button
          type="button"
          className={`btn-ink ${deltaFilter === 'wave3_breakouts' ? 'is-selected' : ''}`}
          data-testid="longitudinal-filter-wave3"
          onClick={() => setDeltaFilter('wave3_breakouts')}
        >
          {techMode ? 'Wave 3 Breakouts (D12–D15)' : 'New Wave 3 Areas (4 areas)'}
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
      </div>

      <div className="plate" data-testid="longitudinal-barchart">
        <BarChart
          title={
            chartMode === 'postings_w3'
              ? techMode
                ? 'Wave 3 Primary Postings by Domain'
                : 'Wave 3 Job Postings by Area'
              : chartMode === 'postings_w2'
              ? techMode
                ? 'Wave 2 Baseline Postings by Domain (Compare vs. W3)'
                : 'Wave 2 Job Postings Before Wave 3 Split'
              : chartMode === 'score_w3'
              ? techMode
                ? 'Wave 3 Composite White-Space Score (0–100)'
                : 'Wave 3 Opportunity Score by Area'
              : techMode
              ? 'Wave 2 Composite White-Space Score (D1–D11 Baseline)'
              : 'Wave 2 Opportunity Score Before Wave 3'
          }
          subtitle={
            techMode
              ? 'Toggle between Wave 2 baseline and Wave 3 counts/scores across the active domain filter.'
              : 'Switch between Wave 2 and Wave 3 buttons above to compare how counts and scores shifted.'
          }
          status="reading"
          max={chartMode === 'score_w3' || chartMode === 'score_w2' ? 100 : undefined}
          unit={chartMode === 'score_w3' || chartMode === 'score_w2' ? 'pts' : 'postings'}
          unitSingular={chartMode === 'score_w3' || chartMode === 'score_w2' ? 'pt' : 'posting'}
          axisTitle={
            chartMode === 'score_w3' || chartMode === 'score_w2'
              ? techMode
                ? 'Composite score (0–100)'
                : 'Score out of 100'
              : techMode
              ? 'Primary postings (n)'
              : 'Job postings'
          }
          source={
            techMode
              ? 'data/longitudinal.json (Wave 1 → Wave 2 → Wave 3)'
              : 'Wave 1 to Wave 3 snapshot records'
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
                ? 'Exact Wave 1 → Wave 2 → Wave 3 posting partition, patent additions, and composite score shifts.'
                : 'How job counts, patent checks, and scores changed from Wave 2 to Wave 3.'}
            </p>
          </div>
          <StatusTag kind="reading">
            {techMode ? 'W2→W3 NET POSTING DELTA = 0' : 'Exact partition preserved'}
          </StatusTag>
        </div>

        <div className="atlas-table-wrap">
          <table className="atlas-table" data-testid="longitudinal-domain-deltas-table">
            <thead>
              <tr>
                <th>{techMode ? 'Domain / Wave' : 'Area'}</th>
                <th>{techMode ? 'W1 → W2 → W3 Postings' : 'Jobs (W1 → W2 → W3)'}</th>
                <th>{techMode ? 'W2→W3 Δ' : 'Job Change'}</th>
                <th>{techMode ? 'Patents W2→W3' : 'Patents Change'}</th>
                <th>{techMode ? 'Score W2→W3' : 'Score Change'}</th>
                <th>{techMode ? 'Delta Summary' : 'What Changed'}</th>
              </tr>
            </thead>
            <tbody>
              {filteredDomainDeltas.map((d) => (
                <tr key={d.domain_id}>
                  <td>
                    <strong>{techMode ? `${d.domain_id} · ${d.domain_name}` : d.domain_plain_name}</strong>
                    <div className="muted-note">{d.wave}</div>
                  </td>
                  <td>
                    {d.postings_w1} → {d.postings_w2} → <strong>{d.postings_w3}</strong>
                  </td>
                  <td>
                    <span className="code-pill">{formatSignedNumber(d.posting_delta_w2_w3)}</span>
                  </td>
                  <td>
                    {d.verified_patents_w2} → {d.verified_patents_w3} (
                    {formatSignedNumber(d.patent_delta_w2_w3)})
                  </td>
                  <td>
                    {d.composite_score_w2 !== null ? d.composite_score_w2.toFixed(2) : '—'} →{' '}
                    <strong>{d.composite_score_w3.toFixed(2)}</strong> (
                    {formatSignedNumber(d.score_delta_w2_w3, 2)})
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
                ? 'Wave 2 vs. Wave 3 global rank and composite score shifts under the 0.30/0.30/0.25/0.15 rubric.'
                : 'Positive rank change means an opportunity moved higher in Wave 3; new entries show a dash for Wave 2.'}
            </p>
          </div>
        </div>

        <div className="delta-grid" data-testid="longitudinal-opportunity-deltas">
          {filteredOpportunityDeltas.map((opp) => (
            <article key={opp.opportunity_id} className="ledger-card state-verified">
              <div className="ledger-card__head">
                <span className="code-pill">
                  {techMode
                    ? `#${opp.rank_w3} (W2: ${opp.rank_w2 ?? 'new'}) · ${opp.opportunity_id} · ${opp.domain_id}`
                    : `Rank #${opp.rank_w3} · ${DOMAIN_SPECS[opp.domain_id].plainTitle}`}
                </span>
                <span className="status-chip state-verified">
                  {opp.rank_w2 === null
                    ? techMode
                      ? 'NEW IN W3'
                      : 'New in Wave 3'
                    : techMode
                    ? `Δ rank ${formatSignedNumber(opp.rank_delta_w2_w3)}`
                    : `Rank shift ${formatSignedNumber(opp.rank_delta_w2_w3)}`}
                </span>
              </div>
              <h3 className="ledger-card__title">
                {techMode ? opp.title_technical : opp.title_plain}
              </h3>
              <div className="meta-row">
                <span>
                  {techMode ? 'W3 score:' : 'Wave 3 score:'} <strong>{opp.score_w3.toFixed(2)}</strong>
                </span>
                <span>
                  {techMode ? 'W2 score:' : 'Wave 2 score:'}{' '}
                  {opp.score_w2 !== null ? opp.score_w2.toFixed(2) : '—'}
                </span>
                <span>
                  {techMode ? 'Score delta:' : 'Change:'}{' '}
                  {formatSignedNumber(opp.score_delta_w2_w3, 2)}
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
