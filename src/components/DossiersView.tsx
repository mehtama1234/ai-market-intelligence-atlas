import React from 'react';
import { StatusTag } from '@mehtama1234/signal-desk-ui';
import { DOMAIN_ORDER, DOMAIN_SPECS, dossiers, toStatusTagKind, WAVE5_ENTITY_IDS } from '../data';
import type { DomainId } from '../types';

interface DossiersViewProps {
  selectedDomain: DomainId | 'ALL';
  selectedEntityId: string;
  onSelectDomain: (domainId: DomainId | 'ALL') => void;
  onSelectEntity: (entityId: string) => void;
  onOpenPatents: (domainId: DomainId, entityId: string) => void;
  techMode: boolean;
}

const QUESTION_META = [
  { key: 'q1_problem', id: 'dossier-q1', plainTitle: '1. What problem are they solving?', techTitle: 'Q1 · Problem Formulation' },
  { key: 'q2_why_hard', id: 'dossier-q2', plainTitle: '2. Why is this genuinely hard?', techTitle: 'Q2 · Technical Bottleneck' },
  { key: 'q3_uvp_mechanism', id: 'dossier-q3', plainTitle: '3. How does their solution work?', techTitle: 'Q3 · UVP & Core Mechanism' },
  { key: 'q4_why_care', id: 'dossier-q4', plainTitle: '4. Why should anyone care?', techTitle: 'Q4 · Operational Impact' },
  { key: 'q5_business_model', id: 'dossier-q5', plainTitle: '5. How do they make money?', techTitle: 'Q5 · Business Model & Unit Economics' },
  { key: 'q6_distribution_wedges', id: 'dossier-q6', plainTitle: '6. How do they win customers?', techTitle: 'Q6 · Distribution Wedges' },
] as const;

export const DossiersView: React.FC<DossiersViewProps> = ({
  selectedDomain,
  selectedEntityId,
  onSelectDomain,
  onSelectEntity,
  onOpenPatents,
  techMode,
}) => {
  const filteredDossiers =
    selectedDomain === 'ALL'
      ? dossiers.dossiers
      : dossiers.dossiers.filter((d) => d.domain_id === selectedDomain);

  const activeDossier =
    filteredDossiers.find((d) => d.entity_id === selectedEntityId) ??
    filteredDossiers[0] ??
    dossiers.dossiers[0];

  if (!activeDossier) {
    return (
      <section className="plate">
        <p>No dossiers loaded yet.</p>
      </section>
    );
  }

  const spec = DOMAIN_SPECS[activeDossier.domain_id];
  const q7 = activeDossier.questions.q7_flagship_fit;

  return (
    <section aria-labelledby="dossiers-heading">
      <div className="plate__head">
        <div>
          <p className="hero-kicker">
            {techMode
              ? `R2 7-QUESTION DOSSIERS · ${dossiers.dossiers.length} ENTITIES (7 PER DOMAIN · ${WAVE5_ENTITY_IDS.size} W5 PROMOTED)`
              : 'PLAIN-LANGUAGE STARTUP PROFILES'}
          </p>
          <h1 id="dossiers-heading" className="hero-title">
            {techMode ? (
              <>
                Seven-question structured dossiers with <em>flagship integration hooks</em>
              </>
            ) : (
              <>
                Seven plain questions answered for every <em>startup and cluster</em>
              </>
            )}
          </h1>
        </div>
        <button
          type="button"
          className="btn-rust"
          data-testid="dossiers-open-patents-cta"
          onClick={() => onOpenPatents(activeDossier.domain_id, activeDossier.entity_id)}
        >
          {techMode
            ? `Check Patents for ${activeDossier.name} →`
            : `Check Patent Filings →`}
        </button>
      </div>

      {/* Domain filter bar */}
      <div className="filter-bar" role="group" aria-label="Filter dossiers by domain">
        <button
          type="button"
          className={`btn-ink ${selectedDomain === 'ALL' ? 'is-selected' : ''}`}
          data-testid="dossiers-filter-ALL"
          onClick={() => onSelectDomain('ALL')}
        >
          {techMode ? `All (${dossiers.dossiers.length})` : `All (${dossiers.dossiers.length})`}
        </button>
        {DOMAIN_ORDER.map((domainId) => {
          const domSpec = DOMAIN_SPECS[domainId];
          return (
            <button
              key={domainId}
              type="button"
              className={`btn-ink ${selectedDomain === domainId ? 'is-selected' : ''}`}
              data-testid={`dossiers-filter-${domainId}`}
              onClick={() => onSelectDomain(domainId)}
            >
              {techMode ? `${domainId} · ${domSpec.techTitle}` : domSpec.plainTitle}
            </button>
          );
        })}
      </div>

      <div className="dossier-shell">
        {/* Startup / Cluster Selector */}
        <aside className="plate" aria-label="Startup and cluster selector">
          <h2 className="plate__title">
            {techMode ? `Entities (${filteredDossiers.length})` : `Pick a Profile (${filteredDossiers.length})`}
          </h2>
          <p className="plate__sub">
            {techMode ? 'Click any Wave 1–5 startup or cluster.' : 'Select a company or group.'}
          </p>
          <div className="entity-list wipe-section">
            {filteredDossiers.map((item) => {
              const isSelected = item.entity_id === activeDossier.entity_id;
              const isWave5Promoted = WAVE5_ENTITY_IDS.has(item.entity_id);
              return (
                <button
                  key={item.entity_id}
                  type="button"
                  className={`entity-btn ${isSelected ? 'is-selected' : ''}`}
                  data-testid={`dossier-pick-${item.entity_id}`}
                  aria-pressed={isSelected}
                  onClick={() => onSelectEntity(item.entity_id)}
                >
                  <span className="entity-btn__name">
                    {item.name}
                    {isWave5Promoted
                      ? techMode
                        ? ' · [W5]'
                        : ' · Wave 5'
                      : ''}
                  </span>
                  <span className="entity-btn__meta">
                    {techMode
                      ? `${item.domain_id} · ${item.entity_kind} · ${item.sqlite_footprint.posting_count} jobs`
                      : `${DOMAIN_SPECS[item.domain_id].plainTitle} · ${item.sqlite_footprint.posting_count} job ads`}
                  </span>
                </button>
              );
            })}
          </div>
        </aside>

        {/* Active 7-Question Dossier */}
        <div>
          <div className="plate">
            <div className="plate__head">
              <div>
                <p className="hero-kicker">
                  {techMode
                    ? `${activeDossier.entity_id} · ${activeDossier.sl_theme} / ${activeDossier.sl_subtheme} · ${activeDossier.problem_type_id}`
                    : `${spec.plainTitle} · ${
                        activeDossier.entity_kind === 'cluster'
                          ? 'Group of similar startups'
                          : activeDossier.entity_kind === 'acquired_startup'
                          ? 'Acquired startup'
                          : activeDossier.entity_kind === 'external_startup'
                          ? 'External startup (outside main landscape set)'
                          : 'Independent startup'
                      }`}
                </p>
                <h2 className="plate__title">{activeDossier.name}</h2>
              </div>
              <StatusTag kind={toStatusTagKind(activeDossier.evidence_status)}>
                {activeDossier.evidence_status}
              </StatusTag>
            </div>

            <p className="q-card__body" data-testid="dossier-summary">
              {techMode
                ? activeDossier.technical_summary_code
                : activeDossier.layman_summary_plain}
            </p>

            <div className="meta-row wipe-section">
              <span className="code-pill">
                {techMode
                  ? `sqlite: ${activeDossier.sqlite_footprint.in_db ? 'YES' : 'NO'} (${
                      activeDossier.sqlite_footprint.posting_count
                    } postings, ${activeDossier.sqlite_footprint.themes.join(',') || 'none'})`
                  : activeDossier.sqlite_footprint.in_db
                  ? `${activeDossier.sqlite_footprint.posting_count} job ads in archive`
                  : 'Not listed directly in job archive'}
              </span>
              <span className="code-pill">
                {techMode
                  ? `flagship_repo: ${q7.flagship_repo}`
                  : `Pairs with: ${q7.flagship_repo}`}
              </span>
              {WAVE5_ENTITY_IDS.has(activeDossier.entity_id) && (
                <span className="code-pill" data-testid="dossier-wave5-badge">
                  {techMode ? 'wave=wave-5 (Tier-B -> Tier-A promoted)' : 'Wave 5 promoted startup'}
                </span>
              )}
            </div>
          </div>

          <div className="q-grid">
            {QUESTION_META.map((meta) => {
              const q = activeDossier.questions[meta.key];
              return (
                <article key={meta.key} className="q-card" data-testid={meta.id}>
                  <div className="q-card__head">
                    <span className="q-card__kicker">
                      {techMode ? meta.techTitle : meta.plainTitle}
                    </span>
                    <StatusTag kind={toStatusTagKind(q.evidence_tag)}>{q.evidence_tag}</StatusTag>
                  </div>
                  <p className="q-card__body">{techMode ? q.technical : q.plain}</p>
                  <p className="muted-note">
                    {techMode ? `Sources: ${q.sources.join(' · ')}` : `Source: ${q.sources[0]}`}
                  </p>
                </article>
              );
            })}

            {/* Q7 Flagship Product Fit */}
            <article className="q-card q-card--wide state-verified" data-testid="dossier-q7">
              <div className="q-card__head">
                <span className="q-card__kicker">
                  {techMode
                    ? `Q7 · Flagship Integration (${q7.flagship_repo} · ${q7.integration_mode})`
                    : `7. How our own tool (${q7.flagship_repo}) fits`}
                </span>
                <StatusTag kind={toStatusTagKind(q7.evidence_tag)}>{q7.evidence_tag}</StatusTag>
              </div>
              <p className="q-card__body">{techMode ? q7.technical : q7.plain}</p>
              <div className="mono-box">
                {techMode
                  ? `mode=${q7.integration_mode} · hook=${q7.concrete_hook}`
                  : `Connection point: ${q7.concrete_hook}`}
              </div>
            </article>
          </div>

          <div className="boundary-box">
            <h3 className="boundary-box__title">What this does not show</h3>
            <p>{activeDossier.what_this_does_not_show}</p>
          </div>
        </div>
      </div>
    </section>
  );
};
