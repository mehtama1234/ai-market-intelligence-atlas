import React from 'react';
import { StatusTag } from '@mehtama1234/signal-desk-ui';
import { RevealPair } from '@mehtama1234/signal-desk-ui/story';
import { atlasState, crosswalk, DOMAIN_ORDER, DOMAIN_SPECS, dossiers, literature, patents, roleMatrix, startupUniverse, synthesis } from '../data';
import type { DomainId } from '../types';

interface OverviewViewProps {
  techMode: boolean;
  onExploreDomains: (domainId?: DomainId) => void;
}

export const OverviewView: React.FC<OverviewViewProps> = ({
  techMode,
  onExploreDomains,
}) => {
  const dossierCount = dossiers.dossiers?.length ?? atlasState.metrics.dossiers_count;
  const patentCount = patents.entries?.length ?? atlasState.metrics.patent_entries_count;
  const paperCount = literature.papers?.length ?? atlasState.metrics.literature_papers_count;
  const domainCount = crosswalk.domains?.length ?? 20;
  const startupCount = startupUniverse.counts?.total_startups ?? atlasState.metrics.startup_universe_count;
  const oppCount = synthesis.opportunities?.length ?? atlasState.metrics.synthesis_opportunities_count;

  return (
    <section aria-labelledby="overview-heading">
      <div className="hero-grid">
        <div>
          <p className="hero-kicker" data-testid="overview-kicker">
            {techMode
              ? `WAVE 1–4 CORPUS · R1–R5 · 3,341 POSTINGS / 389 COMPANIES / ${domainCount} DOMAINS / ${startupCount} STARTUPS`
              : 'WHAT THIS ATLAS DOES, AND WHAT IS VERIFIED'}
          </p>
          <h1
            id="overview-heading"
            className="hero-title"
            data-testid="overview-headline"
          >
            {techMode ? (
              <>
                Twenty-domain AI market intelligence across <em>jobs, {roleMatrix.job_families.length}×{domainCount} matrix, {startupCount} startups, patents, and papers</em>
              </>
            ) : (
              <>
                Plain-language map of AI work, startups, <em>patents, and research</em>
              </>
            )}
          </h1>

          <div className="hero-pitch" data-testid="overview-pitch">
            {techMode ? (
              <>
                <p>
                  Wave 1–4 reconcile {crosswalk.totals.unique_postings.toLocaleString()} unique job
                  postings across {crosswalk.totals.unique_companies} companies,{' '}
                  {crosswalk.totals.controlled_themes} controlled themes (T01–T15),{' '}
                  {roleMatrix.job_families.length} job families, and{' '}
                  {crosswalk.totals.portfolio_packages} portfolio packages into domains D1–D20.
                </p>
                <p>
                  Every domain binds {dossierCount} 7-Q dossiers, {startupCount} indexed startups
                  ({startupUniverse.counts.tier_a_count} Tier-A + {startupUniverse.counts.tier_b_count} Tier-B),{' '}
                  {patentCount} patent and negative-evidence records, {paperCount} verified anchor
                  papers, and {oppCount} ranked white-space pockets.
                </p>
              </>
            ) : (
              <>
                <p>
                  This guide connects what companies are hiring for with what AI startups build,
                  patent, and publish.
                </p>
                <p>
                  Every claim shows its evidence source, and blank patent searches are recorded
                  openly instead of hidden.
                </p>
                <p>
                  You can switch between everyday words and specialist codes at any time from the
                  top bar.
                </p>
              </>
            )}
          </div>

          <div className="hero-actions">
            <button
              type="button"
              className="btn-rust"
              data-testid="overview-primary-cta"
              onClick={() => onExploreDomains('D1')}
            >
              {techMode ? 'Inspect D1–D20 Architecture →' : 'Explore 20 Domains →'}
            </button>
            <StatusTag kind="public">
              {techMode
                ? `${crosswalk.totals.unique_postings} POSTINGS · SHA-256 VERIFIED`
                : 'Public evidence · Sources checked'}
            </StatusTag>
          </div>
        </div>

        <div className="plate" aria-label="Twenty Wave 1 to Wave 4 domain readiness">
          <div className="plate__head">
            <div>
              <h2 className="plate__title">
                {techMode ? 'Wave 1–4 Domain Coverage (D1–D20)' : 'Twenty AI Areas Covered'}
              </h2>
              <p className="plate__sub">
                {techMode
                  ? 'All 20 domains (D1–D6 W1, D7–D11 W2, D12–D15 W3, D16–D20 W4) are disjointly reconciled.'
                  : 'Click any area to inspect its diagram, startups, and product fit.'}
              </p>
            </div>
          </div>

          <div className="readiness-grid" data-testid="overview-domain-tiles">
            {DOMAIN_ORDER.map((domainId) => {
              const domain = crosswalk.domains.find((d) => d.domain_id === domainId);
              const spec = DOMAIN_SPECS[domainId];
              return (
                <button
                  key={domainId}
                  type="button"
                  className="domain-tile state-verified"
                  data-testid={`overview-tile-${domainId}`}
                  onClick={() => onExploreDomains(domainId)}
                >
                  <div className="domain-tile__top">
                    <span className="domain-tile__name">
                      {techMode ? `${domainId} · ${spec.techTitle}` : spec.plainTitle}
                    </span>
                    <span className="domain-tile__count">
                      {domain ? `${domain.primary_postings_count} jobs` : '0 jobs'}
                    </span>
                  </div>
                  <p className="domain-tile__desc">
                    {techMode
                      ? `${spec.wave} · ${domain?.primary_theme_ids.join(', ') ?? ''} · ${domain?.unique_companies_count ?? 0} cos`
                      : `${domain?.unique_companies_count ?? 0} companies hiring · 6 startups`}
                  </p>
                </button>
              );
            })}
          </div>
        </div>
      </div>

      <div className="kpi-strip" aria-label="Corpus accounting totals">
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'EXPANSION.SQLITE POSTINGS' : 'Job Postings Checked'}
          </span>
          <span className="kpi-card__val">
            {crosswalk.totals.unique_postings.toLocaleString()}
          </span>
          <span className="kpi-card__sub">
            {techMode
              ? `${crosswalk.totals.unique_companies} unique companies · 15 themes`
              : `Across ${crosswalk.totals.unique_companies} companies`}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? '7-Q STARTUP DOSSIERS' : 'Startup Profiles'}
          </span>
          <span className="kpi-card__val">{dossierCount}</span>
          <span className="kpi-card__sub">
            {techMode ? `6 entities × ${domainCount} domains · ${startupCount} directory` : `Six profiles in each of ${domainCount} areas`}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'PATENT & NEGATIVE EVIDENCE' : 'Patent Checks'}
          </span>
          <span className="kpi-card__val">{patentCount}</span>
          <span className="kpi-card__sub">
            {techMode
              ? 'USPTO / EPO / WIPO / Google Patents'
              : 'Filings and honest zero-result checks'}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'ANCHOR PAPERS (R4)' : 'Research Papers'}
          </span>
          <span className="kpi-card__val">{paperCount}</span>
          <span className="kpi-card__sub">
            {techMode ? 'OpenAlex / arXiv / EPMC · 7-Q lens' : 'Linked to jobs and patent gaps'}
          </span>
        </div>
      </div>

      <div className="double-rule double-rule--full" />

      <div className="wipe-section" data-testid="before-after-wipe">
        <div className="plate">
          <div className="plate__head">
            <div>
              <h2 className="plate__title">
                {techMode
                  ? 'Before vs. After · Raw Hiring/Patent Silos vs. Reconciled Atlas'
                  : 'See what plain research changes in one drag'}
              </h2>
              <p className="plate__sub">
                {techMode
                  ? 'Drag the divider to compare fragmented ATS/patent silos against the FK-reconciled Wave 1–4 atlas.'
                  : 'Drag the handle to compare guesswork reports with source-checked research.'}
              </p>
            </div>
          </div>

          <RevealPair
            title={
              techMode
                ? 'Comparison 1 · Unreconciled ATS exports vs. FK-locked Wave 1–4 Corpus'
                : 'Pair 1 · Scattered market notes compared with a checked atlas'
            }
            pairName="corpus comparison"
            what={
              techMode
                ? ['Unreconciled Silos', 'Wave 1–4 Corpus']
                : ['Before: Scattered Notes', 'After: Checked Atlas']
            }
            beforeTag="illustrative"
            afterTag="reading"
            beforeTagText={techMode ? 'Unreconciled · Siloed' : 'Scattered Notes (Before)'}
            afterTagText={techMode ? 'Reconciled · SHA-256 + FK' : 'Checked Atlas (After)'}
            before={
              <div className="wipe-card-copy">
                <p>
                  {techMode
                    ? 'Job postings (T01–T15), startup canvases (670), patent registries, and arXiv PDFs live in separate tables with dropped themes and silent 403 search gaps.'
                    : 'Job boards, startup pitches, patent files, and papers sit in separate folders with missing counts and hidden gaps.'}
                </p>
                <ul>
                  <li>
                    {techMode
                      ? 'Robotics, silicon, energy, voice, and defense themes grouped without dedicated cohorts'
                      : 'Robotics, chips, energy, voice, and defense jobs hidden inside broad groups'}
                  </li>
                  <li>
                    {techMode
                      ? 'HTTP 403 registry blocks silently reported as zero patents'
                      : 'Blocked web searches disguised as zero patents'}
                  </li>
                  <li>
                    {techMode
                      ? 'Dense acronyms with zero layman translation or boundaries'
                      : 'Heavy jargon without plain explanations'}
                  </li>
                </ul>
              </div>
            }
            after={
              <div className="wipe-card-copy">
                <p>
                  {techMode
                    ? `All 3,341 postings, 389 companies, ${dossierCount} cohorts, ${patentCount} patent checks, and ${paperCount} papers reconcile under cohort_manifest.json with read-only SQLite SHA-256.`
                    : `All 3,341 job posts, 389 companies, ${dossierCount} startups, ${patentCount} patent checks, and ${paperCount} papers connect with clear sources and honest limits.`}
                </p>
                <ul>
                  <li>
                    {techMode
                      ? 'Exact 3,341 posting reconciliation across T01–T15, D1–D20, and 12×20 matrix'
                      : 'Every job post and company counted without drops'}
                  </li>
                  <li>
                    {techMode
                      ? 'Explicit negative_evidence with queries_run and sources_checked'
                      : 'Empty patent searches shown with exact queries checked'}
                  </li>
                  <li>
                    {techMode
                      ? 'Live Plain words <-> Technical codes toggle across R1–R5'
                      : 'Live switch between plain words and specialist codes'}
                  </li>
                </ul>
              </div>
            }
            left={['Dropped overflow themes', 'Silent failed lookups', 'Unexplained acronyms']}
            arrived={[
              '3,341/389 full reconciliation',
              'Auditable negative evidence',
              'Plain + technical dual mode',
            ]}
            reason={
              techMode
                ? 'Cross-file foreign keys and cached registry receipts keep every claim verifiable offline.'
                : 'Showing exact sources and empty search receipts keeps readers honest about what is proven.'
            }
            initial={0}
          />
        </div>
      </div>

      <div className="boundary-box" data-testid="what-this-does-not-show">
        <h3 className="boundary-box__title">What this does not show</h3>
        <ul>
          <li>
            {techMode
              ? 'ATS posting counts reflect captured snapshots in expansion.sqlite and do not measure total headcount or confidential stealth hiring.'
              : 'Job posting counts show captured public ads, not private hiring or total staff size.'}
          </li>
          <li>
            {techMode
              ? 'Negative patent evidence means zero public filings surfaced for those exact queries at check time; unpublished provisional or PCT applications may exist.'
              : 'A blank patent check means no public filing appeared in our search, not that zero private filings exist.'}
          </li>
          <li>
            {techMode
              ? 'Longitudinal snapshot deltas across Wave 1–4 reflect fixed-archive partition splits rather than monthly live hiring series.'
              : 'Wave comparisons show how our fixed job archive was grouped across waves, not live monthly hiring growth.'}
          </li>
        </ul>
      </div>
    </section>
  );
};
