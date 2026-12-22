import React, { useMemo, useState } from 'react';
import { StatusTag } from '@mehtama1234/signal-desk-ui';
import { atsDeltas, crosswalk, DOMAIN_ORDER, DOMAIN_SPECS, roleMatrix } from '../data';
import type { AtsJobFamilyDelta, DomainId, RoleMatrixCell } from '../types';

interface RoleMatrixViewProps {
  selectedDomain: DomainId | 'ALL';
  onSelectDomain: (domainId: DomainId | 'ALL') => void;
  onOpenDossiers: (domainId: DomainId) => void;
  onInspectDomain: (domainId: DomainId) => void;
  techMode: boolean;
}

export const RoleMatrixView: React.FC<RoleMatrixViewProps> = ({
  selectedDomain,
  onSelectDomain,
  onOpenDossiers,
  onInspectDomain,
  techMode,
}) => {
  const [selectedFamilyFilter, setSelectedFamilyFilter] = useState<string>('ALL');
  const [selectedCellKey, setSelectedCellKey] = useState<string>('JF03::D6');

  const cellMap = useMemo(() => {
    const map = new Map<string, RoleMatrixCell>();
    for (const cell of roleMatrix.cells) {
      map.set(`${cell.family_id}::${cell.domain_id}`, cell);
    }
    return map;
  }, []);

  const familyDeltaMap = useMemo(() => {
    const map = new Map<string, AtsJobFamilyDelta>();
    for (const jf of atsDeltas.job_family_deltas) {
      map.set(jf.family_id, jf);
    }
    return map;
  }, []);

  const visibleFamilies = useMemo(() => {
    if (selectedFamilyFilter === 'ALL') return roleMatrix.job_families;
    return roleMatrix.job_families.filter((jf) => jf.family_id === selectedFamilyFilter);
  }, [selectedFamilyFilter]);

  const visibleDomains = useMemo(() => {
    if (selectedDomain === 'ALL') return DOMAIN_ORDER;
    return DOMAIN_ORDER.filter((d) => d === selectedDomain);
  }, [selectedDomain]);

  const activeCell = useMemo(() => {
    const direct = cellMap.get(selectedCellKey);
    if (
      direct &&
      (selectedFamilyFilter === 'ALL' || direct.family_id === selectedFamilyFilter) &&
      (selectedDomain === 'ALL' || direct.domain_id === selectedDomain)
    ) {
      return direct;
    }
    const firstFam = visibleFamilies[0]?.family_id ?? 'JF01';
    const firstDom = visibleDomains[0] ?? 'D1';
    return (
      cellMap.get(`${firstFam}::${firstDom}`) ??
      roleMatrix.cells.find((c) => c.posting_count > 0) ??
      roleMatrix.cells[0]
    );
  }, [cellMap, selectedCellKey, selectedFamilyFilter, selectedDomain, visibleFamilies, visibleDomains]);

  const activeFamily =
    roleMatrix.job_families.find((jf) => jf.family_id === activeCell?.family_id) ??
    roleMatrix.job_families[0];
  const activeDomainMeta =
    roleMatrix.domains.find((d) => d.domain_id === activeCell?.domain_id) ??
    roleMatrix.domains[0];
  const activeCrosswalkDomain = crosswalk.domains.find(
    (d) => d.domain_id === activeCell?.domain_id
  );
  const activeFamilyDelta = activeFamily ? familyDeltaMap.get(activeFamily.family_id) : undefined;

  const skillGapDetails = useMemo(() => {
    if (!activeCell || !activeCrosswalkDomain) return [];
    return activeCell.linked_skill_gaps
      .map((gid) => activeCrosswalkDomain.skill_demand_gaps.find((g) => g.gap_id === gid))
      .filter((g): g is NonNullable<typeof g> => Boolean(g));
  }, [activeCell, activeCrosswalkDomain]);

  return (
    <section aria-labelledby="matrix-heading">
      <div className="plate__head">
        <div>
          <p className="hero-kicker" data-testid="matrix-kicker">
            {techMode
              ? `R3 ROLE-FUNCTION MATRIX · 12 JOB FAMILIES × 20 DOMAINS (${roleMatrix.total_postings.toLocaleString()} BASELINE + W5 ATS VELOCITY)`
              : 'JOB FAMILIES ACROSS ALL TWENTY AI AREAS'}
          </p>
          <h1 id="matrix-heading" className="hero-title" data-testid="matrix-headline">
            {techMode ? (
              <>
                12 × 20 Role-Function Matrix linking <em>job families, skill gaps, and flagship repos</em>
              </>
            ) : (
              <>
                See which job types appear in each AI area, and <em>which skills are scarce</em>
              </>
            )}
          </h1>
        </div>
        <button
          type="button"
          className="btn-rust"
          data-testid="matrix-primary-cta"
          onClick={() => onOpenDossiers(activeCell?.domain_id ?? 'D1')}
        >
          {techMode
            ? `Inspect ${activeCell?.domain_id ?? 'D1'} Dossiers →`
            : `Read ${DOMAIN_SPECS[activeCell?.domain_id ?? 'D1'].plainTitle} Profiles →`}
        </button>
      </div>

      <div className="kpi-strip">
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'MATRIX POSTINGS SUM' : 'Job Postings Placed'}
          </span>
          <span className="kpi-card__val">{roleMatrix.total_postings.toLocaleString()}</span>
          <span className="kpi-card__sub">
            {techMode ? '100% disjoint across 240 cells' : 'Zero jobs counted twice'}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'CANONICAL JOB FAMILIES' : 'Job Role Families'}
          </span>
          <span className="kpi-card__val">{roleMatrix.job_families.length}</span>
          <span className="kpi-card__sub">
            {techMode ? 'JF01–JF12 deterministic rules' : '12 standard work tracks'}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'DOMAIN COLUMNS' : 'AI Areas Covered'}
          </span>
          <span className="kpi-card__val">{roleMatrix.domains.length}</span>
          <span className="kpi-card__sub">
            {techMode ? 'D1–D20 Wave 1–5 partition' : 'All 20 areas side by side'}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'ACTIVE CELL COUNT' : 'Selected Cell Jobs'}
          </span>
          <span className="kpi-card__val">{activeCell?.posting_count ?? 0}</span>
          <span className="kpi-card__sub">
            {activeCell
              ? `${activeCell.company_count} companies · ${activeCell.share_of_domain_pct.toFixed(1)}% of ${activeCell.domain_id}`
              : 'Select any cell below'}
          </span>
        </div>
      </div>

      {/* Filters */}
      <div className="filter-bar" role="group" aria-label="Filter role matrix by job family and domain">
        <label className="context-strip__label" htmlFor="matrix-family-filter">
          {techMode ? 'Job family:' : 'Job type:'}
        </label>
        <select
          id="matrix-family-filter"
          className="context-strip__select"
          data-testid="matrix-family-select"
          value={selectedFamilyFilter}
          onChange={(e) => setSelectedFamilyFilter(e.target.value)}
        >
          <option value="ALL">
            {techMode ? 'All 12 Job Families (JF01–JF12)' : 'All 12 Job Types'}
          </option>
          {roleMatrix.job_families.map((jf) => (
            <option key={jf.family_id} value={jf.family_id}>
              {techMode
                ? `${jf.family_id} · ${jf.name} (${jf.total_postings})`
                : `${jf.plain_name} (${jf.total_postings})`}
            </option>
          ))}
        </select>

        <button
          type="button"
          className={`btn-ink ${selectedDomain === 'ALL' ? 'is-selected' : ''}`}
          data-testid="matrix-domain-ALL"
          onClick={() => onSelectDomain('ALL')}
        >
          {techMode ? 'All Domains (D1–D20)' : 'All 20 Areas'}
        </button>
        {DOMAIN_ORDER.map((domainId) => (
          <button
            key={domainId}
            type="button"
            className={`btn-ink ${selectedDomain === domainId ? 'is-selected' : ''}`}
            data-testid={`matrix-domain-${domainId}`}
            onClick={() => onSelectDomain(domainId)}
          >
            {techMode ? domainId : DOMAIN_SPECS[domainId].plainTitle}
          </button>
        ))}
      </div>

      {/* 12 x 20 Scroll-safe Matrix Table */}
      <div className="plate">
        <div className="plate__head">
          <div>
            <h2 className="plate__title">
              {techMode
                ? `Role-Function Grid (${visibleFamilies.length} × ${visibleDomains.length})`
                : `Job Count Grid (${visibleFamilies.length} role types × ${visibleDomains.length} areas)`}
            </h2>
            <p className="plate__sub">
              {techMode
                ? 'Click any matrix cell to inspect exact posting counts, sample ATS titles, skill gaps, and linked flagship repos.'
                : 'Click any cell to see real job titles, hiring companies, missing skills, and matching tools.'}
            </p>
          </div>
          <StatusTag kind="public">
            {techMode ? `${roleMatrix.cells.length} CELLS · 3,341 POSTINGS` : 'All 3,341 job ads mapped'}
          </StatusTag>
        </div>

        <div className="atlas-table-wrap" data-testid="role-matrix-table-wrap">
          <table className="matrix-table" data-testid="role-matrix-table">
            <thead>
              <tr>
                <th className="matrix-row-head" scope="col">
                  {techMode ? 'Job Family (JF01–JF12)' : 'Job Role Family'}
                </th>
                {visibleDomains.map((domainId) => {
                  const domSummary = roleMatrix.domains.find((d) => d.domain_id === domainId);
                  return (
                    <th key={domainId} className="matrix-col-head" scope="col">
                      <span className="matrix-col-head__id">
                        {techMode ? domainId : DOMAIN_SPECS[domainId].plainTitle}
                      </span>
                      <span className="matrix-col-head__count">
                        {domSummary?.total_postings ?? 0}
                      </span>
                    </th>
                  );
                })}
              </tr>
            </thead>
            <tbody>
              {visibleFamilies.map((jf) => {
                const jfDelta = familyDeltaMap.get(jf.family_id);
                return (
                <tr key={jf.family_id}>
                  <th className="matrix-row-head" scope="row">
                    <span className="matrix-row-head__title">
                      {techMode ? `${jf.family_id} · ${jf.name}` : jf.plain_name}
                    </span>
                    <span className="matrix-row-head__meta">
                      {jf.total_postings} {techMode ? 'postings' : 'jobs'} · {jf.unique_companies}{' '}
                      {techMode ? 'cos' : 'firms'}
                      {jfDelta
                        ? ` · ${jfDelta.net_delta >= 0 ? `+${jfDelta.net_delta}` : jfDelta.net_delta} live (${jfDelta.velocity_pct.toFixed(0)}%)`
                        : ''}
                    </span>
                  </th>
                  {visibleDomains.map((domainId) => {
                    const key = `${jf.family_id}::${domainId}`;
                    const cell = cellMap.get(key);
                    const count = cell?.posting_count ?? 0;
                    const isSelected =
                      activeCell?.family_id === jf.family_id && activeCell?.domain_id === domainId;
                    const isWarm = count >= 25;

                    return (
                      <td key={key}>
                        <button
                          type="button"
                          className={`matrix-cell-btn ${count === 0 ? 'matrix-cell-btn--zero' : ''} ${
                            isWarm ? 'matrix-cell-btn--warm' : ''
                          } ${isSelected ? 'is-selected' : ''}`}
                          data-testid={`matrix-cell-${jf.family_id}-${domainId}`}
                          aria-pressed={isSelected}
                          aria-label={`${jf.plain_name} in ${DOMAIN_SPECS[domainId].plainTitle}: ${count} postings`}
                          onClick={() => setSelectedCellKey(key)}
                        >
                          <span>{count}</span>
                        </button>
                      </td>
                    );
                  })}
                </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Selected Cell Inspector */}
      {activeCell && activeFamily && activeDomainMeta && (
        <div className="split-grid wipe-section" data-testid="matrix-cell-inspector">
          <div className="plate">
            <div className="plate__head">
              <div>
                <p className="hero-kicker">
                  {techMode
                    ? `${activeCell.family_id} × ${activeCell.domain_id} · CELL INSPECTOR`
                    : 'SELECTED GRID CELL DETAILS'}
                </p>
                <h2 className="plate__title">
                  {techMode
                    ? `${activeFamily.name} in ${activeDomainMeta.name}`
                    : `${activeFamily.plain_name} in ${activeDomainMeta.plain_name}`}
                </h2>
                <p className="plate__sub">
                  {activeCell.posting_count} {techMode ? 'postings' : 'job postings'} ·{' '}
                  {activeCell.company_count} {techMode ? 'companies' : 'companies hiring'} ·{' '}
                  {activeCell.share_of_domain_pct.toFixed(1)}%{' '}
                  {techMode ? `of ${activeCell.domain_id}` : 'of this area'}
                </p>
              </div>
              <StatusTag kind={activeCell.posting_count > 0 ? 'public' : 'illustrative'}>
                {activeCell.posting_count > 0
                  ? techMode
                    ? `${activeCell.posting_count} MATCHED`
                    : `${activeCell.posting_count} postings`
                  : techMode
                  ? '0 POSTINGS IN CELL'
                  : 'Zero postings here'}
              </StatusTag>
            </div>

            <div className="card-stack">
              <div className="drawer-section">
                <h4>{techMode ? 'Sample Job Titles' : 'Example Job Titles'}</h4>
                {activeCell.sample_titles.length > 0 ? (
                  <ul>
                    {activeCell.sample_titles.map((t) => (
                      <li key={t}>{t}</li>
                    ))}
                  </ul>
                ) : (
                  <p className="muted-note">
                    {techMode
                      ? '0 postings matched this job family × domain cell.'
                      : 'No public ads landed in this combination.'}
                  </p>
                )}
              </div>

              <div className="drawer-section">
                <h4>{techMode ? 'Sample Hiring Companies' : 'Example Hiring Companies'}</h4>
                {activeCell.sample_companies.length > 0 ? (
                  <ul className="pill-list">
                    {activeCell.sample_companies.map((c) => (
                      <li key={c} className="code-pill">
                        {c}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="muted-note">
                    {techMode ? 'No companies in this cell.' : 'No hiring companies in this cell.'}
                  </p>
                )}
              </div>
            </div>
          </div>

          <div className="plate plate--sand">
            <div className="plate__head">
              <div>
                <h2 className="plate__title">
                  {techMode ? 'Skill Gaps & Flagship Repo Hooks' : 'Missing Skills & Ready Tools'}
                </h2>
                <p className="plate__sub">
                  {techMode
                    ? `Family gaps (${activeFamily.family_id}) and domain skill gaps (${activeCell.domain_id}).`
                    : 'Hard-to-find skills for this role type and tools we built for it.'}
                </p>
              </div>
            </div>

            <div className="card-stack">
              <div className="ledger-card state-waiting">
                <div className="ledger-card__head">
                  <strong>
                    {techMode
                      ? `${activeFamily.family_id} Family Bottleneck`
                      : `${activeFamily.plain_name} Skill Gap`}
                  </strong>
                  <span className="code-pill">{activeFamily.family_id}</span>
                </div>
                <p className="q-card__body">
                  {techMode ? activeFamily.skill_gaps_technical : activeFamily.skill_gaps_plain}
                </p>
              </div>

              {activeFamilyDelta && (
                <div className="ledger-card state-verified" data-testid="matrix-family-ats-delta">
                  <div className="ledger-card__head">
                    <strong>
                      {techMode
                        ? `${activeFamilyDelta.family_id} W5 Live ATS Velocity & Churn`
                        : `${activeFamilyDelta.family_plain_name} Live Hiring Velocity`}
                    </strong>
                    <span className="code-pill">
                      {activeFamilyDelta.net_delta >= 0
                        ? `+${activeFamilyDelta.net_delta.toLocaleString()}`
                        : activeFamilyDelta.net_delta.toLocaleString()}{' '}
                      net · {activeFamilyDelta.velocity_pct.toFixed(1)}%
                    </span>
                  </div>
                  <p className="muted-note">
                    {techMode
                      ? `Live ${activeFamilyDelta.live_postings_observed.toLocaleString()} (+${activeFamilyDelta.added_postings} / -${activeFamilyDelta.removed_postings}, ${activeFamilyDelta.retained_postings} retained) · churn ${activeFamilyDelta.churn_rate_pct.toFixed(1)}% across ${activeFamilyDelta.polled_ok_baseline_postings} polled baseline (${activeFamilyDelta.custom_portal_postings} custom skipped)`
                      : `${activeFamilyDelta.live_postings_observed.toLocaleString()} live openings (${activeFamilyDelta.added_postings} added, ${activeFamilyDelta.removed_postings} removed) across ${activeFamilyDelta.polled_ok_baseline_postings} checked baseline postings.`}
                  </p>
                </div>
              )}

              {skillGapDetails.length > 0 && (
                <div className="ledger-card state-verified">
                  <div className="ledger-card__head">
                    <strong>
                      {techMode ? 'Linked Domain Skill Gaps' : 'Area Skill Shortages'}
                    </strong>
                    <span className="code-pill">{activeCell.domain_id}</span>
                  </div>
                  <ul>
                    {skillGapDetails.map((g) => (
                      <li key={g.gap_id}>
                        <strong>{techMode ? g.skill_technical : g.skill_plain}</strong> —{' '}
                        {g.supply_bottleneck}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="drawer-section">
                <h4>{techMode ? 'Flagship Repo Links' : 'Matching Open-Source Tools'}</h4>
                <ul className="pill-list">
                  {activeCell.flagship_repos.map((repo) => (
                    <li key={repo} className="code-pill">
                      {repo}
                    </li>
                  ))}
                </ul>
                <div className="hero-actions">
                  <button
                    type="button"
                    className="btn-ink"
                    data-testid="matrix-inspect-domain-btn"
                    onClick={() => onInspectDomain(activeCell.domain_id)}
                  >
                    {techMode
                      ? `Open ${activeCell.domain_id} in Cutaway →`
                      : `Inspect ${DOMAIN_SPECS[activeCell.domain_id].plainTitle} Diagram →`}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Per-Job-Family ATS Hiring Velocity & Churn Attribution */}
      <div className="plate wipe-section" data-testid="matrix-ats-velocity-section">
        <div className="plate__head">
          <div>
            <h2 className="plate__title">
              {techMode
                ? 'Wave 5 Job-Family ATS Hiring Velocity & Churn (JF01–JF12)'
                : 'Live Hiring Speed & Turnover by Job Type'}
            </h2>
            <p className="plate__sub">
              {techMode
                ? 'Un-diluted churn and net velocity computed strictly across polled-ok public ATS boards (custom portals and failed boards excluded).'
                : 'Shows how live public job boards shifted across each of the 12 job families.'}
            </p>
          </div>
          <StatusTag kind="public">
            {techMode ? '12 FAMILIES · 343/346 BOARDS OK' : '12 job types tracked'}
          </StatusTag>
        </div>

        <div className="atlas-table-wrap">
          <table className="atlas-table" data-testid="matrix-ats-velocity-table">
            <thead>
              <tr>
                <th>{techMode ? 'Job Family' : 'Job Type'}</th>
                <th>{techMode ? 'Polled / Custom Baseline' : 'Checked vs. Custom'}</th>
                <th>{techMode ? 'Live Observed' : 'Live Openings'}</th>
                <th>{techMode ? '+Added / -Removed' : 'Added / Removed'}</th>
                <th>{techMode ? 'Churn %' : 'Turnover'}</th>
                <th>{techMode ? 'Velocity %' : 'Net Speed'}</th>
              </tr>
            </thead>
            <tbody>
              {visibleFamilies.map((jf) => {
                const row = familyDeltaMap.get(jf.family_id);
                if (!row) return null;
                return (
                  <tr key={row.family_id}>
                    <td>
                      <strong>
                        {techMode ? `${row.family_id} · ${row.family_name}` : row.family_plain_name}
                      </strong>
                    </td>
                    <td>
                      {row.polled_ok_baseline_postings} / {row.custom_portal_postings} custom
                    </td>
                    <td>
                      <strong>{row.live_postings_observed.toLocaleString()}</strong>
                    </td>
                    <td>
                      +{row.added_postings.toLocaleString()} / -{row.removed_postings.toLocaleString()}
                    </td>
                    <td>{row.churn_rate_pct.toFixed(1)}%</td>
                    <td>
                      <span className="code-pill">
                        {row.net_delta >= 0 ? `+${row.net_delta}` : row.net_delta} ({row.velocity_pct.toFixed(1)}%)
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      <div className="boundary-box" data-testid="matrix-what-this-does-not-show">
        <h3 className="boundary-box__title">What this does not show</h3>
        <p>{roleMatrix.what_this_does_not_show}</p>
      </div>
    </section>
  );
};
