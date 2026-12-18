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
              ? `R4 LITERATURE LAYER · ${literature.papers.length} ANCHOR PAPERS · OPENALEX / ARXIV / EPMC`
              : 'RESEARCH PAPERS TRANSLATED TO JOBS AND PATENTS'}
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
                      ? `${paper.paper_id} · ${paper.venue} (${paper.year})`
                      : `${DOMAIN_SPECS[paper.domain_id].plainTitle} · ${paper.venue} (${paper.year})`}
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
