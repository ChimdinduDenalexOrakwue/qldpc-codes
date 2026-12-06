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
  '[PASS] Matrices: 20/20 H_X·H_Z^T = 0 (mod 2), exact k',
  '[PASS] Corpus:   20/20 graphs, 826 baselines, 4/4 ties (1 distinct)',
  '[PASS] Solvers:  20/20 HiGHS MILP (0% gap) + C++20 BnB (1,304 cosets)',
  '[PASS] Result:   20/20 exact distance match — 0 discrepancies',
];

export function VerifySection({ selectedCode }: VerifySectionProps) {
  const [runner, setRunner] = useState<RunnerKind>('fast');
  const [consoleTab, setConsoleTab] = useState<ConsoleTab>('log');
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [failedId, setFailedId] = useState<string | null>(null);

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

  const copyText = async (text: string, id: string) => {
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard unavailable');
      await navigator.clipboard.writeText(text);
      setFailedId((cur) => (cur === id ? null : cur));
      setCopiedId(id);
      window.setTimeout(() => setCopiedId((cur) => (cur === id ? null : cur)), 1500);
    } catch {
      setCopiedId((cur) => (cur === id ? null : cur));
      setFailedId(id);
      window.setTimeout(() => setFailedId((cur) => (cur === id ? null : cur)), 2000);
    }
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
                content="Clone the repo to verify check matrices, graph metrics, HiGHS MILP proofs (0% gap), and C++20 branch-and-bound proofs (1,304 cosets)."
              />
            </h2>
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
                  aria-label={failedId === activeCmd.id ? 'Copy failed' : 'Copy verification command'}
                  title={failedId === activeCmd.id ? 'Copy failed' : copiedId === activeCmd.id ? 'Copied' : 'Copy'}
                  onClick={() => copyText(activeCmd.cmd, activeCmd.id)}
                >
                  {failedId === activeCmd.id ? (
                    <span className="mono" style={{ fontSize: 11 }}>Copy failed</span>
                  ) : copiedId === activeCmd.id ? (
                    <CheckIcon />
                  ) : (
                    <ClipboardIcon />
                  )}
                </button>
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
                  Log
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={consoleTab === 'json'}
                  className={`console-tab${consoleTab === 'json' ? ' active' : ''}`}
                  onClick={() => setConsoleTab('json')}
                >
                  JSON
                </button>
              </div>

              <button
                type="button"
                className="console-copy-icon-btn"
                aria-label={
                  failedId === 'console'
                    ? 'Copy failed'
                    : consoleTab === 'log'
                      ? 'Copy verification log'
                      : 'Copy certificate JSON'
                }
                title={failedId === 'console' ? 'Copy failed' : copiedId === 'console' ? 'Copied' : 'Copy'}
                onClick={() =>
                  copyText(
                    consoleTab === 'log' ? VERIFICATION_LOG_LINES.join('\n') : certJsonText,
                    'console',
                  )
                }
              >
                {failedId === 'console' ? (
                  <span className="mono" style={{ fontSize: 11 }}>Copy failed</span>
                ) : copiedId === 'console' ? (
                  <CheckIcon />
                ) : (
                  <ClipboardIcon />
                )}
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
              <span>20/20 verified</span>
              <span>{selectedCode.code_id}</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
