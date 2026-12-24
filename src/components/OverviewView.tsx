import React, { useMemo } from 'react';
import { StatusTag } from '@mehtama1234/signal-desk-ui';
import { RevealPair } from '@mehtama1234/signal-desk-ui/story';
import { SystemDrawing } from './figures/SystemDrawing';
import {
  atlasState,
  atsDeltas,
  crosswalk,
  DOMAIN_ORDER,
  DOMAIN_SPECS,
  dossiers,
  flagshipTelemetry,
  literature,
  patents,
  roleMatrix,
  startupUniverse,
  synthesis,
} from '../data';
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
  const flagshipRepoCount = flagshipTelemetry.totals.flagship_repos_count;
  const ecosystemRepoCount = flagshipTelemetry.totals.ecosystem_repos_count;

  const dossiersPerDomain = useMemo(() => {
    const counts = new Map<DomainId, number>();
    for (const d of dossiers.dossiers) {
      counts.set(d.domain_id, (counts.get(d.domain_id) ?? 0) + 1);
    }
    return counts;
  }, []);

  const perDomainDossierCount = Math.round(dossierCount / Math.max(1, domainCount));
  const netDeltaLabel =
    atsDeltas.poll_summary.net_delta >= 0
      ? `+${atsDeltas.poll_summary.net_delta.toLocaleString()}`
      : atsDeltas.poll_summary.net_delta.toLocaleString();

  return (
    <section aria-labelledby="overview-heading">
      <div className="hero-grid">
        <div>
          <p className="hero-kicker" data-testid="overview-kicker">
            {techMode
              ? `WAVE 1–5 CORPUS · R1–R6 · 3,341 POSTINGS / 389 COMPANIES / ${domainCount} DOMAINS / ${startupCount} STARTUPS / ${flagshipRepoCount} RECEIPTS`
              : 'WHAT THIS ATLAS DOES, AND WHAT IS VERIFIED LIVE'}
          </p>
          <h1
            id="overview-heading"
            className="hero-title"
            data-testid="overview-headline"
          >
            {techMode ? (
              <>
                Twenty-domain AI market intelligence across <em>jobs, live ATS delta, {startupCount} startups, {patentCount} patents, and {flagshipRepoCount} flagship receipts</em>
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
                  Wave 1–5 reconcile {crosswalk.totals.unique_postings.toLocaleString()} baseline
                  job postings across {crosswalk.totals.unique_companies} companies,{' '}
                  {crosswalk.totals.controlled_themes} controlled themes (T01–T15),{' '}
                  {roleMatrix.job_families.length} job families, and{' '}
                  {crosswalk.totals.portfolio_packages} portfolio packages into domains D1–D20.
                </p>
                <p>
                  Wave 5 adds live ATS polling ({atsDeltas.poll_summary.boards_succeeded}/
                  {atsDeltas.poll_summary.boards_attempted} boards, {netDeltaLabel} net),{' '}
                  {dossierCount} 7-Q dossiers ({startupUniverse.counts.tier_a_count} Tier-A +{' '}
                  {startupUniverse.counts.tier_b_count} Tier-B = {startupCount}), {patentCount} patent
                  records, {paperCount} papers with citation velocity, and {flagshipRepoCount}{' '}
                  verified flagship receipts across {oppCount} white-space pockets.
                </p>
              </>
            ) : (
              <>
                <p>
                  This guide connects what companies are hiring for with what AI startups build,
                  patent, and publish.
                </p>
                <p>
                  Wave 5 adds live job-board checks, patent re-checks, paper citation speeds,{' '}
                  {dossierCount} startup profiles, and {flagshipRepoCount} verified tool receipts.
                </p>
                <p>
                  Every claim shows its evidence source, and blank patent searches are recorded
                  openly instead of hidden.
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
                ? `${crosswalk.totals.unique_postings} BASELINE · ${atsDeltas.poll_summary.live_postings_observed.toLocaleString()} LIVE ATS`
                : 'Public evidence · Live checks verified'}
            </StatusTag>
          </div>

          <SystemDrawing techMode={techMode} />
        </div>

        <div className="plate" aria-label="Twenty Wave 1 to Wave 5 domain readiness">
          <div className="plate__head">
            <div>
              <h2 className="plate__title">
                {techMode ? 'Wave 1–5 Domain Coverage (D1–D20)' : 'Twenty AI Areas Covered'}
              </h2>
              <p className="plate__sub">
                {techMode
                  ? `All 20 domains carry ${perDomainDossierCount} dossiers each (${dossierCount} total) and live ATS + flagship receipts.`
                  : 'Click any area to inspect its diagram, startups, and verified tool receipts.'}
              </p>
            </div>
          </div>

          <div className="readiness-grid" data-testid="overview-domain-tiles">
            {DOMAIN_ORDER.map((domainId) => {
              const domain = crosswalk.domains.find((d) => d.domain_id === domainId);
              const spec = DOMAIN_SPECS[domainId];
              const domDossierCount = dossiersPerDomain.get(domainId) ?? 0;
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
                      ? `${spec.wave} · ${domain?.primary_theme_ids.join(', ') ?? ''} · ${domDossierCount} dossiers`
                      : `${domain?.unique_companies_count ?? 0} companies hiring · ${domDossierCount} startups`}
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
            {techMode ? 'BASELINE / LIVE ATS POSTINGS' : 'Job Postings Checked'}
          </span>
          <span className="kpi-card__val">
            {crosswalk.totals.unique_postings.toLocaleString()}
          </span>
          <span className="kpi-card__sub">
            {techMode
              ? `${atsDeltas.poll_summary.live_postings_observed.toLocaleString()} live (${netDeltaLabel} net · ${atsDeltas.poll_summary.boards_succeeded}/${atsDeltas.poll_summary.boards_attempted} boards)`
              : `${atsDeltas.poll_summary.live_postings_observed.toLocaleString()} live openings seen (${netDeltaLabel} net)`}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? '7-Q STARTUP DOSSIERS' : 'Startup Profiles'}
          </span>
          <span className="kpi-card__val">{dossierCount}</span>
          <span className="kpi-card__sub">
            {techMode
              ? `${perDomainDossierCount} entities × ${domainCount} domains · ${startupCount} directory`
              : `${perDomainDossierCount} profiles in each of ${domainCount} areas`}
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
            {techMode ? 'FLAGSHIP RECEIPTS & PAPERS' : 'Verified Tools & Papers'}
          </span>
          <span className="kpi-card__val">
            {flagshipRepoCount} / {paperCount}
          </span>
          <span className="kpi-card__sub">
            {techMode
              ? `${flagshipRepoCount} flagship + ${ecosystemRepoCount} hub SHAs · ${flagshipTelemetry.totals.total_ci_workflows} CI`
              : `${flagshipRepoCount} tool receipts · ${paperCount} research papers`}
          </span>
        </div>
      </div>

      {/* Wave 5 Live Telemetry & ATS Delta Summary */}
      <div className="plate plate--sand wipe-section" data-testid="overview-wave5-telemetry">
        <div className="plate__head">
          <div>
            <h2 className="plate__title">
              {techMode
                ? 'Wave 5 Live Telemetry · ATS Delta & Sibling Flagship Receipts'
                : 'What Wave 5 Checked Live'}
            </h2>
            <p className="plate__sub">
              {techMode
                ? atsDeltas.summary_technical
                : atsDeltas.summary_plain}
            </p>
          </div>
          <StatusTag kind="public">
            {techMode
              ? `${flagshipTelemetry.totals.repos_with_verified_artifact}/${flagshipTelemetry.totals.total_repos_count} ARTIFACT SHA-256`
              : `${flagshipRepoCount} tool receipts checked`}
          </StatusTag>
        </div>
        <p className="muted-note">
          {techMode ? flagshipTelemetry.summary_technical : flagshipTelemetry.summary_plain}
        </p>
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
                  ? 'Drag the divider to compare fragmented ATS/patent silos against the FK-reconciled Wave 1–5 atlas.'
                  : 'Drag the handle to compare guesswork reports with source-checked research.'}
              </p>
            </div>
          </div>

          <RevealPair
            title={
              techMode
                ? 'Comparison 1 · Unreconciled ATS exports vs. FK-locked Wave 1–5 Corpus'
                : 'Pair 1 · Scattered market notes compared with a checked atlas'
            }
            pairName="corpus comparison"
            what={
              techMode
                ? ['Unreconciled Silos', 'Wave 1–5 Corpus']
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
                      ? 'Live Plain words <-> Technical codes toggle across R1–R6'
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
              ? 'Longitudinal snapshot deltas across Wave 1–5 pair the fixed 3,341-posting partition with live ATS polling from 343 reachable boards.'
              : 'Wave comparisons show how our fixed archive grew across five waves alongside live job-board checks on reachable public boards.'}
          </li>
        </ul>
      </div>
    </section>
  );
};
