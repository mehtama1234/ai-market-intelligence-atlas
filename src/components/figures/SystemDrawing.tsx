import React from 'react';
import systemSvg from '../../figures/system-iso.svg?raw';
import '../../figures/system-iso.css';
import { Figure } from './Figure';

interface SystemDrawingProps {
  techMode: boolean;
}

const PARTS_PLAIN = [
  'Job postings',
  'Startup profiles',
  'Patent and paper registries',
  'Atlas data files',
  'Ten reading views',
];

const PARTS_TECH = [
  'R1 crosswalk source (postings)',
  'R4 startup universe source',
  'R3 patents + R4 literature sources',
  'data/*.json corpus',
  'Views 1–10 (src/components)',
];

/** Overview signature drawing, generated at build time by scripts/build_figures.py (house-kit drawkit). */
export const SystemDrawing: React.FC<SystemDrawingProps> = ({ techMode }) => {
  const parts = techMode ? PARTS_TECH : PARTS_PLAIN;
  return (
    <Figure
      n={1}
      label="Illustrative"
      title={techMode ? 'Corpus pipeline: sources → data files → views' : 'How the atlas is put together'}
      testId="overview-system-figure"
      className="sysfig"
      caption={
        techMode
          ? 'Three source shelves feed one set of data files, and every view reads from those files. Drawing only; no counts.'
          : 'Three kinds of sources feed one set of data files. Every view reads from those files. The drawing shows the shape, not the counts.'
      }
    >
      <div className="sysfig__stage">
        {/* Generated SVG with classes only; no inline styles. */}
        <div className="sysfig__svg" dangerouslySetInnerHTML={{ __html: systemSvg }} />
        {parts.map((_, i) => (
          <span key={i} className={`sysfig__m sysfig__m--${i + 1}`} aria-hidden="true">
            {i + 1}
          </span>
        ))}
      </div>
      <ol className="sysfig__legend">
        {parts.map((p) => (
          <li key={p}>{p}</li>
        ))}
      </ol>
    </Figure>
  );
};
