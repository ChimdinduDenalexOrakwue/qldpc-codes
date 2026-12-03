import {
  IBM_GROSS,
  LITERATURE_CITATIONS_TOOLTIP,
  SURFACE_121,
  formatSci,
  getCodeById,
  getPointAtP,
} from '../engine/qldpc.ts';
import { InfoTooltip } from './InfoTooltip.tsx';

const W6_CROWN = getCodeById('w6_n240_k16_d14_LP22_C6xC10');
const W7_CROWN = getCodeById('w7_n192_k16_d13_2BGA_D4xC12');

const PT5_240 = getPointAtP(W6_CROWN.bposd_points, 0.05)!;
const PT5_192 = getPointAtP(W7_CROWN.bposd_points, 0.05)!;
const PT5_GROSS = getPointAtP(IBM_GROSS.points, 0.05)!;
const PT5_SURFACE = getPointAtP(SURFACE_121.points, 0.05)!;

const LER_240 = PT5_240.per_logical_ler;
const LER_192 = PT5_192.per_logical_ler;
const LER_GROSS = PT5_GROSS.per_logical_ler;
const LER_SURFACE = PT5_SURFACE.per_logical_ler;

interface BenchmarkBarItem {
  label: string;
  weightTag: string;
  ler: number;
  widthPct: number;
  color: string;
  callout?: string;
  bold?: boolean;
}

const FAILURE_BARS: ReadonlyArray<BenchmarkBarItem> = [
  {
    label: '[[240, 16, 14]] (Lifted Product)',
    weightTag: 'w = 6',
    ler: LER_240,
    widthPct: (LER_240 / LER_SURFACE) * 100,
    color: '#16735B',
    callout: `${PT5_240.block_fails}/10k blocks · ${(PT5_GROSS.block_fails / PT5_240.block_fails).toFixed(1)}× block · ${(LER_GROSS / LER_240).toFixed(1)}× per logical qubit vs. Gross`,
    bold: true,
  },
  {
    label: '[[192, 16, 13]]',
    weightTag: 'w = 7',
    ler: LER_192,
    widthPct: (LER_192 / LER_SURFACE) * 100,
    color: '#2457C5',
    callout: `${PT5_192.block_fails}/10k blocks · ${(PT5_GROSS.block_fails / PT5_192.block_fails).toFixed(1)}× block · ${(LER_GROSS / LER_192).toFixed(1)}× per logical qubit vs. Gross`,
    bold: true,
  },
  {
    label: 'IBM Gross [[144, 12, 12]] (2024)',
    weightTag: 'w = 6',
    ler: LER_GROSS,
    widthPct: (LER_GROSS / LER_SURFACE) * 100,
    color: '#646E7D',
    callout: `${PT5_GROSS.block_fails}/10k blocks · reference yardstick`,
  },
  {
    label: 'Surface-121 [[121, 1, 11]]',
    weightTag: 'w = 4',
    ler: LER_SURFACE,
    widthPct: 100,
    color: '#B8B5AA',
    callout: `${PT5_SURFACE.block_fails}/10k blocks · ${(LER_SURFACE / LER_240).toFixed(1)}× higher per logical qubit`,
  },
];

export function LiteratureComparison() {
  return (
    <section id="benchmarks" className="band-section">
      <div className="container">
        <div className="section-header-row">
          <div className="workbench-heading-block">
            <h2 className="section-title heading-inline-tip">
              <span>Checked against 826 public codes</span>
              <InfoTooltip
                ariaLabel="About the 2021 to 2026 public code audit"
                content="We compare all 20 codes (and run exact graph-match tests on all ties) across n ≤ 300, w ∈ {6, 7, 8}, k ≥ 2, and d ≥ 2. Tier 1 covers 584 codes from 20 research papers (22,546+ surveyed). Tier 2 adds 242 exact frontier entries and 62 backfills from qecchallenge.com (4,158 public codes), omitting 14 trivial d = 1 tuples."
              />
            </h2>
            <p className="section-intro">
              We compare simulated error rates side by side. We also rank all 20 codes against 20 research papers and
              the public qecchallenge.com board.
            </p>
          </div>

          <div className="section-right-tip">
            <InfoTooltip
              align="right"
              ariaLabel="List of all 20 primary papers plus Unitary Foundation qLDPC Challenge"
              triggerText="826 baselines · 20 papers + qecchallenge"
              title="2021–2026 Public Corpus (20 papers + qecchallenge.com)"
              content={LITERATURE_CITATIONS_TOOLTIP}
            />
          </div>
        </div>

        <div className="bench-grid">
          {/* Left Card: Logical failure at p = 5% (proportional linear squared bars) */}
          <div className="plate bench-card">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>Simulated failure rate at 5% noise</span>
                <InfoTooltip
                  ariaLabel="About 5% code-capacity failure rate bars"
                  content="Shows raw block failures out of 10,000 runs and per-logical error rate p_L = 1 − (1 − P_block)^(1/k) under single-round code-capacity noise with BP-OSD decoding. Bar widths scale linearly to Surface-121."
                />
              </h3>
              <span className="plate-meta mono">Lower is better</span>
            </div>

            <div className="ler-bar-list">
              {FAILURE_BARS.map((item) => (
                <div key={item.label} className="ler-bar-item">
                  <div className="ler-bar-top">
                    <span className="ler-bar-title-group">
                      <span className={`bench-bar-name${item.bold ? ' bold' : ''}`}>{item.label}</span>
                      <span className="ler-weight-tag mono">{item.weightTag}</span>
                    </span>
                    <span className="ler-val-text mono" style={{ color: item.bold ? '#14181F' : '#47505E' }}>
                      {formatSci(item.ler)}
                    </span>
                  </div>
                  <div className="bench-bar-track">
                    <div
                      className="bench-bar-fill"
                      style={{
                        width: `${Math.max(item.widthPct, 2)}%`,
                        background: item.color,
                      }}
                    />
                  </div>
                  {item.callout && (
                    <div
                      className="ler-callout-sub mono"
                      style={{
                        color: item.color === '#B8B5AA' ? '#646E7D' : item.color,
                      }}
                    >
                      {item.callout}
                    </div>
                  )}
                </div>
              ))}
            </div>

            <div className="bench-card-footnote mono">
              Code-capacity depolarizing noise (10,000 shots/point) · ideal checks, not circuit-level.
            </div>
          </div>

          {/* Right Card: 2026 Two-Tier Reconciliation Summary (2x2 hairline grid) */}
          <div className="plate bench-card">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>2026 Two-Tier Summary</span>
                <InfoTooltip
                  align="right"
                  ariaLabel="About the 2026 two-tier summary"
                  content="Shows how our 20 proven codes rank in two steps: first against 20 published and arXiv papers alone, then against the full Dec 2026 public corpus including qecchallenge.com."
                />
              </h3>
              <span className="plate-meta mono">2021–2026 corpus</span>
            </div>

            <div className="frontier-summary-grid">
              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono pine-val">4 / 20</div>
                <div className="frontier-stat-label">
                  <span>Undominated vs. papers</span>
                  <InfoTooltip
                    ariaLabel="About published and arXiv paper comparison"
                    content="4 of 20 codes (w=6 [[126,14,8]], [[160,36,6]], [[252,20,10]], and w=7 [[150,33,6]]) are strictly undominated against all 584 codes from 20 primary papers (22,546+ surveyed). Two more tie paper codes, and 14 are exact benchmarks."
                  />
                </div>
                <div className="frontier-stat-meta mono">+ 2 graph ties · 14 benchmarks</div>
              </div>

              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono">4 / 20</div>
                <div className="frontier-stat-label">
                  <span>On full public frontier</span>
                  <InfoTooltip
                    align="right"
                    ariaLabel="About full public comparison including qecchallenge.com"
                    content="Once Oct–Nov 2026 community codes from qecchallenge.com (4,158 public codes) are added: 0/20 stand alone, 1/20 is a distinct non-isomorphic frontier tie (w=7 [[150,33,6]]), 3/20 are exact graph ties ([[72,6,9]], [[160,36,6]], [[240,16,14]]), and 16/20 are benchmarks."
                  />
                </div>
                <div className="frontier-stat-meta mono">1 distinct tie · 3 equiv. (0 solo)</div>
              </div>

              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono">826</div>
                <div className="frontier-stat-label">
                  <span>Public CSS baselines</span>
                  <InfoTooltip
                    ariaLabel="About the 826 baseline filter"
                    content="Exact filter: n ≤ 300, w ∈ {6, 7, 8}, k ≥ 2, and d ≥ 2. We leave out 14 trivial d = 1 tuples from unitaryfoundation/qldpc-challenge (commit 719d99facf6f) so all 242 frontier additions and 62 backfills match cleanly."
                  />
                </div>
                <div className="frontier-stat-meta mono">n ≤ 300 · w = 6–8 · d ≥ 2</div>
              </div>

              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono pine-val">20 / 20</div>
                <div className="frontier-stat-label">
                  <span>Proven exact distance</span>
                  <InfoTooltip
                    align="right"
                    ariaLabel="About two-solver exact proofs"
                    content="Two independent solvers—SciPy HiGHS MILP (0% optimality gap) and zero-symmetry C++20 branch-and-bound—agree on every exact distance. Software cross-checking is distinct from external peer review."
                  />
                </div>
                <div className="frontier-stat-meta mono">HiGHS MILP + C++20 BnB</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
