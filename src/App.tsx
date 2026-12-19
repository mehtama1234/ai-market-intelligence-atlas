import React, { useEffect, useState } from 'react';
import { atlasState, DOMAIN_ORDER, DOMAIN_SPECS, dossiers } from './data';
import type { DomainId, ViewId } from './types';
import { OverviewView } from './components/OverviewView';
import { DomainsView } from './components/DomainsView';
import { CrosswalkView } from './components/CrosswalkView';
import { DossiersView } from './components/DossiersView';
import { PatentsView } from './components/PatentsView';
import { LiteratureView } from './components/LiteratureView';
import { WhiteSpaceRadarView } from './components/WhiteSpaceRadarView';
import { LongitudinalView } from './components/LongitudinalView';

interface ViewMeta {
  id: ViewId;
  stepNum: number;
  labelPlain: string;
  labelTech: string;
  mobileLabel: string;
  questionPlain: string;
  questionTech: string;
  testId: string;
}

const VIEWS: ViewMeta[] = [
  {
    id: 'overview',
    stepNum: 1,
    labelPlain: '1. Overview',
    labelTech: '1. Overview',
    mobileLabel: '1. Overview',
    questionPlain: 'What is covered, and what is checked?',
    questionTech: 'Wave 1–3 Corpus Reconciliation (3,341 / 389 / D1–D15)',
    testId: 'nav-overview',
  },
  {
    id: 'domains',
    stepNum: 2,
    labelPlain: '2. Domains',
    labelTech: '2. Domains',
    mobileLabel: '2. Domains',
    questionPlain: 'How do all fifteen AI areas and our tools connect?',
    questionTech: 'D1–D15 Cutaway & Flagship Architecture Hooks',
    testId: 'nav-domains',
  },
  {
    id: 'crosswalk',
    stepNum: 3,
    labelPlain: '3. Crosswalk',
    labelTech: '3. Crosswalk',
    mobileLabel: '3. Jobs',
    questionPlain: 'Where are companies hiring, and which skills are scarce?',
    questionTech: 'R1 Crosswalk (15 Themes / 10 Tracks / 50 Packages)',
    testId: 'nav-crosswalk',
  },
  {
    id: 'dossiers',
    stepNum: 4,
    labelPlain: '4. Dossiers',
    labelTech: '4. Dossiers',
    mobileLabel: '4. Dossiers',
    questionPlain: 'What problem does each startup solve, and how do we fit?',
    questionTech: 'R2 7-Question Structured Entity Dossiers (90)',
    testId: 'nav-dossiers',
  },
  {
    id: 'patents',
    stepNum: 5,
    labelPlain: '5. Patents',
    labelTech: '5. Patents',
    mobileLabel: '5. Patents',
    questionPlain: 'What is patented, and where did searches find zero filings?',
    questionTech: 'R3 USPTO / EPO / WIPO Patent & Negative-Evidence Ledger (120)',
    testId: 'nav-patents',
  },
  {
    id: 'literature',
    stepNum: 6,
    labelPlain: '6. Papers',
    labelTech: '6. Papers',
    mobileLabel: '6. Papers',
    questionPlain: 'Which research papers back this up, and what remains unsolved?',
    questionTech: 'R4 OpenAlex / arXiv / EPMC Anchor Papers (90)',
    testId: 'nav-literature',
  },
  {
    id: 'synthesis',
    stepNum: 7,
    labelPlain: '7. White-Space',
    labelTech: '7. Radar',
    mobileLabel: '7. Radar',
    questionPlain: 'Where do job demand, open patent space, and research gaps overlap?',
    questionTech: 'R5 Cross-Wave White-Space Synthesis (D1–D15 · 30 Pockets)',
    testId: 'nav-synthesis',
  },
  {
    id: 'longitudinal',
    stepNum: 8,
    labelPlain: '8. Deltas',
    labelTech: '8. Supply',
    mobileLabel: '8. Deltas',
    questionPlain: 'How did coverage change across waves, and where are chip bottlenecks?',
    questionTech: 'Wave 1–3 Snapshot Deltas & T08/T04 Compute Supply Chain',
    testId: 'nav-longitudinal',
  },
];

export const App: React.FC = () => {
  const [view, setView] = useState<ViewId>('overview');
  const [theme, setTheme] = useState<'research-light' | 'research-dark'>('research-light');
  const [techMode, setTechMode] = useState<boolean>(false);
  const [selectedDomain, setSelectedDomain] = useState<DomainId>('D1');
  const [domainFilter, setDomainFilter] = useState<DomainId | 'ALL'>('ALL');
  const [selectedEntityId, setSelectedEntityId] = useState<string>(
    dossiers.dossiers[0]?.entity_id ?? 'd1-hiddenlayer'
  );
  const [patentFocusEntityId, setPatentFocusEntityId] = useState<string | null>(null);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName ?? '';
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      if (e.key === '1') setView('overview');
      else if (e.key === '2') setView('domains');
      else if (e.key === '3') setView('crosswalk');
      else if (e.key === '4') setView('dossiers');
      else if (e.key === '5') setView('patents');
      else if (e.key === '6') setView('literature');
      else if (e.key === '7') setView('synthesis');
      else if (e.key === '8') setView('longitudinal');
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, []);

  const currentView = VIEWS.find((v) => v.id === view) ?? VIEWS[0];

  const handleExploreDomains = (domainId?: DomainId) => {
    if (domainId) {
      setSelectedDomain(domainId);
      setDomainFilter(domainId);
    }
    setView('domains');
  };

  const handleOpenDossiers = (domainId: DomainId, entityId?: string) => {
    setSelectedDomain(domainId);
    setDomainFilter(domainId);
    if (entityId) {
      setSelectedEntityId(entityId);
    } else {
      const first = dossiers.dossiers.find((d) => d.domain_id === domainId);
      if (first) setSelectedEntityId(first.entity_id);
    }
    setView('dossiers');
  };

  const handleOpenPatents = (domainId: DomainId, entityId: string) => {
    setSelectedDomain(domainId);
    setDomainFilter(domainId);
    setPatentFocusEntityId(entityId);
    setView('patents');
  };

  const handleOpenLiterature = (domainId: DomainId) => {
    setSelectedDomain(domainId);
    setDomainFilter(domainId);
    setView('literature');
  };

  const handleOpenSynthesis = (domainId?: DomainId) => {
    if (domainId) {
      setSelectedDomain(domainId);
      setDomainFilter(domainId);
    }
    setView('synthesis');
  };

  return (
    <div>
      {/* Slim single-line top bar (<= 48px on desktop, zero wrapped links) */}
      <header className="topbar" data-testid="topbar">
        <div className="topbar__brand">
          <span className="topbar__mark" aria-hidden="true" />
          <span>{techMode ? 'AI Atlas · Wave 1–3' : 'AI Market Atlas'}</span>
        </div>

        <nav className="topbar__nav" aria-label="Atlas sections">
          {VIEWS.map((v) => (
            <button
              key={v.id}
              type="button"
              className={`topbar__step ${view === v.id ? 'is-active' : ''}`}
              data-testid={v.testId}
              aria-current={view === v.id ? 'page' : undefined}
              onClick={() => setView(v.id)}
            >
              {techMode ? v.labelTech : v.labelPlain}
            </button>
          ))}
        </nav>

        <div className="topbar__tools">
          <button
            type="button"
            className="topbar__btn"
            data-testid="tech-mode-toggle"
            aria-pressed={techMode}
            onClick={() => setTechMode((prev) => !prev)}
          >
            {techMode ? 'Technical codes' : 'Plain words'}
          </button>
          <button
            type="button"
            className="topbar__btn"
            data-testid="theme-toggle-btn"
            aria-pressed={theme === 'research-dark'}
            onClick={() =>
              setTheme((t) => (t === 'research-light' ? 'research-dark' : 'research-light'))
            }
          >
            {theme === 'research-light' ? 'Dark' : 'Light'}
          </button>
        </div>
      </header>

      {/* Whisper-quiet View N of 8 context strip */}
      <div className="context-strip">
        <div className="context-strip__left">
          <span data-testid="view-counter">
            View {currentView.stepNum} of {VIEWS.length}
          </span>
          <span>·</span>
          <span>{techMode ? currentView.questionTech : currentView.questionPlain}</span>
        </div>
        <div className="context-strip__right">
          <label className="context-strip__label" htmlFor="global-domain-jump">
            {techMode ? 'Domain scope:' : 'Focus area:'}
          </label>
          <select
            id="global-domain-jump"
            className="context-strip__select"
            data-testid="global-domain-select"
            value={domainFilter}
            onChange={(e) => {
              const val = e.target.value as DomainId | 'ALL';
              setDomainFilter(val);
              if (val !== 'ALL') {
                setSelectedDomain(val);
              }
            }}
          >
            <option value="ALL">
              {techMode ? 'All Wave 1–3 (D1–D15)' : 'All 15 Areas'}
            </option>
            {DOMAIN_ORDER.map((id) => (
              <option key={id} value={id}>
                {techMode ? `${id} · ${DOMAIN_SPECS[id].techTitle}` : DOMAIN_SPECS[id].plainTitle}
              </option>
            ))}
          </select>
          <span className="code-pill">
            {techMode ? `wave=${atlasState.current_wave}` : 'Wave 1–3'}
          </span>
        </div>
      </div>

      <div className="double-rule" />

      <main className="shell">
        {view === 'overview' && (
          <OverviewView
            techMode={techMode}
            onExploreDomains={handleExploreDomains}
          />
        )}
        {view === 'domains' && (
          <DomainsView
            selectedDomain={selectedDomain}
            onSelectDomain={(id) => {
              setSelectedDomain(id);
              setDomainFilter(id);
            }}
            onOpenDossiers={handleOpenDossiers}
            techMode={techMode}
          />
        )}
        {view === 'crosswalk' && (
          <CrosswalkView
            selectedDomain={domainFilter}
            onSelectDomain={setDomainFilter}
            onOpenDossiers={handleOpenDossiers}
            techMode={techMode}
          />
        )}
        {view === 'dossiers' && (
          <DossiersView
            selectedDomain={domainFilter}
            selectedEntityId={selectedEntityId}
            onSelectDomain={setDomainFilter}
            onSelectEntity={setSelectedEntityId}
            onOpenPatents={handleOpenPatents}
            techMode={techMode}
          />
        )}
        {view === 'patents' && (
          <PatentsView
            selectedDomain={domainFilter}
            focusEntityId={patentFocusEntityId}
            onSelectDomain={(val) => {
              setDomainFilter(val);
              setPatentFocusEntityId(null);
            }}
            onClearEntityFocus={() => setPatentFocusEntityId(null)}
            onOpenLiterature={handleOpenLiterature}
            techMode={techMode}
          />
        )}
        {view === 'literature' && (
          <LiteratureView
            selectedDomain={domainFilter}
            onSelectDomain={setDomainFilter}
            onJumpToPatent={handleOpenPatents}
            onReturnOverview={() => setView('overview')}
            techMode={techMode}
          />
        )}
        {view === 'synthesis' && (
          <WhiteSpaceRadarView
            selectedDomain={domainFilter}
            onSelectDomain={setDomainFilter}
            onOpenDossiers={handleOpenDossiers}
            onOpenPatents={handleOpenPatents}
            onOpenLiterature={handleOpenLiterature}
            techMode={techMode}
          />
        )}
        {view === 'longitudinal' && (
          <LongitudinalView
            onInspectDomain={handleExploreDomains}
            onOpenSynthesis={handleOpenSynthesis}
            onOpenDossiers={(domainId) => handleOpenDossiers(domainId)}
            techMode={techMode}
          />
        )}
      </main>

      {/* Sticky mobile bottom 8-view bar */}
      <nav className="mobile-nav" aria-label="Mobile sections">
        {VIEWS.map((v) => (
          <button
            key={v.id}
            type="button"
            className={`mobile-nav__btn ${view === v.id ? 'is-active' : ''}`}
            data-testid={`mobile-${v.testId}`}
            onClick={() => setView(v.id)}
          >
            {v.mobileLabel}
          </button>
        ))}
      </nav>
    </div>
  );
};
