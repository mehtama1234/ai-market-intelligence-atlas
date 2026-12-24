import React from 'react';
import { StatusTag } from '@mehtama1234/signal-desk-ui';
import { DomainPostingsChart } from './figures/DomainPostingsChart';
import {
  atsDeltas,
  crosswalk,
  DOMAIN_ORDER,
  DOMAIN_SPECS,
  domainsCatalog,
  dossiers,
  flagshipTelemetry,
  literature,
  patents,
  shortHash,
  synthesis,
} from '../data';
import type { DomainId } from '../types';

interface DomainsViewProps {
  selectedDomain: DomainId;
  onSelectDomain: (domainId: DomainId) => void;
  onOpenDossiers: (domainId: DomainId) => void;
  techMode: boolean;
}

const CHAMBER_LINES: Record<DomainId, { plain: [string, string]; tech: [string, string] }> = {
  D1: { plain: ['Safety Door &', 'Guardrails'], tech: ['AI Security &', 'Firewalls'] },
  D2: { plain: ['Source-Checked', 'Answers'], tech: ['Grounded RAG &', 'Knowledge'] },
  D3: { plain: ['Speed &', 'Reliability'], tech: ['Inference &', 'Serving'] },
  D4: { plain: ['Data Hygiene &', 'Model Tuning'], tech: ['Post-Training &', 'Alignment'] },
  D5: { plain: ['Medical Safety &', 'Human Sign-Off'], tech: ['Clinical &', 'Regulated AI'] },
  D6: { plain: ['Multi-Step Work', '& Control Plane'], tech: ['Multi-Agent', 'Systems'] },
  D7: { plain: ['Physical Robots', '& Safety Limits'], tech: ['Robotics &', 'Sim-to-Real'] },
  D8: { plain: ['Custom Chips &', 'Light Links'], tech: ['AI Hardware &', 'Optical Fabrics'] },
  D9: { plain: ['Power Grids &', 'Factory Control'], tech: ['Energy, Grid &', 'Industrial AI'] },
  D10: { plain: ['Live Voice &', 'Turn Timing'], tech: ['Real-Time Voice', '& Turn Control'] },
  D11: { plain: ['Defense Autonomy', '& Flight Checks'], tech: ['Aerospace &', 'Mission Checks'] },
  D12: { plain: ['Finance Risk &', 'Fraud Audits'], tech: ['Financial Risk &', 'Audit Trails'] },
  D13: { plain: ['Legal Contracts', '& Rule Proof'], tech: ['Legal Workflows', '& Citation Proof'] },
  D14: { plain: ['Learning Tools', '& Media Proof'], tech: ['Education &', 'Media Provenance'] },
  D15: { plain: ['Farms, Water &', 'Earth Sensors'], tech: ['AgTech, Water &', 'Earth Telemetry'] },
  D16: { plain: ['Coding Agents &', 'Proof Checks'], tech: ['Coding Agents &', 'Verification'] },
  D17: { plain: ['Biotech &', 'Automated Lab AI'], tech: ['Biotech, Genomics', '& Wet-Lab AI'] },
  D18: { plain: ['Frontier Models &', 'Glass-Box Checks'], tech: ['Pre-Training &', 'Interpretability'] },
  D19: { plain: ['Chip Kernels &', 'Cluster Training'], tech: ['GPU Kernels &', 'Compilers'] },
  D20: { plain: ['Field Engineers,', 'Product & Policy'], tech: ['FDE, AI GTM &', 'Governance Ops'] },
};

const WAVE1_DOMAINS: DomainId[] = ['D1', 'D2', 'D3', 'D4', 'D5', 'D6'];
const WAVE2_DOMAINS: DomainId[] = ['D7', 'D8', 'D9', 'D10', 'D11'];
const WAVE3_DOMAINS: DomainId[] = ['D12', 'D13', 'D14', 'D15'];
const WAVE4_DOMAINS: DomainId[] = ['D16', 'D17', 'D18', 'D19', 'D20'];

export const DomainsView: React.FC<DomainsViewProps> = ({
  selectedDomain,
  onSelectDomain,
  onOpenDossiers,
  techMode,
}) => {
  const domainData =
    crosswalk.domains.find((d) => d.domain_id === selectedDomain) ?? crosswalk.domains[0];
  const domainCatalogEntry =
    domainsCatalog.domains.find((d) => d.domain_id === selectedDomain) ?? domainsCatalog.domains[0];
  const spec = DOMAIN_SPECS[selectedDomain];
  const domainDossiers = dossiers.dossiers.filter((d) => d.domain_id === selectedDomain);
  const domainPatents = patents.entries.filter((p) => p.domain_id === selectedDomain);
  const verifiedPatents = domainPatents.filter((p) => p.status === 'verified_filing').length;
  const negativePatents = domainPatents.filter((p) => p.status === 'negative_evidence').length;
  const domainPapers = literature.papers.filter((p) => p.domain_id === selectedDomain);
  const domainSynthesis = synthesis.domain_scores.find((d) => d.domain_id === selectedDomain);
  const domainAtsDelta = atsDeltas.domain_deltas.find((d) => d.domain_id === selectedDomain);
  const domainFlagshipRepos = flagshipTelemetry.flagship_repos.filter((repo) =>
    domainCatalogEntry.flagship_repos.includes(repo.repo_slug as never) ||
    repo.mapped_domains.includes(selectedDomain)
  );

  const renderChamberRow = (
    rowDomains: DomainId[],
    startX: number,
    y: number,
    slabY: number,
    pinY: number
  ) => {
    const w = 174;
    const h = 122;
    const step = 194;

    return rowDomains.map((domainId, idx) => {
      const x = startX + idx * step;
      const isSelected = domainId === selectedDomain;
      const dom = crosswalk.domains.find((d) => d.domain_id === domainId);

      return (
        <g
          key={domainId}
          className="cutaway-svg__group"
          onClick={() => onSelectDomain(domainId)}
        >
          {idx < rowDomains.length - 1 && (
            <g>
              <line
                x1={x + w}
                y1={y + h / 2}
                x2={x + w + 18}
                y2={y + h / 2}
                stroke="currentColor"
                strokeWidth="1.8"
              />
              <polygon
                points={`${x + w + 18},${y + h / 2} ${x + w + 11},${y + h / 2 - 4} ${x + w + 11},${y + h / 2 + 4}`}
                fill="currentColor"
              />
            </g>
          )}

          <rect
            x={x}
            y={y}
            width={w}
            height={h}
            rx="4"
            fill={isSelected ? 'var(--sand)' : 'var(--paper)'}
            stroke="currentColor"
            strokeWidth={isSelected ? '3' : '1.5'}
          />

          {isSelected && (
            <rect
              x={x + 4}
              y={y + 4}
              width={w - 8}
              height={h - 8}
              rx="2"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.2"
            />
          )}

          <line
            x1={x}
            y1={y + 30}
            x2={x + w}
            y2={y + 30}
            stroke="currentColor"
            strokeOpacity="0.35"
            strokeWidth="1"
          />

          <text
            x={x + 10}
            y={y + 21}
            fill="currentColor"
            className="cutaway-svg__label"
          >
            {domainId} · {dom?.primary_theme_ids.slice(0, 2).join('+')}
          </text>

          <text
            x={x + 10}
            y={y + 49}
            fill="currentColor"
            className="cutaway-svg__title"
          >
            <tspan x={x + 10}>
              {techMode ? CHAMBER_LINES[domainId].tech[0] : CHAMBER_LINES[domainId].plain[0]}
            </tspan>
            <tspan x={x + 10} dy="18">
              {techMode ? CHAMBER_LINES[domainId].tech[1] : CHAMBER_LINES[domainId].plain[1]}
            </tspan>
          </text>

          <text
            x={x + 10}
            y={y + 92}
            fill="currentColor"
            className="cutaway-svg__mono"
          >
            {dom?.primary_postings_count ?? 0} postings
          </text>

          <text
            x={x + 10}
            y={y + 111}
            fill="currentColor"
            className="cutaway-svg__mono"
          >
            {dom?.unique_companies_count ?? 0} companies
          </text>

          <line
            x1={x + w / 2}
            y1={y + h}
            x2={x + w / 2}
            y2={pinY}
            stroke="currentColor"
            strokeWidth={isSelected ? '2.2' : '1.2'}
          />
          <circle cx={x + w / 2} cy={pinY} r="3.5" fill="currentColor" />
          <line
            x1={x + w / 2 - 4}
            y1={slabY}
            x2={x + w / 2 + 4}
            y2={slabY}
            stroke="currentColor"
            strokeWidth="1"
          />
        </g>
      );
    });
  };

  return (
    <section aria-labelledby="domains-heading">
      <div className="plate__head">
        <div>
          <p className="hero-kicker">
            {techMode
              ? 'ARCHITECTURAL CUTAWAY · D1–D20 WAVE 1–5 FLAGSHIP TELEMETRY & RECEIPTS'
              : 'EXPLORE ALL TWENTY AI AREAS'}
          </p>
          <h1 id="domains-heading" className="hero-title">
            {techMode ? (
              <>
                Twenty domain chambers across <em>Wave 1 software, Wave 2 physical, Wave 3 vertical, and Wave 4 frontier/ops systems</em>
              </>
            ) : (
              <>
                Click any station to inspect how <em>startups and tools fit together</em>
              </>
            )}
          </h1>
        </div>
        <StatusTag kind="reading">
          {techMode ? `${selectedDomain} SELECTED · 20 CHAMBERS` : `Viewing ${spec.plainTitle}`}
        </StatusTag>
      </div>

      {/* Hand-crafted 4-row Architectural Mechanism Cutaway SVG + >=14px HTML leader pins */}
      <div className="cutaway-wrap" aria-label="Twenty domains mechanism cutaway">
        <svg
          className="cutaway-svg"
          viewBox="0 0 1200 746"
          role="img"
          aria-label="Four-row architectural cross-section of the twenty Wave 1, Wave 2, Wave 3, and Wave 4 AI domains"
          data-testid="domains-cutaway"
        >
          <defs>
            <pattern
              id="atlasHatch"
              width="8"
              height="8"
              patternUnits="userSpaceOnUse"
              patternTransform="rotate(45)"
            >
              <line
                x1="0"
                y1="0"
                x2="0"
                y2="8"
                stroke="currentColor"
                strokeOpacity="0.2"
                strokeWidth="1.4"
              />
            </pattern>
          </defs>

          {/* Row 1 Datum: Wave 1 D1-D6 */}
          <line x1="20" y1="24" x2="1180" y2="24" stroke="currentColor" strokeOpacity="0.4" strokeWidth="1.2" />
          <line x1="20" y1="18" x2="20" y2="30" stroke="currentColor" strokeOpacity="0.65" strokeWidth="1.5" />
          <line x1="1180" y1="18" x2="1180" y2="30" stroke="currentColor" strokeOpacity="0.65" strokeWidth="1.5" />
          <text
            x="600"
            y="17"
            textAnchor="middle"
            fill="currentColor"
            className="cutaway-svg__label"
          >
            {techMode
              ? 'ROW 1 · WAVE 1 CHAMBERS (D1–D6: SAFETY, RAG, SERVING, TUNING, CLINICAL, AGENTS)'
              : 'ROW 1 · CORE SOFTWARE STATIONS (D1–D6)'}
          </text>

          {/* Row 1 Architectural floor slab */}
          <rect
            x="20"
            y="162"
            width="1160"
            height="12"
            fill="url(#atlasHatch)"
            stroke="currentColor"
            strokeWidth="1.5"
          />

          {renderChamberRow(WAVE1_DOMAINS, 24, 38, 162, 184)}

          {/* Row 2 Datum: Wave 2 D7-D11 */}
          <line x1="20" y1="208" x2="1180" y2="208" stroke="currentColor" strokeOpacity="0.4" strokeWidth="1.2" />
          <line x1="20" y1="202" x2="20" y2="214" stroke="currentColor" strokeOpacity="0.65" strokeWidth="1.5" />
          <line x1="1180" y1="202" x2="1180" y2="214" stroke="currentColor" strokeOpacity="0.65" strokeWidth="1.5" />
          <text
            x="600"
            y="201"
            textAnchor="middle"
            fill="currentColor"
            className="cutaway-svg__label"
          >
            {techMode
              ? 'ROW 2 · WAVE 2 CHAMBERS (D7–D11: ROBOTICS, SILICON, ENERGY, VOICE, AEROSPACE)'
              : 'ROW 2 · PHYSICAL, HARDWARE, ENERGY, VOICE & DEFENSE STATIONS (D7–D11)'}
          </text>

          {/* Row 2 Architectural floor slab */}
          <rect
            x="20"
            y="346"
            width="1160"
            height="12"
            fill="url(#atlasHatch)"
            stroke="currentColor"
            strokeWidth="1.5"
          />

          {renderChamberRow(WAVE2_DOMAINS, 125, 222, 346, 368)}

          {/* Row 3 Datum: Wave 3 D12-D15 */}
          <line x1="20" y1="392" x2="1180" y2="392" stroke="currentColor" strokeOpacity="0.4" strokeWidth="1.2" />
          <line x1="20" y1="386" x2="20" y2="398" stroke="currentColor" strokeOpacity="0.65" strokeWidth="1.5" />
          <line x1="1180" y1="386" x2="1180" y2="398" stroke="currentColor" strokeOpacity="0.65" strokeWidth="1.5" />
          <text
            x="600"
            y="385"
            textAnchor="middle"
            fill="currentColor"
            className="cutaway-svg__label"
          >
            {techMode
              ? 'ROW 3 · WAVE 3 VERTICALS (D12–D15: FINANCE, LEGAL, EDUCATION/MEDIA, AG/EARTH)'
              : 'ROW 3 · FINANCE, LEGAL, LEARNING & FARM/EARTH STATIONS (D12–D15)'}
          </text>

          {/* Row 3 Architectural floor slab */}
          <rect
            x="20"
            y="530"
            width="1160"
            height="12"
            fill="url(#atlasHatch)"
            stroke="currentColor"
            strokeWidth="1.5"
          />

          {renderChamberRow(WAVE3_DOMAINS, 222, 406, 530, 552)}

          {/* Row 4 Datum: Wave 4 D16-D20 */}
          <line x1="20" y1="576" x2="1180" y2="576" stroke="currentColor" strokeOpacity="0.4" strokeWidth="1.2" />
          <line x1="20" y1="570" x2="20" y2="582" stroke="currentColor" strokeOpacity="0.65" strokeWidth="1.5" />
          <line x1="1180" y1="570" x2="1180" y2="582" stroke="currentColor" strokeOpacity="0.65" strokeWidth="1.5" />
          <text
            x="600"
            y="569"
            textAnchor="middle"
            fill="currentColor"
            className="cutaway-svg__label"
          >
            {techMode
              ? 'ROW 4 · WAVE 4 CHAMBERS (D16–D20: CODING AGENTS, BIOTECH, FRONTIER/INTERP, KERNELS, FDE/GTM)'
              : 'ROW 4 · CODING, BIOTECH, FRONTIER, KERNEL & FIELD OPS STATIONS (D16–D20)'}
          </text>

          {/* Row 4 Architectural floor slab */}
          <rect
            x="20"
            y="714"
            width="1160"
            height="12"
            fill="url(#atlasHatch)"
            stroke="currentColor"
            strokeWidth="1.5"
          />

          {renderChamberRow(WAVE4_DOMAINS, 125, 590, 714, 736)}
        </svg>

        {/* Clickable >= 14px, >= 44px HTML leader pins (4 rows of 5 on desktop) */}
        <div className="leader-pins">
          {DOMAIN_ORDER.map((domainId) => {
            const dom = crosswalk.domains.find((d) => d.domain_id === domainId);
            const domSpec = DOMAIN_SPECS[domainId];
            const isSelected = domainId === selectedDomain;

            return (
              <button
                key={domainId}
                type="button"
                className={`leader-pin state-verified ${isSelected ? 'is-selected' : ''}`}
                data-testid={`domain-pin-${domainId}`}
                aria-pressed={isSelected}
                onClick={() => onSelectDomain(domainId)}
              >
                <span className="leader-pin__num">
                  {techMode ? domSpec.meshHopLabelTech : domSpec.meshHopLabelPlain}
                </span>
                <span className="leader-pin__title">
                  {techMode ? domSpec.techTitle : domSpec.plainTitle}
                </span>
                <span className="leader-pin__status">
                  {dom ? `${dom.primary_postings_count} jobs · ${dom.unique_companies_count} cos` : ''}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      <DomainPostingsChart techMode={techMode} selectedDomain={selectedDomain} />

      {/* Selected Domain Detail & Flagship Product Fit Panel */}
      <div className="split-grid wipe-section" data-testid="domain-detail-panel">
        <div className="plate">
          <div className="plate__head">
            <div>
              <p className="hero-kicker">
                {techMode
                  ? `${selectedDomain} · ${spec.wave.toUpperCase()} · FLAGSHIP SYSTEM SPECIFICATION`
                  : `${selectedDomain} · WHAT OUR TOOL DOES`}
              </p>
              <h2 className="plate__title">
                {techMode ? spec.techTitle : spec.plainTitle}
              </h2>
              <p className="plate__sub">
                {domainData.flagship_products.join(' · ')}
              </p>
            </div>
            <StatusTag kind="public">
              {techMode ? 'VERIFIED BENCHMARK' : 'Checked tool'}
            </StatusTag>
          </div>

          <p className="q-card__body">
            {techMode ? spec.flagshipSummaryTech : spec.flagshipSummaryPlain}
          </p>

          <div className="mono-box">
            {techMode ? spec.verifiedMetricTech : spec.verifiedMetricPlain}
          </div>

          <p className="muted-note wipe-section">
            {techMode
              ? domainCatalogEntry.disjoint_split_rule_technical
              : domainCatalogEntry.disjoint_split_rule_plain}
          </p>

          <div className="hero-actions">
            <button
              type="button"
              className="btn-rust"
              data-testid="domains-open-dossiers-cta"
              onClick={() => onOpenDossiers(selectedDomain)}
            >
              {techMode
                ? `Inspect ${selectedDomain} 7-Q Dossiers (${domainDossiers.length}) →`
                : `Read ${domainDossiers.length} Startup Profiles →`}
            </button>
          </div>
        </div>

        <div className="plate plate--sand">
          <div className="plate__head">
            <div>
              <h2 className="plate__title">
                {techMode ? 'Domain Telemetry & Corpus Counts' : 'What We Found in This Area'}
              </h2>
              <p className="plate__sub">
                {techMode
                  ? `Primary themes: ${domainData.primary_theme_ids.join(', ')} · Secondary: ${
                      domainData.secondary_theme_ids.join(', ') || 'none'
                    }`
                  : 'Reconciled counts across job ads, startups, patents, and papers.'}
              </p>
            </div>
          </div>

          <div className="card-stack">
            <div className="ledger-card state-verified">
              <div className="meta-row">
                <strong>{techMode ? 'R1 Job Demand & W5 Live ATS' : 'Hiring Demand & Live Shift'}</strong>
                <span>
                  {domainData.primary_postings_count} baseline ·{' '}
                  {domainData.unique_companies_count} companies
                  {domainAtsDelta
                    ? ` · ${domainAtsDelta.live_postings_observed.toLocaleString()} live (${
                        domainAtsDelta.net_delta >= 0
                          ? `+${domainAtsDelta.net_delta}`
                          : domainAtsDelta.net_delta
                      } net)`
                    : ''}
                </span>
              </div>
              <p className="muted-note">
                {techMode
                  ? `Integration hook: ${spec.integrationHook}${
                      domainAtsDelta
                        ? ` · churn ${domainAtsDelta.churn_rate_pct.toFixed(1)}% (${domainAtsDelta.polled_ok_baseline_postings} polled / ${domainAtsDelta.custom_portal_postings} custom portal)`
                        : ''
                    }`
                  : `Role clusters tracked: ${domainData.under_explored_role_clusters.length} groups`}
              </p>
            </div>

            <div className="ledger-card state-verified">
              <div className="meta-row">
                <strong>{techMode ? 'R2–R4 Evidence Ledger' : 'Profiles, Patents, and Papers'}</strong>
                <span>
                  {domainDossiers.length} dossiers · {verifiedPatents} verified filings ·{' '}
                  {negativePatents} negative evidence · {domainPapers.length} papers
                </span>
              </div>
              <p className="muted-note">
                {techMode
                  ? `startups-landscape themes: ${domainData.startups_landscape_themes.join(', ')}`
                  : `Startups covered: ${domainDossiers.map((d) => d.name).join(', ')}`}
              </p>
            </div>

            <div className="ledger-card state-verified" data-testid="domain-flagship-receipts">
              <div className="meta-row">
                <strong>
                  {techMode ? 'R5 Verified Flagship Telemetry Receipts' : 'Verified Software Tool Receipts'}
                </strong>
                <span className="code-pill">
                  {techMode
                    ? `readiness ${domainSynthesis?.sub_scores.flagship_readiness_score.toFixed(1) ?? '—'}/100 · ${(domainSynthesis?.flagship_receipts ?? []).length} receipts`
                    : `${domainFlagshipRepos.length} linked tools checked`}
                </span>
              </div>
              <div className="card-stack">
                {domainFlagshipRepos.map((repo) => (
                  <div key={repo.repo_slug} className="drawer-section">
                    <div className="meta-row">
                      <strong>{repo.repo_slug}</strong>
                      <span className="code-pill">
                        {techMode
                          ? `HEAD:${shortHash(repo.git_head_sha)} · SHA256:${shortHash(repo.artifact_sha256)}`
                          : `Code stamp ${shortHash(repo.git_head_sha)} · File ${shortHash(repo.artifact_sha256)}`}
                      </span>
                    </div>
                    <p className="muted-note">
                      {techMode
                        ? `${repo.receipt_kind} · ${repo.artifact_path} · ${repo.ci_workflow_count} CI workflows · ${repo.verified_capabilities[0] ?? ''}`
                        : `${repo.ci_workflow_count} automated test workflows · ${repo.verified_capabilities[0] ?? ''}`}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="boundary-box">
            <h3 className="boundary-box__title">What this does not show</h3>
            <p>{spec.humanBoundaryNote}</p>
          </div>
        </div>
      </div>
    </section>
  );
};
