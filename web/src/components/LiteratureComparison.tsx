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
    callout: `${PT5_240.block_fails}/10k blk (${(PT5_GROSS.block_fails / PT5_240.block_fails).toFixed(1)}× blk · ${(LER_GROSS / LER_240).toFixed(1)}×/log vs. Gross)`,
    bold: true,
  },
  {
    label: '[[192, 16, 13]]',
    weightTag: 'w = 7',
    ler: LER_192,
    widthPct: (LER_192 / LER_SURFACE) * 100,
    color: '#2457C5',
    callout: `${PT5_192.block_fails}/10k blk (${(PT5_GROSS.block_fails / PT5_192.block_fails).toFixed(1)}× blk · ${(LER_GROSS / LER_192).toFixed(1)}×/log vs. Gross)`,
    bold: true,
  },
  {
    label: 'IBM Gross code [[144, 12, 12]] (2024)',
    weightTag: 'w = 6',
    ler: LER_GROSS,
    widthPct: (LER_GROSS / LER_SURFACE) * 100,
    color: '#646E7D',
    callout: `${PT5_GROSS.block_fails}/10k blk`,
  },
  {
    label: 'Surface-121 [[121, 1, 11]]',
    weightTag: 'w = 4',
    ler: LER_SURFACE,
    widthPct: 100,
    color: '#B8B5AA',
    callout: `${PT5_SURFACE.block_fails}/10k blk (${(LER_SURFACE / LER_240).toFixed(1)}× higher/log)`,
  },
];

export function LiteratureComparison() {
  return (
    <section id="benchmarks" className="band-section">
      <div className="container">
        <div className="section-header-row">
          <div className="heading-with-tip">
            <h2 className="section-title">Reconciled against 2026 public corpus</h2>
            <InfoTooltip
              ariaLabel="About the 2021 to 2026 public corpus comparison"
              content="Every certified code is audited for two-tier Pareto status (and exact 3-colored Tanner-graph isomorphism on all frontier ties) across n ≤ 300, w ≤ 8 (w ∈ {6, 7, 8}), k ≥ 2, and d ≥ 2 (explicitly omitting 14 trivial d = 1 Pareto tuples in unitaryfoundation/qldpc-challenge) against 584 published/arXiv CSS baselines from 20 primary 2021–2026 papers (22,546+ surveyed codes) plus 242 exact-certified Pareto-frontier submissions and 62 exact backfills from qecchallenge.com (4,158 public codes)."
            />
          </div>

          <div className="section-right-tip">
            <InfoTooltip
              align="right"
              ariaLabel="List of all 20 primary papers plus Unitary Foundation qLDPC Challenge"
              triggerText="826 baselines · 20 papers + qecchallenge"
              title="2021–2026 Public Corpus (20 papers [22,546+ surveyed] + qecchallenge.com [4,158])"
              content={LITERATURE_CITATIONS_TOOLTIP}
            />
          </div>
        </div>

        <div className="bench-grid">
          {/* Left Card: Logical failure at p = 5% (proportional linear squared bars) */}
          <div className="plate">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>Code-capacity failure at p = 5%</span>
                <InfoTooltip
                  ariaLabel="About p = 5% code-capacity failure rate bars"
                  content="Observed block failure counts (out of 10,000 shots) and transformed per-logical error estimates p_L = 1 − (1 − P_block)^(1/k) under single-round code-capacity depolarizing BP-OSD decoding. Bar lengths scale linearly with p_L relative to Surface-121 (1.80×10⁻³ = 100%)."
                />
              </h3>
              <span className="plate-meta mono">Code-capacity · Lower is better</span>
            </div>

            <div className="ler-bar-list">
              {FAILURE_BARS.map((item) => (
                <div key={item.label} className="ler-bar-item">
                  <div className="ler-bar-top">
                    <span className="ler-bar-title-group">
                      <span className={`bench-bar-name${item.bold ? ' bold' : ''}`}>{item.label}</span>
                      <span className="ler-weight-tag mono">{item.weightTag}</span>
                    </span>
                    <span className="ler-bar-num-group mono">
                      {item.callout && (
                        <span
                          className="ler-callout-tag"
                          style={{
                            color: item.color === '#B8B5AA' ? '#646E7D' : item.color,
                          }}
                        >
                          {item.callout}
                        </span>
                      )}
                      <span className="ler-val-text" style={{ color: item.bold ? '#14181F' : '#47505E' }}>
                        {formatSci(item.ler)}
                      </span>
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
                </div>
              ))}
            </div>
          </div>

          {/* Right Card: 2026 Two-Tier Reconciliation Summary (2x2 hairline grid) */}
          <div className="plate">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>2026 Two-Tier Summary</span>
                <InfoTooltip
                  align="right"
                  ariaLabel="About the 2026 two-tier summary metrics"
                  content="Honest two-tier reconciliation across all 20 mutually Pareto-optimal exact-distance-certified codes against (1) 20 primary published/arXiv papers alone and (2) the full Dec 2026 public corpus including unitaryfoundation/qldpc-challenge (qecchallenge.com)."
                />
              </h3>
              <span className="plate-meta mono">2021–2026 corpus</span>
            </div>

            <div className="frontier-summary-grid">
              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono pine-val">4 / 20</div>
                <div className="frontier-stat-label">
                  <span>Undominated vs. arXiv</span>
                  <InfoTooltip
                    ariaLabel="About published and arXiv paper comparison"
                    content="4 of 20 codes (w=6 [[126,14,8]], [[160,36,6]], [[252,20,10]], and w=7 [[150,33,6]]) are strictly undominated against all 584 published/arXiv CSS entries across 20 primary papers (drawn from 22,546+ surveyed codes), plus 2 isomorphic frontier ties ([[72,6,9]], [[240,16,14]]) and 14 dominated benchmarks."
                  />
                </div>
                <div className="frontier-stat-meta mono">+ 2 equiv. · 14 superseded</div>
              </div>

              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono">4 / 20</div>
                <div className="frontier-stat-label">
                  <span>On full public frontier</span>
                  <InfoTooltip
                    align="right"
                    ariaLabel="About full public corpus comparison including qecchallenge.com"
                    content="Including Oct–Nov 2026 exact-certified community submissions on unitaryfoundation/qldpc-challenge (qecchallenge.com, 4,158 public codes): 0/20 are strictly undominated, 1/20 is a pynauty-verified non-isomorphic frontier tie (w=7 [[150,33,6]]), 3/20 are isomorphic frontier ties ([[72,6,9]], [[160,36,6]], [[240,16,14]]), and 16/20 are exact-certified benchmarks."
                  />
                </div>
                <div className="frontier-stat-meta mono">1 distinct tie · 3 equiv. (0 solo)</div>
              </div>

              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono">826</div>
                <div className="frontier-stat-label">
                  <span>Public CSS baselines</span>
                  <InfoTooltip
                    ariaLabel="About the 826 baseline scope filter"
                    content="Exact corpus filter: n ≤ 300, w ≤ 8 (w ∈ {6, 7, 8}), k ≥ 2, and d ≥ 2 — explicitly omitting 14 trivial d = 1 Pareto tuples from unitaryfoundation/qldpc-challenge (commit 719d99facf6f) so all 242 community frontier additions and 62 exact backfills reproduce identically."
                  />
                </div>
                <div className="frontier-stat-meta mono">n ≤ 300 · w ≤ 8 · d ≥ 2 (14 d=1 omitted)</div>
              </div>

              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono pine-val">20 / 20</div>
                <div className="frontier-stat-label">
                  <span>Proven exact distance</span>
                  <InfoTooltip
                    align="right"
                    ariaLabel="About exact distance proofs"
                    content="Every code's minimum distance is proven exact (0% MILP optimality gap) by two independent solver implementations (distinct from external peer review): SciPy HiGHS MILP and a zero-symmetry C++20 branch-and-bound prover."
                  />
                </div>
                <div className="frontier-stat-meta mono">HiGHS MILP + C++20 branch-and-bound</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
