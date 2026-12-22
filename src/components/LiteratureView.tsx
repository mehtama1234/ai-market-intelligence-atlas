import React, { useMemo, useState } from 'react';
import { StatusTag } from '@mehtama1234/signal-desk-ui';
import {
  crosswalk,
  DOMAIN_ORDER,
  DOMAIN_SPECS,
  formatCommercializationStatus,
  literature,
  toStatusTagKind,
} from '../data';
import type { DomainId } from '../types';

interface LiteratureViewProps {
  selectedDomain: DomainId | 'ALL';
  onSelectDomain: (domainId: DomainId | 'ALL') => void;
  onJumpToPatent: (domainId: DomainId, patentEntryId: string) => void;
  onReturnOverview: () => void;
  techMode: boolean;
}

const LENS_META = [
  { key: 'q1_problem', id: 'literature-q1', plainTitle: '1. What problem does this paper tackle?', techTitle: 'Q1 · Problem' },
  { key: 'q2_why_hard', id: 'literature-q2', plainTitle: '2. Why was it hard before?', techTitle: 'Q2 · Bottleneck' },
  { key: 'q3_mechanism', id: 'literature-q3', plainTitle: '3. How does the method work?', techTitle: 'Q3 · Mechanism' },
  { key: 'q4_why_care', id: 'literature-q4', plainTitle: '4. Why does it matter in practice?', techTitle: 'Q4 · Practical Impact' },
  { key: 'q5_commercialization_economics', id: 'literature-q5', plainTitle: '5. What are the costs and economics?', techTitle: 'Q5 · Commercialization Economics' },
  { key: 'q6_adoption_channel', id: 'literature-q6', plainTitle: '6. How do teams adopt it?', techTitle: 'Q6 · Adoption Channel' },
] as const;

export const LiteratureView: React.FC<LiteratureViewProps> = ({
  selectedDomain,
  onSelectDomain,
  onJumpToPatent,
  onReturnOverview,
  techMode,
}) => {
  const [selectedVenue, setSelectedVenue] = useState<string>('ALL');
  const [selectedPaperId, setSelectedPaperId] = useState<string>(
    literature.papers[0]?.paper_id ?? ''
  );

  const venues = useMemo(() => {
    const uniq = Array.from(new Set(literature.papers.map((p) => p.venue)));
    return uniq.sort();
  }, []);

  const roleLookup = useMemo(() => {
    const map = new Map<string, { plain: string; tech: string }>();
    for (const dom of crosswalk.domains) {
      for (const rc of dom.under_explored_role_clusters) {
        map.set(rc.cluster_id, { plain: rc.title_plain, tech: rc.title_technical });
      }
    }
    return map;
  }, []);

  const filteredPapers = literature.papers.filter((p) => {
    if (selectedDomain !== 'ALL' && p.domain_id !== selectedDomain) return false;
    if (selectedVenue !== 'ALL' && p.venue !== selectedVenue) return false;
    return true;
  });

  const activePaper =
    filteredPapers.find((p) => p.paper_id === selectedPaperId) ??
    filteredPapers[0] ??
    literature.papers[0];

  const velocitySummary = literature.velocity_summary;
  const domainAcceleratingHighlights =
    selectedDomain === 'ALL'
      ? velocitySummary.fastest_accelerating_by_domain
      : velocitySummary.fastest_accelerating_by_domain.filter(
          (item) => item.domain_id === selectedDomain
        );

  if (!activePaper) {
    return (
      <section className="plate">
        <p>No literature papers loaded yet.</p>
      </section>
    );
  }

  return (
    <section aria-labelledby="literature-heading">
      <div className="plate__head">
        <div>
          <p className="hero-kicker">
            {techMode
              ? `R4 LITERATURE LAYER · ${literature.papers.length} ANCHOR PAPERS · OPENALEX CITATION VELOCITY (${velocitySummary.reference_year})`
              : 'RESEARCH PAPERS, CITATION SPEED, AND TRANSLATION TIME'}
          </p>
          <h1 id="literature-heading" className="hero-title">
            {techMode ? (
              <>
                Conference &amp; journal anchor papers mapped to <em>7-Q commercialization &amp; patent gaps</em>
              </>
            ) : (
              <>
                Key AI papers explained simply, with <em>open bottlenecks and next roles</em>
              </>
            )}
          </h1>
        </div>
        <button
          type="button"
          className="btn-rust"
          data-testid="literature-back-overview-cta"
          onClick={onReturnOverview}
        >
          {techMode ? 'Return to Atlas Overview →' : 'Back to Overview →'}
        </button>
      </div>

      {/* Wave 5 Citation Velocity & Translation Lag KPI Strip */}
      <div className="kpi-strip" data-testid="literature-velocity-kpis">
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'TOTAL OPENALEX CITATIONS' : 'Total Paper Citations'}
          </span>
          <span className="kpi-card__val">{velocitySummary.total_citations.toLocaleString()}</span>
          <span className="kpi-card__sub">
            {techMode
              ? `Across ${literature.papers.length} papers (ref ${velocitySummary.reference_year})`
              : `Across ${literature.papers.length} key papers`}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'MEAN CITATIONS / YEAR' : 'Average Citations Per Year'}
          </span>
          <span className="kpi-card__val">{velocitySummary.mean_citations_per_year.toFixed(1)}</span>
          <span className="kpi-card__sub">
            {techMode ? 'Annualized velocity since pub year' : 'Yearly citation pace'}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'W4->W5 STATUS TRANSITIONS' : 'New Product Shifts'}
          </span>
          <span className="kpi-card__val">{velocitySummary.status_transitions_count}</span>
          <span className="kpi-card__sub">
            {techMode ? 'commercialization_status upgrades' : 'Papers newly turned into products'}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'ACTIVE PAPER VELOCITY' : 'Selected Paper Speed'}
          </span>
          <span className="kpi-card__val">{activePaper.citations_per_year.toFixed(1)}/yr</span>
          <span className="kpi-card__sub">
            {activePaper.translation_lag_years !== null
              ? techMode
                ? `${activePaper.cited_by_count.toLocaleString()} cites · ${activePaper.translation_lag_years}y lag`
                : `${activePaper.cited_by_count.toLocaleString()} citations · ${activePaper.translation_lag_years} yr to market`
              : techMode
              ? `${activePaper.cited_by_count.toLocaleString()} cites · academic_only`
              : `${activePaper.cited_by_count.toLocaleString()} citations · research only`}
          </span>
        </div>
      </div>

      {/* Domain & Venue Filter Controls */}
      <div className="filter-bar" role="group" aria-label="Filter papers by domain and venue">
        <button
          type="button"
          className={`btn-ink ${selectedDomain === 'ALL' ? 'is-selected' : ''}`}
          data-testid="literature-filter-ALL"
          onClick={() => onSelectDomain('ALL')}
        >
          {techMode ? `All (${literature.papers.length})` : `All (${literature.papers.length})`}
        </button>
        {DOMAIN_ORDER.map((domainId) => (
          <button
            key={domainId}
            type="button"
            className={`btn-ink ${selectedDomain === domainId ? 'is-selected' : ''}`}
            data-testid={`literature-filter-${domainId}`}
            onClick={() => onSelectDomain(domainId)}
          >
            {techMode ? domainId : DOMAIN_SPECS[domainId].plainTitle}
          </button>
        ))}

        <label className="context-strip__label" htmlFor="venue-filter-select">
          {techMode ? 'Venue:' : 'Conference / Journal:'}
        </label>
        <select
          id="venue-filter-select"
          className="context-strip__select"
          data-testid="literature-venue-select"
          value={selectedVenue}
          onChange={(e) => setSelectedVenue(e.target.value)}
        >
          <option value="ALL">All venues ({venues.length})</option>
          {venues.map((v) => (
            <option key={v} value={v}>
              {v}
            </option>
          ))}
        </select>
      </div>

      <div className="dossier-shell">
        {/* Paper Selector */}
        <aside className="plate" aria-label="Anchor paper selector">
          <h2 className="plate__title">
            {techMode ? `Anchor Papers (${filteredPapers.length})` : `Pick a Paper (${filteredPapers.length})`}
          </h2>
          <p className="plate__sub">
            {techMode ? 'Verified against OpenAlex / arXiv / EPMC.' : 'Click a paper to read its 7-question summary.'}
          </p>
          <div className="entity-list wipe-section">
            {filteredPapers.map((paper) => {
              const isSelected = paper.paper_id === activePaper.paper_id;
              return (
                <button
                  key={paper.paper_id}
                  type="button"
                  className={`entity-btn ${isSelected ? 'is-selected' : ''}`}
                  data-testid={`literature-pick-${paper.paper_id}`}
                  aria-pressed={isSelected}
                  onClick={() => setSelectedPaperId(paper.paper_id)}
                >
                  <span className="entity-btn__name">{paper.title}</span>
                  <span className="entity-btn__meta">
                    {techMode
                      ? `${paper.paper_id} · ${paper.venue} (${paper.year}) · ${paper.citations_per_year.toFixed(0)}/yr`
                      : `${DOMAIN_SPECS[paper.domain_id].plainTitle} · ${paper.year} · ${paper.citations_per_year.toFixed(0)} cites/yr`}
                  </span>
                </button>
              );
            })}
          </div>
        </aside>

        {/* Active Paper 7-Q Lens */}
        <div>
          <div className="plate">
            <div className="plate__head">
              <div>
                <p className="hero-kicker">
                  {techMode
                    ? `${activePaper.paper_id} · ${activePaper.domain_id} · ${activePaper.venue} (${activePaper.year})`
                    : `${DOMAIN_SPECS[activePaper.domain_id].plainTitle} · ${activePaper.venue} (${activePaper.year})`}
                </p>
                <h2 className="plate__title">{activePaper.title}</h2>
                <p className="plate__sub">{activePaper.authors.join(', ')}</p>
              </div>
              <StatusTag kind="public">
                {formatCommercializationStatus(activePaper.commercialization_status, techMode)}
              </StatusTag>
            </div>

            <div className="meta-row wipe-section" data-testid="literature-velocity-meta">
              <span className="code-pill">
                {techMode
                  ? `cited_by_count: ${activePaper.cited_by_count.toLocaleString()}`
                  : `${activePaper.cited_by_count.toLocaleString()} total citations`}
              </span>
              <span className="code-pill">
                {techMode
                  ? `citations_per_year: ${activePaper.citations_per_year.toFixed(2)}`
                  : `${activePaper.citations_per_year.toFixed(1)} citations per year`}
              </span>
              <span className="code-pill">
                {activePaper.translation_lag_years !== null
                  ? techMode
                    ? `translation_lag_years: ${activePaper.translation_lag_years} (comm ${activePaper.commercialization_year})`
                    : `Years to product: ${activePaper.translation_lag_years} (${activePaper.commercialization_year})`
                  : techMode
                  ? 'translation_lag_years: null (academic_only)'
                  : 'Not yet commercialized'}
              </span>
              {activePaper.commercialization_transition.changed && (
                <span className="status-chip state-verified">
                  {techMode
                    ? `${activePaper.commercialization_transition.from_status} -> ${activePaper.commercialization_transition.to_status}`
                    : 'Upgraded in Wave 5'}
                </span>
              )}
            </div>

            <div className="drawer-section wipe-section" data-testid="literature-transition-note">
              <h4>
                {techMode ? 'Wave 5 Commercialization Transition' : 'How This Research Moved to Practice'}
              </h4>
              <p>
                {techMode
                  ? activePaper.commercialization_transition.transition_note_technical
                  : activePaper.commercialization_transition.transition_note_plain}
              </p>
            </div>

            <div className="meta-row wipe-section" data-testid="literature-identifiers">
              {activePaper.identifiers.openalex_id && (
                <span className="code-pill">OpenAlex: {activePaper.identifiers.openalex_id}</span>
              )}
              {activePaper.identifiers.arxiv_id && (
                <span className="code-pill">arXiv: {activePaper.identifiers.arxiv_id}</span>
              )}
              {activePaper.identifiers.doi && (
                <span className="code-pill">DOI: {activePaper.identifiers.doi}</span>
              )}
              {activePaper.identifiers.pmcid && (
                <span className="code-pill">PMCID: {activePaper.identifiers.pmcid}</span>
              )}
              <a
                href={activePaper.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-link"
              >
                {techMode ? 'Open Verified Source Record' : 'Read Official Paper Record'}
              </a>
            </div>
          </div>

          <div className="q-grid">
            {LENS_META.map((meta) => {
              const q = activePaper.lens_7q[meta.key];
              return (
                <article key={meta.key} className="q-card" data-testid={meta.id}>
                  <div className="q-card__head">
                    <span className="q-card__kicker">
                      {techMode ? meta.techTitle : meta.plainTitle}
                    </span>
                    <StatusTag kind={toStatusTagKind(q.evidence_tag)}>{q.evidence_tag}</StatusTag>
                  </div>
                  <p className="q-card__body">{techMode ? q.technical : q.plain}</p>
                </article>
              );
            })}

            <article className="q-card q-card--wide state-verified" data-testid="literature-q7">
              <div className="q-card__head">
                <span className="q-card__kicker">
                  {techMode ? 'Q7 · Flagship Product Fit' : '7. How our own tools use this research'}
                </span>
                <StatusTag kind={toStatusTagKind(activePaper.lens_7q.q7_flagship_fit.evidence_tag)}>
                  {activePaper.lens_7q.q7_flagship_fit.evidence_tag}
                </StatusTag>
              </div>
              <p className="q-card__body">
                {techMode
                  ? activePaper.lens_7q.q7_flagship_fit.technical
                  : activePaper.lens_7q.q7_flagship_fit.plain}
              </p>
            </article>
          </div>

          <div className="split-grid wipe-section">
            <div className="plate">
              <h3 className="plate__title">
                {techMode ? 'Unsolved Bottlenecks & Downstream Roles' : 'Remaining Limits & Jobs Created'}
              </h3>
              <ul className="pill-list wipe-section">
                {activePaper.downstream_job_roles.map((clusterId) => {
                  const role = roleLookup.get(clusterId);
                  return (
                    <li key={clusterId} className="code-pill">
                      {techMode
                        ? `${clusterId}: ${role?.tech ?? clusterId}`
                        : role?.plain ?? clusterId}
                    </li>
                  );
                })}
              </ul>
              <ul className="wipe-section">
                {activePaper.unsolved_bottlenecks.map((b, idx) => (
                  <li key={idx}>{b}</li>
                ))}
              </ul>
            </div>

            <div className="plate plate--sand">
              <h3 className="plate__title">
                {techMode ? 'Linked Patent White-Space Opportunities' : 'Related Patent Opportunities'}
              </h3>
              <div className="card-stack wipe-section">
                {activePaper.downstream_patent_opportunities.map((opp) => (
                  <div key={opp.patent_entry_id} className="ledger-card state-waiting">
                    <div className="ledger-card__head">
                      <span className="code-pill">{opp.patent_entry_id}</span>
                      <button
                        type="button"
                        className="btn-ink"
                        onClick={() => onJumpToPatent(activePaper.domain_id, opp.patent_entry_id)}
                      >
                        {techMode ? 'Inspect Patent Entry →' : 'Open Patent Check →'}
                      </button>
                    </div>
                    <p className="q-card__body">{opp.opportunity_summary}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="plate wipe-section" data-testid="literature-velocity-highlights">
            <div className="plate__head">
              <div>
                <h3 className="plate__title">
                  {techMode
                    ? `Fastest-Accelerating Bottlenecks Across D1–D20 (${domainAcceleratingHighlights.length})`
                    : `Fastest-Moving Research Bottlenecks (${domainAcceleratingHighlights.length})`}
                </h3>
                <p className="plate__sub">
                  {techMode
                    ? 'Top citations_per_year paper per domain from velocity_summary.fastest_accelerating_by_domain.'
                    : 'Highest yearly citation papers in each area and the main problem still left unsolved.'}
                </p>
              </div>
              <StatusTag kind="public">
                {techMode ? `TOP ${velocitySummary.top_accelerating_bottlenecks.length} GLOBAL TRACKED` : 'Ranked by yearly speed'}
              </StatusTag>
            </div>

            <div className="atlas-table-wrap">
              <table className="atlas-table" data-testid="literature-velocity-table">
                <thead>
                  <tr>
                    <th>{techMode ? 'Domain' : 'Area'}</th>
                    <th>{techMode ? 'Fastest Paper' : 'Paper'}</th>
                    <th>{techMode ? 'Velocity / Total' : 'Speed & Citations'}</th>
                    <th>{techMode ? 'Lag & Status' : 'Time to Market'}</th>
                    <th>{techMode ? 'Top Bottleneck' : 'Remaining Bottleneck'}</th>
                  </tr>
                </thead>
                <tbody>
                  {domainAcceleratingHighlights.map((item) => (
                    <tr key={item.paper_id}>
                      <td>
                        <button
                          type="button"
                          className="btn-ink"
                          onClick={() => setSelectedPaperId(item.paper_id)}
                        >
                          {techMode ? item.domain_id : DOMAIN_SPECS[item.domain_id].plainTitle}
                        </button>
                      </td>
                      <td>
                        <strong>{item.title}</strong>
                      </td>
                      <td>
                        <strong>{item.citations_per_year.toFixed(1)}/yr</strong> ({item.cited_by_count.toLocaleString()})
                      </td>
                      <td>
                        {item.translation_lag_years !== null ? `${item.translation_lag_years}y` : '—'} ·{' '}
                        {formatCommercializationStatus(item.commercialization_status, techMode)}
                      </td>
                      <td>{item.top_bottleneck}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="boundary-box">
            <h3 className="boundary-box__title">What this does not show</h3>
            <p>
              {techMode
                ? 'Anchor papers represent foundational peer-reviewed or arXiv milestones, not a complete systematic meta-analysis of all concurrent work.'
                : `These six papers per area (${literature.papers.length} total) are key anchors, not every study ever written on the topic.`}
            </p>
          </div>
        </div>
      </div>
    </section>
  );
};
