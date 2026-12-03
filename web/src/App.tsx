import { useState } from 'react';
import { GlossaryAndFooter } from './components/GlossaryAndFooter.tsx';
import {
  GitHubIcon,
  HeroQldpcSvgDesktop,
  HeroQldpcSvgMobile,
  TannerLatticeMark,
} from './components/Icons.tsx';
import { InfoTooltip } from './components/InfoTooltip.tsx';
import { LiteratureComparison } from './components/LiteratureComparison.tsx';
import { ParetoWorkbench, type WorkbenchMode } from './components/ParetoWorkbench.tsx';
import { TannerInspector } from './components/TannerInspector.tsx';
import { VerifySection } from './components/VerifySection.tsx';
import { DEFAULT_CODE_ID, getCodeById } from './engine/qldpc.ts';

type ActiveNav = 'explorer' | 'benchmarks' | 'verify';

export function App() {
  const [activeNav, setActiveNav] = useState<ActiveNav>('explorer');
  const [selectedCodeId, setSelectedCodeId] = useState<string>(DEFAULT_CODE_ID);
  const [workbenchMode, setWorkbenchMode] = useState<WorkbenchMode>('pareto');

  const selectedCode = getCodeById(selectedCodeId);

  const handleInspectCode = (codeId: string) => {
    setSelectedCodeId(codeId);
    const el = document.getElementById('inspector');
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  return (
    <div className="page-shell">
      {/* Header (60px Desktop / 52px Mobile) */}
      <header className="site-header">
        <div className="container header-inner">
          <div className="header-left">
            <a href="#top" className="brand-link" onClick={() => setActiveNav('explorer')}>
              <TannerLatticeMark />
              <span>qLDPC.</span>
            </a>

            <nav className="nav-links" aria-label="Primary navigation">
              <a
                href="#explorer"
                className={`nav-link${activeNav === 'explorer' ? ' active' : ''}`}
                onClick={() => setActiveNav('explorer')}
              >
                Explorer
              </a>
              <a
                href="#benchmarks"
                className={`nav-link${activeNav === 'benchmarks' ? ' active' : ''}`}
                onClick={() => setActiveNav('benchmarks')}
              >
                Benchmarks
              </a>
              <a
                href="#verify"
                className={`nav-link${activeNav === 'verify' ? ' active' : ''}`}
                onClick={() => setActiveNav('verify')}
              >
                Verify
              </a>
              <a
                href="https://doi.org/10.5281/zenodo.24727878"
                target="_blank"
                rel="noreferrer"
                className="nav-link"
              >
                Paper
              </a>
            </nav>
          </div>

          <div className="header-right">
            <a
              href="https://github.com/ChimdinduDenalexOrakwue/qldpc-codes"
              target="_blank"
              rel="noreferrer"
              className="header-ext"
            >
              <GitHubIcon />
              <span>GitHub</span>
            </a>
          </div>

          <div className="mobile-header-links">
            <a href="#explorer" className="mobile-nav-link" onClick={() => setActiveNav('explorer')}>
              Explorer
            </a>
            <a
              href="https://doi.org/10.5281/zenodo.24727878"
              target="_blank"
              rel="noreferrer"
              className="mobile-nav-link"
            >
              Paper
            </a>
            <a
              href="https://github.com/ChimdinduDenalexOrakwue/qldpc-codes"
              target="_blank"
              rel="noreferrer"
              className="mobile-nav-icon"
              aria-label="qLDPC on GitHub"
            >
              <GitHubIcon />
            </a>
          </div>
        </div>
      </header>

      <main id="top">
        {/* Visual Hero */}
        <section className="hero-section">
          <div className="container">
            <div className="hero-grid">
              <div className="hero-copy-col">
                <p className="hero-eyebrow mono">PROVEN QUANTUM ERROR CODES</p>
                <h1 className="hero-title">Quantum memory codes with proven error limits</h1>
                <p className="hero-subtitle">
                  Quantum bits lose data fast from stray noise. Error codes protect them by spreading safe logical
                  qubits across many physical ones. A code&apos;s <strong>distance</strong> sets how many flips it can
                  catch at once. Random search only guesses that limit. Inspect 20 codes here whose exact distance is
                  proven by two math solvers and checked against 826 public codes.
                </p>

                <div className="hero-actions desktop-only-flex">
                  <a href="#explorer" className="primary-btn" onClick={() => setActiveNav('explorer')}>
                    Explore 20 proven codes ↓
                  </a>
                  <a
                    href="https://doi.org/10.5281/zenodo.24727878"
                    target="_blank"
                    rel="noreferrer"
                    className="paper-link"
                  >
                    Read the paper ↗
                  </a>
                </div>
              </div>

              <div className="hero-visual-col">
                <div className="hero-diagram-frame">
                  <div className="desktop-only-block">
                    <HeroQldpcSvgDesktop />
                  </div>
                  <div className="mobile-only-block">
                    <HeroQldpcSvgMobile />
                  </div>
                </div>

                <div className="hero-why-row">
                  <InfoTooltip
                    align="right"
                    ariaLabel="Why do quantum error codes matter?"
                    triggerText="Why do quantum error codes matter?"
                    content="Real qubits flip easily from tiny bursts of heat or light. Standard 2D surface codes need over 100 physical qubits to guard just 1 logical qubit. Low-weight qLDPC codes pack 6 to 60 safe logical qubits into one compact block (72 to 280 physical qubits) while keeping each parity check small (weight 6 to 8)."
                  />
                </div>

                <a
                  href="#explorer"
                  className="primary-btn mobile-hero-cta mobile-only-block"
                  onClick={() => setActiveNav('explorer')}
                >
                  Explore 20 proven codes ↓
                </a>
              </div>
            </div>
          </div>
        </section>

        {/* Interactive Code Explorer Workbench (Mode 1 Pareto Frontier & Mode 2 Error-Rate Simulator) */}
        <ParetoWorkbench
          selectedCode={selectedCode}
          onSelectCode={setSelectedCodeId}
          onInspectCode={handleInspectCode}
          mode={workbenchMode}
          onModeChange={setWorkbenchMode}
        />

        {/* Dynamic Check Matrix & Tanner Graph Inspector */}
        <TannerInspector code={selectedCode} />

        {/* Verified Against 2026 Literature */}
        <LiteratureComparison />

        {/* Verify Locally Dark Terminal & Verification Console */}
        <VerifySection selectedCode={selectedCode} />

        {/* Quiet Glossary Drawer & Centered Footer */}
        <GlossaryAndFooter />
      </main>
    </div>
  );
}

export default App;
