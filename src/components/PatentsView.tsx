import React, { useEffect, useMemo, useState } from 'react';
import { StatusTag } from '@mehtama1234/signal-desk-ui';
import { DOMAIN_ORDER, DOMAIN_SPECS, patents, patentSnapshots } from '../data';
import type { DomainId, PatentEntry } from '../types';

interface PatentsViewProps {
  selectedDomain: DomainId | 'ALL';
  focusEntityId: string | null;
  onSelectDomain: (domainId: DomainId | 'ALL') => void;
  onClearEntityFocus: () => void;
  onOpenLiterature: (domainId: DomainId) => void;
  techMode: boolean;
}

export const PatentsView: React.FC<PatentsViewProps> = ({
  selectedDomain,
  focusEntityId,
  onSelectDomain,
  onClearEntityFocus,
  onOpenLiterature,
  techMode,
}) => {
  const [statusFilter, setStatusFilter] = useState<'ALL' | 'verified_filing' | 'negative_evidence'>('ALL');
  const [drawerEntry, setDrawerEntry] = useState<PatentEntry | null>(null);

  useEffect(() => {
    if (!drawerEntry) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setDrawerEntry(null);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [drawerEntry]);

  const filtered = patents.entries.filter((entry) => {
    if (selectedDomain !== 'ALL' && entry.domain_id !== selectedDomain) return false;
    if (statusFilter !== 'ALL' && entry.status !== statusFilter) return false;
    if (focusEntityId && entry.entity_id !== focusEntityId && entry.entry_id !== focusEntityId) {
      return false;
    }
    return true;
  });

  const verifiedCount = patents.entries.filter((e) => e.status === 'verified_filing').length;
  const negativeCount = patents.entries.filter((e) => e.status === 'negative_evidence').length;
  const incumbentCount = patents.entries.filter((e) => e.entity_kind === 'incumbent').length;
  const entityCount = patents.entries.length - incumbentCount;
  const reverifiedCount = patents.entries.filter((e) => Boolean(e.reverified_at)).length;
  const reverifSummary = patents.reverification_summary ?? patentSnapshots.reverification_summary;
  const targetDomain: DomainId = selectedDomain === 'ALL' ? 'D1' : selectedDomain;

  const drawerLiveReceipts = useMemo(() => {
    if (!drawerEntry || !patentSnapshots.live_verification_log) return [];
    return patentSnapshots.live_verification_log.filter(
      (row) => row.entity_id === drawerEntry.entity_id
    );
  }, [drawerEntry]);

  return (
    <section aria-labelledby="patents-heading">
      <div className="plate__head">
        <div>
          <p className="hero-kicker">
            {techMode
              ? `R3 PATENT LEDGER · ${patents.entries.length} ENTRIES · WAVE 5 RE-VERIFIED ${reverifSummary?.checked_at ?? '2026-12-22'} (${reverifSummary?.registries_verified.join(' / ') ?? 'USPTO / EPO'})`
              : 'PATENT FILINGS AND HONEST ZERO-RESULT CHECKS'}
          </p>
          <h1 id="patents-heading" className="hero-title">
            {techMode ? (
              <>
                Source-backed patent claims, workarounds, and <em>explicit negative evidence</em>
              </>
            ) : (
              <>
                What companies patented, how to work around it, and <em>where searches came up empty</em>
              </>
            )}
          </h1>
        </div>
        <button
          type="button"
          className="btn-rust"
          data-testid="patents-open-literature-cta"
          onClick={() => onOpenLiterature(targetDomain)}
        >
          {techMode ? `Inspect ${targetDomain} Papers →` : 'Explore Research Papers →'}
        </button>
      </div>

      <div className="kpi-strip">
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'TOTAL LEDGER ENTRIES' : 'Total Patent Checks'}
          </span>
          <span className="kpi-card__val">{patents.entries.length}</span>
          <span className="kpi-card__sub">
            {techMode
              ? `${entityCount} entities + ${incumbentCount} incumbents (${patents.entries.length} checks)`
              : `Covers ${entityCount} startups and ${incumbentCount} large vendors`}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'VERIFIED FILINGS' : 'Public Filings Found'}
          </span>
          <span className="kpi-card__val">{verifiedCount}</span>
          <span className="kpi-card__sub">
            {techMode
              ? `${reverifSummary?.promoted_to_verified ?? 0} W5 promoted · patent_id + source_url`
              : `${reverifSummary?.promoted_to_verified ?? 0} newly found in Wave 5`}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'NEGATIVE EVIDENCE' : 'Empty Search Receipts'}
          </span>
          <span className="kpi-card__val">{negativeCount}</span>
          <span className="kpi-card__sub">
            {techMode
              ? `Hatched · ${reverifiedCount} re-verified ${reverifSummary?.checked_at ?? '2026-12-22'}`
              : `Hatched · ${reverifiedCount} re-checked ${reverifSummary?.checked_at ?? '2026-12-22'}`}
          </span>
        </div>
        <div className="kpi-card">
          <span className="kpi-card__label">
            {techMode ? 'SHOWING NOW' : 'Entries Shown'}
          </span>
          <span className="kpi-card__val">{filtered.length}</span>
          <span className="kpi-card__sub">
            {focusEntityId ? 'Filtered to selected item' : 'Matches active filters'}
          </span>
        </div>
      </div>

      {/* Domain & Status Filters */}
      <div className="filter-bar" role="group" aria-label="Filter patents by domain and status">
        <button
          type="button"
          className={`btn-ink ${selectedDomain === 'ALL' ? 'is-selected' : ''}`}
          data-testid="patents-filter-ALL"
          onClick={() => onSelectDomain('ALL')}
        >
          {techMode ? 'All Domains' : 'All Areas'}
        </button>
        {DOMAIN_ORDER.map((domainId) => (
          <button
            key={domainId}
            type="button"
            className={`btn-ink ${selectedDomain === domainId ? 'is-selected' : ''}`}
            data-testid={`patents-filter-${domainId}`}
            onClick={() => onSelectDomain(domainId)}
          >
            {techMode ? domainId : DOMAIN_SPECS[domainId].plainTitle}
          </button>
        ))}

        <button
          type="button"
          className={`btn-ink ${statusFilter === 'ALL' ? 'is-selected' : ''}`}
          data-testid="patents-status-ALL"
          onClick={() => setStatusFilter('ALL')}
        >
          All statuses
        </button>
        <button
          type="button"
          className={`btn-ink ${statusFilter === 'verified_filing' ? 'is-selected' : ''}`}
          data-testid="patents-status-verified"
          onClick={() => setStatusFilter('verified_filing')}
        >
          Verified filing
        </button>
        <button
          type="button"
          className={`btn-ink state-unrun ${statusFilter === 'negative_evidence' ? 'is-selected' : ''}`}
          data-testid="patents-status-negative"
          onClick={() => setStatusFilter('negative_evidence')}
        >
          Negative evidence
        </button>

        {focusEntityId && (
          <button
            type="button"
            className="btn-ink"
            data-testid="patents-clear-focus"
            onClick={onClearEntityFocus}
          >
            Show all entities
          </button>
        )}
      </div>

      {/* Patent & Negative-Evidence Ledger Cards */}
      <div className="card-stack">
        {filtered.length === 0 && (
          <div className="plate plate--sand">
            <h2 className="plate__title">
              {techMode ? '0 entries match current domain/status filter' : 'No patent checks match this filter'}
            </h2>
            <p className="plate__sub">
              {techMode
                ? 'Every entity in this domain has verified filings; switch domain or clear the status filter.'
                : 'Try switching to All Areas or All statuses to inspect all records.'}
            </p>
            <div className="hero-actions">
              <button
                type="button"
                className="btn-ink"
                onClick={() => {
                  onSelectDomain('ALL');
                  setStatusFilter('ALL');
                  onClearEntityFocus();
                }}
              >
                Show all entries
              </button>
            </div>
          </div>
        )}
        {filtered.map((entry) => {
          const isVerified = entry.status === 'verified_filing';
          return (
            <article
              key={entry.entry_id}
              className={`ledger-card ${isVerified ? 'state-verified' : 'state-unrun'}`}
              data-testid={`patent-card-${entry.entry_id}`}
            >
              <div className="ledger-card__head">
                <div>
                  <div className="meta-row">
                    <span className="code-pill">
                      {techMode
                        ? `${entry.domain_id} · ${entry.entity_kind} · ${entry.entry_id}`
                        : `${DOMAIN_SPECS[entry.domain_id].plainTitle} · ${
                            entry.entity_kind === 'incumbent' ? 'Large vendor' : 'Startup / group'
                          }`}
                    </span>
                    <span className={`status-chip ${isVerified ? 'state-verified' : 'state-unrun'}`}>
                      {isVerified
                        ? techMode
                          ? `${entry.patent_id} (${entry.jurisdiction})`
                          : `Verified filing · ${entry.patent_id}`
                        : techMode
                        ? 'NEGATIVE_EVIDENCE (0 findings)'
                        : 'Negative evidence · 0 public filings found'}
                    </span>
                    {(entry.reverified_at || entry.checked_at) && (
                      <span className="code-pill" data-testid={`patent-reverified-${entry.entry_id}`}>
                        {techMode
                          ? `reverified:${entry.reverified_at ?? entry.checked_at}`
                          : `Re-checked ${entry.reverified_at ?? entry.checked_at}`}
                      </span>
                    )}
                  </div>
                  <h2 className="ledger-card__title">
                    {entry.entity_name}
                    {isVerified ? ` — ${entry.title}` : ''}
                  </h2>
                </div>

                <button
                  type="button"
                  className="btn-ink"
                  data-testid={`inspect-provenance-${entry.entry_id}`}
                  onClick={() => setDrawerEntry(entry)}
                >
                  {techMode ? 'Inspect Provenance →' : 'View Search Receipt →'}
                </button>
              </div>

              <p className="q-card__body" data-testid="patent-mechanism-text">
                {isVerified
                  ? techMode
                    ? `[${entry.patent_id} · ${entry.jurisdiction} · ${entry.filing_or_pub_date}] ${entry.claim_mechanism_technical}`
                    : entry.claim_mechanism_plain
                  : techMode
                  ? `[${entry.sources_checked.join('/')} · checked ${entry.checked_at} · ${entry.queries_run.length} queries] ${entry.notes}`
                  : entry.notes}
              </p>

              {isVerified ? (
                <div className="split-grid">
                  <div className="drawer-section">
                    <h4>
                      {techMode
                        ? `Moat vs. Workaround (${entry.moat_strength})`
                        : `Protection strength: ${entry.moat_strength}`}
                    </h4>
                    <p>{entry.moat_vs_workaround}</p>
                  </div>
                  <div className="drawer-section">
                    <h4>{techMode ? 'White-Space Gap' : 'Open Area Left Unpatented'}</h4>
                    <p>{entry.white_space_gap}</p>
                  </div>
                </div>
              ) : (
                <div className="split-grid">
                  <div className="drawer-section">
                    <h4>{techMode ? 'Queries & Registries Checked' : 'Registries Checked'}</h4>
                    <p>
                      {entry.sources_checked.join(', ')} ·{' '}
                      {techMode ? `checked_at ${entry.checked_at}` : `Checked ${entry.checked_at}`}
                    </p>
                  </div>
                  <div className="drawer-section">
                    <h4>{techMode ? 'White-Space / FTO Note' : 'Open Area Opportunity'}</h4>
                    <p>{entry.white_space_gap}</p>
                  </div>
                </div>
              )}
            </article>
          );
        })}
      </div>

      <div className="boundary-box">
        <h3 className="boundary-box__title">What this does not show</h3>
        <p>
          {techMode
            ? 'Patent checks reflect verified cached registry lookups; unpublished 18-month provisional filings or non-English domestic utility models outside queried terms are not exhaustive.'
            : 'New patent applications can stay private for 18 months before publication, so a clean search today does not promise no private application exists.'}
        </p>
      </div>

      {/* Provenance Drawer */}
      {drawerEntry && (
        <div
          className="drawer-scrim"
          role="presentation"
          onClick={() => setDrawerEntry(null)}
        >
          <div
            className="drawer-panel"
            role="dialog"
            aria-modal="true"
            aria-label="Patent provenance receipt"
            data-testid="provenance-drawer"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="plate__head">
              <div>
                <p className="hero-kicker">
                  {techMode ? `PROVENANCE RECEIPT · ${drawerEntry.entry_id}` : 'SEARCH & SOURCE RECEIPT'}
                </p>
                <h3 className="plate__title">{drawerEntry.entity_name}</h3>
              </div>
              <button
                type="button"
                className="btn-ink"
                data-testid="close-provenance-drawer"
                onClick={() => setDrawerEntry(null)}
              >
                Close
              </button>
            </div>

            {drawerEntry.status === 'verified_filing' ? (
              <>
                <div className="drawer-section">
                  <h4>{techMode ? 'Filing Metadata' : 'Official Filing Details'}</h4>
                  <ul>
                    <li>Patent ID: {drawerEntry.patent_id}</li>
                    <li>Jurisdiction: {drawerEntry.jurisdiction}</li>
                    <li>Assignee: {drawerEntry.assignee}</li>
                    <li>Date: {drawerEntry.filing_or_pub_date}</li>
                    {(drawerEntry.reverified_at || drawerEntry.checked_at) && (
                      <li>
                        {techMode ? 'Wave 5 Re-Verified:' : 'Re-checked on:'}{' '}
                        {drawerEntry.reverified_at ?? drawerEntry.checked_at}
                      </li>
                    )}
                  </ul>
                </div>
                <div className="drawer-section">
                  <h4>{techMode ? 'Verified Registry URL' : 'Public Registry Link'}</h4>
                  <a
                    href={drawerEntry.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-link"
                  >
                    Open {drawerEntry.patent_id} record
                  </a>
                </div>
                <div className="drawer-section">
                  <h4>{techMode ? 'Claim Mechanism' : 'What the Patent Covers'}</h4>
                  <p>
                    {techMode
                      ? drawerEntry.claim_mechanism_technical
                      : drawerEntry.claim_mechanism_plain}
                  </p>
                </div>
              </>
            ) : (
              <>
                <div className="drawer-section">
                  <h4>{techMode ? 'Verification Timestamp & Tag' : 'Empty Search Confirmation'}</h4>
                  <p>
                    Status: negative_evidence (0 findings) · Checked at: {drawerEntry.checked_at}
                    {drawerEntry.reverified_at ? ` · Re-verified: ${drawerEntry.reverified_at}` : ''}
                  </p>
                </div>
                <div className="drawer-section">
                  <h4>{techMode ? 'sources_checked' : 'Patent Databases Checked'}</h4>
                  <ul data-testid="provenance-sources-checked">
                    {drawerEntry.sources_checked.map((src) => (
                      <li key={src}>{src}</li>
                    ))}
                  </ul>
                </div>
                <div className="drawer-section">
                  <h4>{techMode ? 'queries_run' : 'Exact Search Queries Run'}</h4>
                  <ul data-testid="provenance-queries-run">
                    {drawerEntry.queries_run.map((q) => (
                      <li key={q}>{q}</li>
                    ))}
                  </ul>
                </div>
                <div className="drawer-section">
                  <h4>{techMode ? 'Honest Limit & FTO Notes' : 'Why Nothing Appeared'}</h4>
                  <p>{drawerEntry.notes}</p>
                </div>
              </>
            )}

            {drawerLiveReceipts.length > 0 && (
              <div className="drawer-section" data-testid="provenance-live-receipts">
                <h4>
                  {techMode
                    ? `Wave 5 Live Registry Sync Log (${drawerLiveReceipts.length})`
                    : `Live Registry Search Receipts (${drawerLiveReceipts.length})`}
                </h4>
                <ul>
                  {drawerLiveReceipts.map((log, idx) => (
                    <li key={`${log.registry}-${idx}`}>
                      <strong>{log.registry}</strong> · HTTP {log.http_status ?? 'err'} ·{' '}
                      {log.verified_ok
                        ? techMode
                          ? `verified_ok=true (matched=${log.matched_result_count ?? log.result_count ?? 0})`
                          : `Verified JSON (${log.matched_result_count ?? log.result_count ?? 0} matches)`
                        : techMode
                        ? `verified_ok=false (${log.error_reason ?? 'blocked'})`
                        : `Not counted (${log.error_reason ?? 'blocked'})`}{' '}
                      · {log.checked_at_utc}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <StatusTag kind="public">
              {techMode ? 'CACHED IN PATENT_SEARCH_SNAPSHOTS.JSON' : 'Saved offline receipt'}
            </StatusTag>
          </div>
        </div>
      )}
    </section>
  );
};
