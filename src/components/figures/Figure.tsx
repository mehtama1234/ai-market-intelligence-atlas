import React from 'react';

/** The only labels a house-style figure may carry. "Illustrative" is for drawings with no numbers. */
export type FigureLabel =
  | 'Measured'
  | 'Simulated'
  | 'Planning estimate'
  | 'Assumed'
  | 'Not known'
  | 'Illustrative';

interface FigureProps {
  n: number;
  label: FigureLabel;
  title: string;
  caption: React.ReactNode;
  testId: string;
  className?: string;
  children: React.ReactNode;
}

/** A figure plate: FIG number, one evidence label, a title, the drawing or chart, and a plain caption. */
export const Figure: React.FC<FigureProps> = ({ n, label, title, caption, testId, className, children }) => (
  <figure className={`fig-plate ${className ?? ''}`} data-testid={testId} data-fig-label={label}>
    <div className="fig-plate__head">
      <span className="fig-plate__no">FIG {n}</span>
      <span className="fig-plate__label">{label}</span>
    </div>
    <p className="fig-plate__title">{title}</p>
    <div className="fig-plate__body">{children}</div>
    <figcaption className="fig-plate__caption">{caption}</figcaption>
  </figure>
);
