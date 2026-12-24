import React from 'react';
import { synthesis } from '../../data';
import { Figure } from './Figure';

interface ScoreCompositionChartProps {
  techMode: boolean;
}

const PARTS = [
  { key: 'hiring_demand_score', plain: 'Job demand', cls: 'seg-1' },
  { key: 'patent_white_space_score', plain: 'Open patent space', cls: 'seg-2' },
  { key: 'literature_bottleneck_score', plain: 'Research gaps', cls: 'seg-3' },
  { key: 'flagship_readiness_score', plain: 'Tool fit', cls: 'seg-4' },
] as const;

const TOP_N = 10;

/**
 * Hand-made stacked bars: each of the top ten opportunities' overall score, split into the four
 * weighted parts of the rubric in data/synthesis.json (weight x sub-score).
 */
export const ScoreCompositionChart: React.FC<ScoreCompositionChartProps> = ({ techMode }) => {
  const weights = synthesis.rubric.weights as unknown as Record<string, number>;
  const top = [...synthesis.opportunities].sort((a, b) => a.rank - b.rank).slice(0, TOP_N);

  return (
    <Figure
      n={3}
      label="Planning estimate"
      title={techMode ? `Composite score breakdown, top ${TOP_N} pockets` : `What makes up the top ${TOP_N} scores`}
      testId="synthesis-composition-figure"
      className="stack-fig"
      caption={
        techMode
          ? 'Segment = rubric weight × sub-score, from data/synthesis.json. The weights are a chosen rubric, so the totals are a planning estimate.'
          : 'Each bar is one overall score, split into its four weighted parts. The weights are a chosen rule, so read the totals as an estimate.'
      }
    >
      <ul className="stack__legend">
        {PARTS.map((p) => (
          <li key={p.key}>
            <svg className="stack__swatch" viewBox="0 0 10 10" aria-hidden="true" focusable="false">
              <rect className={`stack__seg ${p.cls}`} x="0" y="0" width="10" height="10" />
            </svg>
            {techMode ? `${p.key} × ${weights[p.key].toFixed(2)}` : `${p.plain} (${Math.round(weights[p.key] * 100)}%)`}
          </li>
        ))}
      </ul>
      <ol className="stack">
        {top.map((opp) => {
          let x = 0;
          const subs = opp.sub_scores as unknown as Record<string, number>;
          return (
            <li key={opp.opportunity_id} className="stack__row">
              <span className="stack__label">
                <span className="stack__rank">{opp.rank}.</span> {techMode ? opp.title_technical : opp.title_plain}
              </span>
              <svg className="stack__track" viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true" focusable="false">
                {PARTS.map((p) => {
                  const w = weights[p.key] * subs[p.key];
                  const seg = <rect key={p.key} className={`stack__seg ${p.cls}`} x={x} y="0" width={w} height="10" />;
                  x += w;
                  return seg;
                })}
              </svg>
              <span className="stack__value">{opp.composite_score.toFixed(2)}</span>
            </li>
          );
        })}
      </ol>
    </Figure>
  );
};
