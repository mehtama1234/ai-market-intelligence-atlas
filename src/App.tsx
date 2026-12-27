import React, { useEffect, useState } from 'react';
import { atlasState, DOMAIN_ORDER, DOMAIN_SPECS, dossiers } from './data';
import type { DomainId, ViewId } from './types';
import { OverviewView } from './components/OverviewView';
import { DomainsView } from './components/DomainsView';
import { CrosswalkView } from './components/CrosswalkView';
import { RoleMatrixView } from './components/RoleMatrixView';
import { StartupUniverseView } from './components/StartupUniverseView';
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
    questionPlain: 'What is covered, and what is checked live?',
    questionTech: 'Wave 1–5 Telemetry & Corpus Reconciliation (3,341 / 389 / D1–D20 / 670 / 31 Receipts)',
    testId: 'nav-overview',
  },
  {
    id: 'domains',
    stepNum: 2,
    labelPlain: '2. Domains',
    labelTech: '2. Domains',
    mobileLabel: '2. Domains',
    questionPlain: 'How do all twenty AI areas and our verified tools connect?',
    questionTech: 'D1–D20 Cutaway & Verified Flagship Telemetry Receipts (31 Repos)',
    testId: 'nav-domains',
  },
  {
    id: 'crosswalk',
    stepNum: 3,
    labelPlain: '3. Jobs',
    labelTech: '3. Jobs',
    mobileLabel: '3. Jobs',
    questionPlain: 'Where are companies hiring, and how did live boards shift?',
    questionTech: 'R1 Crosswalk & Wave 5 Live ATS Delta (343/346 Boards · 15 Themes / 50 Packages)',
    testId: 'nav-crosswalk',
  },
  {
    id: 'matrix',
    stepNum: 4,
    labelPlain: '4. Matrix',
    labelTech: '4. Matrix',
    mobileLabel: '4. Matrix',
    questionPlain: 'How do job types map across all twenty AI areas?',
    questionTech: 'R3 Role-Function Matrix (12 Job Families × 20 Domains · 3,341 + ATS Velocity)',
    testId: 'nav-matrix',
  },
  {
    id: 'universe',
    stepNum: 5,
    labelPlain: '5. Startups',
    labelTech: '5. Startups',
    mobileLabel: '5. Startups',
    questionPlain: 'Which 670 startups sit in each area and topic?',
    questionTech: 'R4 Startup Universe Index (140 Tier-A + 530 Tier-B = 670)',
    testId: 'nav-universe',
  },
  {
    id: 'dossiers',
    stepNum: 6,
    labelPlain: '6. Dossiers',
    labelTech: '6. Dossiers',
    mobileLabel: '6. Dossiers',
    questionPlain: 'What problem does each startup solve, and how do we fit?',
    questionTech: 'R2 7-Question Structured Entity Dossiers (140 · 7 per Domain)',
    testId: 'nav-dossiers',
  },
  {
    id: 'patents',
    stepNum: 7,
    labelPlain: '7. Patents',
    labelTech: '7. Patents',
    mobileLabel: '7. Patents',
    questionPlain: 'What is patented, and where did live searches find zero filings?',
    questionTech: 'R3 USPTO / EPO / WIPO / Google Patents Re-Verified Ledger (180)',
    testId: 'nav-patents',
  },
  {
    id: 'literature',
    stepNum: 8,
    labelPlain: '8. Papers',
    labelTech: '8. Papers',
    mobileLabel: '8. Papers',
    questionPlain: 'Which research papers move fastest, and what remains unsolved?',
    questionTech: 'R4 OpenAlex Citation Velocity & Translation Lag (120 Anchor Papers)',
    testId: 'nav-literature',
  },
  {
    id: 'synthesis',
    stepNum: 9,
    labelPlain: '9. Radar',
    labelTech: '9. Radar',
    mobileLabel: '9. Radar',
    questionPlain: 'Where do job demand, open patent space, and verified tools overlap?',
    questionTech: 'R5 Cross-Wave White-Space Synthesis & Flagship Receipts (D1–D20 · 40 Pockets)',
    testId: 'nav-synthesis',
  },
  {
    id: 'longitudinal',
    stepNum: 10,
    labelPlain: '10. Deltas',
    labelTech: '10. Deltas',
    mobileLabel: '10. Deltas',
    questionPlain: 'How did coverage change across five waves, and what shifted live?',
    questionTech: 'Wave 1–5 Snapshot Deltas, Live ATS Delta & T08/T04 Compute Supply Chain',
    testId: 'nav-longitudinal',
  },
];

export const App: React.FC = () => {
  const [view, setView] = useState<ViewId>('overview');
  // Dark mode follows the reader's system setting until they press the theme button.
  const systemDark = () =>
    typeof window !== 'undefined' &&
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-color-scheme: dark)').matches;
  const [theme, setTheme] = useState<'research-light' | 'research-dark'>(() =>
    systemDark() ? 'research-dark' : 'research-light'
  );
  const [themePinned, setThemePinned] = useState<boolean>(false);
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
    if (themePinned || typeof window.matchMedia !== 'function') return undefined;
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const onChange = (e: MediaQueryListEvent) => setTheme(e.matches ? 'research-dark' : 'research-light');
    mq.addEventListener('change', onChange);
    return () => mq.removeEventListener('change', onChange);
  }, [themePinned]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName ?? '';
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      if (e.key === '1') setView('overview');
      else if (e.key === '2') setView('domains');
      else if (e.key === '3') setView('crosswalk');
      else if (e.key === '4') setView('matrix');
      else if (e.key === '5') setView('universe');
      else if (e.key === '6') setView('dossiers');
      else if (e.key === '7') setView('patents');
      else if (e.key === '8') setView('literature');
      else if (e.key === '9') setView('synthesis');
      else if (e.key === '0') setView('longitudinal');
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
          <span>{techMode ? 'AI Atlas · W1–5' : 'AI Map'}</span>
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
            onClick={() => {
              setThemePinned(true);
              setTheme((t) => (t === 'research-light' ? 'research-dark' : 'research-light'));
            }}
          >
            {theme === 'research-light' ? 'Dark' : 'Light'}
          </button>
        </div>
      </header>

      {/* Whisper-quiet View N of 10 context strip */}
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
              {techMode ? 'All Wave 1–5 (D1–D20)' : 'All 20 Areas'}
            </option>
            {DOMAIN_ORDER.map((id) => (
              <option key={id} value={id}>
                {techMode ? `${id} · ${DOMAIN_SPECS[id].techTitle}` : DOMAIN_SPECS[id].plainTitle}
              </option>
            ))}
          </select>
          <span className="code-pill">
            {techMode ? `wave=${atlasState.current_wave}` : 'Wave 1–5'}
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
        {view === 'matrix' && (
          <RoleMatrixView
            selectedDomain={domainFilter}
            onSelectDomain={setDomainFilter}
            onOpenDossiers={handleOpenDossiers}
            onInspectDomain={handleExploreDomains}
            techMode={techMode}
          />
        )}
        {view === 'universe' && (
          <StartupUniverseView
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

        <footer
          className="ecosystem-bar"
          data-testid="ecosystem-bar"
          aria-label="Connected 3-Way Live AI Job Market Ecosystem"
        >
          <span className="ecosystem-bar__label">
            {techMode ? '3-Way AI Market Ecosystem · Live Hubs' : '3-Way Live AI Job Market Ecosystem'}
          </span>
          <nav className="ecosystem-bar__links" aria-label="Connected ecosystem hubs">
            <span className="ecosystem-bar__current" aria-current="page">
              Startup &amp; 20-Domain Atlas (Here)
            </span>
            <a
              className="ecosystem-bar__link"
              href="https://mehtama1234.github.io/fortune-1000-ai-jobs/"
              target="_blank"
              rel="noopener noreferrer"
            >
              Fortune 1000 Live Audit ↗
            </a>
            <a
              className="ecosystem-bar__link"
              href="https://mehtama1234.github.io/all-market-ai-jobs/"
              target="_blank"
              rel="noopener noreferrer"
            >
              All-Market Census (17 Profiles) ↗
            </a>
            <a
              className="ecosystem-bar__link"
              href="https://github.com/mehtama1234/ai-engineering-portfolio"
              target="_blank"
              rel="noopener noreferrer"
            >
              17-Track Career Portfolio ↗
            </a>
          </nav>
        </footer>
      </main>

      {/* Sticky mobile bottom 10-view bar */}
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
