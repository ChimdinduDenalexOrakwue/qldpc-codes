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

const LER_240 = getPointAtP(W6_CROWN.bposd_points, 0.05)!.per_logical_ler;
const LER_192 = getPointAtP(W7_CROWN.bposd_points, 0.05)!.per_logical_ler;
const LER_GROSS = getPointAtP(IBM_GROSS.points, 0.05)!.per_logical_ler;
const LER_SURFACE = getPointAtP(SURFACE_121.points, 0.05)!.per_logical_ler;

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
    callout: `${(LER_GROSS / LER_240).toFixed(1)}× lower vs. IBM [[144,12,12]]`,
    bold: true,
  },
  {
    label: '[[192, 16, 13]]',
    weightTag: 'w = 7',
    ler: LER_192,
    widthPct: (LER_192 / LER_SURFACE) * 100,
    color: '#2457C5',
    callout: `${(LER_GROSS / LER_192).toFixed(1)}× lower vs. IBM [[144,12,12]]`,
    bold: true,
  },
  {
    label: 'IBM Gross code [[144, 12, 12]] (2024)',
    weightTag: 'w = 6',
    ler: LER_GROSS,
    widthPct: (LER_GROSS / LER_SURFACE) * 100,
    color: '#646E7D',
  },
  {
    label: 'Surface-121 [[121, 1, 11]]',
    weightTag: 'w = 4',
    ler: LER_SURFACE,
    widthPct: 100,
    color: '#B8B5AA',
    callout: `${(LER_SURFACE / LER_240).toFixed(1)}× higher`,
  },
];

export function LiteratureComparison() {
  return (
    <section id="benchmarks" className="band-section">
      <div className="container">
        <div className="section-header-row">
          <div className="heading-with-tip">
            <h2 className="section-title">Verified against 2026 literature</h2>
            <InfoTooltip
              ariaLabel="About the 2021 to 2026 literature comparison"
              content="Every certified code is audited for strict Pareto dominance across n, k, d, and check weight w against 572 curated finite-length Calderbank–Shor–Steane (CSS) qLDPC baselines from 19 primary 2021–2026 papers (incorporating the complete exact Pareto frontier of 22,546+ published codes)."
            />
          </div>

          <div className="section-right-tip">
            <InfoTooltip
              align="right"
              ariaLabel="List of all 19 primary 2021 to 2026 baseline papers"
              triggerText="572 baselines · 19 papers"
              title="2021–2026 Literature Corpus (19 primary papers; 22,546+ codes surveyed)"
              content={LITERATURE_CITATIONS_TOOLTIP}
            />
          </div>
        </div>

        <div className="bench-grid">
          {/* Left Card: Logical failure at p = 5% (proportional linear squared bars) */}
          <div className="plate">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>Logical failure at p = 5%</span>
                <InfoTooltip
                  ariaLabel="About p = 5% logical failure rate bars"
                  content="Per-logical error rate under identical depolarizing BP-OSD decoding (10,000 shots). Bar lengths are strictly linear relative to Surface-121 (1.80×10⁻³ = 100%)."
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

          {/* Right Card: 2026 Frontier Summary (2x2 hairline grid) */}
          <div className="plate">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>2026 Frontier Summary</span>
                <InfoTooltip
                  align="right"
                  ariaLabel="About the 2026 Frontier Summary metrics"
                  content="Summary across all 20 mutually Pareto-optimal exact-distance-certified codes compared against both exact-proven and heuristic upper-bound published tables."
                />
              </h3>
              <span className="plate-meta mono">2021–2026 corpus</span>
            </div>

            <div className="frontier-summary-grid">
              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono pine-val">9 / 20</div>
                <div className="frontier-stat-label">
                  <span>Novel exact frontier</span>
                  <InfoTooltip
                    ariaLabel="About Novel exact frontier status"
                    content="8 of 20 codes are strictly undominated and untied across all 572 curated 2021–2026 CSS baselines (exact proofs + heuristic upper bounds; 22,546+ published codes), plus exact-certified [[196,12,14]] — led by our weight-6 girth-8 high-rate Lifted Product LP(1×2, 2×1) family."
                  />
                </div>
                <div className="frontier-stat-meta mono">8 vs. all bounds · 1 vs. exact proofs</div>
              </div>

              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono">11 / 20</div>
                <div className="frontier-stat-label">
                  <span>On exact 2026 frontier</span>
                  <InfoTooltip
                    align="right"
                    ariaLabel="About On exact 2026 frontier status"
                    content="Includes 9 novel frontier codes plus 2 alternative algebraic constructions verified permutation-isomorphic to published 2026 codes: [[240,16,14]] (Abelian Lifted Product equivalent to Lee 2026 Two-Block Group Algebra) and [[72,6,9]] (Coset-2BGA equivalent to Khesin–Lu 2026 mirror code). All 20/20 are mutually Pareto-optimal."
                  />
                </div>
                <div className="frontier-stat-meta mono">9 novel + 2 known equiv.</div>
              </div>

              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono">572</div>
                <div className="frontier-stat-label">
                  <span>Curated CSS baselines</span>
                </div>
                <div className="frontier-stat-meta mono">19 papers (22,546+ surveyed)</div>
              </div>

              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono pine-val">20 / 20</div>
                <div className="frontier-stat-label">
                  <span>Proven exact distance</span>
                  <InfoTooltip
                    align="right"
                    ariaLabel="About exact distance proofs"
                    content="Every code's minimum distance is proven exact (0% MILP optimality gap) independently by SciPy HiGHS MILP and a zero-symmetry C++20 branch-and-bound solver."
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
