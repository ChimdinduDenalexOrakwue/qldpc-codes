import { useMemo, useState, type ReactNode } from 'react';
import { type CertifiedCode, buildCleanCertificateExcerpt } from '../engine/qldpc.ts';
import { CheckIcon, ClipboardIcon } from './Icons.tsx';
import { InfoTooltip } from './InfoTooltip.tsx';

type RunnerKind = 'make' | 'uv' | 'cpp';
type ConsoleTab = 'log' | 'json';

interface VerifySectionProps {
  selectedCode: CertifiedCode;
}

const VERIFICATION_LOG_LINES = [
  '[PASS] Structural GF(2): 20/20 CSS orthogonality (H_X · H_Z^T = 0 mod 2), exact rank k & witnesses',
  '[PASS] Structural GF(2): 20/20 connected Tanner graphs, exact girths & 826-baseline Pareto (n≤300, w≤8, d≥2)',
  '[PASS] Tanner Isom.:     4/4 frontier ties verified (3 isomorphic, 1 non-isomorphic via 3-colored Tanner graph)',
  '[PASS] Exact Distance:   20/20 SciPy HiGHS MILP proven exact distance (0% MILP optimality gap)',
  '[PASS] Exact Distance:   20/20 standalone C++20 branch-and-bound exact distance (all 1,304 cosets)',
  '[PASS] Two-Solver Parity: 20/20 exact distance agreement — 0 DISCREPANCIES',
];

export function VerifySection({ selectedCode }: VerifySectionProps) {
  const [runner, setRunner] = useState<RunnerKind>('make');
  const [consoleTab, setConsoleTab] = useState<ConsoleTab>('log');
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const commands: ReadonlyArray<{
    id: RunnerKind;
    label: string;
    cmd: string;
    renderCmd: () => ReactNode;
  }> = useMemo(
    () => [
      {
        id: 'make',
        label: 'make',
        cmd: 'make verify-all',
        renderCmd: () => (
          <>
            make <span className="tok-str">verify-all</span>
          </>
        ),
      },
      {
        id: 'uv',
        label: 'uv',
        cmd: 'uv run --with numpy --with scipy python3 verify_qldpc_certificates.py',
        renderCmd: () => (
          <>
            uv run --with numpy --with scipy python3 <span className="tok-str">verify_qldpc_certificates.py</span>
          </>
        ),
      },
      {
        id: 'cpp',
        label: 'cpp',
        cmd: `./src/exact_dist_bnb certificates/${selectedCode.code_id}.json`,
        renderCmd: () => (
          <>
            ./src/exact_dist_bnb <span className="tok-str">certificates/{selectedCode.code_id}.json</span>
          </>
        ),
      },
    ],
    [selectedCode.code_id],
  );

  const activeCmd = commands.find((c) => c.id === runner) ?? commands[0];
  const certJsonText = useMemo(() => buildCleanCertificateExcerpt(selectedCode), [selectedCode]);

  const copyText = (text: string, id: string) => {
    navigator.clipboard?.writeText(text).catch(() => {});
    setCopiedId(id);
    window.setTimeout(() => setCopiedId((cur) => (cur === id ? null : cur)), 1500);
  };

  return (
    <section id="verify" className="band-section sdk-section">
      <div className="container">
        <div className="sdk-heading-row">
          <div className="heading-with-tip">
            <h2 className="section-title">Verify locally</h2>
            <InfoTooltip
              ariaLabel="About local independent certificate verification"
              content="Reproduce every GF(2) orthogonality check, Tanner graph metric, SciPy HiGHS MILP proof, and C++20 exact branch-and-bound distance proof locally from the open-source repository."
            />
          </div>
        </div>

        <div className="sdk-grid">
          {/* Dark #161A21 Single-Row Segmented Terminal [ make | uv | cpp ] */}
          <div className="terminal-box">
            <div className="terminal-chrome">
              <div className="terminal-chrome-left">
                <span className="terminal-dots" aria-hidden="true">
                  <span className="terminal-dot" />
                  <span className="terminal-dot" />
                  <span className="terminal-dot" />
                </span>
                <span className="terminal-title mono">terminal</span>
                <InfoTooltip
                  darkSurface
                  ariaLabel="About local verification runners"
                  content="make verify-all compiles C++20 solvers and runs full two-solver HiGHS MILP + C++20 BnB + colored Tanner isomorphism (~21–30 min; use make verify-fast for ~5–7 s C++20 BnB). uv runs the Python certificate verifier directly. cpp invokes the standalone C++20 branch-and-bound prover on the selected certificate."
                />
              </div>

              <div className="terminal-switcher" role="tablist" aria-label="Verification runner">
                {commands.map((item) => {
                  const isActive = runner === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      role="tab"
                      aria-selected={isActive}
                      className={`terminal-switch-tab mono${isActive ? ' active' : ''}`}
                      onClick={() => setRunner(item.id)}
                    >
                      {item.label}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="terminal-row" role="tabpanel" aria-label={`${activeCmd.label} verification command`}>
              <code className="terminal-cmd mono">
                <span className="tok-kw">$ </span>
                {activeCmd.renderCmd()}
              </code>
              <button
                type="button"
                className="term-copy-btn"
                aria-label="Copy verification command"
                title={copiedId === activeCmd.id ? 'Copied' : 'Copy'}
                onClick={() => copyText(activeCmd.cmd, activeCmd.id)}
              >
                {copiedId === activeCmd.id ? <CheckIcon /> : <ClipboardIcon />}
              </button>
            </div>
          </div>

          {/* Dark #161A21 Verification Console */}
          <div className="console-box">
            <div className="console-tabs-bar">
              <div className="console-tabs" role="tablist" aria-label="Verification output view">
                <button
                  type="button"
                  role="tab"
                  aria-selected={consoleTab === 'log'}
                  className={`console-tab${consoleTab === 'log' ? ' active' : ''}`}
                  onClick={() => setConsoleTab('log')}
                >
                  Verification Log
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={consoleTab === 'json'}
                  className={`console-tab${consoleTab === 'json' ? ' active' : ''}`}
                  onClick={() => setConsoleTab('json')}
                >
                  Certificate JSON
                </button>
              </div>

              <button
                type="button"
                className="console-copy-icon-btn"
                aria-label={consoleTab === 'log' ? 'Copy verification log' : 'Copy certificate JSON'}
                title={copiedId === 'console' ? 'Copied' : 'Copy'}
                onClick={() =>
                  copyText(
                    consoleTab === 'log' ? VERIFICATION_LOG_LINES.join('\n') : certJsonText,
                    'console',
                  )
                }
              >
                {copiedId === 'console' ? <CheckIcon /> : <ClipboardIcon />}
              </button>
            </div>

            {consoleTab === 'log' ? (
              <pre className="console-pre">
                <code>
                  {VERIFICATION_LOG_LINES.map((line, idx) => (
                    <span key={idx} className="console-log-line">
                      <span className="tok-str">[PASS]</span>
                      {line.slice(6)}
                      {idx < VERIFICATION_LOG_LINES.length - 1 ? '\n' : ''}
                    </span>
                  ))}
                </code>
              </pre>
            ) : (
              <pre className="console-pre console-json-pre">
                <code>{certJsonText}</code>
              </pre>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
