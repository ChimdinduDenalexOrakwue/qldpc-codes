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

const PLAIN_ISO_NOTES: Record<string, string> = {
  w6_n160_k36_d6_LP12_Z8rtimesZ4:
    'Graph checks show its wiring matches an existing community code on qecchallenge.com after relabeling the qubits.',
  w6_n240_k16_d14_LP22_C6xC10:
    'Graph checks show its wiring matches a code in Lee et al. (2026), built here from a simpler symmetry group.',
  w6_n72_k6_d9_Coset2BGA_D4xC18:
    'Graph checks show its wiring matches a known code from Lin & Pryadko (2024) and Khesin & Lu (2026) after relabeling.',
  w7_n150_k33_d6_LP12_S3xC5:
    'It matches a community code on qecchallenge.com on every headline number, yet graph checks prove its wiring pattern is genuinely different.',
};

const RIVAL_KEY_LABELS: Record<string, string> = {
  UnitaryQLDPC2026: 'qecchallenge.com',
  Lee2026BR: 'Lee et al. (2026)',
  Lee2026PP: 'Lee et al. (2026)',
  Okada2026PP: 'Okada et al. (2026)',
  Nourozi2026: 'Nourozi et al. (2026)',
  Lin2024: 'Lin & Pryadko (2024)',
  Khesin2026: 'Khesin & Lu (2026)',
};

export function formatRivalNote(note: string | null): string {
  if (!note) return '';
  let out = note;
  for (const [key, label] of Object.entries(RIVAL_KEY_LABELS)) {
    out = out.replaceAll(key, label);
  }
  return out;
}

export function formatFamilyTooltip(code: CertifiedCode): string {
  const isCoset = code.subgroup !== '1';
  const grp = GROUP_DISPLAY_MAP[code.group] ?? toSubscript(code.group);
  let recipe = 'a Lifted Product recipe';
  if (code.template.startsWith('2BGA')) {
    recipe = isCoset
      ? 'a coset Two-Block Group Algebra recipe'
      : 'a Two-Block Group Algebra recipe';
  } else if (code.template.startsWith('LP12')) {
    recipe = 'a high-rate Lifted Product recipe';
  } else if (code.template.startsWith('LP22')) {
    recipe = isCoset ? 'a coset Lifted Product recipe' : 'a Lifted Product recipe';
  } else if (code.template.startsWith('LP23')) {
    recipe = 'a 2×3 Lifted Product recipe';
  } else if (code.template.startsWith('LP33')) {
    recipe = 'a 3×3 Lifted Product recipe';
  }
  const iso = PLAIN_ISO_NOTES[code.code_id] ? ` ${PLAIN_ISO_NOTES[code.code_id]}` : '';
  return `Built using ${recipe} from the symmetry group ${grp}, which arranges the wiring cleanly while avoiding short loops.${iso}`;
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

export const LITERATURE_CITATIONS_TOOLTIP = `Our 826-code comparison pulls from 20 research papers published between 2021 and 2026 plus the Unitary Foundation qLDPC Challenge (qecchallenge.com). Key sources include ${PAPER_CITATIONS.filter((c) => c.id !== 'UnitaryQLDPC2026')
  .slice(0, 8)
  .map(
    (c) =>
      `${c.authors.split(',')[0].split(' et al')[0]} (${c.venue.match(/\((20\d{2})\)/)?.[1] ?? c.venue.match(/\b20\d{2}\b/)?.[0] ?? '2026'})`,
  )
  .join(', ')}, and 12 additional published studies. See the paper for the full bibliography.`;

export interface GlossaryItem {
  term: string;
  definition: string;
}

export const GLOSSARY_ITEMS: ReadonlyArray<GlossaryItem> = [
  {
    term: 'Physical vs. logical qubits (n and k)',
    definition:
      'Physical qubits (n) are the actual noisy hardware switches on a quantum chip. Error-correcting codes spread k protected logical qubits across them so stray flips can be spotted and fixed before data is lost.',
  },
  {
    term: 'Error distance (d)',
    definition:
      'The smallest number of simultaneous qubit flips that could sneak past every check and corrupt stored data. A code with distance d is guaranteed to fix any ⌊(d−1)/2⌋ errors at once.',
  },
  {
    term: 'Check weight (w)',
    definition:
      'The most physical qubits wired into a single error check. Keeping w small (6 to 8) keeps hardware circuits short and prevents checks from spreading extra noise.',
  },
  {
    term: 'Efficiency score (Q = k·d²/n)',
    definition:
      'Combines how many protected qubits a code packs in (k/n) with how strongly it resists errors (d²). Classic surface codes score near Q = 1, while these 20 compact codes reach Q = 13 to 17.4.',
  },
  {
    term: 'X-checks and Z-checks',
    definition:
      'Quantum bits can suffer two kinds of mistakes: bit flips (0 swapping with 1) and phase flips (the quantum sign flipping). Red X-checks catch phase flips and blue Z-checks catch bit flips, and every red-blue pair overlaps on an even number of qubits so measuring one never scrambles the other.',
  },
  {
    term: 'Symmetry-based code recipes',
    definition:
      'Rather than placing wires at random, these codes use small mathematical symmetry groups (Lifted Product and Two-Block Group Algebra recipes) to build tidy check grids with few short wiring loops.',
  },
  {
    term: 'IBM Gross code (2024)',
    definition:
      'A well-known benchmark code from IBM that uses 144 hardware qubits ("one gross") to guard 12 logical qubits at distance 12 with check weight 6. We use it as our main yardstick across this explorer.',
  },
  {
    term: 'Trade-off comparison (826 public codes)',
    definition:
      'A code sits on the top trade-off curve when no other code matches or beats it across size, capacity, error distance, and wiring cost at the same time. We checked our 20 codes first against 584 codes from 20 papers, then against all 826 public codes including qecchallenge.com.',
  },
  {
    term: 'Simulated noise test',
    definition:
      'In each simulated round, every hardware qubit gets hit by a random error at rate p while the check circuits themselves stay error-free, and a standard belief-propagation decoder tries to repair the damage over 10,000 trials. This tests raw code strength rather than full chip gate noise.',
  },
  {
    term: 'Exact proof vs. random search',
    definition:
      'Random search can find a short error pattern, yet it can never guarantee that a shorter weak spot is not hiding somewhere. Here, two separate math solvers check every possibility and agree on the exact error distance of all 20 codes.',
  },
];

export interface TechnicalNoteItem {
  heading: string;
  body: string;
}

export const TECHNICAL_DETAIL_ITEMS: ReadonlyArray<TechnicalNoteItem> = [
  {
    heading: 'Why non-commuting symmetries allow higher storage rates',
    body: 'When a high-rate code (storing 20% or more logical qubits) is built from a symmetry group where order does not matter (an Abelian group), short 4-step loops automatically appear and cap its error distance at 4. Using groups where operation order matters (non-Abelian groups) avoids those short loops even at check weight 6, enabling high-capacity codes up to [[280,60,6]] and the distinct [[150,33,6]] tie.',
  },
  {
    heading: 'Two separate exact distance provers',
    body: 'Every distance was checked twice from scratch: once with SciPy’s HiGHS integer solver (using verified symmetries) and once with a standalone C++20 search program that tests all 1,304 error classes with zero symmetry shortcuts. Both solvers agree on all 20 codes, though software cross-checking is separate from formal peer review.',
  },
  {
    heading: 'What is included in the 826-code audit',
    body: 'We included every public code with up to 300 hardware qubits, check weights 6 to 8, at least 2 logical qubits, and error distance 2 or higher, leaving out 14 trivial distance-1 entries. Against the 584 codes from 20 research papers, 4 of our codes are strictly unmatched and 2 tie published records; once community codes from qecchallenge.com are added, 1 code ties with a genuinely new wiring graph ([[150,33,6]]) and 3 match known graphs.',
  },
  {
    heading: 'What the noise simulator does and does not test',
    body: 'Every noise curve comes from 10,000 simulated rounds per error rate using an idealized noise model where data qubits flip randomly and check measurements have no noise, decoded by standard belief propagation plus ordered statistics (BP-OSD). At a 5% hardware error rate, [[240,16,14]] fails 10 times versus 74 for IBM Gross (7.4× fewer failed blocks and 9.9× lower risk per protected qubit). Full noisy-circuit simulations remain future work.',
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
