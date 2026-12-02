import { useMemo, useState } from 'react';
import {
  CERTIFIED_CODES,
  FEATURED_CODE_IDS,
  IBM_GROSS,
  LITERATURE_CODES,
  PLOT_LANDMARK_IDS,
  SIMULATOR_SERIES,
  type CertifiedCode,
  evaluateLerAtP,
  formatCompactParams,
  formatParams,
  formatRatio,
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

const GROSS_LER_5 = getPointAtP(IBM_GROSS.points, 0.05)!.per_logical_ler;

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
  w6_n160_k36_d6_LP12_Z8rtimesZ4: { dx: 0, dy: 16, anchor: 'middle', text: '[[160,36,6]] · girth (8,8)' },
  w7_n150_k33_d6_LP12_S3xC5: { dx: -8, dy: -13, anchor: 'end', text: '[[150,33,6]] · distinct tie' },
  w6_n196_k12_d14_LP22_C7xC7: { dx: 0, dy: -14, anchor: 'middle', text: '[[196,12,14]]' },
  w8_n160_k32_d8_LP12_Z16rtimesZ2: { dx: 0, dy: -16, anchor: 'middle', text: '[[160,32,8]]' },
  w8_n270_k58_d9_LP12_Z9rtimesZ6: { dx: 0, dy: -13, anchor: 'middle', text: '[[270,58,9]] · Q=17.4' },
};

function getFrontierBadge(code: CertifiedCode): { label: string; cls: string; tooltip: string } {
  if (code.pareto_status === 'frontier_nonisomorphic_tie_2026') {
    return {
      label: 'DISTINCT TIE',
      cls: 'all-2026',
      tooltip:
        code.isomorphic_note ??
        'Strictly undominated vs. all 584 published/arXiv entries (20 primary papers); non-isomorphic (pynauty=False) exact-frontier parameter tie on qecchallenge.com.',
    };
  }
  if (code.pareto_status === 'frontier_isomorphic_2026') {
    const arxivSuffix =
      code.pareto_status_published_arxiv === 'strictly_undominated_vs_published_arxiv_2026'
        ? ' Strictly undominated vs. published/arXiv papers alone.'
        : '';
    return {
      label: 'KNOWN EQUIV.',
      cls: 'iso-2026',
      tooltip: `${
        code.isomorphic_note ??
        'On the exact 2026 CSS Pareto frontier; verified permutation-isomorphic realization of a published or qecchallenge.com code.'
      }${arxivSuffix}`,
    };
  }
  if (code.pareto_status_published_arxiv === 'strictly_undominated_vs_published_arxiv_2026') {
    return {
      label: 'ARXIV FRONTIER',
      cls: 'exact-2026',
      tooltip: code.dominated_by_note
        ? `Strictly undominated vs. all 584 published/arXiv entries (20 primary papers); superseded on the full Dec 2026 qecchallenge.com leaderboard by ${code.dominated_by_note}.`
        : 'Strictly undominated vs. all 584 published/arXiv entries (20 primary papers); superseded on qecchallenge.com.',
    };
  }
  return {
    label: 'BENCHMARK',
    cls: 'certified-2026',
    tooltip: code.dominated_by_note
      ? `Exact-distance-certified benchmark; superseded on the 2026 exact CSS frontier by ${code.dominated_by_note}.`
      : 'Exact-distance-certified benchmark superseded by 2026 exact CSS constructions.',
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

  // Dynamic scorecard metrics for the selected code (code-capacity depolarizing at p = 5%)
  const selectedPt5 = getPointAtP(selectedCode.bposd_points, 0.05)!;
  const grossPt5 = getPointAtP(IBM_GROSS.points, 0.05)!;
  const selectedLer5 = selectedPt5.per_logical_ler;
  const grossVsSelected = selectedLer5 > 0 ? GROSS_LER_5 / selectedLer5 : 0;
  const blockRatioVsGross =
    selectedPt5.block_fails > 0 ? grossPt5.block_fails / selectedPt5.block_fails : 0;
  const isLowerThanGross = grossVsSelected >= 1;
  const grossMetricPrimary = isLowerThanGross
    ? formatRatio(grossVsSelected)
    : formatRatio(selectedLer5 / GROSS_LER_5);
  const grossMetricSub = isLowerThanGross ? 'per-logical at 5%' : 'higher per-logical at 5%';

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
      return `0/10,000 block errors at p = ${physicalPPercent}% (95% upper bound < 3.0×10⁻⁴)`;
    }
    const vsGross = grossEval.perLogicalLer > 0 ? grossEval.perLogicalLer / crownEval.perLogicalLer : 0;
    const vsSurf =
      surfaceEval.perLogicalLer > 0 ? surfaceEval.perLogicalLer / crownEval.perLogicalLer : 0;
    if (crownEval.measured) {
      const blkRatio =
        crownEval.blockFails > 0 ? grossEval.blockFails / crownEval.blockFails : 0;
      return `${crownEval.blockFails}/10k vs ${grossEval.blockFails}/10k block (${formatRatio(blkRatio)} block · ${formatRatio(vsGross)}/logical vs. Gross) · ${formatRatio(vsSurf)} vs. Surface-121`;
    }
    return `Interpolated at p = ${physicalPPercent}%: ~${formatRatio(vsGross)}/logical vs. IBM [[144,12,12]] · ~${formatRatio(vsSurf)} vs. Surface-121`;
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
        aria-label="Pareto frontier plot comparing 20 exact-distance-certified qLDPC codes against 826 deduplicated 2021 to 2026 baselines (20 primary papers plus qecchallenge.com) and IBM Gross and Surface-121 reference codes"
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
              Physical qubits (n)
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
              Efficiency Q = k·d²/n
            </text>
          </>
        )}

        {/* 572-code 2021–2026 Literature Cloud (clipped cleanly to [40,300] x [0,qMax]) */}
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
            x={grossX - 9}
            y={grossY - 7}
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
            {isMobile ? 'IBM Gross' : 'IBM Gross [[144,12,12]] (2024)'}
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
            {isMobile ? 'Surface-121' : 'Surface-121 [[121,1,11]]'}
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
          Physical depolarizing error rate (p)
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
          Per-logical failure rate p<tspan baselineShift="sub" fontSize="8">L</tspan>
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
          <div className="heading-with-tip">
            <h2 className="section-title">
              {mode === 'pareto' ? 'Explore 20 certified codes' : 'Simulate logical failure rates'}
            </h2>
            {mode === 'pareto' ? (
              <InfoTooltip
                ariaLabel="About the 20 exact-distance-certified qLDPC codes"
                content="All 20 Calderbank–Shor–Steane (CSS) codes (w ∈ {6, 7, 8}, 72 ≤ n ≤ 280) are mutually Pareto-optimal and exact-distance-certified (0% MILP optimality gap) independently by SciPy HiGHS MILP and a C++20 exact branch-and-bound solver."
              />
            ) : (
              <InfoTooltip
                ariaLabel="About the BP-OSD error-rate simulator"
                content="Identical code-capacity depolarizing channel (X, Y, Z each p/3) decoded with Belief Propagation + Order-2 Ordered Statistics Decoding (BP-OSD: 50 Normalized Min-Sum BP iterations + order-2 combination sweep) over 10,000 independent shots per point."
              />
            )}
          </div>

          <div className="mode-switch" role="tablist" aria-label="Explorer mode">
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'pareto'}
              className={`mode-tab${mode === 'pareto' ? ' active' : ''}`}
              onClick={() => onModeChange('pareto')}
            >
              Pareto Frontier
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'simulator'}
              className={`mode-tab${mode === 'simulator' ? ' active' : ''}`}
              onClick={() => onModeChange('simulator')}
            >
              Error-Rate Simulator
            </button>
          </div>
        </div>

        {/* MODE 1: PARETO FRONTIER + 4-COLUMN SCORECARD + SORTABLE CATALOG */}
        {mode === 'pareto' && (
          <>
            <div className="plate pareto-plate">
              {/* Weight Filter Bar + Legend */}
              <div className="filter-legend-row">
                <div className="weight-filter-group" role="group" aria-label="Filter codes by stabilizer weight">
                  {(
                    [
                      { key: 'all', label: `All ${WEIGHT_COUNTS.all}`, cls: 'wf-all' },
                      { key: 6, label: `Weight 6 · ${WEIGHT_COUNTS[6]}`, cls: 'wf-6' },
                      { key: 7, label: `Weight 7 · ${WEIGHT_COUNTS[7]}`, cls: 'wf-7' },
                      { key: 8, label: `Weight 8 · ${WEIGHT_COUNTS[8]}`, cls: 'wf-8' },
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
                    <span>Certified codes (20)</span>
                  </span>
                  <span className="pareto-legend-item">
                    <span className="legend-dot" aria-hidden="true" />
                    <span>Public 2021–2026 (826)</span>
                  </span>
                  <span className="pareto-legend-item">
                    <span className="legend-square" aria-hidden="true" />
                    <span>Reference baselines</span>
                  </span>
                </div>
              </div>

              {/* Plot Title + InfoTooltip */}
              <div className="plot-subbar">
                <span className="plate-title-with-tip">
                  <span className="plot-axis-label mono">Efficiency (Q = k·d²/n) vs. physical qubits (n)</span>
                  <InfoTooltip
                    ariaLabel="What is Efficiency Q?"
                    content="Higher Q means more logical qubits (k) and stronger error distance (d) per physical qubit (n). A code is Pareto-optimal if no published code at the same or lower check weight w achieves smaller n, larger k, and larger d."
                  />
                </span>
                <span className="selected-pill-tag mono">
                  Active: {formatParams(selectedCode)} · w = {selectedCode.w}
                </span>
              </div>

              {/* Pareto SVG */}
              <div className="pareto-svg-wrap desktop-only-block">{renderParetoSvg(false)}</div>
              <div className="pareto-svg-wrap mobile-only-block">{renderParetoSvg(true)}</div>
            </div>

            {/* 4-Column Plain-English Scorecard (ZERO inline helper captions) */}
            <div className="scorecard-plate qldpc-scorecard">
              <div className="scorecard-grid">
                {/* Cell 1: Logical qubits */}
                <div className="scorecard-cell">
                  <div className="scorecard-label-row">
                    <span>Logical qubits</span>
                    <InfoTooltip
                      ariaLabel="About logical qubits and encoding rate"
                      content={`Number of protected logical qubits encoded in one ${selectedCode.n}-qubit block (encoding rate k/n = ${(selectedCode.rate * 100).toFixed(2)}%, vs. 0.83% for Surface-121).`}
                    />
                  </div>
                  <div className="scorecard-value-row">
                    <span className="scorecard-verdict mono-verdict">{selectedCode.k}</span>
                    <span className="scorecard-pct muted mono">
                      {selectedCode.n} physical · {(selectedCode.rate * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="score-bar-track">
                    <div
                      className="score-bar-fill"
                      style={{
                        width: `${Math.min(100, Math.max(8, (selectedCode.rate / 0.25) * 100))}%`,
                        background: getWeightColor(selectedCode.w),
                      }}
                    />
                  </div>
                </div>

                {/* Cell 2: Certified distance */}
                <div className="scorecard-cell">
                  <div className="scorecard-label-row">
                    <span>Certified distance</span>
                    <InfoTooltip
                      ariaLabel="About certified code distance"
                      content="Minimum number of single-qubit flips required to cause an undetected logical error (equal for bit-flip X and phase-flip Z checks). Proven exact (0% MILP optimality gap) independently by SciPy HiGHS MILP and C++20 branch-and-bound across all 2k logical cosets."
                    />
                  </div>
                  <div className="scorecard-value-row">
                    <span className="scorecard-verdict mono-verdict">d = {selectedCode.d}</span>
                    <span className="scorecard-pct muted mono">
                      d<sub>X</sub> = d<sub>Z</sub> = {selectedCode.d}
                    </span>
                  </div>
                  <div className="score-bar-track">
                    <div
                      className="score-bar-fill"
                      style={{
                        width: `${Math.min(100, (selectedCode.d / 14) * 100)}%`,
                        background: '#14181F',
                      }}
                    />
                  </div>
                </div>

                {/* Cell 3: vs. IBM Gross (2024) */}
                <div className="scorecard-cell">
                  <div className="scorecard-label-row">
                    <span>vs. IBM Gross (2024)</span>
                    <InfoTooltip
                      ariaLabel="About comparison against IBM Gross code (2024)"
                      content={`Code-capacity depolarizing BP-OSD at p = 5% (10,000 shots): ${selectedPt5.block_fails}/10,000 block errors vs. ${grossPt5.block_fails}/10,000 for IBM Gross [[144,12,12]] (${blockRatioVsGross > 0 ? `${blockRatioVsGross.toFixed(1)}× block ratio` : '0 observed'}); transformed per-logical rate ${formatSci(selectedLer5)} vs. ${formatSci(GROSS_LER_5)}.`}
                    />
                  </div>
                  <div className="scorecard-value-row">
                    <span
                      className={`scorecard-verdict mono-verdict ${isLowerThanGross ? 'pine-val' : 'muted-val'}`}
                    >
                      {grossMetricPrimary}
                    </span>
                    <span className={`scorecard-pct mono ${isLowerThanGross ? 'pine-val' : 'muted'}`}>
                      {grossMetricSub}
                    </span>
                  </div>
                  <div className="score-bar-track">
                    <div
                      className="score-bar-fill"
                      style={{
                        width: `${isLowerThanGross ? Math.min(100, Math.max(18, (grossVsSelected / 10) * 100)) : Math.max(10, (GROSS_LER_5 / Math.max(selectedLer5, GROSS_LER_5)) * 100)}%`,
                        background: isLowerThanGross ? '#16735B' : '#9AA3B0',
                      }}
                    />
                  </div>
                </div>

                {/* Cell 4: Verification */}
                <div className="scorecard-cell">
                  <div className="scorecard-label-row">
                    <span>Verification</span>
                    <InfoTooltip
                      align="right"
                      ariaLabel="About exact-distance certification"
                      content="Proven exact (0% MILP optimality gap) independently by two solvers: SciPy HiGHS mixed-integer linear programming (MILP) with verified symmetry orbits, and zero-symmetry C++20 exact branch-and-bound across every logical coset."
                    />
                  </div>
                  <div className="scorecard-value-row">
                    <span className="scorecard-verdict">Proven exact</span>
                    <span className="scorecard-pct pine-val mono">2 solvers agree</span>
                  </div>
                  <div className="score-bar-track">
                    <div className="score-bar-fill" style={{ width: '100%', background: '#16735B' }} />
                  </div>
                </div>
              </div>
            </div>

            {/* Sortable 20-Code Catalog Table */}
            <div className="plate catalog-plate">
              <div className="catalog-head-bar">
                <div className="plate-title-with-tip">
                  <h3 className="plate-title">Certified code catalog</h3>
                  <span className="plate-meta mono">
                    Showing {visibleCatalogRows.length} of {filteredCodes.length}
                  </span>
                </div>
                {weightFilter === 'all' && sortKey === 'featured' && (
                  <button
                    type="button"
                    className="catalog-expand-btn mono"
                    onClick={() => setShowAllRows((v) => !v)}
                  >
                    {showAllRows ? 'Show featured 5' : 'Show all 20 codes'}
                  </button>
                )}
              </div>

              <div className="bench-table-scroll">
                <table className="compact-table catalog-table">
                  <thead>
                    <tr>
                      <th>
                        <button type="button" className="sort-th-btn" onClick={() => handleSort('n')}>
                          CODE [[n, k, d]]{sortKey === 'n' ? (sortDir === 'asc' ? ' ↑' : ' ↓') : ''}
                        </button>
                      </th>
                      <th>
                        <button type="button" className="sort-th-btn" onClick={() => handleSort('w')}>
                          WEIGHT{sortKey === 'w' ? (sortDir === 'asc' ? ' ↑' : ' ↓') : ''}
                        </button>
                      </th>
                      <th className="num">
                        <button type="button" className="sort-th-btn num" onClick={() => handleSort('rate')}>
                          RATE k/n{sortKey === 'rate' ? (sortDir === 'asc' ? ' ↑' : ' ↓') : ''}
                        </button>
                      </th>
                      <th className="num">
                        <button type="button" className="sort-th-btn num" onClick={() => handleSort('kd2_over_n')}>
                          EFFICIENCY Q{sortKey === 'kd2_over_n' ? (sortDir === 'asc' ? ' ↑' : ' ↓') : ''}
                        </button>
                      </th>
                      <th className="num">
                        <button type="button" className="sort-th-btn num" onClick={() => handleSort('ler5')}>
                          ERROR p<sub>L</sub>(5%){sortKey === 'ler5' ? (sortDir === 'asc' ? ' ↑' : ' ↓') : ''}
                        </button>
                      </th>
                      <th className="hide-mobile-col">2026 STATUS</th>
                      <th className="num">INSPECT</th>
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
                            {formatParams(code)}
                          </td>
                          <td className="mono">w = {code.w}</td>
                          <td className="num mono">{(code.rate * 100).toFixed(1)}%</td>
                          <td className="num mono bold-ink">{code.kd2_over_n.toFixed(2)}</td>
                          <td className="num mono">{formatSci(ler5)}</td>
                          <td className="hide-mobile-col">
                            <span className="frontier-badge-wrap">
                              <span className={`frontier-tag mono ${badge.cls}`}>{badge.label}</span>
                              <InfoTooltip
                                align="right"
                                ariaLabel={`2026 frontier status for ${formatParams(code)}: ${badge.label}`}
                                title={`${badge.label} · ${formatParams(code)}`}
                                content={badge.tooltip}
                              />
                            </span>
                          </td>
                          <td className="num">
                            <button
                              type="button"
                              className="inspect-row-btn"
                              onClick={(e) => {
                                e.stopPropagation();
                                onInspectCode(code.code_id);
                              }}
                            >
                              <span className="desktop-only-inline">Inspect check matrix →</span>
                              <span className="mobile-only-inline">Inspect →</span>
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
                    ariaLabel="About physical depolarizing error rate p"
                    content="Per-qubit depolarizing noise probability p where X, Y, and Z errors each occur with probability p/3 prior to syndrome extraction and BP-OSD decoding."
                  />
                </span>
                <span className="sim-p-readout mono">
                  p = {physicalPPercent}%{isInterpolatedP ? ' (interpolated)' : ''}
                </span>
              </div>

              <div className="sim-slider-wrap">
                <input
                  type="range"
                  min={1}
                  max={15}
                  step={1}
                  value={physicalPPercent}
                  aria-label="Physical depolarizing error rate percentage"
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
                  Per-logical failure rate p<sub>L</sub> vs. physical noise p
                </h3>
                <span className="plate-title-with-tip">
                  <span className="plate-meta mono">BP-OSD · 10,000 shots</span>
                  <InfoTooltip
                    align="right"
                    ariaLabel="About BP-OSD decoder settings"
                    content="Identical code-capacity depolarizing channel (X, Y, Z each p/3) decoded with Belief Propagation + Order-2 Ordered Statistics Decoding (BP-OSD: 50 Normalized Min-Sum BP iterations + order-2 combination sweep) over 10,000 independent shots per point."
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
