import React, { useMemo, useState } from 'react';
import { StatusTag } from '@mehtama1234/signal-desk-ui';
import { DOMAIN_ORDER, DOMAIN_SPECS, startupUniverse } from '../data';
import type { DomainId, StartupUniverseEntry } from '../types';

interface StartupUniverseViewProps {
  selectedDomain: DomainId | 'ALL';
  onSelectDomain: (domainId: DomainId | 'ALL') => void;
  onOpenDossiers: (domainId: DomainId, entityId?: string) => void;
  techMode: boolean;
}

const PAGE_SIZE = 20;

function formatLabelSlug(slug: string): string {
  return slug
    .split('-')
    .map((part) => (part ? part[0].toUpperCase() + part.slice(1) : ''))
    .join(' ');
}

export const StartupUniverseView: React.FC<StartupUniverseViewProps> = ({
  selectedDomain,
  onSelectDomain,
  onOpenDossiers,
  techMode,
}) => {
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [themeFilter, setThemeFilter] = useState<string>('ALL');
  const [problemTypeFilter, setProblemTypeFilter] = useState<string>('ALL');
  const [tierFilter, setTierFilter] = useState<'ALL' | 'tier_a' | 'tier_b'>('ALL');
  const [strengthFilter, setStrengthFilter] = useState<'ALL' | 'strong' | 'moderate' | 'thin'>('ALL');
  const [page, setPage] = useState<number>(1);
  const [selectedCompanyId, setSelectedCompanyId] = useState<string>(
    startupUniverse.startups[0]?.company_id ?? ''
  );

  const linkedDossierCount = useMemo(
    () => startupUniverse.startups.filter((s) => s.tier_a_dossier_id !== null).length,
    []
  );

  const filteredStartups = useMemo<StartupUniverseEntry[]>(() => {
    const q = searchQuery.trim().toLowerCase();
    return startupUniverse.startups.filter((s) => {
      if (selectedDomain !== 'ALL' && s.domain_id !== selectedDomain) return false;
      if (themeFilter !== 'ALL' && s.sl_theme !== themeFilter) return false;
      if (problemTypeFilter !== 'ALL' && s.problem_type_id !== problemTypeFilter) return false;
      if (tierFilter !== 'ALL' && s.evidence_tier !== tierFilter) return false;
      if (strengthFilter !== 'ALL' && s.evidence_strength !== strengthFilter) return false;
      if (q) {
        const hay = `${s.name} ${s.slug} ${s.company_id} ${s.sl_theme} ${s.sl_subtheme} ${s.problem_type_id} ${s.north_star_plain} ${s.problem_summary} ${s.uvp_summary}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [selectedDomain, themeFilter, problemTypeFilter, tierFilter, strengthFilter, searchQuery]);

  const totalPages = Math.max(1, Math.ceil(filteredStartups.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);

  const pageItems = useMemo(() => {
    const start = (safePage - 1) * PAGE_SIZE;
    return filteredStartups.slice(start, start + PAGE_SIZE);
  }, [filteredStartups, safePage]);

  const activeStartup = useMemo(() => {
    return (
      filteredStartups.find((s) => s.company_id === selectedCompanyId) ??
      pageItems[0] ??
      null
    );
  }, [filteredStartups, selectedCompanyId, pageItems]);

  const resetAllFilters = () => {
    setSearchQuery('');
    setThemeFilter('ALL');
    setProblemTypeFilter('ALL');
    setTierFilter('ALL');
    setStrengthFilter('ALL');
    onSelectDomain('ALL');
    setPage(1);
  };

  return (
    <section aria-labelledby="universe-heading">
      <div className="plate__head">
        <div>
          <p className="hero-kicker" data-testid="universe-kicker">
            {techMode
              ? `R4 STARTUP UNIVERSE INDEX · ${startupUniverse.counts.total_startups} / ${startupUniverse.counts.total_startups} (${startupUniverse.counts.tier_a_count} TIER-A + ${startupUniverse.counts.tier_b_count} TIER-B)`
              : 'FULL 670 STARTUP DIRECTORY'}
          </p>
          <h1 id="universe-heading" className="hero-title" data-testid="universe-headline">
            {techMode ? (
              <>
                Complete 670-startup directory joining <em>Tier-A dossiers, Tier-B profiles, and 18 problem types</em>
              </>
            ) : (
              <>
                Search and filter all 670 tracked startups by <em>area, topic, and evidence depth</em>
              </>
            )}
          </h1>
        </div>
        <button
          type="button"
          className="btn-ink"
          data-testid="universe-reset-filters"
          onClick={resetAllFilters}
        >
          {techMode ? 'Reset All Facets' : 'Reset Filters'}
        </button>
      </div>

      {/* KPI Strip */}
      <div className="kpi-strip">
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'TOTAL STARTUPS INDEXED' : 'Total Startups Indexed'}
          </span>
          <span className="kpi-card__val">{startupUniverse.counts.total_startups}</span>
          <span className="kpi-card__sub">
            {techMode
              ? `${startupUniverse.counts.themes_count} SL themes · ${startupUniverse.counts.problem_types_count} problem types`
              : `${startupUniverse.counts.themes_count} topics · ${startupUniverse.counts.problem_types_count} problem groups`}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'TIER-A DEEP RECORDS' : 'Deep-Checked Startups'}
          </span>
          <span className="kpi-card__val">{startupUniverse.counts.tier_a_count}</span>
          <span className="kpi-card__sub">
            {techMode
              ? `4-pillar previews (${linkedDossierCount} linked to 7-Q dossiers)`
              : `4-part breakdown (${linkedDossierCount} linked to 7-Q dossiers)`}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'TIER-B NORMALIZED PROFILES' : 'Standard Profiles'}
          </span>
          <span className="kpi-card__val">{startupUniverse.counts.tier_b_count}</span>
          <span className="kpi-card__sub">
            {techMode ? 'Normalized Vision/Canvas/Problem summaries' : 'Clear goal and product summary'}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'MATCHING FILTERS' : 'Showing Now'}
          </span>
          <span className="kpi-card__val" data-testid="universe-filtered-count">
            {filteredStartups.length}
          </span>
          <span className="kpi-card__sub">
            Page {safePage} of {totalPages}
          </span>
        </div>
      </div>

      {/* Facet Controls */}
      <div className="plate plate--sand">
        <div className="universe-controls" role="group" aria-label="Filter startup directory">
          <div className="universe-field">
            <label className="context-strip__label" htmlFor="universe-search-input">
              {techMode ? 'Search name / slug / summary' : 'Search startups'}
            </label>
            <input
              id="universe-search-input"
              type="search"
              className="universe-input"
              data-testid="universe-search-input"
              placeholder={techMode ? 'e.g. Akto, Nuro, Goodfire, kernel...' : 'Search by company or topic...'}
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setPage(1);
              }}
            />
          </div>

          <div className="universe-field">
            <label className="context-strip__label" htmlFor="universe-domain-select">
              {techMode ? 'Domain (D1–D20)' : 'AI Area'}
            </label>
            <select
              id="universe-domain-select"
              className="universe-select"
              data-testid="universe-domain-select"
              value={selectedDomain}
              onChange={(e) => {
                onSelectDomain(e.target.value as DomainId | 'ALL');
                setPage(1);
              }}
            >
              <option value="ALL">{techMode ? 'All Domains (20)' : 'All 20 Areas'}</option>
              {DOMAIN_ORDER.map((id) => (
                <option key={id} value={id}>
                  {techMode ? `${id} · ${DOMAIN_SPECS[id].techTitle}` : DOMAIN_SPECS[id].plainTitle}
                </option>
              ))}
            </select>
          </div>

          <div className="universe-field">
            <label className="context-strip__label" htmlFor="universe-theme-select">
              {techMode ? `sl_theme (${startupUniverse.facets.themes.length})` : 'Topic Group'}
            </label>
            <select
              id="universe-theme-select"
              className="universe-select"
              data-testid="universe-theme-select"
              value={themeFilter}
              onChange={(e) => {
                setThemeFilter(e.target.value);
                setPage(1);
              }}
            >
              <option value="ALL">All themes ({startupUniverse.facets.themes.length})</option>
              {startupUniverse.facets.themes.map((t) => (
                <option key={t} value={t}>
                  {techMode ? t : formatLabelSlug(t)}
                </option>
              ))}
            </select>
          </div>

          <div className="universe-field">
            <label className="context-strip__label" htmlFor="universe-problem-select">
              {techMode
                ? `problem_type_id (${startupUniverse.facets.problem_types.length})`
                : 'Problem Type'}
            </label>
            <select
              id="universe-problem-select"
              className="universe-select"
              data-testid="universe-problem-select"
              value={problemTypeFilter}
              onChange={(e) => {
                setProblemTypeFilter(e.target.value);
                setPage(1);
              }}
            >
              <option value="ALL">
                All problem types ({startupUniverse.facets.problem_types.length})
              </option>
              {startupUniverse.facets.problem_types.map((pt) => (
                <option key={pt} value={pt}>
                  {techMode ? pt : formatLabelSlug(pt)}
                </option>
              ))}
            </select>
          </div>

          <div className="universe-field">
            <label className="context-strip__label" htmlFor="universe-tier-select">
              {techMode ? 'evidence_tier' : 'Profile Depth'}
            </label>
            <select
              id="universe-tier-select"
              className="universe-select"
              data-testid="universe-tier-select"
              value={tierFilter}
              onChange={(e) => {
                setTierFilter(e.target.value as 'ALL' | 'tier_a' | 'tier_b');
                setPage(1);
              }}
            >
              <option value="ALL">All tiers ({startupUniverse.counts.total_startups})</option>
              <option value="tier_a">
                {techMode
                  ? `tier_a (${startupUniverse.counts.tier_a_count})`
                  : `Deep-checked (${startupUniverse.counts.tier_a_count})`}
              </option>
              <option value="tier_b">
                {techMode
                  ? `tier_b (${startupUniverse.counts.tier_b_count})`
                  : `Standard profile (${startupUniverse.counts.tier_b_count})`}
              </option>
            </select>
          </div>
        </div>

        {/* Evidence Strength Quick Pills */}
        <div className="filter-bar" role="group" aria-label="Filter by evidence strength">
          <button
            type="button"
            className={`btn-ink ${strengthFilter === 'ALL' ? 'is-selected' : ''}`}
            data-testid="universe-strength-ALL"
            onClick={() => {
              setStrengthFilter('ALL');
              setPage(1);
            }}
          >
            {techMode ? 'All Strength' : 'Any Evidence Level'}
          </button>
          {(['strong', 'moderate', 'thin'] as const).map((level) => (
            <button
              key={level}
              type="button"
              className={`btn-ink ${strengthFilter === level ? 'is-selected' : ''}`}
              data-testid={`universe-strength-${level}`}
              onClick={() => {
                setStrengthFilter(level);
                setPage(1);
              }}
            >
              {techMode ? `strength=${level}` : `${formatLabelSlug(level)} evidence`}
            </button>
          ))}
        </div>
      </div>

      {/* Inline Preview Panel for Selected Startup (with 4-pillar Tier-A preview + conditional 7-Q Dossier link) */}
      {activeStartup && (
        <div className="plate wipe-section" data-testid="universe-detail-preview">
          <div className="plate__head">
            <div>
              <p className="hero-kicker">
                {techMode
                  ? `${activeStartup.company_id} · ${activeStartup.domain_id} · ${activeStartup.evidence_tier.toUpperCase()} · ${activeStartup.sl_theme} / ${activeStartup.sl_subtheme}`
                  : `${DOMAIN_SPECS[activeStartup.domain_id].plainTitle} · ${
                      activeStartup.evidence_tier === 'tier_a' ? 'Deep-checked startup' : 'Standard startup profile'
                    }`}
              </p>
              <h2 className="plate__title">{activeStartup.name}</h2>
              <p className="plate__sub">
                {techMode
                  ? `problem_type=${activeStartup.problem_type_id} · strength=${activeStartup.evidence_strength} · ${activeStartup.sources_count} sources · ${activeStartup.sqlite_posting_count} SQLite postings`
                  : `${formatLabelSlug(activeStartup.problem_type_id)} · ${activeStartup.sources_count} public sources · ${activeStartup.sqlite_posting_count} job ads in archive`}
              </p>
            </div>
            <div className="radar-actions">
              <StatusTag kind={activeStartup.evidence_tier === 'tier_a' ? 'public' : 'reading'}>
                {activeStartup.evidence_tier === 'tier_a'
                  ? techMode
                    ? 'TIER-A (4-PILLAR)'
                    : 'Deep-checked'
                  : techMode
                  ? 'TIER-B'
                  : 'Standard profile'}
              </StatusTag>
              {activeStartup.tier_a_dossier_id !== null && (
                <button
                  type="button"
                  className="btn-rust"
                  data-testid="universe-open-dossier-btn"
                  onClick={() =>
                    onOpenDossiers(activeStartup.domain_id, activeStartup.tier_a_dossier_id ?? undefined)
                  }
                >
                  {techMode
                    ? `Open 7-Q Dossier (${activeStartup.tier_a_dossier_id}) →`
                    : 'Open 7-Q Dossier →'}
                </button>
              )}
            </div>
          </div>

          <p className="q-card__body">{activeStartup.north_star_plain}</p>

          {activeStartup.four_pillar_summary ? (
            <div className="four-pillar-grid" data-testid="universe-four-pillar-preview">
              <div className="four-pillar-card">
                <h4>{techMode ? 'Pillar 1 · Problem' : '1. Problem Solved'}</h4>
                <p>{activeStartup.four_pillar_summary.problem}</p>
              </div>
              <div className="four-pillar-card">
                <h4>{techMode ? 'Pillar 2 · Mechanism' : '2. How It Works'}</h4>
                <p>{activeStartup.four_pillar_summary.mechanism}</p>
              </div>
              <div className="four-pillar-card">
                <h4>{techMode ? 'Pillar 3 · Business Model' : '3. Business Model'}</h4>
                <p>{activeStartup.four_pillar_summary.business_model}</p>
              </div>
              <div className="four-pillar-card">
                <h4>{techMode ? 'Pillar 4 · Evidence Boundary' : '4. Evidence Boundary'}</h4>
                <p>{activeStartup.four_pillar_summary.evidence_boundary}</p>
              </div>
            </div>
          ) : (
            <div className="four-pillar-grid" data-testid="universe-tier-b-preview">
              <div className="four-pillar-card">
                <h4>{techMode ? 'Problem Summary' : 'Problem Summary'}</h4>
                <p>{activeStartup.problem_summary}</p>
              </div>
              <div className="four-pillar-card">
                <h4>{techMode ? 'UVP Summary' : 'Main Value Proposition'}</h4>
                <p>{activeStartup.uvp_summary}</p>
              </div>
            </div>
          )}

          {activeStartup.evidence_tier === 'tier_a' && activeStartup.tier_a_dossier_id === null && (
            <p className="muted-note wipe-section" data-testid="universe-no-dossier-note">
              {techMode
                ? `Note: ${activeStartup.name} has SQLite overlap + 4-pillar profile but no standalone 7-Q dossier in dossiers.json.`
                : `Note: ${activeStartup.name} includes a 4-part profile here, with no separate 7-question dossier yet.`}
            </p>
          )}

          <p className="muted-note wipe-section">{activeStartup.what_this_does_not_show}</p>
        </div>
      )}

      {/* Paginated Startup Directory Grid */}
      <div className="wipe-section">
        {pageItems.length === 0 ? (
          <div className="plate plate--sand">
            <h2 className="plate__title">
              {techMode ? '0 startups match active filters' : 'No startups match your filters'}
            </h2>
            <p className="plate__sub">
              {techMode
                ? 'Clear search text or broaden domain/theme/problem_type filters.'
                : 'Try clearing the search box or resetting filters.'}
            </p>
            <div className="hero-actions">
              <button type="button" className="btn-ink" onClick={resetAllFilters}>
                Reset all filters
              </button>
            </div>
          </div>
        ) : (
          <div className="universe-grid" data-testid="universe-list">
            {pageItems.map((startup) => {
              const isSelected = activeStartup?.company_id === startup.company_id;
              return (
                <article
                  key={startup.company_id}
                  className={`universe-card ${
                    startup.evidence_tier === 'tier_a' ? 'state-verified' : 'state-waiting'
                  } ${isSelected ? 'is-selected' : ''}`}
                  data-testid={`universe-card-${startup.slug}`}
                >
                  <div className="ledger-card__head">
                    <div>
                      <div className="meta-row">
                        <span className="code-pill">
                          {techMode
                            ? `${startup.domain_id} · ${startup.evidence_tier}`
                            : DOMAIN_SPECS[startup.domain_id].plainTitle}
                        </span>
                        <span
                          className={`status-chip ${
                            startup.evidence_tier === 'tier_a' ? 'state-verified' : 'state-waiting'
                          }`}
                        >
                          {startup.evidence_tier === 'tier_a'
                            ? techMode
                              ? 'Tier-A'
                              : 'Deep-checked'
                            : techMode
                            ? 'Tier-B'
                            : 'Standard'}
                        </span>
                      </div>
                      <h3 className="ledger-card__title">{startup.name}</h3>
                    </div>

                    <button
                      type="button"
                      className="btn-ink"
                      data-testid={`universe-inspect-${startup.slug}`}
                      aria-pressed={isSelected}
                      onClick={() => setSelectedCompanyId(startup.company_id)}
                    >
                      {isSelected ? 'Selected' : techMode ? 'Preview' : 'Inspect'}
                    </button>
                  </div>

                  <p className="q-card__body">{startup.uvp_summary}</p>

                  <div className="meta-row">
                    <span>
                      {techMode ? startup.sl_theme : formatLabelSlug(startup.sl_theme)}
                    </span>
                    <span>·</span>
                    <span>
                      {techMode ? startup.evidence_strength : `${startup.evidence_strength} evidence`}
                    </span>
                    <span>·</span>
                    <span>{startup.sources_count} sources</span>
                    {startup.sqlite_posting_count > 0 && (
                      <>
                        <span>·</span>
                        <span>{startup.sqlite_posting_count} job ads</span>
                      </>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        )}

        {/* Pagination Bar */}
        {filteredStartups.length > 0 && (
          <div className="universe-pagination" data-testid="universe-pagination">
            <span className="muted-note">
              Showing {(safePage - 1) * PAGE_SIZE + 1}–
              {Math.min(safePage * PAGE_SIZE, filteredStartups.length)} of{' '}
              {filteredStartups.length} matching startups
            </span>
            <div className="hero-actions">
              <button
                type="button"
                className="btn-ink"
                data-testid="universe-prev-page"
                disabled={safePage <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                ← Previous
              </button>
              <span className="code-pill">
                Page {safePage} / {totalPages}
              </span>
              <button
                type="button"
                className="btn-ink"
                data-testid="universe-next-page"
                disabled={safePage >= totalPages}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              >
                Next →
              </button>
            </div>
          </div>
        )}
      </div>

      <div className="boundary-box" data-testid="universe-what-this-does-not-show">
        <h3 className="boundary-box__title">What this does not show</h3>
        <p>{startupUniverse.what_this_does_not_show}</p>
      </div>
    </section>
  );
};
