import { useMemo, useState } from 'react';
import {
  CERTIFIED_CODES,
  FEATURED_CODE_IDS,
  LITERATURE_CODES,
  PLOT_LANDMARK_IDS,
  SIMULATOR_SERIES,
  type CertifiedCode,
  evaluateLerAtP,
  formatCompactParams,
  formatParams,
  formatRatio,
  formatRivalNote,
  formatSci,
  getPointAtP,
  getWeightColor,
} from '../engine/qldpc.ts';
import { InfoTooltip } from './InfoTooltip.tsx';

export type WorkbenchMode = 'pareto' | 'simulator';
type WeightFilter = 'all' | 6 | 7 | 8;
type SortKey = 'featured' | 'n' | 'w' | 'rate' | 'kd2_over_n' | 'ler5';
type SortDir = 'asc' | 'desc';

interface ParetoWorkbenchProps {
  selectedCode: CertifiedCode;
  onSelectCode: (codeId: string) => void;
  onInspectCode: (codeId: string) => void;
  mode: WorkbenchMode;
  onModeChange: (mode: WorkbenchMode) => void;
}

const WEIGHT_COUNTS = {
  all: CERTIFIED_CODES.length,
  6: CERTIFIED_CODES.filter((c) => c.w === 6).length,
  7: CERTIFIED_CODES.filter((c) => c.w === 7).length,
  8: CERTIFIED_CODES.filter((c) => c.w === 8).length,
};

function getCodeLer5(code: CertifiedCode): number {
  return getPointAtP(code.bposd_points, 0.05)?.per_logical_ler ?? 0;
}

// Desktop & Mobile plot coordinate helpers
const N_MIN = 40;
const N_MAX = 300;
const Q_MIN = 0;

interface LandmarkLabelPos {
  dx: number;
  dy: number;
  anchor: 'start' | 'middle' | 'end';
  text: string;
}

const LANDMARK_OFFSETS: Record<string, LandmarkLabelPos> = {
  w6_n160_k36_d6_LP12_Z8rtimesZ4: { dx: 10, dy: 16, anchor: 'start', text: '[[160,36,6]]' },
  w7_n150_k33_d6_LP12_S3xC5: { dx: -10, dy: 4, anchor: 'end', text: '[[150,33,6]] · tie' },
  w6_n196_k12_d14_LP22_C7xC7: { dx: 0, dy: -14, anchor: 'middle', text: '[[196,12,14]]' },
  w8_n160_k32_d8_LP12_Z16rtimesZ2: { dx: 0, dy: -15, anchor: 'middle', text: '[[160,32,8]]' },
  w8_n270_k58_d9_LP12_Z9rtimesZ6: { dx: 0, dy: -13, anchor: 'middle', text: '[[270,58,9]]' },
};

function getFrontierBadge(code: CertifiedCode): { label: string; cls: string; tooltip: string } {
  if (code.pareto_status === 'frontier_nonisomorphic_tie_2026') {
    return {
      label: 'DISTINCT TIE',
      cls: 'all-2026',
      tooltip:
        'No code across the 20 published papers matches or beats this one on size, capacity, error distance, and wiring cost. It ties a public [[150, 33, 6]] entry on qecchallenge.com on those numbers, yet graph checks prove its wiring pattern is genuinely different.',
    };
  }
  if (code.pareto_status === 'frontier_isomorphic_2026') {
    const arxivSuffix =
      code.pareto_status_published_arxiv === 'strictly_undominated_vs_published_arxiv_2026'
        ? ' No code across the 20 published papers beats it.'
        : '';
    return {
      label: 'KNOWN MATCH',
      cls: 'iso-2026',
      tooltip: `Ties the best public trade-off across all 826 known codes. Graph checks show its wiring matches an existing published code after relabeling the qubits.${arxivSuffix}`,
    };
  }
  if (code.pareto_status_published_arxiv === 'strictly_undominated_vs_published_arxiv_2026') {
    const rival = formatRivalNote(code.dominated_by_note);
    return {
      label: 'PAPER TOP',
      cls: 'exact-2026',
      tooltip: rival
        ? `No code from the 20 published research papers beats this one across all four design metrics. A newer community code later surpassed it: ${rival}.`
        : 'No code from the 20 published research papers beats this one across all four design metrics. A newer community entry on qecchallenge.com later surpassed it.',
    };
  }
  const rival = formatRivalNote(code.dominated_by_note);
  return {
    label: 'BENCHMARK',
    cls: 'certified-2026',
    tooltip: rival
      ? `A reference code with a mathematically proven error distance. Newer 2026 public codes achieve stronger numbers: ${rival}.`
      : 'A reference code with a mathematically proven error distance that newer 2026 public codes now surpass.',
  };
}

export function ParetoWorkbench({
  selectedCode,
  onSelectCode,
  onInspectCode,
  mode,
  onModeChange,
}: ParetoWorkbenchProps) {
  const [weightFilter, setWeightFilter] = useState<WeightFilter>('all');
  const [sortKey, setSortKey] = useState<SortKey>('featured');
  const [sortDir, setSortDir] = useState<SortDir>('desc');
  const [showAllRows, setShowAllRows] = useState(false);
  const [physicalPPercent, setPhysicalPPercent] = useState(5);

  const physicalP = physicalPPercent / 100;

  const filteredCodes = useMemo(() => {
    const base =
      weightFilter === 'all'
        ? [...CERTIFIED_CODES]
        : CERTIFIED_CODES.filter((c) => c.w === weightFilter);

    if (sortKey === 'featured') {
      const rank = new Map(FEATURED_CODE_IDS.map((id, i) => [id, i]));
      return base.sort((a, b) => {
        const ra = rank.has(a.code_id) ? rank.get(a.code_id)! : 99;
        const rb = rank.has(b.code_id) ? rank.get(b.code_id)! : 99;
        if (ra !== rb) return ra - rb;
        return b.kd2_over_n - a.kd2_over_n;
      });
    }

    const mult = sortDir === 'asc' ? 1 : -1;
    return base.sort((a, b) => {
      if (sortKey === 'n') return (a.n - b.n) * mult;
      if (sortKey === 'w') return (a.w - b.w) * mult || (a.n - b.n);
      if (sortKey === 'rate') return (a.rate - b.rate) * mult;
      if (sortKey === 'kd2_over_n') return (a.kd2_over_n - b.kd2_over_n) * mult;
      return (getCodeLer5(a) - getCodeLer5(b)) * mult;
    });
  }, [weightFilter, sortKey, sortDir]);

  const visibleCatalogRows = useMemo(() => {
    if (showAllRows || weightFilter !== 'all' || sortKey !== 'featured') {
      return filteredCodes;
    }
    const topFive = filteredCodes.slice(0, 5);
    if (!topFive.some((c) => c.code_id === selectedCode.code_id)) {
      return [...topFive.slice(0, 4), selectedCode];
    }
    return topFive;
  }, [filteredCodes, showAllRows, weightFilter, sortKey, selectedCode]);

  const handleSort = (key: Exclude<SortKey, 'featured'>) => {
    if (sortKey === key) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortKey(key);
      setSortDir(key === 'n' || key === 'w' || key === 'ler5' ? 'asc' : 'desc');
    }
  };

  const guaranteedFixes = Math.floor((selectedCode.d - 1) / 2);

  // Mode 2 simulator evaluated values at physicalP
  const simEvaluations = useMemo(() => {
    return SIMULATOR_SERIES.map((series) => ({
      series,
      evalAtP: evaluateLerAtP(series.points, physicalP),
    }));
  }, [physicalP]);

  const crownEval = simEvaluations[0].evalAtP;
  const grossEval = simEvaluations[3].evalAtP;
  const surfaceEval = simEvaluations[4].evalAtP;
  const isInterpolatedP = !crownEval.measured;

  const simSummaryText = useMemo(() => {
    if (crownEval.zeroObserved) {
      return `0 failed blocks in 10,000 runs at p = ${physicalPPercent}% (95% bound < 3.0×10⁻⁴)`;
    }
    const vsGross = grossEval.perLogicalLer > 0 ? grossEval.perLogicalLer / crownEval.perLogicalLer : 0;
    const vsSurf =
      surfaceEval.perLogicalLer > 0 ? surfaceEval.perLogicalLer / crownEval.perLogicalLer : 0;
    if (crownEval.measured) {
      const blkRatio =
        crownEval.blockFails > 0 ? grossEval.blockFails / crownEval.blockFails : 0;
      return `${crownEval.blockFails}/10k vs ${grossEval.blockFails}/10k failed blocks (${formatRatio(blkRatio)} fewer blocks · ${formatRatio(vsGross)} lower per qubit vs. Gross) · ${formatRatio(vsSurf)} lower vs. Surface-121`;
    }
    return `Estimated at p = ${physicalPPercent}%: ~${formatRatio(vsGross)} lower per qubit vs. IBM Gross · ~${formatRatio(vsSurf)} lower vs. Surface-121`;
  }, [crownEval, grossEval, surfaceEval, physicalPPercent]);

  // Pareto SVG renderer (shared geometry parameterized for Desktop vs Mobile)
  const renderParetoSvg = (isMobile: boolean) => {
    const W = isMobile ? 336 : 1160;
    const H = isMobile ? 186 : 306;
    const padL = isMobile ? 34 : 52;
    const padR = isMobile ? 14 : 26;
    const padT = isMobile ? 16 : 20;
    const padB = isMobile ? 28 : 38;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const qMax = weightFilter === 6 ? 20 : weightFilter === 7 ? 30 : 40;
    const xOf = (n: number) => padL + ((n - N_MIN) / (N_MAX - N_MIN)) * plotW;
    const yOf = (q: number) => padT + (1 - (q - Q_MIN) / (qMax - Q_MIN)) * plotH;

    const xTicks = isMobile ? [50, 100, 150, 200, 250, 300] : [50, 100, 150, 200, 250, 300];
    const yTicks = qMax === 20 ? [0, 5, 10, 15, 20] : qMax === 30 ? [0, 10, 20, 30] : [0, 10, 20, 30, 40];

    const selX = xOf(selectedCode.n);
    const selY = yOf(selectedCode.kd2_over_n);
    const badgeLabel = `${formatCompactParams(selectedCode)} · Q=${selectedCode.kd2_over_n.toFixed(2)}`;
    const badgeW = isMobile ? 132 : Math.max(150, badgeLabel.length * 6.9 + 18);
    const badgeH = isMobile ? 20 : 22;

    // Smart placement for active callout badge so it never clips or overlaps IBM Gross on mobile
    let badgeX = selX + 12;
    let badgeY = selY - badgeH / 2;
    if (isMobile) {
      badgeX = Math.max(padL + 4, Math.min(W - padR - badgeW - 4, selX - badgeW / 2));
      badgeY = selY - badgeH - 13;
      if (badgeY < padT + 4) {
        badgeY = selY + 13;
      }
    } else {
      if (badgeX + badgeW > W - padR - 4) {
        badgeX = selX - badgeW - 12;
      }
      if (badgeX < padL + 4) {
        badgeX = padL + 4;
      }
      if (badgeY < padT + 4) {
        badgeY = selY + 12;
      }
      if (badgeY + badgeH > H - padB - 4) {
        badgeY = H - padB - badgeH - 4;
      }
    }

    const clipId = isMobile ? 'pareto-clip-m' : 'pareto-clip-d';
    const grossX = xOf(144);
    const grossY = yOf(12.0);
    const surfX = xOf(121);
    const surfY = yOf(1.0);

    return (
      <svg
        viewBox={`0 0 ${W} ${H}`}
        width="100%"
        style={{ display: 'block' }}
        role="img"
        aria-label="Trade-off plot comparing 20 exact-distance-certified quantum LDPC codes against 826 public baselines, IBM Gross, and Surface-121"
      >
        <defs>
          <clipPath id={clipId}>
            <rect x={padL} y={padT} width={plotW} height={plotH} />
          </clipPath>
        </defs>

        {/* Plot background frame */}
        <rect x={padL} y={padT} width={plotW} height={plotH} fill="#FAF9F6" stroke="#DFDDD5" strokeWidth="1" />

        {/* Grid lines */}
        {yTicks.map((q) => {
          const y = yOf(q);
          return (
            <g key={`yg-${q}`}>
              {q > 0 && q < qMax && (
                <line x1={padL} y1={y} x2={W - padR} y2={y} stroke="#EAE8E0" strokeWidth="1" />
              )}
              <text
                x={padL - 8}
                y={y + 3.5}
                textAnchor="end"
                fill="#646E7D"
                fontSize={isMobile ? '8.5' : '10'}
                fontFamily="IBM Plex Mono, monospace"
              >
                {q}
              </text>
            </g>
          );
        })}

        {xTicks.map((n) => {
          const x = xOf(n);
          return (
            <g key={`xg-${n}`}>
              <line x1={x} y1={padT} x2={x} y2={H - padB} stroke="#EAE8E0" strokeWidth="1" />
              <text
                x={x}
                y={H - padB + (isMobile ? 13 : 16)}
                textAnchor="middle"
                fill="#646E7D"
                fontSize={isMobile ? '8.5' : '10'}
                fontFamily="IBM Plex Mono, monospace"
              >
                {n}
              </text>
            </g>
          );
        })}

        {/* Axis labels (Desktop) */}
        {!isMobile && (
          <>
            <text
              x={padL + plotW / 2}
              y={H - 4}
              textAnchor="middle"
              fill="#646E7D"
              fontSize="10.5"
              fontFamily="IBM Plex Mono, monospace"
            >
              Qubits (n)
            </text>
            <text
              x={15}
              y={padT + plotH / 2}
              textAnchor="middle"
              fill="#646E7D"
              fontSize="10.5"
              fontFamily="IBM Plex Mono, monospace"
              transform={`rotate(-90 15 ${padT + plotH / 2})`}
            >
              Q = k·d²/n
            </text>
          </>
        )}

        {/* 826-code 2021–2026 Literature Cloud (clipped cleanly to [40,300] x [0,qMax]) */}
        <g clipPath={`url(#${clipId})`}>
          {LITERATURE_CODES.map((entry, idx) => {
            if (entry.n < N_MIN || entry.n > N_MAX || entry.kd2_over_n < Q_MIN || entry.kd2_over_n > qMax) {
              return null;
            }
            const matchesWeight = weightFilter === 'all' || entry.w === weightFilter;
            return (
              <circle
                key={`lit-${idx}`}
                cx={xOf(entry.n)}
                cy={yOf(entry.kd2_over_n)}
                r={isMobile ? 2.1 : 2.8}
                fill={entry.exact_distance ? '#9AA3B0' : '#CBC7BC'}
                fillOpacity={matchesWeight ? (entry.exact_distance ? 0.52 : 0.42) : 0.14}
              />
            );
          })}
        </g>

        {/* Reference Baselines: IBM Gross [[144,12,12]] & Surface-121 [[121,1,11]] */}
        <g>
          <rect
            x={grossX - (isMobile ? 3.5 : 4.5)}
            y={grossY - (isMobile ? 3.5 : 4.5)}
            width={isMobile ? 7 : 9}
            height={isMobile ? 7 : 9}
            fill="#FFFFFF"
            stroke="#47505E"
            strokeWidth="1.6"
          />
          <text
            x={grossX - 8}
            y={grossY - 10}
            textAnchor="end"
            fill="#47505E"
            fontSize={isMobile ? '8' : '10'}
            fontWeight="500"
            fontFamily="IBM Plex Mono, monospace"
            paintOrder="stroke"
            stroke="#FAF9F6"
            strokeWidth="3.2"
            strokeLinejoin="round"
          >
            IBM Gross
          </text>

          <rect
            x={surfX - (isMobile ? 3.5 : 4.5)}
            y={surfY - (isMobile ? 3.5 : 4.5)}
            width={isMobile ? 7 : 9}
            height={isMobile ? 7 : 9}
            fill="#FFFFFF"
            stroke="#646E7D"
            strokeWidth="1.5"
          />
          <text
            x={surfX + 9}
            y={surfY + 3.5}
            textAnchor="start"
            fill="#646E7D"
            fontSize={isMobile ? '8' : '10'}
            fontFamily="IBM Plex Mono, monospace"
          >
            Surface-121
          </text>
        </g>

        {/* Active Code Dashed Crosshairs & Target Reticle */}
        <g pointerEvents="none">
          <line
            x1={selX}
            y1={padT}
            x2={selX}
            y2={H - padB}
            stroke="#14181F"
            strokeOpacity="0.22"
            strokeWidth="1"
            strokeDasharray="3 3"
          />
          <line
            x1={padL}
            y1={selY}
            x2={W - padR}
            y2={selY}
            stroke="#14181F"
            strokeOpacity="0.22"
            strokeWidth="1"
            strokeDasharray="3 3"
          />
          <rect
            x={selX - (isMobile ? 8 : 10)}
            y={selY - (isMobile ? 8 : 10)}
            width={isMobile ? 16 : 20}
            height={isMobile ? 16 : 20}
            fill="none"
            stroke="#14181F"
            strokeWidth="1.4"
          />
        </g>

        {/* 20 Dual-Certified Frontier Diamonds (interactive click targets) */}
        {CERTIFIED_CODES.map((code) => {
          const cx = xOf(code.n);
          const cy = yOf(code.kd2_over_n);
          const isSelected = code.code_id === selectedCode.code_id;
          const isMatch = weightFilter === 'all' || code.w === weightFilter;
          const color = getWeightColor(code.w);
          const r = isSelected ? (isMobile ? 5.8 : 7.2) : isMobile ? 4.2 : 5.4;

          return (
            <g
              key={code.code_id}
              className="pareto-point-group"
              role="button"
              tabIndex={0}
              aria-label={`Select certified code ${formatParams(code)}, weight ${code.w}, efficiency Q equals ${code.kd2_over_n.toFixed(2)}`}
              onClick={() => onSelectCode(code.code_id)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  onSelectCode(code.code_id);
                }
              }}
              style={{ cursor: 'pointer', opacity: isMatch || isSelected ? 1 : 0.22 }}
            >
              {/* Generous invisible hit area */}
              <rect x={cx - 11} y={cy - 11} width="22" height="22" fill="transparent" />
              <polygon
                points={`${cx},${cy - r} ${cx + r},${cy} ${cx},${cy + r} ${cx - r},${cy}`}
                fill={color}
                stroke={isSelected ? '#14181F' : '#FFFFFF'}
                strokeWidth={isSelected ? 1.8 : 1.1}
              />
            </g>
          );
        })}

        {/* Non-overlapping Landmark Annotations (Desktop only, suppressed when active badge covers it) */}
        {!isMobile &&
          CERTIFIED_CODES.map((code) => {
            if (!PLOT_LANDMARK_IDS.has(code.code_id)) return null;
            if (code.code_id === selectedCode.code_id) return null;
            const isMatch = weightFilter === 'all' || code.w === weightFilter;
            if (!isMatch) return null;
            const cfg = LANDMARK_OFFSETS[code.code_id];
            if (!cfg) return null;
            const cx = xOf(code.n);
            const cy = yOf(code.kd2_over_n);
            return (
              <text
                key={`lbl-${code.code_id}`}
                x={cx + cfg.dx}
                y={cy + cfg.dy}
                textAnchor={cfg.anchor}
                fill="#47505E"
                fontSize="10"
                fontWeight="500"
                fontFamily="IBM Plex Mono, monospace"
                paintOrder="stroke"
                stroke="#FAF9F6"
                strokeWidth="3.2"
                strokeLinejoin="round"
                pointerEvents="none"
              >
                {cfg.text}
              </text>
            );
          })}

        {/* Active Code Callout Badge (#14181F squared tag) */}
        <g pointerEvents="none">
          <rect x={badgeX} y={badgeY} width={badgeW} height={badgeH} rx="2" fill="#14181F" />
          <text
            x={badgeX + badgeW / 2}
            y={badgeY + (isMobile ? 13.2 : 14.5)}
            textAnchor="middle"
            fill="#F7F6F2"
            fontSize={isMobile ? '8.8' : '10.2'}
            fontWeight="600"
            fontFamily="IBM Plex Mono, monospace"
          >
            {badgeLabel}
          </text>
        </g>
      </svg>
    );
  };

  // Mode 2 Log-Scale BP-OSD Error-Rate Plot SVG
  const renderSimulatorSvg = () => {
    const W = 776;
    const H = 330;
    const padL = 62;
    const padR = 24;
    const padT = 20;
    const padB = 42;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const pMin = 0.01;
    const pMax = 0.15;
    const logMin = -5; // 10^-5
    const logMax = 0; // 10^0

    const xOf = (p: number) => padL + ((p - pMin) / (pMax - pMin)) * plotW;
    const yOf = (ler: number) => {
      const clamped = Math.max(1e-5, Math.min(1, ler));
      const lv = Math.log10(clamped);
      return padT + (1 - (lv - logMin) / (logMax - logMin)) * plotH;
    };

    const pTicks = [0.01, 0.03, 0.05, 0.07, 0.09, 0.11, 0.13, 0.15];
    const yExps = [-5, -4, -3, -2, -1, 0];

    // Break-even pL = p curve path
    const breakEvenPts: string[] = [];
    for (let i = 0; i <= 28; i++) {
      const pv = pMin + (i / 28) * (pMax - pMin);
      breakEvenPts.push(`${i === 0 ? 'M' : 'L'}${xOf(pv).toFixed(1)},${yOf(pv).toFixed(1)}`);
    }

    const cursorX = xOf(physicalP);
    const crownY = !crownEval.zeroObserved ? yOf(crownEval.perLogicalLer) : null;
    const grossY = !grossEval.zeroObserved ? yOf(grossEval.perLogicalLer) : null;
    const showGapBracket =
      crownY !== null && grossY !== null && Math.abs(crownY - grossY) >= 18 && grossEval.perLogicalLer > crownEval.perLogicalLer;

    const gapRatio =
      showGapBracket && crownEval.perLogicalLer > 0
        ? formatRatio(grossEval.perLogicalLer / crownEval.perLogicalLer)
        : '';
    const gapBadgeText = `${gapRatio} lower · ${formatSci(crownEval.perLogicalLer)}`;
    const gapBadgeW = Math.max(154, gapBadgeText.length * 6.8 + 16);
    const gapMidY = showGapBracket && crownY !== null && grossY !== null ? (crownY + grossY) / 2 : 0;
    const gapBadgeX = cursorX + 18 + gapBadgeW < W - padR ? cursorX + 16 : cursorX - gapBadgeW - 16;

    return (
      <svg
        viewBox={`0 0 ${W} ${H}`}
        width="100%"
        style={{ display: 'block' }}
        role="img"
        aria-label="Log-scale BP-OSD logical failure rate curves across physical depolarizing noise from 1 percent to 15 percent comparing certified qLDPC codes against IBM Gross and Surface-121"
      >
        <rect x={padL} y={padT} width={plotW} height={plotH} fill="#FAF9F6" stroke="#DFDDD5" strokeWidth="1" />

        {/* Horizontal log-decade grid lines */}
        {yExps.map((exp) => {
          const y = padT + (1 - (exp - logMin) / (logMax - logMin)) * plotH;
          const label =
            exp === 0 ? '10⁰' : exp === -1 ? '10⁻¹' : exp === -2 ? '10⁻²' : exp === -3 ? '10⁻³' : exp === -4 ? '10⁻⁴' : '10⁻⁵';
          return (
            <g key={`ye-${exp}`}>
              {exp > logMin && exp < logMax && (
                <line x1={padL} y1={y} x2={W - padR} y2={y} stroke="#EAE8E0" strokeWidth="1" />
              )}
              <text
                x={padL - 9}
                y={y + 3.5}
                textAnchor="end"
                fill="#646E7D"
                fontSize="10.5"
                fontFamily="IBM Plex Mono, monospace"
              >
                {label}
              </text>
            </g>
          );
        })}

        {/* Vertical p grid lines */}
        {pTicks.map((pv) => {
          const x = xOf(pv);
          return (
            <g key={`pt-${pv}`}>
              <line x1={x} y1={padT} x2={x} y2={H - padB} stroke="#EAE8E0" strokeWidth="1" />
              <text
                x={x}
                y={H - padB + 17}
                textAnchor="middle"
                fill="#646E7D"
                fontSize="10"
                fontFamily="IBM Plex Mono, monospace"
              >
                {Math.round(pv * 100)}%
              </text>
            </g>
          );
        })}

        {/* Axis labels */}
        <text
          x={padL + plotW / 2}
          y={H - 5}
          textAnchor="middle"
          fill="#646E7D"
          fontSize="10.5"
          fontFamily="IBM Plex Mono, monospace"
        >
          Hardware qubit error rate (p)
        </text>
        <text
          x={16}
          y={padT + plotH / 2}
          textAnchor="middle"
          fill="#646E7D"
          fontSize="10.5"
          fontFamily="IBM Plex Mono, monospace"
          transform={`rotate(-90 16 ${padT + plotH / 2})`}
        >
          Failure rate per protected qubit (p<tspan baselineShift="sub" fontSize="8">L</tspan>)
        </text>

        {/* Break-even guide pL = p */}
        <path
          d={breakEvenPts.join(' ')}
          fill="none"
          stroke="#B8B5AA"
          strokeWidth="1.2"
          strokeDasharray="4 4"
        />
        <text
          x={xOf(0.088)}
          y={yOf(0.088) - 11}
          fill="#646E7D"
          fontSize="9.5"
          fontFamily="IBM Plex Mono, monospace"
        >
          break-even (p<tspan baselineShift="sub" fontSize="7.2">L</tspan> = p)
        </text>

        {/* Subtle floor zone tint for p <= 3% */}
        <rect
          x={padL + 1}
          y={padT + 1}
          width={xOf(0.03) - padL - 1}
          height={plotH - 2}
          fill="#EBF6F2"
          fillOpacity="0.45"
        />

        {/* Active vertical cursor line at selected physical p */}
        <line
          x1={cursorX}
          y1={padT}
          x2={cursorX}
          y2={H - padB}
          stroke="#14181F"
          strokeWidth="1.25"
          strokeDasharray="3 3"
          strokeOpacity="0.45"
        />
        <rect
          x={cursorX - (isInterpolatedP ? 50 : 24)}
          y={padT + 4}
          width={isInterpolatedP ? 100 : 48}
          height="17"
          rx="2"
          fill="#14181F"
        />
        <text
          x={cursorX}
          y={padT + 15.5}
          textAnchor="middle"
          fill="#F7F6F2"
          fontSize="9.5"
          fontWeight="600"
          fontFamily="IBM Plex Mono, monospace"
        >
          {isInterpolatedP ? `p = ${physicalPPercent}% (interp.)` : `p = ${physicalPPercent}%`}
        </text>

        {/* 5 Real BP-OSD Curves */}
        {SIMULATOR_SERIES.map((series) => {
          const pts = series.points.filter(
            (pt) => pt.p >= pMin - 1e-6 && pt.p <= pMax + 1e-6 && pt.per_logical_ler > 0,
          );
          const dPath = pts
            .map((pt, i) => `${i === 0 ? 'M' : 'L'}${xOf(pt.p).toFixed(1)},${yOf(pt.per_logical_ler).toFixed(1)}`)
            .join(' ');
          return (
            <g key={series.id}>
              <path
                d={dPath}
                fill="none"
                stroke={series.color}
                strokeWidth={series.id === SIMULATOR_SERIES[0].id ? 2.5 : series.isBaseline ? 1.8 : 2}
                strokeDasharray={series.dash}
              />
              {pts.map((pt) => (
                <rect
                  key={`${series.id}-${pt.p}`}
                  x={xOf(pt.p) - 2.4}
                  y={yOf(pt.per_logical_ler) - 2.4}
                  width="4.8"
                  height="4.8"
                  fill={series.color}
                  stroke="#FFFFFF"
                  strokeWidth="0.7"
                />
              ))}
            </g>
          );
        })}

        {/* Observed 0/10,000 floor badge in clean open bottom-right space (zero curve overlap) */}
        <rect x={W - padR - 294} y={H - padB - 30} width="284" height="22" rx="2" fill="#EBF6F2" stroke="#CBE3D9" />
        <text
          x={W - padR - 152}
          y={H - padB - 15.5}
          textAnchor="middle"
          fill="#16735B"
          fontSize="9.2"
          fontWeight="600"
          fontFamily="IBM Plex Mono, monospace"
        >
          0/10,000 at p ≤ 3% (95% UB &lt; 3.0×10⁻⁴)
        </text>

        {/* Active cursor intersection markers */}
        {simEvaluations.map(({ series, evalAtP }) => {
          if (evalAtP.zeroObserved || evalAtP.perLogicalLer <= 0) return null;
          const cy = yOf(evalAtP.perLogicalLer);
          return (
            <rect
              key={`act-${series.id}`}
              x={cursorX - 4}
              y={cy - 4}
              width="8"
              height="8"
              fill={series.color}
              stroke="#14181F"
              strokeWidth="1.2"
            />
          );
        })}

        {/* Exact gap bracket between IBM Gross and [[240,16,14]] at active p */}
        {showGapBracket && crownY !== null && grossY !== null && (
          <g pointerEvents="none">
            <line x1={cursorX + 8} y1={grossY} x2={cursorX + 8} y2={crownY} stroke="#16735B" strokeWidth="1.6" />
            <line x1={cursorX + 5} y1={grossY} x2={cursorX + 11} y2={grossY} stroke="#16735B" strokeWidth="1.4" />
            <line x1={cursorX + 5} y1={crownY} x2={cursorX + 11} y2={crownY} stroke="#16735B" strokeWidth="1.4" />
            <rect x={gapBadgeX} y={gapMidY - 11} width={gapBadgeW} height="22" rx="2" fill="#16735B" />
            <text
              x={gapBadgeX + gapBadgeW / 2}
              y={gapMidY + 3.2}
              textAnchor="middle"
              fill="#FFFFFF"
              fontSize="10"
              fontWeight="600"
              fontFamily="IBM Plex Mono, monospace"
            >
              {gapBadgeText}
            </text>
          </g>
        )}
      </svg>
    );
  };

  return (
    <section id="explorer" className="workbench-section">
      <div className="container">
        {/* Top Workbench Header + Segmented Mode Switcher */}
        <div className="workbench-top-row">
          <div className="workbench-heading-block">
            <h2 className="section-title heading-inline-tip">
              <span>{mode === 'pareto' ? 'Code Trade-Offs' : 'Noise Simulator'}</span>
              {mode === 'pareto' ? (
                <InfoTooltip
                  ariaLabel="About the 20 exact-distance quantum codes"
                  title="Efficiency Score Q = k·d²/n"
                  content="Each diamond is one of our 20 compact codes, using 72 to 280 hardware qubits with 6 to 8 qubits per check. Higher Q means a code packs more protected qubits (k) and stronger error protection (d) into each hardware qubit (n). Two separate math solvers proved every error limit exactly."
                />
              ) : (
                <InfoTooltip
                  ariaLabel="About the simulated error-rate test"
                  title="Simulated Noise Test"
                  content="In each trial, every hardware qubit suffers random bit or phase errors at rate p before a standard belief-propagation decoder repairs them over 10,000 runs per level. Because check circuits are assumed error-free, this measures raw code strength rather than full chip gate noise."
                />
              )}
            </h2>
          </div>

          <div className="mode-switch" role="tablist" aria-label="Explorer mode">
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'pareto'}
              className={`mode-tab${mode === 'pareto' ? ' active' : ''}`}
              onClick={() => onModeChange('pareto')}
            >
              Plot
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'simulator'}
              className={`mode-tab${mode === 'simulator' ? ' active' : ''}`}
              onClick={() => onModeChange('simulator')}
            >
              Noise
            </button>
          </div>
        </div>

        {/* MODE 1: PARETO PLOT + 4-COLUMN SCORECARD + SORTABLE CATALOG */}
        {mode === 'pareto' && (
          <>
            <div className="plate pareto-plate">
              {/* Weight Filter Bar + Legend */}
              <div className="filter-legend-row">
                <div className="weight-filter-group" role="group" aria-label="Filter codes by check weight">
                  {(
                    [
                      { key: 'all', label: `All`, cls: 'wf-all' },
                      { key: 6, label: `w=6`, cls: 'wf-6' },
                      { key: 7, label: `w=7`, cls: 'wf-7' },
                      { key: 8, label: `w=8`, cls: 'wf-8' },
                    ] as const
                  ).map((item) => {
                    const active = weightFilter === item.key;
                    return (
                      <button
                        key={String(item.key)}
                        type="button"
                        aria-pressed={active}
                        className={`weight-filter-btn mono ${item.cls}${active ? ' active' : ''}`}
                        onClick={() => setWeightFilter(item.key)}
                      >
                        {item.label}
                      </button>
                    );
                  })}
                </div>

                <div className="pareto-legend-row">
                  <span className="pareto-legend-item">
                    <span className="legend-diamond" aria-hidden="true" />
                    <span>Ours ({WEIGHT_COUNTS.all})</span>
                  </span>
                  <span className="pareto-legend-item">
                    <span className="legend-dot" aria-hidden="true" />
                    <span>Public (826)</span>
                  </span>
                  <span className="pareto-legend-item">
                    <span className="legend-square" aria-hidden="true" />
                    <span>Ref.</span>
                  </span>
                </div>
              </div>

              {/* Pareto SVG */}
              <div className="pareto-svg-wrap desktop-only-block">{renderParetoSvg(false)}</div>
              <div className="pareto-svg-wrap mobile-only-block">{renderParetoSvg(true)}</div>
            </div>

            {/* Selected Code Plain-English Readout Strip */}
            <div className="selected-code-bar">
              <div className="selected-code-main">
                <span className="selected-code-id mono">{formatParams(selectedCode)}</span>
                <span className="selected-code-desc">
                  Guards <strong>{selectedCode.k}</strong> logical qubits across{' '}
                  <strong>{selectedCode.n}</strong> hardware qubits (w={selectedCode.w}), fixing up
                  to <strong>{guaranteedFixes}</strong> simultaneous errors.
                </span>
                <InfoTooltip
                  ariaLabel="About selected quantum code parameters"
                  title={`Parameters of ${formatParams(selectedCode)}`}
                  content={`Storage rate ${(selectedCode.rate * 100).toFixed(1)}% with proven error distance d = ${selectedCode.d} (fixes any ${guaranteedFixes} bit or phase flips at once and detects up to ${selectedCode.d - 1}). Verified independently by two math solvers (HiGHS and C++20 branch-and-bound).`}
                />
              </div>
              <button
                type="button"
                className="selected-code-inspect-btn"
                onClick={() => onInspectCode(selectedCode.code_id)}
              >
                Inspect checks →
              </button>
            </div>

            {/* Sortable 20-Code Catalog Table */}
            <div className="plate catalog-plate">
              <div className="catalog-head-bar">
                <div className="plate-title-with-tip">
                  <h3 className="plate-title">Codes</h3>
                  <span className="plate-meta mono">
                    {visibleCatalogRows.length}/{filteredCodes.length}
                  </span>
                </div>
                {weightFilter === 'all' && sortKey === 'featured' && (
                  <button
                    type="button"
                    className="catalog-expand-btn mono"
                    onClick={() => setShowAllRows((v) => !v)}
                  >
                    {showAllRows ? 'Top 5' : 'All 20'}
                  </button>
                )}
              </div>

              <div className="bench-table-scroll">
                <table className="compact-table catalog-table">
                  <thead>
                    <tr>
                      <th>
                        <button type="button" className="sort-th-btn" onClick={() => handleSort('n')}>
                          [[n,k,d]]{sortKey === 'n' ? (sortDir === 'asc' ? ' ↑' : ' ↓') : ''}
                        </button>
                      </th>
                      <th>
                        <button type="button" className="sort-th-btn" onClick={() => handleSort('w')}>
                          w{sortKey === 'w' ? (sortDir === 'asc' ? ' ↑' : ' ↓') : ''}
                        </button>
                      </th>
                      <th className="num hide-mobile-col">
                        <button type="button" className="sort-th-btn num" onClick={() => handleSort('rate')}>
                          Rate{sortKey === 'rate' ? (sortDir === 'asc' ? ' ↑' : ' ↓') : ''}
                        </button>
                      </th>
                      <th className="num">
                        <button type="button" className="sort-th-btn num" onClick={() => handleSort('kd2_over_n')}>
                          Q{sortKey === 'kd2_over_n' ? (sortDir === 'asc' ? ' ↑' : ' ↓') : ''}
                        </button>
                      </th>
                      <th className="num hide-mobile-col">
                        <button type="button" className="sort-th-btn num" onClick={() => handleSort('ler5')}>
                          p<sub>L</sub>(5%){sortKey === 'ler5' ? (sortDir === 'asc' ? ' ↑' : ' ↓') : ''}
                        </button>
                      </th>
                      <th className="hide-mobile-col">Status</th>
                      <th className="num">View</th>
                    </tr>
                  </thead>
                  <tbody>
                    {visibleCatalogRows.map((code) => {
                      const isSel = code.code_id === selectedCode.code_id;
                      const ler5 = getCodeLer5(code);
                      const badge = getFrontierBadge(code);
                      return (
                        <tr
                          key={code.code_id}
                          className={`catalog-row${isSel ? ' selected' : ''}`}
                          onClick={() => onSelectCode(code.code_id)}
                        >
                          <td className="mono bold-ink">
                            <span
                              className="row-weight-swatch"
                              style={{ background: getWeightColor(code.w) }}
                              aria-hidden="true"
                            />
                            {formatCompactParams(code)}
                          </td>
                          <td className="mono">{code.w}</td>
                          <td className="num mono hide-mobile-col">{(code.rate * 100).toFixed(1)}%</td>
                          <td className="num mono bold-ink">{code.kd2_over_n.toFixed(2)}</td>
                          <td className="num mono hide-mobile-col">{formatSci(ler5)}</td>
                          <td className="hide-mobile-col">
                            <span className="frontier-badge-wrap">
                              <span className={`frontier-tag mono ${badge.cls}`}>{badge.label}</span>
                              <InfoTooltip
                                align="right"
                                ariaLabel={`2026 status for ${formatParams(code)}: ${badge.label}`}
                                title={`${badge.label} · ${formatParams(code)}`}
                                content={badge.tooltip}
                              />
                            </span>
                          </td>
                          <td className="num">
                            <button
                              type="button"
                              className="inspect-row-btn"
                              aria-label={`Inspect check matrix for ${formatParams(code)}`}
                              onClick={(e) => {
                                e.stopPropagation();
                                onInspectCode(code.code_id);
                              }}
                            >
                              →
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {/* MODE 2: INTERACTIVE BP-OSD ERROR-RATE SIMULATOR */}
        {mode === 'simulator' && (
          <div className="sim-grid">
            {/* Left Controls (400px Desktop) */}
            <div className="plate sim-controls-card">
              <div className="sim-slider-head">
                <span className="plate-title-with-tip">
                  <span className="plate-title">Physical noise rate</span>
                  <InfoTooltip
                    ariaLabel="About physical noise rate p"
                    content="The chance p that any single hardware qubit gets hit by a random bit flip, phase flip, or both before error correction runs. This idealized test uses error-free check circuits."
                  />
                </span>
                <span className="sim-p-readout mono">
                  p = {physicalPPercent}%{isInterpolatedP ? ' (interp.)' : ''}
                </span>
              </div>

              <div className="sim-slider-wrap">
                <input
                  type="range"
                  min={1}
                  max={15}
                  step={1}
                  value={physicalPPercent}
                  aria-label="Physical noise rate percentage"
                  className="qldpc-slider"
                  onChange={(e) => setPhysicalPPercent(Number(e.target.value))}
                />
                <div className="sim-slider-ticks mono">
                  <span>1%</span>
                  <span>5%</span>
                  <span>10%</span>
                  <span>15%</span>
                </div>
              </div>

              {/* 5 Curve Readout Rows */}
              <div className="sim-curve-list">
                {simEvaluations.map(({ series, evalAtP }) => {
                  const isSel = !series.isBaseline && selectedCode.code_id === series.id;
                  return (
                    <button
                      key={series.id}
                      type="button"
                      className={`sim-curve-row${isSel ? ' active' : ''}${series.isBaseline ? ' baseline' : ''}`}
                      onClick={() => {
                        if (!series.isBaseline) {
                          onSelectCode(series.id);
                        }
                      }}
                    >
                      <span className="sim-curve-left">
                        <span
                          className="sim-curve-line"
                          style={{
                            borderTopColor: series.color,
                            borderTopStyle: series.dash ? 'dashed' : 'solid',
                          }}
                          aria-hidden="true"
                        />
                        <span className="sim-curve-name">{series.label}</span>
                        <span className="sim-curve-w mono">{series.params}</span>
                      </span>
                      <span className="sim-curve-val mono" style={{ color: series.isBaseline ? '#47505E' : series.color }}>
                        {evalAtP.zeroObserved
                          ? '0/10k (<3.0×10⁻⁴)'
                          : evalAtP.measured
                            ? formatSci(evalAtP.perLogicalLer)
                            : `${formatSci(evalAtP.perLogicalLer)} (interp.)`}
                      </span>
                    </button>
                  );
                })}
              </div>

              {/* Pine Summary Bar */}
              <div className="sim-summary-bar mono">{simSummaryText}</div>
            </div>

            {/* Right Log-Scale Plot (824px Desktop) */}
            <div className="plate sim-plot-card">
              <div className="sim-plot-head">
                <h3 className="plate-title">
                  Logical error rate p<sub>L</sub> vs. physical noise p
                </h3>
                <span className="plate-title-with-tip">
                  <span className="plate-meta mono">Ideal checks · 10k runs</span>
                  <InfoTooltip
                    align="right"
                    ariaLabel="About BP-OSD simulator settings"
                    content="Each point comes from 10,000 simulated rounds where hardware qubits suffer random errors and a standard belief-propagation decoder (BP-OSD) tries to repair them. Check circuits are assumed noise-free."
                  />
                </span>
              </div>
              <div className="sim-svg-wrap">{renderSimulatorSvg()}</div>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
