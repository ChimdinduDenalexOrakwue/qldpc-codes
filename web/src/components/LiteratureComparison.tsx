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
    label: '[[240,16,14]]',
    weightTag: 'w=6',
    ler: LER_240,
    widthPct: (LER_240 / LER_SURFACE) * 100,
    color: '#16735B',
    callout: `${PT5_240.block_fails} / 10,000 failed blocks`,
    bold: true,
  },
  {
    label: '[[192,16,13]]',
    weightTag: 'w=7',
    ler: LER_192,
    widthPct: (LER_192 / LER_SURFACE) * 100,
    color: '#2457C5',
    callout: `${PT5_192.block_fails} / 10,000 failed blocks`,
    bold: true,
  },
  {
    label: 'IBM Gross',
    weightTag: 'w=6',
    ler: LER_GROSS,
    widthPct: (LER_GROSS / LER_SURFACE) * 100,
    color: '#646E7D',
    callout: `${PT5_GROSS.block_fails} / 10,000 failed blocks`,
  },
  {
    label: 'Surface-121',
    weightTag: 'w=4',
    ler: LER_SURFACE,
    widthPct: 100,
    color: '#B8B5AA',
    callout: `${PT5_SURFACE.block_fails} / 10,000 failed blocks`,
  },
];

export function LiteratureComparison() {
  return (
    <section id="benchmarks" className="band-section">
      <div className="container">
        <div className="section-header-row">
          <div className="workbench-heading-block">
            <h2 className="section-title heading-inline-tip">
              <span>Benchmarks</span>
              <InfoTooltip
                ariaLabel="About the 2021 to 2026 public code audit"
                title="826 Public Codes (20 Papers + qecchallenge.com)"
                content="We compared all 20 codes against 826 public codes using up to 300 hardware qubits, check weights 6 to 8, at least 2 logical qubits, and distance 2 or higher. That list combines 584 codes from 20 research papers with 242 community entries from qecchallenge.com."
              />
            </h2>
          </div>

          <div className="section-right-tip">
            <InfoTooltip
              align="right"
              ariaLabel="List of all 20 primary papers plus Unitary Foundation qLDPC Challenge"
              triggerText="20 papers"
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
                <span>Noise at 5%</span>
                <InfoTooltip
                  ariaLabel="About 5% simulated failure rate bars"
                  title="Simulated Noise at 5% (10,000 Runs)"
                  content="Shows how often each code fails when hardware qubits have a 5% error rate across 10,000 simulated rounds with ideal check circuits. Our [[240,16,14]] code failed 10 times versus 74 for IBM Gross—7.4× fewer failed blocks, and 9.9× lower risk per protected qubit."
                />
              </h3>
              <span className="plate-meta mono">pL</span>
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
          </div>

          {/* Right Card: 2026 Two-Tier Reconciliation Summary (2x2 hairline grid) */}
          <div className="plate bench-card">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>2026 Audit</span>
                <InfoTooltip
                  align="right"
                  ariaLabel="About the 2026 two-tier summary"
                  content="We checked our 20 proven codes twice: first against 584 codes from 20 published papers, and second against all 826 public codes including community entries on qecchallenge.com."
                />
              </h3>
              <span className="plate-meta mono">826 codes</span>
            </div>

            <div className="audit-summary-list">
              <div className="audit-summary-row">
                <div className="audit-summary-head">
                  <span className="audit-summary-title">Published paper check</span>
                  <InfoTooltip
                    ariaLabel="About published and arXiv paper comparison"
                    content="Four of our 20 codes ([[126,14,8]], [[160,36,6]], [[252,20,10]], and [[150,33,6]]) are not beaten by any of the 584 codes across 20 published research papers. Two more tie published records, and the other 14 serve as proven-distance benchmarks."
                  />
                </div>
                <p className="audit-summary-text">
                  Compared against 584 codes from 20 published papers across size, capacity, error
                  distance, and check weight.
                </p>
              </div>

              <div className="audit-summary-row">
                <div className="audit-summary-head">
                  <span className="audit-summary-title">Full public corpus &amp; graph ties</span>
                  <InfoTooltip
                    align="right"
                    ariaLabel="About full public comparison including qecchallenge.com"
                    content="Once recent community codes from qecchallenge.com are included, one code ties the best public trade-off with a distinct wiring graph ([[150,33,6]]), three tie with matching graphs ([[72,6,9]], [[160,36,6]], [[240,16,14]]), and 16 serve as benchmarks."
                  />
                </div>
                <p className="audit-summary-text">
                  Adding community entries from qecchallenge.com brings the reference pool to 826
                  public codes (excluding trivial distance-1 cases), checked for graph equivalence.
                </p>
              </div>

              <div className="audit-summary-row">
                <div className="audit-summary-head">
                  <span className="audit-summary-title">Two-solver exact distance proof</span>
                  <InfoTooltip
                    align="right"
                    ariaLabel="About two-solver exact proofs"
                    content="Two separate math programs—SciPy’s HiGHS integer solver and a custom C++20 search program—proved every error distance and agreed on all 20 codes. Software cross-checking is separate from formal peer review."
                  />
                </div>
                <p className="audit-summary-text">
                  Every code’s minimum undetectable error weight is verified independently by both
                  an integer solver and an exhaustive C++20 search.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Cyclic Floquet Measurement Gates & Optical-Link Decoding */}
        <div className="bench-grid" style={{ marginTop: '14px' }}>
          <div className="plate bench-card">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>Cyclic Floquet Gates</span>
                <InfoTooltip
                  ariaLabel="About cyclic measurement monodromy across 10 non-Abelian CSS codes"
                  title="Non-Commuting Gates From Measurement Loops"
                  content="Static wiring alone gives zero non-commuting Clifford pairs on these codes. Running cyclic Floquet measurement loops across all 10 non-Abelian CSS codes (including all 4 top-tier codes) produces 112,102 certified non-commuting pairs from 1,637 distinct measurement generators (1,612 exact check-weight preserving), lifting mean minimum detector overlap from 18.86% to 54.77%. Every gate is verified with exact Aaronson–Gottesman mod-4 phases and exact small-code wavefunctions to ≤ 2.2 × 10⁻¹⁵."
                />
              </h3>
              <span className="plate-meta mono">10/10 codes</span>
            </div>

            <div className="ler-bar-list">
              <div className="ler-bar-item">
                <div className="ler-bar-top">
                  <span className="ler-bar-title-group">
                    <span className="bench-bar-name bold">Weight-preserving loops</span>
                    <span className="ler-weight-tag mono">1,612 / 1,637 gens</span>
                  </span>
                  <span className="ler-val-text mono" style={{ color: '#16735B' }}>
                    54.77% overlap
                  </span>
                </div>
                <div className="bench-bar-track">
                  <div className="bench-bar-fill" style={{ width: '54.8%', background: '#16735B' }} />
                </div>
                <div className="ler-callout-sub mono" style={{ color: '#16735B' }}>
                  112,102 certified non-commuting Clifford pairs · 4/4 top-tier codes
                </div>
              </div>

              <div className="ler-bar-item">
                <div className="ler-bar-top">
                  <span className="ler-bar-title-group">
                    <span className="bench-bar-name">Earlier single-step loops</span>
                    <span className="ler-weight-tag mono">baseline</span>
                  </span>
                  <span className="ler-val-text mono" style={{ color: '#646E7D' }}>
                    18.86% overlap
                  </span>
                </div>
                <div className="bench-bar-track">
                  <div className="bench-bar-fill" style={{ width: '18.9%', background: '#B8B5AA' }} />
                </div>
                <div className="ler-callout-sub mono" style={{ color: '#646E7D' }}>
                  0 non-commuting pairs before cyclic plaquette-order loops
                </div>
              </div>
            </div>
          </div>

          <div className="plate bench-card">
            <div className="bench-card-header">
              <h3 className="bench-card-title">
                <span>Optical-Link Decoding</span>
                <InfoTooltip
                  align="right"
                  ariaLabel="About photonic-link aware BP-OSD decoding"
                  title="Accounting for Noisier Long-Range Photonic Links"
                  content="When long-range parity checks jump across modular chips over optical links, those edges carry higher physical noise than local chip couplers. Telling the BP-OSD decoder which checks cross optical links cuts logical failure rates by 2.192× geometric mean (and up to 25.14× peak) compared with uniform noise assumptions."
                />
              </h3>
              <span className="plate-meta mono">BP-OSD</span>
            </div>

            <div className="ler-bar-list">
              <div className="ler-bar-item">
                <div className="ler-bar-top">
                  <span className="ler-bar-title-group">
                    <span className="bench-bar-name bold">Link-aware BP-OSD</span>
                    <span className="ler-weight-tag mono">10× link noise</span>
                  </span>
                  <span className="ler-val-text mono" style={{ color: '#2457C5' }}>
                    2.192× lower LER
                  </span>
                </div>
                <div className="bench-bar-track">
                  <div className="bench-bar-fill" style={{ width: '45.6%', background: '#2457C5' }} />
                </div>
                <div className="ler-callout-sub mono" style={{ color: '#2457C5' }}>
                  Geometric mean reduction · up to 25.14× lower failure rate on peak split
                </div>
              </div>

              <div className="ler-bar-item">
                <div className="ler-bar-top">
                  <span className="ler-bar-title-group">
                    <span className="bench-bar-name">Uniform-noise BP-OSD</span>
                    <span className="ler-weight-tag mono">link-blind</span>
                  </span>
                  <span className="ler-val-text mono" style={{ color: '#646E7D' }}>
                    1.00× baseline
                  </span>
                </div>
                <div className="bench-bar-track">
                  <div className="bench-bar-fill" style={{ width: '100%', background: '#B8B5AA' }} />
                </div>
                <div className="ler-callout-sub mono" style={{ color: '#646E7D' }}>
                  Treats local couplers and noisier optical links identically
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
