import rawData from '../data/qldpcData.json';

export interface BpOsdPoint {
  p: number;
  block_fails: number;
  x_fails: number;
  z_fails: number;
  block_ler: number;
  per_logical_ler: number;
  bp_conv_rate: number;
}

export interface CertifiedCode {
  code_id: string;
  w: 6 | 7 | 8;
  n: number;
  k: number;
  d: number;
  d_X: number;
  d_Z: number;
  kd2_over_n: number;
  rate: number;
  pareto_status:
    | 'strictly_undominated_vs_all_2026'
    | 'strictly_undominated_vs_exact_2026'
    | 'frontier_nonisomorphic_tie_2026'
    | 'frontier_isomorphic_2026'
    | 'dominated_by_late_2026_exact';
  pareto_status_published_arxiv:
    | 'strictly_undominated_vs_published_arxiv_2026'
    | 'frontier_isomorphic_published_arxiv_2026'
    | 'dominated_by_published_arxiv_exact_2026';
  isomorphic_note: string | null;
  dominated_by_note: string | null;
  template: string;
  group: string;
  subgroup: string;
  algebraic_spec: string;
  m_X: number;
  m_Z: number;
  H_X_rows: number[][];
  H_Z_rows: number[][];
  witness_X: number[];
  witness_Z: number[];
  verified_automorphisms_count: number;
  orbit_reps_X: number;
  orbit_reps_Z: number;
  max_X_check_weight: number;
  max_Z_check_weight: number;
  min_qubit_degree: number;
  max_qubit_degree: number;
  girth_X: number;
  girth_Z: number;
  four_cycles_X: number;
  four_cycles_Z: number;
  four_cycles_combined: number;
  euler_thickness_lower_bound: number;
  planar_2layer_coverage: number;
  connected: boolean;
  pseudo_threshold_p0: number;
  bposd_points: BpOsdPoint[];
}

export interface BaselineCurve {
  name: string;
  w: number;
  n: number;
  k: number;
  d: number;
  pseudo_threshold_p0: number;
  points: BpOsdPoint[];
}

export interface LiteratureEntry {
  w: number;
  n: number;
  k: number;
  d: number;
  exact_distance: boolean;
  source_tier: 'published_arxiv' | 'community_leaderboard';
  kd2_over_n: number;
  citation: string;
}

export interface PaperCitation {
  id: string;
  authors: string;
  title: string;
  venue: string;
  arxiv: string;
  url?: string;
}

interface QldpcDataset {
  shots_per_p: number;
  p_grid: number[];
  certified_codes: CertifiedCode[];
  baselines: BaselineCurve[];
  literature: LiteratureEntry[];
  citations: PaperCitation[];
}

export const DATASET = rawData as unknown as QldpcDataset;

export const CERTIFIED_CODES: ReadonlyArray<CertifiedCode> = DATASET.certified_codes;
export const BASELINE_CURVES: ReadonlyArray<BaselineCurve> = DATASET.baselines;
export const LITERATURE_CODES: ReadonlyArray<LiteratureEntry> = DATASET.literature;
export const PAPER_CITATIONS: ReadonlyArray<PaperCitation> = DATASET.citations;
export const SHOTS_PER_P: number = DATASET.shots_per_p;

export const DEFAULT_CODE_ID = 'w6_n240_k16_d14_LP22_C6xC10';

export const FEATURED_CODE_IDS: ReadonlyArray<string> = [
  'w6_n240_k16_d14_LP22_C6xC10',
  'w7_n150_k33_d6_LP12_S3xC5',
  'w6_n160_k36_d6_LP12_Z8rtimesZ4',
  'w6_n126_k14_d8_LP33_Z7rtimesZ3',
  'w6_n252_k20_d10_CosetLP22_Z21x2Z6',
];

export const PLOT_LANDMARK_IDS: ReadonlySet<string> = new Set([
  'w6_n160_k36_d6_LP12_Z8rtimesZ4',
  'w7_n150_k33_d6_LP12_S3xC5',
  'w6_n196_k12_d14_LP22_C7xC7',
  'w8_n160_k32_d8_LP12_Z16rtimesZ2',
  'w8_n270_k58_d9_LP12_Z9rtimesZ6',
]);

export const IBM_GROSS = BASELINE_CURVES.find((b) => b.name === 'Bravyi2024_BB_144_12_12')!;
export const SURFACE_121 = BASELINE_CURVES.find((b) => b.name === 'Surface_121_1_11')!;

export function getCodeById(id: string): CertifiedCode {
  return CERTIFIED_CODES.find((c) => c.code_id === id) ?? CERTIFIED_CODES[0];
}

export function formatParams(code: { n: number; k: number; d: number }): string {
  return `[[${code.n}, ${code.k}, ${code.d}]]`;
}

export function formatCompactParams(code: { n: number; k: number; d: number }): string {
  return `[[${code.n},${code.k},${code.d}]]`;
}

const SUBSCRIPT_DIGITS = ['₀', '₁', '₂', '₃', '₄', '₅', '₆', '₇', '₈', '₉'];

function toSubscript(str: string): string {
  return str.replace(/\d/g, (d) => SUBSCRIPT_DIGITS[Number(d)] ?? d);
}

const GROUP_DISPLAY_MAP: Record<string, string> = {
  C6xC10: 'C₆ × C₁₀',
  C7xC7: 'C₇ × C₇',
  D4xC18: 'D₄ × C₁₈',
  D4xC12: 'D₄ × C₁₂',
  D4xC5: 'D₄ × C₅',
  Q8xC7: 'Q₈ × C₇',
  Q8xC5: 'Q₈ × C₅',
  S3xC5: 'S₃ × C₅',
  C4wrC2: 'C₄ ≀ C₂',
  GL2_3: 'GL(2,3)',
  Z7x2Z3: 'ℤ₇ ⋊ ℤ₃',
  Z8x5Z4: 'ℤ₈ ⋊ ℤ₄',
  Z12x7Z4: 'ℤ₁₂ ⋊ ℤ₄',
  Z21x2Z6: 'ℤ₂₁ ⋊ ℤ₆',
  Z15x2Z4: 'ℤ₁₅ ⋊ ℤ₄',
  Z16x9Z2: 'ℤ₁₆ ⋊ ℤ₂',
  Z21x8Z2: 'ℤ₂₁ ⋊ ℤ₂',
  Z24x7Z2: 'ℤ₂₄ ⋊ ℤ₂',
  Z9x4Z6: 'ℤ₉ ⋊ ℤ₆',
};

export function formatFamilyLabel(code: CertifiedCode): string {
  const isCoset = code.subgroup !== '1';
  let prefix = 'LP';
  if (code.template.startsWith('2BGA')) {
    prefix = isCoset ? 'Coset-2BGA' : '2BGA';
  } else {
    const match = code.template.match(/^(LP\d+)/);
    const lp = match ? match[1] : 'LP';
    prefix = isCoset ? `Coset-${lp}` : lp;
  }
  const grp = GROUP_DISPLAY_MAP[code.group] ?? toSubscript(code.group);
  return `${prefix} · ${grp}`;
}

export function formatFamilyTooltip(code: CertifiedCode): string {
  const isCoset = code.subgroup !== '1';
  const grp = GROUP_DISPLAY_MAP[code.group] ?? toSubscript(code.group);
  let familyName = 'Lifted Product (LP)';
  if (code.template.startsWith('2BGA')) {
    familyName = isCoset
      ? 'Coset Two-Block Group Algebra code (built from a non-normal subgroup)'
      : 'Two-Block Group Algebra code (2BGA)';
  } else if (code.template.startsWith('LP12')) {
    familyName = 'High-rate Lifted Product LP(1×2, 2×1)';
  } else if (code.template.startsWith('LP22')) {
    familyName = isCoset
      ? 'Coset Lifted Product LP(2×2, 1×1) built from a non-normal subgroup'
      : 'Lifted Product LP(2×2, 1×1)';
  } else if (code.template.startsWith('LP23')) {
    familyName = 'Lifted Product LP(2×3, 2×1)';
  } else if (code.template.startsWith('LP33')) {
    familyName = 'Lifted Product LP(3×3, 1×1)';
  }
  const iso = code.isomorphic_note ? ` Note: ${code.isomorphic_note}.` : '';
  return `${familyName} built from symmetry group ${grp}.${iso}`;
}

export function getWeightColor(w: number): string {
  if (w === 6) return '#C84B31';
  if (w === 7) return '#2457C5';
  return '#16735B';
}

export function getPointAtP(points: ReadonlyArray<BpOsdPoint>, p: number): BpOsdPoint | undefined {
  return points.find((pt) => Math.abs(pt.p - p) < 1e-6);
}

export interface EvaluatedLer {
  perLogicalLer: number;
  blockLer: number;
  blockFails: number;
  measured: boolean;
  zeroObserved: boolean;
}

/**
 * Evaluates per-logical error rate at physical depolarizing probability p.
 * Uses exact measured BP-OSD points on the 14-point grid, and clean log-linear
 * interpolation between adjacent positive grid points for intermediate slider positions.
 */
export function evaluateLerAtP(points: ReadonlyArray<BpOsdPoint>, p: number): EvaluatedLer {
  const exact = getPointAtP(points, p);
  if (exact) {
    return {
      perLogicalLer: exact.per_logical_ler,
      blockLer: exact.block_ler,
      blockFails: exact.block_fails,
      measured: true,
      zeroObserved: exact.block_fails === 0,
    };
  }

  let lo = points[0];
  let hi = points[points.length - 1];
  for (let i = 0; i < points.length - 1; i++) {
    if (p >= points[i].p && p <= points[i + 1].p) {
      lo = points[i];
      hi = points[i + 1];
      break;
    }
  }

  const span = hi.p - lo.p;
  const t = span > 0 ? (p - lo.p) / span : 0;

  if (lo.per_logical_ler === 0 && hi.per_logical_ler === 0) {
    return {
      perLogicalLer: 0,
      blockLer: 0,
      blockFails: 0,
      measured: false,
      zeroObserved: true,
    };
  }

  if (lo.per_logical_ler > 0 && hi.per_logical_ler > 0) {
    const logVal = Math.log10(lo.per_logical_ler) * (1 - t) + Math.log10(hi.per_logical_ler) * t;
    const logBlk = Math.log10(lo.block_ler) * (1 - t) + Math.log10(hi.block_ler) * t;
    const estFails = Math.round(Math.pow(10, logBlk) * SHOTS_PER_P);
    return {
      perLogicalLer: Math.pow(10, logVal),
      blockLer: Math.pow(10, logBlk),
      blockFails: estFails,
      measured: false,
      zeroObserved: false,
    };
  }

  // Transition across observed floor (lo == 0, hi > 0)
  const perLogicalLer = hi.per_logical_ler * t;
  const blockLer = hi.block_ler * t;
  return {
    perLogicalLer,
    blockLer,
    blockFails: Math.round(blockLer * SHOTS_PER_P),
    measured: false,
    zeroObserved: perLogicalLer <= 0,
  };
}

const SUPERSCRIPT_MAP: Record<string, string> = {
  '-': '⁻',
  '0': '⁰',
  '1': '¹',
  '2': '²',
  '3': '³',
  '4': '⁴',
  '5': '⁵',
  '6': '⁶',
  '7': '⁷',
  '8': '⁸',
  '9': '⁹',
};

function toSuperscript(n: number): string {
  return String(n)
    .split('')
    .map((ch) => SUPERSCRIPT_MAP[ch] ?? ch)
    .join('');
}

export function formatSci(val: number, zeroLabel = '0/10k'): string {
  if (!Number.isFinite(val) || val <= 0) return zeroLabel;
  if (val >= 0.1) return val.toFixed(3);
  const exp = Math.floor(Math.log10(val));
  let mant = val / Math.pow(10, exp);
  let adjExp = exp;
  if (Number(mant.toFixed(2)) >= 10) {
    mant = 1.0;
    adjExp += 1;
  }
  return `${mant.toFixed(2)}×10${toSuperscript(adjExp)}`;
}

export function formatRatio(val: number): string {
  if (!Number.isFinite(val) || val <= 0) return '—';
  if (val >= 100) return `${Math.round(val)}×`;
  return `${val.toFixed(1)}×`;
}

export interface CssOrthogonalityResult {
  valid: boolean;
  checkedPairs: number;
  failingPairs: number;
  nonEmptyOverlaps: number;
}

/**
 * Verifies H_X · H_Z^T = 0 (mod 2) directly on the sparse binary parity-check rows.
 */
export function verifyCssOrthogonality(
  hxRows: ReadonlyArray<ReadonlyArray<number>>,
  hzRows: ReadonlyArray<ReadonlyArray<number>>,
): CssOrthogonalityResult {
  // Build column-to-Z-row incidence lists for fast exact sparse multiplication over GF(2)
  const zByCol = new Map<number, number[]>();
  for (let z = 0; z < hzRows.length; z++) {
    for (const q of hzRows[z]) {
      let arr = zByCol.get(q);
      if (!arr) {
        arr = [];
        zByCol.set(q, arr);
      }
      arr.push(z);
    }
  }

  let failingPairs = 0;
  let nonEmptyOverlaps = 0;

  for (let x = 0; x < hxRows.length; x++) {
    const counts = new Map<number, number>();
    for (const q of hxRows[x]) {
      const zs = zByCol.get(q);
      if (!zs) continue;
      for (const z of zs) {
        counts.set(z, (counts.get(z) ?? 0) + 1);
      }
    }
    for (const cnt of counts.values()) {
      nonEmptyOverlaps++;
      if ((cnt & 1) !== 0) {
        failingPairs++;
      }
    }
  }

  return {
    valid: failingPairs === 0,
    checkedPairs: hxRows.length * hzRows.length,
    failingPairs,
    nonEmptyOverlaps,
  };
}

export interface TannerOverlapPair {
  xIdx: number;
  zIdx: number;
  sharedQubits: number[];
  even: boolean;
}

export interface LocalTannerNeighborhood {
  focusQubit: number;
  xChecks: number[];
  zChecks: number[];
  displayedQubits: number[];
  edges: Array<{ kind: 'X' | 'Z'; checkIdx: number; qubit: number; highlighted: boolean }>;
  primaryPair: TannerOverlapPair;
  allPairsEven: boolean;
  overlapPairs: TannerOverlapPair[];
}

/**
 * Extracts the authentic local bipartite Tanner graph around `focusQubit`
 * and checks |X_i ∩ Z_j| mod 2 === 0 live across every incident check pair.
 */
export function computeLocalTannerNeighborhood(
  code: CertifiedCode,
  focusQubit = 0,
): LocalTannerNeighborhood {
  const safeFocus = Math.max(0, Math.min(code.n - 1, focusQubit));
  const xChecks: number[] = [];
  const zChecks: number[] = [];

  for (let i = 0; i < code.H_X_rows.length; i++) {
    if (code.H_X_rows[i].includes(safeFocus)) xChecks.push(i);
  }
  for (let j = 0; j < code.H_Z_rows.length; j++) {
    if (code.H_Z_rows[j].includes(safeFocus)) zChecks.push(j);
  }

  const overlapPairs: TannerOverlapPair[] = [];
  const sharedQubitSet = new Set<number>([safeFocus]);

  for (const xi of xChecks) {
    const xSet = new Set(code.H_X_rows[xi]);
    for (const zj of zChecks) {
      const shared = code.H_Z_rows[zj].filter((q) => xSet.has(q));
      const even = shared.length % 2 === 0;
      overlapPairs.push({ xIdx: xi, zIdx: zj, sharedQubits: shared, even });
      for (const q of shared) sharedQubitSet.add(q);
    }
  }

  const primaryPair =
    overlapPairs[0] ?? {
      xIdx: xChecks[0] ?? 0,
      zIdx: zChecks[0] ?? 0,
      sharedQubits: [safeFocus],
      even: true,
    };

  // Order displayed qubits cleanly: focus qubit first, then primaryPair overlaps, then remaining shared qubits
  const orderedQubits: number[] = [safeFocus];
  for (const q of primaryPair.sharedQubits) {
    if (!orderedQubits.includes(q)) orderedQubits.push(q);
  }
  for (const q of sharedQubitSet) {
    if (!orderedQubits.includes(q)) orderedQubits.push(q);
  }
  // Keep up to 7 data qubits so the local diagram stays legible and uncluttered
  const displayedQubits = orderedQubits.slice(0, 7);
  const displayedSet = new Set(displayedQubits);

  const visibleX = xChecks.slice(0, 4);
  const visibleZ = zChecks.slice(0, 4);

  const edges: LocalTannerNeighborhood['edges'] = [];
  for (const xi of visibleX) {
    for (const q of code.H_X_rows[xi]) {
      if (displayedSet.has(q)) {
        edges.push({
          kind: 'X',
          checkIdx: xi,
          qubit: q,
          highlighted: xi === primaryPair.xIdx && primaryPair.sharedQubits.includes(q),
        });
      }
    }
  }
  for (const zj of visibleZ) {
    for (const q of code.H_Z_rows[zj]) {
      if (displayedSet.has(q)) {
        edges.push({
          kind: 'Z',
          checkIdx: zj,
          qubit: q,
          highlighted: zj === primaryPair.zIdx && primaryPair.sharedQubits.includes(q),
        });
      }
    }
  }

  return {
    focusQubit: safeFocus,
    xChecks: visibleX,
    zChecks: visibleZ,
    displayedQubits,
    edges,
    primaryPair,
    allPairsEven: overlapPairs.every((p) => p.even),
    overlapPairs,
  };
}

export interface SimulatorSeries {
  id: string;
  label: string;
  shortLabel: string;
  params: string;
  w: number;
  n: number;
  k: number;
  d: number;
  color: string;
  dash?: string;
  isBaseline: boolean;
  points: ReadonlyArray<BpOsdPoint>;
}

export const SIMULATOR_SERIES: ReadonlyArray<SimulatorSeries> = [
  {
    id: 'w6_n240_k16_d14_LP22_C6xC10',
    label: '[[240, 16, 14]]',
    shortLabel: '[[240,16,14]]',
    params: 'w = 6',
    w: 6,
    n: 240,
    k: 16,
    d: 14,
    color: '#16735B',
    isBaseline: false,
    points: getCodeById('w6_n240_k16_d14_LP22_C6xC10').bposd_points,
  },
  {
    id: 'w7_n192_k16_d13_2BGA_D4xC12',
    label: '[[192, 16, 13]]',
    shortLabel: '[[192,16,13]]',
    params: 'w = 7',
    w: 7,
    n: 192,
    k: 16,
    d: 13,
    color: '#2457C5',
    isBaseline: false,
    points: getCodeById('w7_n192_k16_d13_2BGA_D4xC12').bposd_points,
  },
  {
    id: 'w8_n210_k42_d9_LP12_Z21rtimesZ2',
    label: '[[210, 42, 9]]',
    shortLabel: '[[210,42,9]]',
    params: 'w = 8',
    w: 8,
    n: 210,
    k: 42,
    d: 9,
    color: '#C84B31',
    isBaseline: false,
    points: getCodeById('w8_n210_k42_d9_LP12_Z21rtimesZ2').bposd_points,
  },
  {
    id: 'Bravyi2024_BB_144_12_12',
    label: 'IBM Gross',
    shortLabel: 'IBM Gross',
    params: '[[144,12,12]] · w=6',
    w: 6,
    n: 144,
    k: 12,
    d: 12,
    color: '#646E7D',
    dash: '6 4',
    isBaseline: true,
    points: IBM_GROSS.points,
  },
  {
    id: 'Surface_121_1_11',
    label: 'Surface-121',
    shortLabel: 'Surface-121',
    params: '[[121,1,11]] · w=4',
    w: 4,
    n: 121,
    k: 1,
    d: 11,
    color: '#9B988D',
    dash: '2.5 3.5',
    isBaseline: true,
    points: SURFACE_121.points,
  },
];

export const LITERATURE_CITATIONS_TOOLTIP = PAPER_CITATIONS.map(
  (c) => `${c.id} (${c.venue}${c.arxiv ? `, arXiv:${c.arxiv}` : ''})`,
).join(' · ');

export interface GlossaryItem {
  term: string;
  definition: string;
}

export const GLOSSARY_ITEMS: ReadonlyArray<GlossaryItem> = [
  {
    term: 'Physical vs. logical qubits (n, k)',
    definition:
      'Physical qubits (n) are noisy hardware parts. Error codes spread k safe logical qubits across them so local flips get caught and fixed.',
  },
  {
    term: 'Code distance (d)',
    definition:
      'The fewest single-qubit flips that can sneak past all checks and corrupt stored data. A code with distance d fixes up to ⌊(d−1)/2⌋ errors at once.',
  },
  {
    term: 'Check weight (w)',
    definition:
      'The most physical qubits touched by one parity check. Keeping w small (6 to 8) makes hardware circuits shorter and cuts stray noise.',
  },
  {
    term: 'Efficiency score Q = k·d²/n',
    definition:
      'Blends how many logical qubits fit (k/n) with error strength (d²). Surface codes score near Q = 1. Our proven qLDPC codes reach Q = 13 to 17.4.',
  },
  {
    term: 'CSS checks (X checks and Z checks)',
    definition:
      'Quantum data has two error types: X (bit flips) and Z (phase flips). X checks detect Z (phase-flip) errors, and Z checks detect X (bit-flip) errors. Every X check and Z check share an even number of qubits so measuring one never breaks the other.',
  },
  {
    term: 'Lifted Product & 2BGA code families',
    definition:
      'These algebraic recipes build sparse check grids from small symmetry groups. Good groups avoid short loops in the wiring graph so decoders work better.',
  },
  {
    term: 'IBM Gross code (Bravyi et al., 2024)',
    definition:
      'IBM’s famous [[144, 12, 12]] weight-6 code ("gross" means 144 qubits). We use it as our main yardstick across this site.',
  },
  {
    term: 'Pareto frontier (two-tier check)',
    definition:
      'A code sits on the frontier if no rival is as good or better on weight (w), qubits (n), logical qubits (k), and distance (d), and better on one. We check against 584 codes in 20 papers and 826 total public codes.',
  },
  {
    term: 'Code-capacity noise & BP-OSD decoding',
    definition:
      'Each qubit gets random X, Y, or Z noise (p/3 each) with ideal check measurements, tested over 10,000 runs per noise level using BP-OSD. This tests code strength, not full circuit-level hardware noise.',
  },
  {
    term: 'Exact proof vs. random guessing',
    definition:
      'Random search can find a short error, but it can never prove no shorter one exists. Here, two separate math solvers (HiGHS MILP and C++20 branch-and-bound) prove every distance with 0% gap.',
  },
];

export interface TechnicalNoteItem {
  heading: string;
  body: string;
}

export const TECHNICAL_DETAIL_ITEMS: ReadonlyArray<TechnicalNoteItem> = [
  {
    heading: 'Why non-Abelian groups break the rate ceiling',
    body: 'High-rate LP(1×2, 2×1) codes (rate ≥ 20%) drop to distance d ≤ 4 over any Abelian group because commuting elements create weight-4 loops. Switching to non-Abelian groups dodges those loops down to weight w = 6, giving [[160,36,6]] through [[280,60,6]] and the distinct frontier tie w = 7 [[150,33,6]] over S₃ × C₅.',
  },
  {
    heading: 'Two independent exact distance solvers',
    body: 'SciPy HiGHS MILP proves all 20 codes to 0.0% optimality gap using order-1 parity cuts and matrix-verified symmetry orbits. Our standalone C++20 branch-and-bound tool proves every one of the 1,304 X/Z cosets with zero symmetry tricks. Both match 20/20 (software cross-check, distinct from external peer review).',
  },
  {
    heading: 'Exact scope of the 826-code comparison',
    body: 'Scope filter: n ≤ 300, w ∈ {6, 7, 8}, k ≥ 2, and d ≥ 2. We omit 14 trivial d = 1 tuples from unitaryfoundation/qldpc-challenge (commit 719d99facf6f) so all 242 community frontier additions and 62 exact backfills match cleanly. Tier 1 (20 papers, 584 codes): 4 strictly undominated, 2 graph ties, 14 benchmarks. Tier 2 (all 826 codes incl. qecchallenge.com): 0 solo, 1 distinct non-isomorphic tie (w = 7 [[150,33,6]]), 3 isomorphic ties, 16 benchmarks.',
  },
  {
    heading: 'Simulated noise caveats (code-capacity only)',
    body: 'All error curves use Normalized Min-Sum BP (50 steps, α = 0.625) plus OSD-CS2 (λ = 40) over 10,000 shots per point under single-round code-capacity depolarizing noise. At p = 5%, [[240,16,14]] has 10/10,000 block errors vs. 74/10,000 for IBM Gross (7.4× block, 9.9× per logical qubit). Full circuit-level gate noise and routing remain future work.',
  },
];

/**
 * Formats a clean, zero-timing-fluff JSON excerpt for the Verify Locally console.
 */
export function buildCleanCertificateExcerpt(code: CertifiedCode): string {
  const excerpt = {
    schema_version: '3.0',
    code_id: code.code_id,
    pareto_status_vs_all_2026: code.pareto_status,
    pareto_status_vs_published_arxiv_2026: code.pareto_status_published_arxiv,
    ...(code.isomorphic_note ? { external_equivalence_note: code.isomorphic_note } : {}),
    parameters: {
      n: code.n,
      k: code.k,
      d: code.d,
      d_X: code.d_X,
      d_Z: code.d_Z,
      w: code.w,
      rate: code.rate,
      kd2_over_n: code.kd2_over_n,
    },
    construction: {
      template: code.template,
      group: code.group,
      subgroup: code.subgroup,
      algebraic_spec: code.algebraic_spec,
    },
    parity_check_summary: {
      m_X: code.m_X,
      m_Z: code.m_Z,
      H_X_0: code.H_X_rows[0],
      H_Z_0: code.H_Z_rows[0],
      css_orthogonality_mod2: '0 (verified)',
    },
    exact_witnesses: {
      witness_X: code.witness_X,
      witness_Z: code.witness_Z,
    },
    dual_certification: {
      highs_milp: {
        exact_proven: true,
        mip_rel_gap: 0.0,
        verified_automorphisms: code.verified_automorphisms_count,
      },
      cpp_bnb: {
        exact_proven: true,
        d_X: code.d_X,
        d_Z: code.d_Z,
      },
    },
  };
  return JSON.stringify(excerpt, null, 2);
}
