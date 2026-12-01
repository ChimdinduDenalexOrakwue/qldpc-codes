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
    label: '[[240, 16, 14]]',
    weightTag: 'w = 6',
    ler: LER_240,
    widthPct: (LER_240 / LER_SURFACE) * 100,
    color: '#16735B',
    callout: `${(LER_GROSS / LER_240).toFixed(1)}× lower vs. Gross`,
    bold: true,
  },
  {
    label: '[[192, 16, 13]]',
    weightTag: 'w = 7',
    ler: LER_192,
    widthPct: (LER_192 / LER_SURFACE) * 100,
    color: '#2457C5',
    callout: `${(LER_GROSS / LER_192).toFixed(1)}× lower vs. Gross`,
    bold: true,
  },
  {
    label: 'IBM Gross [[144, 12, 12]]',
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
              content="Every certified code is checked for strict Pareto dominance across n, k, d, and check weight w against 379 published finite-length CSS qLDPC codes from 2021–2026."
            />
          </div>

          <div className="section-right-tip">
            <InfoTooltip
              align="right"
              ariaLabel="List of all 14 primary 2021 to 2026 baseline papers"
              triggerText="379 baselines · 14 papers"
              title="2021–2026 Literature Corpus (14 primary papers)"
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
                  content="Summary across all 20 mutually Pareto-optimal dual-certified codes compared against both exact-proven and heuristic upper-bound published tables."
                />
              </h3>
              <span className="plate-meta mono">2021–2026 corpus</span>
            </div>

            <div className="frontier-summary-grid">
              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono pine-val">18 / 20</div>
                <div className="frontier-stat-label">
                  <span>Beat All 2026</span>
                  <InfoTooltip
                    ariaLabel="About Beat All 2026 status"
                    content="18 of 20 certified codes are strictly undominated even when compared against uncertified heuristic distance upper bounds (e.g., GAP QDistRnd) across all 379 published 2021–2026 codes."
                  />
                </div>
                <div className="frontier-stat-meta mono">Exact + heuristic UB</div>
              </div>

              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono">20 / 20</div>
                <div className="frontier-stat-label">
                  <span>Beat Exact 2026</span>
                  <InfoTooltip
                    align="right"
                    ariaLabel="About Beat Exact 2026 status"
                    content="All 20 certified codes are strictly undominated against every published code with an exact-proven distance (183 exact-certified literature entries) and mutually Pareto-optimal with each other."
                  />
                </div>
                <div className="frontier-stat-meta mono">100% mutually Pareto</div>
              </div>

              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono">379</div>
                <div className="frontier-stat-label">
                  <span>Published baselines</span>
                </div>
                <div className="frontier-stat-meta mono">14 primary papers</div>
              </div>

              <div className="frontier-stat-cell">
                <div className="frontier-stat-num mono pine-val">0%</div>
                <div className="frontier-stat-label">
                  <span>Exact MILP gap</span>
                </div>
                <div className="frontier-stat-meta mono">HiGHS + C++20 BnB</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
