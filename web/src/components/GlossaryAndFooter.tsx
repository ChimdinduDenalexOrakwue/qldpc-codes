import { useState } from 'react';
import { GLOSSARY_ITEMS, TECHNICAL_DETAIL_ITEMS } from '../engine/qldpc.ts';
import { BookIcon, DocIcon, GitHubIcon, IndexGridIcon, XLogoIcon } from './Icons.tsx';

export function GlossaryAndFooter() {
  const [glossaryOpen, setGlossaryOpen] = useState(false);
  const [techOpen, setTechOpen] = useState(false);

  return (
    <>
      <section className="glossary-drawer-section">
        <div className="container drawer-stack">
          <div className="glossary-card">
            <button
              type="button"
              className="drawer-trigger"
              aria-expanded={glossaryOpen}
              onClick={() => setGlossaryOpen((v) => !v)}
            >
              <span className="drawer-title-wrap">
                <BookIcon />
                <span className="drawer-title">Words you&apos;ll see</span>
              </span>
              <span className="drawer-icon" aria-hidden="true">
                {glossaryOpen ? '−' : '+'}
              </span>
            </button>

            {glossaryOpen && (
              <div className="drawer-body">
                <div className="glossary-grid">
                  {GLOSSARY_ITEMS.map((item) => (
                    <div key={item.term}>
                      <div className="glossary-term">{item.term}</div>
                      <div className="glossary-def">{item.definition}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="glossary-card">
            <button
              type="button"
              className="drawer-trigger"
              aria-expanded={techOpen}
              onClick={() => setTechOpen((v) => !v)}
            >
              <span className="drawer-title-wrap">
                <DocIcon color="#646E7D" />
                <span className="drawer-title">Technical details &amp; proof methods</span>
              </span>
              <span className="drawer-icon" aria-hidden="true">
                {techOpen ? '−' : '+'}
              </span>
            </button>

            {techOpen && (
              <div className="drawer-body">
                <div className="glossary-grid">
                  {TECHNICAL_DETAIL_ITEMS.map((item) => (
                    <div key={item.heading}>
                      <div className="glossary-term">{item.heading}</div>
                      <div className="glossary-def">{item.body}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </section>

      <footer className="site-footer">
        <div className="container">
          <div className="footer-ants-row">
            <a
              href="https://doi.org/10.5281/zenodo.24727878"
              target="_blank"
              rel="noreferrer"
              className="footer-icon-link"
            >
              <DocIcon color="currentColor" />
              <span>Paper (Zenodo)</span>
            </a>
            <span className="footer-vrule" aria-hidden="true" />
            <a
              href="https://github.com/ChimdinduDenalexOrakwue/qldpc-codes"
              target="_blank"
              rel="noreferrer"
              className="footer-icon-link"
            >
              <GitHubIcon />
              <span>GitHub</span>
            </a>
            <span className="footer-vrule" aria-hidden="true" />
            <a
              href="https://research-index-4t5.pages.dev"
              target="_blank"
              rel="noreferrer"
              className="footer-icon-link"
            >
              <IndexGridIcon />
              <span>Research Index</span>
            </a>
            <span className="footer-vrule" aria-hidden="true" />
            <a
              href="https://x.com/denalexorakwue"
              target="_blank"
              rel="noreferrer"
              className="footer-icon-link"
            >
              <XLogoIcon />
              <span>Denalex Orakwue</span>
            </a>
          </div>
        </div>
      </footer>
    </>
  );
}
