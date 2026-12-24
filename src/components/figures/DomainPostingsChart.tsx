import React from 'react';
import { crosswalk, DOMAIN_ORDER, DOMAIN_SPECS } from '../../data';
import type { DomainId } from '../../types';
import { Figure } from './Figure';

interface DomainPostingsChartProps {
  techMode: boolean;
  selectedDomain: DomainId;
}

/** Hand-made bar chart in the house ink: primary postings per domain, read from data/crosswalk.json. */
export const DomainPostingsChart: React.FC<DomainPostingsChartProps> = ({ techMode, selectedDomain }) => {
  const rows = DOMAIN_ORDER.map((id) => {
    const dom = crosswalk.domains.find((d) => d.domain_id === id);
    return { id, count: dom?.primary_postings_count ?? 0 };
  });
  const max = Math.max(1, ...rows.map((r) => r.count));
  const total = rows.reduce((sum, r) => sum + r.count, 0);

  return (
    <Figure
      n={2}
      label="Measured"
      title={techMode ? 'Primary postings per domain (D1–D20)' : 'Jobs counted in each of the twenty areas'}
      testId="domains-postings-figure"
      className="hbar-fig"
      caption={
        techMode
          ? `primary_postings_count from data/crosswalk.json. Rows sum to ${total.toLocaleString()} postings in the fixed baseline. Live board counts are not included.`
          : `Each job is counted once, in its main area. The rows add up to ${total.toLocaleString()} jobs. Live job-board counts are not included.`
      }
    >
      <ol className="hbar">
        {rows.map((r) => {
          const spec = DOMAIN_SPECS[r.id];
          const isSel = r.id === selectedDomain;
          return (
            <li key={r.id} className={`hbar__row ${isSel ? 'is-selected' : ''}`} aria-current={isSel ? 'true' : undefined}>
              <span className="hbar__label">{techMode ? `${r.id} · ${spec.techTitle}` : spec.plainTitle}</span>
              <svg className="hbar__track" viewBox={`0 0 ${max} 10`} preserveAspectRatio="none" aria-hidden="true" focusable="false">
                <rect className="hbar__bar" x="0" y="0" width={r.count} height="10" />
              </svg>
              <span className="hbar__value">{r.count.toLocaleString()}</span>
            </li>
          );
        })}
      </ol>
    </Figure>
  );
};
