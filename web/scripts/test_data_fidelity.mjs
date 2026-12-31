/**
 * Automated Data Fidelity, GF(2) CSS Orthogonality, and BP-OSD Verification Suite.
 *
 * Cross-checks `src/data/qldpcData.json` and `public/certificates/*.json` against
 * the authoritative `open_problems/qldpc_codes/` artifacts:
 *   1. Exact 20-code parameter, girth, witness, automorphism, and H_X/H_Z parity-check match
 *   2. Exact GF(2) orthogonality H_X * H_Z^T = 0 (mod 2) & witness kernel checks across all 20 codes
 *   3. Exact 26-curve BP-OSD error-rate fidelity and headline ratios (9.9x Gross, 28.8x Surface-121, 4.3x w7)
 *   4. Exact 826-entry literature corpus & 21-citation parity (n <= 300, w <= 8, k >= 2, d >= 2; 14 d=1 omitted)
 *   5. Byte-for-byte equality of all 20 downloadable public certificates
 *   6. Zero PII / path leak / timing-fluff audit in src/
 */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const webRoot = path.resolve(__dirname, '..');
const standaloneRoot = path.resolve(webRoot, '..');
const workspaceRoot = path.resolve(webRoot, '../qldpc_codes');
const srcCodesRoot = fs.existsSync(path.join(standaloneRoot, 'results/certified_records_summary.json'))
  ? standaloneRoot
  : workspaceRoot;

const webData = JSON.parse(fs.readFileSync(path.join(webRoot, 'src/data/qldpcData.json'), 'utf8'));
const summary = JSON.parse(
  fs.readFileSync(path.join(srcCodesRoot, 'results/certified_records_summary.json'), 'utf8'),
);
const bposd = JSON.parse(fs.readFileSync(path.join(srcCodesRoot, 'results/bposd_benchmarks.json'), 'utf8'));
const lit = JSON.parse(fs.readFileSync(path.join(srcCodesRoot, 'results/literature_baseline.json'), 'utf8'));

// 1. Portfolio cardinality & weight distribution
assert.equal(webData.certified_codes.length, 20, 'Expected 20 certified codes');
assert.equal(summary.certified_codes.length, 20, 'Expected 20 summary records');
assert.equal(webData.baselines.length, 6, 'Expected 6 BP-OSD baselines');
assert.equal(webData.literature.length, 826, 'Expected 826 deduplicated public CSS baseline codes');
assert.equal(webData.citations.length, 21, 'Expected 21 citations (20 primary papers + UnitaryQLDPC2026)');
const liftedSurgeryCit = webData.citations.find((c) => c.id === 'LiftedSurgery2026');
assert.ok(liftedSurgeryCit, 'Missing LiftedSurgery2026 citation');
assert.equal(liftedSurgeryCit.authors, 'Tushar Pandey', 'LiftedSurgery2026 author must be Tushar Pandey');
assert.ok(webData.citations.find((c) => c.id === 'Nourozi2026'), 'Missing Nourozi2026 citation');
assert.ok(webData.citations.find((c) => c.id === 'UnitaryQLDPC2026'), 'Missing UnitaryQLDPC2026 citation');

const wCounts = { 6: 0, 7: 0, 8: 0 };
const statusCounts = {
  strictly_undominated_vs_all_2026: 0,
  strictly_undominated_vs_exact_2026: 0,
  frontier_nonisomorphic_tie_2026: 0,
  frontier_isomorphic_2026: 0,
  dominated_by_late_2026_exact: 0,
};
const pubStatusCounts = {
  strictly_undominated_vs_published_arxiv_2026: 0,
  frontier_isomorphic_published_arxiv_2026: 0,
  dominated_by_published_arxiv_exact_2026: 0,
};
let totalCheckedOrthogonalPairs = 0;

function verifyOrthogonalityMod2(hxRows, hzRows) {
  const zByCol = new Map();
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
  for (let x = 0; x < hxRows.length; x++) {
    const counts = new Map();
    for (const q of hxRows[x]) {
      const zs = zByCol.get(q);
      if (!zs) continue;
      for (const z of zs) {
        counts.set(z, (counts.get(z) ?? 0) + 1);
      }
    }
    for (const [z, cnt] of counts.entries()) {
      assert.equal(cnt % 2, 0, `CSS orthogonality violation at X${x} ∩ Z${z} (overlap=${cnt})`);
    }
  }
  return hxRows.length * hzRows.length;
}

function verifyKernelMembership(rows, vec, label) {
  const s = new Set(vec);
  for (let r = 0; r < rows.length; r++) {
    let overlap = 0;
    for (const q of rows[r]) {
      if (s.has(q)) overlap++;
    }
    assert.equal(overlap % 2, 0, `Witness ${label} fails syndrome check on row ${r} (overlap=${overlap})`);
  }
}

const bposdCertMap = new Map(bposd.certified_codes.map((c) => [c.code_id, c]));

// 2. Per-code verbatim check against summary, certificate JSON, public certificate, and GF(2) algebra
for (const rec of summary.certified_codes) {
  const code = webData.certified_codes.find((c) => c.code_id === rec.code_id);
  assert.ok(code, `Missing certified code ${rec.code_id}`);

  wCounts[code.w]++;
  assert.ok(code.pareto_status in statusCounts, `Unknown pareto_status ${code.pareto_status}`);
  statusCounts[code.pareto_status]++;
  assert.ok(
    code.pareto_status_published_arxiv in pubStatusCounts,
    `Unknown pareto_status_published_arxiv ${code.pareto_status_published_arxiv}`,
  );
  pubStatusCounts[code.pareto_status_published_arxiv]++;

  // Parameter fidelity
  for (const field of ['w', 'n', 'k', 'd', 'd_X', 'd_Z', 'kd2_over_n', 'rate', 'pareto_status']) {
    assert.deepEqual(code[field], rec[field], `Mismatch in ${rec.code_id}.${field}`);
  }
  assert.ok(
    Math.abs(code.kd2_over_n - (code.k * code.d * code.d) / code.n) < 1e-3,
    `Q formula mismatch on ${code.code_id}`,
  );

  // Raw certificate parity & byte-for-byte public copy check
  const srcCertPath = path.join(srcCodesRoot, 'certificates', `${rec.code_id}.json`);
  const pubCertPath = path.join(webRoot, 'public/certificates', `${rec.code_id}.json`);
  const srcRaw = fs.readFileSync(srcCertPath, 'utf8');
  const pubRaw = fs.readFileSync(pubCertPath, 'utf8');
  assert.equal(pubRaw, srcRaw, `Public certificate differs from source for ${rec.code_id}`);

  const cert = JSON.parse(srcRaw);
  assert.equal(code.m_X, cert.parity_check_matrices.m_X);
  assert.equal(code.m_Z, cert.parity_check_matrices.m_Z);
  assert.deepEqual(code.H_X_rows, cert.parity_check_matrices.H_X_rows);
  assert.deepEqual(code.H_Z_rows, cert.parity_check_matrices.H_Z_rows);
  assert.deepEqual(code.witness_X, cert.exact_witnesses.witness_X);
  assert.deepEqual(code.witness_Z, cert.exact_witnesses.witness_Z);
  assert.equal(code.verified_automorphisms_count, cert.verified_automorphisms.length);
  assert.equal(code.girth_X, cert.hardware_metrics.girth_X);
  assert.equal(code.girth_Z, cert.hardware_metrics.girth_Z);
  assert.equal(code.planar_2layer_coverage, cert.hardware_metrics.planar_2layer_coverage);

  // Exact GF(2) orthogonality H_X * H_Z^T = 0 (mod 2)
  totalCheckedOrthogonalPairs += verifyOrthogonalityMod2(code.H_X_rows, code.H_Z_rows);

  // Witness weight and kernel checks
  assert.equal(code.witness_X.length, code.d_X, `witness_X weight mismatch on ${code.code_id}`);
  assert.equal(code.witness_Z.length, code.d_Z, `witness_Z weight mismatch on ${code.code_id}`);
  verifyKernelMembership(code.H_Z_rows, code.witness_X, `${code.code_id}.witness_X`);
  verifyKernelMembership(code.H_X_rows, code.witness_Z, `${code.code_id}.witness_Z`);

  // BP-OSD points verbatim fidelity (excluding timing fields)
  const srcBench = bposdCertMap.get(rec.code_id);
  assert.ok(srcBench, `Missing source BP-OSD for ${rec.code_id}`);
  assert.equal(code.bposd_points.length, srcBench.points.length);
  for (let i = 0; i < srcBench.points.length; i++) {
    for (const k of ['p', 'block_fails', 'x_fails', 'z_fails', 'block_ler', 'per_logical_ler', 'bp_conv_rate']) {
      assert.equal(code.bposd_points[i][k], srcBench.points[i][k], `BP-OSD mismatch ${rec.code_id}[${i}].${k}`);
    }
  }
}

assert.deepEqual(wCounts, { 6: 9, 7: 5, 8: 6 }, 'Weight counts must be w6=9, w7=5, w8=6');
assert.deepEqual(
  statusCounts,
  {
    strictly_undominated_vs_all_2026: 0,
    strictly_undominated_vs_exact_2026: 0,
    frontier_nonisomorphic_tie_2026: 1,
    frontier_isomorphic_2026: 3,
    dominated_by_late_2026_exact: 16,
  },
  'Expected honest v3 full-public Pareto counts (0 solo, 1 non-iso tie, 3 iso ties, 16 dominated)',
);
assert.deepEqual(
  pubStatusCounts,
  {
    strictly_undominated_vs_published_arxiv_2026: 4,
    frontier_isomorphic_published_arxiv_2026: 2,
    dominated_by_published_arxiv_exact_2026: 14,
  },
  'Expected honest v3 published/arXiv Pareto counts (4 undominated, 2 iso ties, 14 dominated)',
);

// 3. Exact BP-OSD baseline fidelity & headline ratios
for (const srcBase of bposd.baselines) {
  const webBase = webData.baselines.find((b) => b.name === srcBase.name);
  assert.ok(webBase, `Missing baseline ${srcBase.name}`);
  assert.equal(webBase.points.length, srcBase.points.length);
  for (let i = 0; i < srcBase.points.length; i++) {
    assert.equal(webBase.points[i].per_logical_ler, srcBase.points[i].per_logical_ler);
    assert.equal(webBase.points[i].block_fails, srcBase.points[i].block_fails);
  }
}

const ptAt = (pts, p) => pts.find((pt) => Math.abs(pt.p - p) < 1e-6);
const c240 = webData.certified_codes.find((c) => c.code_id === 'w6_n240_k16_d14_LP22_C6xC10');
const c192 = webData.certified_codes.find((c) => c.code_id === 'w7_n192_k16_d13_2BGA_D4xC12');
const c210 = webData.certified_codes.find((c) => c.code_id === 'w8_n210_k42_d9_LP12_Z21rtimesZ2');
const gross = webData.baselines.find((b) => b.name === 'Bravyi2024_BB_144_12_12');
const surf121 = webData.baselines.find((b) => b.name === 'Surface_121_1_11');

// Zero observed errors at p <= 3% for [[240,16,14]]
for (const p of [0.005, 0.01, 0.02, 0.03]) {
  assert.equal(ptAt(c240.bposd_points, p).block_fails, 0, `Expected 0 errors at p=${p}`);
}

const ler240 = ptAt(c240.bposd_points, 0.05).per_logical_ler;
const ler192 = ptAt(c192.bposd_points, 0.05).per_logical_ler;
const ler210 = ptAt(c210.bposd_points, 0.05).per_logical_ler;
const lerGross = ptAt(gross.points, 0.05).per_logical_ler;
const lerSurf = ptAt(surf121.points, 0.05).per_logical_ler;

assert.equal(ptAt(c240.bposd_points, 0.05).block_fails, 10, 'Expected 10/10,000 block fails at p=5% for [[240,16,14]]');
assert.equal(ptAt(gross.points, 0.05).block_fails, 74, 'Expected 74/10,000 block fails at p=5% for IBM Gross');
assert.equal((74 / 10).toFixed(1), '7.4', 'Expected 7.4x raw block error ratio vs IBM Gross');
assert.equal((lerGross / ler240).toFixed(1), '9.9', 'Expected 9.9x per-logical ratio vs IBM Gross');
assert.equal((lerSurf / ler240).toFixed(1), '28.8', 'Expected 28.8x ratio vs Surface-121');
assert.equal((lerGross / ler192).toFixed(1), '4.3', 'Expected 4.3x ratio for [[192,16,13]] vs IBM Gross');
assert.ok(Math.abs(ler210 - 0.00110316) < 1e-8, 'Expected exact pL(5%) for [[210,42,9]]');

// Verify crown jewel q0 neighborhood exact match to DESIGN_SPEC.md
assert.deepEqual(c240.H_X_rows[0], [0, 32, 41, 120, 180, 217]);
assert.deepEqual(c240.H_Z_rows[0], [0, 82, 89, 120, 149, 158]);
const xInc0 = c240.H_X_rows.map((r, i) => (r.includes(0) ? i : -1)).filter((i) => i >= 0);
const zInc0 = c240.H_Z_rows.map((r, i) => (r.includes(0) ? i : -1)).filter((i) => i >= 0);
assert.deepEqual(xInc0, [0, 29, 38]);
assert.deepEqual(zInc0, [0, 60, 97]);

// 4. Literature corpus exact count, d >= 2 scope filter & spot parity
assert.equal(webData.literature.length, lit.codes.length);
assert.equal(lit.corpus_summary.omitted_trivial_d1_challenge_pareto_tuples, 14);
assert.equal(lit.corpus_summary.scope_filter.d_min, 2);
assert.equal(lit.corpus_summary.scope_filter.n_max, 300);
assert.equal(lit.corpus_summary.scope_filter.w_max, 8);
for (let i = 0; i < lit.codes.length; i++) {
  assert.equal(webData.literature[i].n, lit.codes[i].n);
  assert.equal(webData.literature[i].k, lit.codes[i].k);
  assert.equal(webData.literature[i].d, lit.codes[i].d);
  assert.equal(webData.literature[i].w, lit.codes[i].w);
  assert.equal(webData.literature[i].kd2_over_n, lit.codes[i].kd2_over_n);
  assert.ok(lit.codes[i].d >= 2 && lit.codes[i].n <= 300 && lit.codes[i].w <= 8, 'Baseline entry out of scope');
}

// 5. Hygiene check across src/ and index.html (zero local absolute paths, affiliation boilerplate, or timing fields)
const srcFiles = [
  path.join(webRoot, 'index.html'),
  path.join(webRoot, 'src/App.tsx'),
  path.join(webRoot, 'src/main.tsx'),
  path.join(webRoot, 'src/styles.css'),
  path.join(webRoot, 'src/engine/qldpc.ts'),
  path.join(webRoot, 'src/data/qldpcData.json'),
  ...fs
    .readdirSync(path.join(webRoot, 'src/components'))
    .map((f) => path.join(webRoot, 'src/components', f)),
];

const hygieneRe = new RegExp(
  ['\\/Us' + 'ers\\/', '\\/ho' + 'me\\/', 'Independent ' + 'Researcher', '@' + 'gmail\\.com'].join('|'),
  'i',
);
const retractedQldpcRe = /(?:25\.14|2\.192|4\.767|order 512)/i;
for (const fp of srcFiles) {
  const txt = fs.readFileSync(fp, 'utf8');
  assert.equal(hygieneRe.test(txt), false, `PII/path leak in ${fp}`);
  assert.equal(/milp_sec|bnb_sec|elapsed_sec|total_elapsed_sec/.test(txt), false, `Timing field leaked in ${fp}`);
  assert.equal(retractedQldpcRe.test(txt), false, `Retracted qLDPC metric/wording leaked in ${fp}`);
}

const litCompSrc = fs.readFileSync(path.join(webRoot, 'src/components/LiteratureComparison.tsx'), 'utf8');
for (const tok of ['2.099×', '1.692×', '4.41×', '4.409×', '3.085×', '1.930×', '3.410×', '294,000', '> 512']) {
  assert.ok(litCompSrc.includes(tok), `LiteratureComparison.tsx must report verified metric ${tok}`);
}

const indexHtml = fs.readFileSync(path.join(webRoot, 'index.html'), 'utf8');
const ldMatch = indexHtml.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/);
assert.ok(ldMatch, 'index.html must contain an application/ld+json block');
const ldJson = JSON.parse(ldMatch[1]);
const ldGraph = Array.isArray(ldJson['@graph']) ? ldJson['@graph'] : [ldJson];
const scholarlyNode = ldGraph.find((n) => n['@type'] === 'ScholarlyArticle' || (Array.isArray(n['@type']) && n['@type'].includes('ScholarlyArticle')));
const appNode = ldGraph.find((n) => n['@type'] === 'WebApplication' || (Array.isArray(n['@type']) && n['@type'].includes('WebApplication')));
assert.ok(scholarlyNode, 'index.html JSON-LD must include a ScholarlyArticle node');
assert.equal(
  scholarlyNode.license,
  'https://creativecommons.org/licenses/by/4.0/',
  'ScholarlyArticle.license must be CC BY 4.0 (matching live Zenodo record)',
);
assert.ok(appNode, 'index.html JSON-LD must include a WebApplication node');
assert.equal(
  appNode.license,
  'https://opensource.org/licenses/MIT',
  'WebApplication.license must remain MIT',
);

console.log(
  `DATA FIDELITY & GF(2) PASSED: 20/20 certified codes (${totalCheckedOrthogonalPairs.toLocaleString()} H_X·H_Z^T pairs = 0 mod 2, 20/20 witnesses verified) | Tier-1 arXiv: 4 undominated + 2 iso ties + 14 bench | Tier-2 full public: 0 solo + 1 non-iso tie + 3 iso ties + 16 bench | 26/26 BP-OSD curves (10/10k vs 74/10k = 7.4x block / 9.9x per-logical vs Gross) | 826 baselines & 21 citations | 20/20 byte-exact public certificates | JSON-LD CC BY 4.0 / MIT | 0 PII/timing leaks`,
);
