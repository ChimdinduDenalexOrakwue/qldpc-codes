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
import { ProjectSwitcher, RESEARCH_HUB_URL } from './components/ProjectSwitcher.tsx';
import { TannerInspector } from './components/TannerInspector.tsx';
import { VerifySection } from './components/VerifySection.tsx';
import { VideoExplainer } from './components/VideoExplainer.tsx';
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
            <div className="header-brand-group">
              <a href={RESEARCH_HUB_URL} className="header-hub-link">
                ← All Research
              </a>
              <span className="header-hub-divider" aria-hidden="true" />
              <a href="#top" className="brand-link" onClick={() => setActiveNav('explorer')}>
                <TannerLatticeMark />
                <span>qLDPC.</span>
              </a>
            </div>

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
            <ProjectSwitcher currentId="qldpc" />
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
            <a
              href={RESEARCH_HUB_URL}
              className="mobile-hub-link"
              aria-label="All Research Hub"
            >
              ← Hub
            </a>
            <ProjectSwitcher currentId="qldpc" compact />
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
                <h1 className="hero-title heading-inline-tip">
                  <span>Quantum Error Codes</span>
                  <InfoTooltip
                    ariaLabel="About quantum error-correcting codes"
                    title="How Quantum Error Codes Work"
                    content="Quantum bits lose data easily whenever stray noise hits a chip. Error-correcting codes spread protected logical qubits across many physical qubits using simple overlapping parity checks. Unlike flat surface grids that spend over a hundred hardware qubits to guard one logical qubit, compact qLDPC codes guard many logical qubits at once while keeping every error limit proven by two independent math solvers."
                  />
                </h1>

                <div className="hero-actions desktop-only-flex">
                  <a href="#explorer" className="primary-btn" onClick={() => setActiveNav('explorer')}>
                    Explore ↓
                  </a>
                  <a
                    href="https://doi.org/10.5281/zenodo.24727878"
                    target="_blank"
                    rel="noreferrer"
                    className="paper-link"
                  >
                    Paper ↗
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

                <a
                  href="#explorer"
                  className="primary-btn mobile-hero-cta mobile-only-block"
                  onClick={() => setActiveNav('explorer')}
                >
                  Explore ↓
                </a>
              </div>
            </div>
          </div>
        </section>

        {/* Explainer Cinema Stage */}
        <section className="video-band" aria-label="Video explainer">
          <div className="container">
            <VideoExplainer
              slug="qldpc_quantum_codes"
              title="Protecting Quantum Bits on Two Flat Circuit Layers"
              durationLabel="2:48"
              version="e0b0e580"
            />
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
