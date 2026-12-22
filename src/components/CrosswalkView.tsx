import React from 'react';
import { StatusTag } from '@mehtama1234/signal-desk-ui';
import { BarChart } from '@mehtama1234/signal-desk-ui/charts';
import { atsDeltas, crosswalk, DOMAIN_ORDER, DOMAIN_SPECS, formatHiringStatus, toStatusTagKind } from '../data';
import type { DomainId } from '../types';

interface CrosswalkViewProps {
  selectedDomain: DomainId | 'ALL';
  onSelectDomain: (domainId: DomainId | 'ALL') => void;
  onOpenDossiers: (domainId: DomainId) => void;
  techMode: boolean;
}

export const CrosswalkView: React.FC<CrosswalkViewProps> = ({
  selectedDomain,
  onSelectDomain,
  onOpenDossiers,
  techMode,
}) => {
  const activeDomains =
    selectedDomain === 'ALL'
      ? crosswalk.domains
      : crosswalk.domains.filter((d) => d.domain_id === selectedDomain);

  const clusters = activeDomains.flatMap((d) =>
    d.under_explored_role_clusters.map((c) => ({
      ...c,
      domain_id: d.domain_id,
      domain_plain: d.plain_name,
      domain_tech: d.name,
      primary_themes: d.primary_theme_ids,
    }))
  );

  const gaps = activeDomains.flatMap((d) =>
    d.skill_demand_gaps.map((g) => ({
      ...g,
      domain_id: d.domain_id,
    }))
  );

  const hiringMappings = activeDomains.flatMap((d) =>
    d.startup_hiring_mappings.map((m) => ({
      ...m,
      domain_id: d.domain_id,
    }))
  );

  const activeAtsDeltas =
    selectedDomain === 'ALL'
      ? atsDeltas.domain_deltas
      : atsDeltas.domain_deltas.filter((d) => d.domain_id === selectedDomain);

  const targetDomainForCta: DomainId = selectedDomain === 'ALL' ? 'D1' : selectedDomain;

  return (
    <section aria-labelledby="crosswalk-heading">
      <div className="plate__head">
        <div>
          <p className="hero-kicker">
            {techMode
              ? 'R1 CROSSWALK & W5 ATS DELTA · EXPANSION.SQLITE (3,341 / 389) × LIVE BOARDS (343/346)'
              : 'JOBS, LIVE HIRING SHIFTS, AND STARTUP HIRING'}
          </p>
          <h1 id="crosswalk-heading" className="hero-title">
            {techMode ? (
              <>
                Reconciled job-role demand across <em>15 themes, 10 tracks, and 50 packages</em>
              </>
            ) : (
              <>
                Where companies are hiring and which <em>roles are hard to fill</em>
              </>
            )}
          </h1>
        </div>
        <button
          type="button"
          className="btn-rust"
          data-testid="crosswalk-open-dossiers-cta"
          onClick={() => onOpenDossiers(targetDomainForCta)}
        >
          {techMode
            ? `Inspect ${targetDomainForCta} Dossiers →`
            : 'Open Startup Profiles →'}
        </button>
      </div>

      <div className="kpi-strip">
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'TOTAL POSTINGS' : 'Total Job Postings'}
          </span>
          <span className="kpi-card__val">{crosswalk.totals.unique_postings.toLocaleString()}</span>
          <span className="kpi-card__sub">
            {techMode ? '100% partitioned T01–T15' : 'Every posting accounted for'}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'UNIQUE COMPANIES' : 'Companies Tracked'}
          </span>
          <span className="kpi-card__val">{crosswalk.totals.unique_companies}</span>
          <span className="kpi-card__sub">
            {techMode
              ? `${crosswalk.totals.company_exact_overlaps} exact overlaps with 670 startups`
              : `${crosswalk.totals.company_exact_overlaps} startups also appear in job ads`}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'THEMES & TRACKS' : 'Job Themes'}
          </span>
          <span className="kpi-card__val">
            {crosswalk.totals.controlled_themes} / {crosswalk.totals.portfolio_tracks}
          </span>
          <span className="kpi-card__sub">
            {techMode ? '15 SQLite themes · 10 portfolio tracks' : '15 themes grouped into 10 tracks'}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'PORTFOLIO PACKAGES' : 'Skill Toolkits'}
          </span>
          <span className="kpi-card__val">{crosswalk.totals.portfolio_packages}</span>
          <span className="kpi-card__sub">
            {techMode ? 'TR01–TR10 zero-dep packages mapped' : '50 open toolkits linked to gaps'}
          </span>
        </div>
      </div>

      {/* Interactive Domain Filter */}
      <div className="filter-bar" role="group" aria-label="Filter crosswalk by domain">
        <button
          type="button"
          className={`btn-ink ${selectedDomain === 'ALL' ? 'is-selected' : ''}`}
          data-testid="crosswalk-filter-ALL"
          onClick={() => onSelectDomain('ALL')}
        >
          {techMode ? 'All Domains (D1–D20)' : 'All 20 Areas'}
        </button>
        {DOMAIN_ORDER.map((domainId) => {
          const spec = DOMAIN_SPECS[domainId];
          return (
            <button
              key={domainId}
              type="button"
              className={`btn-ink ${selectedDomain === domainId ? 'is-selected' : ''}`}
              data-testid={`crosswalk-filter-${domainId}`}
              onClick={() => onSelectDomain(domainId)}
            >
              {techMode ? `${domainId} · ${spec.techTitle}` : spec.plainTitle}
            </button>
          );
        })}
      </div>

      {/* Signal Desk BarChart */}
      <div className="plate">
        <BarChart
          title={
            techMode
              ? 'Primary Postings by Domain (D1–D20, Reconciled Sum = 3,341)'
              : 'Captured Job Postings Across All Twenty Areas'
          }
          subtitle={
            techMode
              ? 'Disjoint primary theme partition from expansion.sqlite (read-only SHA-256 verified).'
              : 'Counts of public job postings sorted into each area.'
          }
          status="reading"
          unit="postings"
          unitSingular="posting"
          axisTitle={techMode ? 'Primary postings (n)' : 'Job postings'}
          source={
            techMode
              ? 'expansion.sqlite (3,341 postings, 389 companies)'
              : 'Public job posting archive'
          }
          bars={crosswalk.domains.map((d) => ({
            label: techMode ? `${d.domain_id} · ${d.name}` : d.plain_name,
            value: d.primary_postings_count,
            status: 'reading',
          }))}
        />
      </div>

      {/* Wave 5 Live ATS Snapshot Delta & Churn Attribution */}
      <div className="plate wipe-section" data-testid="crosswalk-ats-delta-section">
        <div className="plate__head">
          <div>
            <h2 className="plate__title">
              {techMode
                ? `Wave 5 Live ATS Snapshot Delta & Churn Attribution (${activeAtsDeltas.length} Domains)`
                : `Live Job Board Changes Across AI Areas (${activeAtsDeltas.length})`}
            </h2>
            <p className="plate__sub">
              {techMode ? atsDeltas.summary_technical : atsDeltas.summary_plain}
            </p>
          </div>
          <StatusTag kind="public">
            {techMode
              ? `${atsDeltas.poll_summary.boards_succeeded}/${atsDeltas.poll_summary.boards_attempted} BOARDS OK · ${atsDeltas.poll_summary.custom_portals_skipped} CUSTOM SKIPPED`
              : `${atsDeltas.poll_summary.boards_succeeded} boards checked · ${atsDeltas.poll_summary.custom_portals_skipped} custom sites excluded`}
          </StatusTag>
        </div>

        <div className="atlas-table-wrap">
          <table className="atlas-table" data-testid="crosswalk-ats-delta-table">
            <thead>
              <tr>
                <th>{techMode ? 'Domain' : 'Area'}</th>
                <th>{techMode ? 'Polled / Custom / Failed Baseline' : 'Checked vs. Custom Sites'}</th>
                <th>{techMode ? 'Live Observed' : 'Live Openings'}</th>
                <th>{techMode ? '+Added / -Removed / Retained' : 'Added / Removed'}</th>
                <th>{techMode ? 'Net Δ & Churn %' : 'Net Change & Churn'}</th>
              </tr>
            </thead>
            <tbody>
              {activeAtsDeltas.map((d) => (
                <tr key={d.domain_id}>
                  <td>
                    <strong>{techMode ? `${d.domain_id} · ${d.domain_name}` : d.domain_plain_name}</strong>
                  </td>
                  <td>
                    {techMode
                      ? `${d.polled_ok_baseline_postings} polled · ${d.custom_portal_postings} custom · ${d.failed_board_postings} err`
                      : `${d.polled_ok_baseline_postings} checked (${d.custom_portal_postings} custom excluded)`}
                  </td>
                  <td>
                    <strong>{d.live_postings_observed.toLocaleString()}</strong>
                  </td>
                  <td>
                    +{d.added_postings.toLocaleString()} / -{d.removed_postings.toLocaleString()} ({d.retained_postings} kept)
                  </td>
                  <td>
                    <span className="code-pill">
                      {d.net_delta >= 0 ? `+${d.net_delta.toLocaleString()}` : d.net_delta.toLocaleString()} · {d.churn_rate_pct.toFixed(1)}%
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Under-explored Role Clusters Table */}
      <div className="plate wipe-section">
        <div className="plate__head">
          <div>
            <h2 className="plate__title">
              {techMode
                ? `Under-Explored Role Clusters (${clusters.length})`
                : `Hard-to-Spot Job Groups (${clusters.length})`}
            </h2>
            <p className="plate__sub">
              {techMode
                ? 'Cluster IDs, theme codes, posting density, and startup hiring blind spots.'
                : 'Specialized jobs that standard hiring boards often lump under generic titles.'}
            </p>
          </div>
          <StatusTag kind="public">
            {techMode ? `${clusters.length} LOCKED ROLE CLUSTERS` : 'Public evidence'}
          </StatusTag>
        </div>

        <div className="atlas-table-wrap">
          <table className="atlas-table" data-testid="crosswalk-cluster-table">
            <thead>
              <tr>
                <th>{techMode ? 'Cluster / Theme' : 'Area'}</th>
                <th>{techMode ? 'Technical Role Cluster' : 'Job Role Group'}</th>
                <th>{techMode ? 'Postings / Cos' : 'Demand'}</th>
                <th>{techMode ? 'Why Under-Explored & Startup Gap' : 'Why This Is Overlooked'}</th>
                <th>{techMode ? 'Tag' : 'Evidence'}</th>
              </tr>
            </thead>
            <tbody>
              {clusters.map((c) => (
                <tr key={c.cluster_id}>
                  <td>
                    <span className="code-pill">
                      {techMode
                        ? `${c.cluster_id} · ${c.primary_themes.join(',')}`
                        : c.domain_plain}
                    </span>
                  </td>
                  <td>
                    <strong>{techMode ? c.title_technical : c.title_plain}</strong>
                    <div className="muted-note">
                      {techMode
                        ? `Samples: ${c.sample_titles.slice(0, 2).join('; ')}`
                        : `Example firms: ${c.sample_companies.slice(0, 3).join(', ')}`}
                    </div>
                  </td>
                  <td>
                    <strong>{c.posting_count}</strong>{' '}
                    {techMode ? `postings / ${c.company_count} cos` : `jobs at ${c.company_count} firms`}
                  </td>
                  <td>
                    <div>{c.why_under_explored}</div>
                    <div className="muted-note">{c.startup_gap_note}</div>
                  </td>
                  <td>
                    <StatusTag kind={toStatusTagKind(c.status_tag)}>{c.status_tag}</StatusTag>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Skill Demand Gaps & Startup Hiring Mappings */}
      <div className="split-grid wipe-section">
        <div className="plate">
          <div className="plate__head">
            <div>
              <h2 className="plate__title">
                {techMode ? `Skill Demand Gaps (${gaps.length})` : `Missing Skills in Job Ads (${gaps.length})`}
              </h2>
              <p className="plate__sub">
                {techMode
                  ? 'Linked portfolio packages (TR01–TR10) addressing each supply bottleneck.'
                  : 'Skills employers ask for that few engineers know how to combine.'}
              </p>
            </div>
          </div>

          <div className="card-stack" data-testid="crosswalk-gap-list">
            {gaps.map((g) => (
              <div key={g.gap_id} className="ledger-card state-waiting">
                <div className="ledger-card__head">
                  <h3 className="ledger-card__title">
                    {techMode ? g.skill_technical : g.skill_plain}
                  </h3>
                  <span className="code-pill">
                    {techMode ? g.gap_id : g.domain_id}
                  </span>
                </div>
                <p className="q-card__body">{g.demand_signals}</p>
                <p className="muted-note">{g.supply_bottleneck}</p>
                <ul className="pill-list">
                  {g.linked_packages.map((pkg) => (
                    <li key={pkg} className="code-pill">
                      {techMode ? `pkg:${pkg}` : pkg}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>

        <div className="plate plate--sand">
          <div className="plate__head">
            <div>
              <h2 className="plate__title">
                {techMode
                  ? `Wave 1–5 Startup Hiring Mappings (${hiringMappings.length})`
                  : `How Tracked Startups Show Up in Job Ads (${hiringMappings.length})`}
              </h2>
              <p className="plate__sub">
                {techMode
                  ? 'Exact ATS match vs. adjacent cluster proxy vs. unmatched in expansion.sqlite.'
                  : 'Solid edges show startups found directly in our job archive; dashed shows nearby matches.'}
              </p>
            </div>
          </div>

          <div className="card-stack">
            {hiringMappings.map((m) => (
              <div
                key={m.entity_id}
                className={`ledger-card ${
                  m.in_expansion_sqlite ? 'state-verified' : 'state-unrun'
                }`}
              >
                <div className="ledger-card__head">
                  <span className="entity-btn__name">{m.name}</span>
                  <span className="code-pill">
                    {techMode ? m.entity_id : m.domain_id}
                  </span>
                </div>
                <div className="meta-row">
                  <span>{formatHiringStatus(m.hiring_signal_status, techMode)}</span>
                  <span>
                    {m.in_expansion_sqlite
                      ? `${m.sqlite_posting_count} postings (${m.sqlite_themes.join(', ')})`
                      : techMode
                      ? `0 rows in sqlite · proxy ${m.hired_role_clusters.join(', ')}`
                      : '0 direct ads in archive'}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="boundary-box">
        <h3 className="boundary-box__title">What this does not show</h3>
        <p>
          {techMode
            ? `${atsDeltas.what_this_does_not_show} Unmatched startups in expansion.sqlite reflect ATS snapshot scope, not lack of hiring.`
            : `${atsDeltas.what_this_does_not_show} If a startup shows zero job ads here, it may use a private hiring system or have been acquired.`}
        </p>
      </div>
    </section>
  );
};
