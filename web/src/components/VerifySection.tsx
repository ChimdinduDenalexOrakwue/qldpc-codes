import { useMemo, useState, type ReactNode } from 'react';
import { type CertifiedCode, buildCleanCertificateExcerpt } from '../engine/qldpc.ts';
import { CheckIcon, ClipboardIcon } from './Icons.tsx';
import { InfoTooltip } from './InfoTooltip.tsx';

type RunnerKind = 'fast' | 'all' | 'uv' | 'cpp';
type ConsoleTab = 'log' | 'json';

interface VerifySectionProps {
  selectedCode: CertifiedCode;
}

const VERIFICATION_LOG_LINES = [
  '[PASS] Check matrices: 20/20 commute (H_X · H_Z^T = 0 mod 2), exact k & witnesses',
  '[PASS] Graph & corpus: 20/20 connected graphs, girths & 826-code audit (d >= 2)',
  '[PASS] Graph ties:     4/4 frontier ties checked (3 exact matches, 1 distinct)',
  '[PASS] Solver 1 (MILP): 20/20 SciPy HiGHS exact proofs (0.0% optimality gap)',
  '[PASS] Solver 2 (C++):  20/20 zero-symmetry C++20 BnB proofs (1,304/1,304 cosets)',
  '[PASS] Two-solver check: 20/20 exact distance agreement — 0 DISCREPANCIES',
];

export function VerifySection({ selectedCode }: VerifySectionProps) {
  const [runner, setRunner] = useState<RunnerKind>('fast');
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
        id: 'fast',
        label: 'fast',
        cmd: 'make verify-fast',
        renderCmd: () => (
          <>
            make <span className="tok-str">verify-fast</span>
          </>
        ),
      },
      {
        id: 'all',
        label: 'full',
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
          <div className="workbench-heading-block">
            <h2 className="section-title heading-inline-tip">
              <span>Verify locally</span>
              <InfoTooltip
                ariaLabel="About local proof verification"
                content="Clone the open-source repo to recheck every check matrix, graph metric, HiGHS MILP proof, and C++20 branch-and-bound distance proof on your own machine."
              />
            </h2>
            <p className="section-intro">
              Never take a distance claim on faith. Run the fast C++20 prover in seconds or rerun both independent math
              solvers from scratch.
            </p>
          </div>
        </div>

        <div className="sdk-grid">
          {/* Left Column: Dark Command Terminal + Crisp Verification Checklist */}
          <div className="sdk-left-col">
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
                    content="fast runs make verify-fast (all 20 codes via C++20 BnB + matrix & graph checks in ~5–7 s). full runs make verify-all (adds full HiGHS MILP proofs, ~21–30 min). uv runs the Python verifier directly. cpp proves the selected certificate JSON alone."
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

            <div className="plate verify-checklist-card">
              <div className="verify-checklist-item">
                <span className="verify-dot" aria-hidden="true" />
                <span>
                  <strong>Check matrices:</strong> Verifies all X and Z checks commute (H<sub>X</sub> · H<sub>Z</sub>ᵀ =
                  0 mod 2) and match each code&apos;s size.
                </span>
              </div>
              <div className="verify-checklist-item">
                <span className="verify-dot" aria-hidden="true" />
                <span>
                  <strong>Fast proof (~5–7 s):</strong> C++20 branch-and-bound checks all 20 codes and 1,304 cosets.
                </span>
              </div>
              <div className="verify-checklist-item">
                <span className="verify-dot" aria-hidden="true" />
                <span>
                  <strong>Two-solver check:</strong> Adds SciPy HiGHS MILP (0% gap) and 3-colored graph tie tests.
                </span>
              </div>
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

            <div className="console-status-bar mono">
              <span>20/20 certificates verified</span>
              <span>Active: {selectedCode.code_id}</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
