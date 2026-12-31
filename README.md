# Proven Quantum LDPC Error-Correcting Codes (`qLDPC`)

[![Live Explorer](https://img.shields.io/badge/Live_Explorer-qldpc--codes.pages.dev-16735B.svg)](https://qldpc-codes.pages.dev)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24727878.svg)](https://doi.org/10.5281/zenodo.24727878)
[![CI](https://github.com/ChimdinduDenalexOrakwue/qldpc-codes/actions/workflows/ci.yml/badge.svg)](https://github.com/ChimdinduDenalexOrakwue/qldpc-codes/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0003--9851--042X-A6CE39.svg)](https://orcid.org/0009-0003-9851-042X)

> **Try the Live Explorer:** [qldpc-codes.pages.dev](https://qldpc-codes.pages.dev). Inspect all 20 proven quantum LDPC codes and compare them with 826 public codes. You can also test noise curves and check every parity table in your browser (source in [`web/`](web/)).

## Why This Matters

Quantum bits (qubits) lose data fast from stray heat and noise. Quantum error-correcting codes fix this by spreading `k` safe logical qubits across `n` physical qubits. Each parity check touches at most `w` qubits (called **check weight**). Standard 2D surface codes guard only `k = 1` logical qubit per block. Quantum LDPC (`qLDPC`) codes pack `6` to `60` logical qubits into one compact block (`72 <= n <= 280`, `w in {6, 7, 8}`).

A code's **distance (`d`)** is the fewest single-qubit flips that can sneak past every check and corrupt stored data. A code with distance `d` can always fix up to `(d - 1) / 2` errors at once. Finding exact distance is hard. Many papers use random search instead, which can only guess an upper limit. A guess can never prove that no shorter hidden error exists.

This repo gives you **20 connected CSS quantum LDPC codes** whose exact distance (`d_X = d_Z = d`) is proven by **two separate math solvers**. Both SciPy HiGHS MILP (`0%` gap) and our standalone C++20 branch-and-bound prover check every code and agree `20 / 20`. We also add **v6.1 cyclic Floquet Clifford gates** (`112,102` certified non-commuting pairs) and **optical-link BP-OSD decoding** (`2.099×` geometric-mean error drop across `294,000` verified shots).

## Key Results at a Glance

- **Checked against 826 public codes (`n <= 300`, `w = 6–8`, `k >= 2`, `d >= 2`):**
  - **Tier 1 — Published & arXiv papers (`584` codes from `20` primary 2021–2026 papers):** **`4 / 20`** codes are strictly undominated (`w = 6` `[[126, 14, 8]]`, `[[160, 36, 6]]`, `[[252, 20, 10]]`, and `w = 7` `[[150, 33, 6]]`). Two more (`[[72, 6, 9]]`, `[[240, 16, 14]]`) tie paper codes with matching graphs. The other `14 / 20` act as exact-proven benchmarks.
  - **Tier 2 — Full public corpus (all `826` codes, adding `qecchallenge.com`):** **`0 / 20`** stand alone once late-2026 community entries join. One code (`w = 7` `[[150, 33, 6]]`) is a **non-isomorphic exact record tie**: it matches `@FarLab`'s parameters, yet graph checks prove it has a distinct check graph. Three codes (`[[72, 6, 9]]`, `[[160, 36, 6]]`, `[[240, 16, 14]]`) are exact graph ties, and `16 / 20` are exact benchmarks.
- **v6.1 Non-Commuting Floquet Clifford Gates (`112,102` Certified Pairs):** Cyclic measurement loops generate logical Clifford gates that static wiring cannot reach. Across **10/10** audited non-Abelian CSS codes and **4/4** `tier0` codes, our `v6.1` prover certifies **`112,102`** non-commuting Clifford pairs (up from `0` in `v6`), with symplectic orders exceeding the `512`-step search cap (`> 512`) on nine codes. It finds `1,637` distinct measurement generators (`1,612` exact weight-preserving + `25` non-weight-preserving `entangling_cz_cx` gates of weight `13–18`, depth-3–6 mixing, `0` fully weight-1 FT measurement gates) and lifts mean minimum detector overlap from **`18.86%` to `54.77%`**. Every gate passes exact symplectic, mod-4 phase, and $2^n$ state-vector controls (`<= 2.2e-15`).
- **Photonic-Link BP-OSD Decoding (`2.099×` Mean / `4.41×` Peak on `20,000` Shots):** Real modular chips connect flat tiles with noisier long-range optical links (`10×` noise ratio). Telling the X-only (`H_Z`) noiseless-syndrome `OSD-CS2` decoder which links cross optical tiles cuts logical error rates by **`2.099×`** geometric mean (`1.692×` hetero-only; `294,000` verified shots across 40 points) and **`4.41×`** peak (`4.409×` exact on `20,000` matched-seed shots for `[[126, 14, 8]]` at `p_loc = 0.0018`: `272/20,000` uniform vs. `62/20,000` H+Planar; `3/10` codes trail hetero-only).
- **4-Tile Planar Chiplet Routing (`v6_planar_crossing_partition.py`):** We tested a `2×2` chiplet grid across 10 audited CSS codes (`20,000` paired BP-OSD runs per method). Our crossing-bond router cuts non-planar links to **`218`**. That beats max-fair KL (`317`, `-31.2%`), fair KL (`365`, `-40.3%`), and Spectral (`427`, `-49.0%`). It also cuts planar wire crossings by **`40%`** (`2,169` vs. `3,635` max-fair KL). Pooled BP-OSD block error rate drops to **`3.47%`** vs. `4.30%` max-fair KL ($p = 1.7 \times 10^{-5}$) and `4.91%` Spectral ($p = 6.4 \times 10^{-13}$). Two exact `Sp(2, F_2)` 2-design witnesses (`D4xC18` and `C4wrC2`, order `6`) also pass closed-group checks.
- **Simulated Code-Capacity Noise (`5%` Depolarizing):** Under `5%` ideal-check noise (`10,000` runs/point, BP-OSD), our weight-6 `[[240, 16, 14]]` code logs **`10 / 10,000`** block errors vs. **`74 / 10,000`** for IBM's Gross code `[[144, 12, 12]]`. That is **`7.4×` fewer block errors** and **`9.9×` lower per-logical error rate** (`6.25e-05` vs. `6.19e-04`). Through `3%` noise, it has `0 / 10,000` observed failures.

![Exact-Distance-Certified Finite-Length CSS qLDPC Codes: 2026 Corpus and Code-Capacity Benchmarks](docs/figures/qldpc_pareto_hero.svg)

---

## Verify Locally

Build all three C++20 tools with zero warnings, run all 22 automated tests, and re-prove all 20 codes from scratch in about `5–7` seconds:

```bash
pip install -r requirements.txt
make clean && make all && make test && make verify-fast
```

More verification and benchmark commands:

```bash
# Full two-solver proof (HiGHS MILP + C++20 BnB + 3-colored graph tie check, all 20 codes, ~21–30 min):
make verify-all

# Standalone 3-colored Tanner-graph isomorphism check on all 4 record ties:
make verify-iso

# Run the standalone C++20 exact distance prover on any JSON certificate:
./src/exact_dist_bnb certificates/w6_n126_k14_d8_LP33_Z7rtimesZ3.json

# Run both HiGHS MILP and C++20 BnB on one code:
python3 verify_qldpc_certificates.py --workers 4 --code w6_n160_k36_d6

# Re-run all 26 code-capacity BP-OSD noise curves (10,000 shots/point):
python3 src/run_bposd_benchmarks.py 10000 8
```

### Python Package & CLI (`qldpc-dist-cert`)

The standalone two-solver distance certifier is packaged as **`qldpc-dist-cert`** (import `qldpc_cert`, CLI `qldpc-dist-cert`):

```bash
# Install locally from this repository:
pip install .

# Certify any CSS code (.json, .npz, or sparse .txt) from the CLI:
qldpc-dist-cert certificates/w6_n126_k14_d8_LP33_Z7rtimesZ3.json --threads 2 --cross-check-milp

# Or call directly from Python:
python3 -c "import qldpc_cert; print(qldpc_cert.__version__)"
```

---

## All 20 Proven Codes (`certificates/*.json`)

Every number below matches `certificates/*.json` and `results/certified_records_summary.json` verbatim. All 20 codes have connected check graphs, `d_X = d_Z = d`, and `20 / 20` exact match between HiGHS MILP (`1,278.43s`) and C++20 BnB (`5.02s` across all `1,304` cosets).

| Code ID | `w` | `[[n, k, d]]` | Girth `(X,Z)` | `k/n` | `kd^2/n` | Algebraic Family & Group | HiGHS MILP (orbits) | C++20 BnB | Tier 1 (Papers) | Tier 2 (All 826 incl. `qecchallenge`) |
|---|---:|---|---|---:|---:|---|---:|---:|---|---|
| `w6_n72_k6_d9_Coset2BGA_D4xC18` | 6 | `[[72, 6, 9]]` | `(6,6)` | 0.0833 | 6.75 | `2BGA_w6_42` over `D4xC18 / H4_11` | 7.22s (3+3/12) | 0.020s | **ISO-TIE** (`Khesin2026`) | **KNOWN EQUIV.** (`72-6-9.json`) |
| `w6_n126_k14_d8_LP33_Z7rtimesZ3` | 6 | `[[126, 14, 8]]` | `(6,6)` | 0.1111 | 7.11 | `LP33x11_w6_111_3` over `Z7x2Z3 / 1` | 11.03s (14+14/28) | 0.033s | **UNDOMINATED** | **BENCHMARK** (`120-24-8-b.json`) |
| `w6_n160_k36_d6_LP12_Z8rtimesZ4` | 6 | `[[160, 36, 6]]` | `(8,8)` | 0.2250 | 8.10 | `LP12x21_w6_22_22` over `Z8x5Z4 / 1` | 5.96s (12+10/72) | 0.050s | **UNDOMINATED** | **KNOWN EQUIV.** (`160-36-6.json`) |
| `w6_n196_k12_d14_LP22_C7xC7` | 6 | `[[196, 12, 14]]` | `(6,6)` | 0.0612 | 12.00 | `LP22x11_w6_21_3` over `C7xC7 / 1` | 171.34s (2+2/24) | 1.116s | **BENCHMARK** (`Lin2024` exact) | **BENCHMARK** (`192-12-14.json`) |
| `w6_n200_k44_d6_LP12_D4xC5` | 6 | `[[200, 44, 6]]` | `(8,8)` | 0.2200 | 7.92 | `LP12x21_w6_22_22` over `D4xC5 / 1` | 7.30s (10+12/88) | 0.078s | **BENCHMARK** (`Nourozi2026`) | **BENCHMARK** (`186-64-6.json`) |
| `w6_n240_k16_d14_LP22_C6xC10` | 6 | `[[240, 16, 14]]` | `(6,6)` | 0.0667 | 13.07 | `LP22x11_w6_12_3` over `C6xC10 / 1` | 238.46s (2+3/32) | 1.050s | **ISO-TIE** (`Lee2026BR`) | **KNOWN EQUIV.** (`240-16-14.json`) |
| `w6_n240_k52_d6_LP12_Z12rtimesZ4` | 6 | `[[240, 52, 6]]` | `(4,4)` | 0.2167 | 7.80 | `LP12x21_w6_22_22` over `Z12x7Z4 / 1` | 8.47s (10+10/104) | 0.084s | **BENCHMARK** (`Nourozi2026`) | **BENCHMARK** (`186-64-6.json`+) |
| `w6_n252_k20_d10_CosetLP22_Z21x2Z6` | 6 | `[[252, 20, 10]]` | `(6,6)` | 0.0794 | 7.94 | `LP22x11_w6_12_3` over `Z21x2Z6 / H2_2` | 168.10s (20+20/40) | 0.078s | **UNDOMINATED** | **BENCHMARK** (`196-28-10.json`+) |
| `w6_n280_k60_d6_LP12_Q8xC7` | 6 | `[[280, 60, 6]]` | `(6,6)` | 0.2143 | 7.71 | `LP12x21_w6_22_22` over `Q8xC7 / 1` | 8.75s (10+8/120) | 0.145s | **BENCHMARK** (`Nourozi2026`) | **BENCHMARK** (`186-64-6.json`+) |
| `w7_n150_k33_d6_LP12_S3xC5` | 7 | `[[150, 33, 6]]` | `(4,4)` | 0.2200 | 7.92 | `LP12x21_w7_32_22` over `S3xC5 / 1` | 4.34s (9+9/66) | 0.041s | **UNDOMINATED** | **DISTINCT TIE** (`150-33-6.json`, non-iso) |
| `w7_n192_k16_d13_2BGA_D4xC12` | 7 | `[[192, 16, 13]]` | `(6,6)` | 0.0833 | 14.08 | `2BGA_w7_43` over `D4xC12 / 1` | 78.30s (2+2/32) | 0.858s | **BENCHMARK** (`Lee2026BR`) | **BENCHMARK** (`Lee2026BR`) |
| `w7_n192_k22_d8_LP33_C4wrC2` | 7 | `[[192, 22, 8]]` | `(4,4)` | 0.1146 | 7.33 | `LP33x11_w7_111_4` over `C4wrC2 / 1` | 16.76s (16+20/44) | 0.070s | **BENCHMARK** (`Lee2026BR`) | **BENCHMARK** (`120-24-8-b.json`+) |
| `w7_n240_k20_d12_LP22_Z15rtimesZ4` | 7 | `[[240, 20, 12]]` | `(4,4)` | 0.0833 | 12.00 | `LP22x11_w7_21_4` over `Z15x2Z4 / 1` | 178.32s (9+11/40) | 0.262s | **BENCHMARK** (`Lee2026BR`) | **BENCHMARK** (`Lee2026BR`) |
| `w7_n240_k31_d8_LP23_S3xC5` | 7 | `[[240, 31, 8]]` | `(6,6)` | 0.1292 | 8.27 | `LP23x21_w7_111_32` over `S3xC5 / 1` | 18.70s (8+10/62) | 0.097s | **BENCHMARK** (`Lee2026BR`) | **BENCHMARK** (`Lee2026BR`+) |
| `w8_n160_k32_d8_LP12_Z16rtimesZ2` | 8 | `[[160, 32, 8]]` | `(4,4)` | 0.2000 | 12.80 | `LP12x21_w8_32_32` over `Z16x9Z2 / 1` | 12.65s (6+6/64) | 0.100s | **BENCHMARK** (`Okada2026PP`) | **BENCHMARK** (`136-38-8.json`) |
| `w8_n200_k40_d8_LP12_Q8xC5` | 8 | `[[200, 40, 8]]` | `(4,4)` | 0.2000 | 12.80 | `LP12x21_w8_32_32` over `Q8xC5 / 1` | 27.91s (6+6/80) | 0.112s | **BENCHMARK** (`Lee2026PP`) | **BENCHMARK** (`152-42-8.json`+) |
| `w8_n210_k42_d9_LP12_Z21rtimesZ2` | 8 | `[[210, 42, 9]]` | `(4,4)` | 0.2000 | 16.20 | `LP12x21_w8_32_32` over `Z21x8Z2 / 1` | 50.16s (7+8/84) | 0.222s | **BENCHMARK** (`Lee2026PP`) | **BENCHMARK** (`Lee2026PP`) |
| `w8_n240_k48_d9_LP12_Z24rtimesZ2` | 8 | `[[240, 48, 9]]` | `(4,4)` | 0.2000 | 16.20 | `LP12x21_w8_32_32` over `Z24x7Z2 / 1` | 72.21s (9+8/96) | 0.238s | **BENCHMARK** (`Okada2026PP`) | **BENCHMARK** (`Okada2026PP`) |
| `w8_n240_k50_d8_LP12_GL23` | 8 | `[[240, 50, 8]]` | `(4,4)` | 0.2083 | 13.33 | `LP12x21_w8_32_32` over `GL2_3 / 1` | 86.20s (27+26/100) | 0.147s | **BENCHMARK** (`Okada2026PP`) | **BENCHMARK** (`Okada2026PP`) |
| `w8_n270_k58_d9_LP12_Z9rtimesZ6` | 8 | `[[270, 58, 9]]` | `(4,4)` | 0.2148 | 17.40 | `LP12x21_w8_32_32` over `Z9x4Z6 / 1` | 106.26s (15+13/116) | 0.217s | **BENCHMARK** (`Okada2026PP`) | **BENCHMARK** (`Okada2026PP`) |

---

## Limits & Honest Scope

- **Two-tier public check:** Against `20` published papers (`584` codes), `4 / 20` of our codes are strictly undominated and `2 / 20` tie paper codes. Adding `qecchallenge.com` (`826` codes total) leaves `0 / 20` solo, `1 / 20` non-isomorphic record tie (`w = 7 [[150, 33, 6]]`), `3 / 20` graph ties, and `16 / 20` exact benchmarks.
- **Two solvers vs. peer review:** Two separate solvers agree `20 / 20` on every exact distance. Software checks catch bugs well, yet they do not replace peer review.
- **Code-capacity vs. full circuit noise:** Our BP-OSD error curves test code-capacity and X-only (`H_Z`) noiseless-syndrome optical-link noise (`OSD-CS2`). Full gate-level hardware noise depends on the target chip.
- **2-layer chip wiring:** Greedy 2-layer packing fits `95.5%–97.4%` of edges for our sparse weight-6 `LP12` codes (vs. `90.9%` for IBM Gross). None hits `100%` under greedy layout, so full 2-layer wiring needs custom routing or optical links.
- **4-tile routing limits and 2-tile `[KILL]`:** On 2 tiles, opposite-corner crossings vanish. The router gives no gain over matched KL (`308` vs. `308` links, $p = 1.0$, `[KILL]`). On 4 tiles, algebraic `cut_rank` is higher (`1,947` vs. `1,797` Spectral and `1,878` max-fair KL). Per-code $p < 0.05$ holds on `3 / 10` codes vs. max-fair KL (`0 / 10` worse).

---

## Technical Details & Full Tables

<details>
<summary>How the exact distance solvers, non-Abelian lifts, and 826-code audit work</summary>

### 1. Why Random Guesses Are Not Proofs
Across `584` codes from `20` primary 2021–2026 papers, **`140 / 584` (`24.0%`)** started with heuristic upper bounds (`QDistRnd`/`DistRandCSS`) only. Even after adding `62` exact backfills and `242` community record codes (`826` total), **`78 / 826` (`9.4%`)** remain unproven.

- **SciPy HiGHS MILP (`src/milp_certifier.py`):** Minimizes `sum_j v_j` over binary vectors `v` with `H_Z v = 2 y` and `<l, v> = 2 z + 1` (`mip_rel_gap = 0.0`, `398 / 1,304` orbit reps in `1,278.43s`).
- **Standalone C++20 Branch-and-Bound (`src/exact_dist_bnb.cpp`):** Has zero external libraries and checks all `1,304 / 1,304` X/Z cosets directly in **`5.02s`** (`255×` faster than HiGHS, `20 / 20` exact match).

### 2. Why Non-Abelian Groups Break the Weight-6 Rate Ceiling
Our search builds `1,274` exact commuting left/right group actions (`194` regular + `1,080` non-normal coset actions `G/H`). For the high-rate `LP(1x2, 2x1)` layout (`k/n >= 20%`), Abelian group rings cap at `d <= 4` due to weight-4 syzygies. Non-Abelian lifts dodge that cap down to check weight `w = 6`, producing `[[160, 36, 6]]` through `[[280, 60, 6]]`, `w = 7 [[150, 33, 6]]` over `S_3 × C_5`, and `w = 6 [[252, 20, 10]]`.

### 3. Exact 826-Code Corpus Breakdown (`results/literature_baseline.json`, v3.0)

| Weight `w` | Papers (`20`) | Paper Heur. UB | `qecchallenge.com` Added | Combined Total | Exact-Proven Now | Still Heur. UB |
|---:|---:|---:|---:|---:|---:|---:|
| 6 | 145 | 37 (25.5%) | 115 | 260 | 243 | 17 (6.5%) |
| 7 | 169 | 25 (14.8%) | 23 | 192 | 181 | 11 (5.7%) |
| 8 | 270 | 78 (28.9%) | 104 | 374 | 324 | 50 (13.4%) |
| **Total** | **584** | **140 (24.0%)** | **242** | **826** | **748** | **78 (9.4%)** |

</details>

<details>
<summary>Repository file map</summary>

```text
qldpc-codes/
├── LICENSE                            # MIT License
├── Makefile                           # Zero-warning C++20 build, test, verify-all, verify-fast, and verify-iso
├── pyproject.toml                     # Python packaging for `qldpc-dist-cert` (import `qldpc_cert`)
├── README.md                          # Documentation & benchmark reference
├── qldpc_cert/                        # Installable Python package & CLI wrapping exact_dist_bnb + HiGHS MILP
├── requirements.txt                   # Python dependencies (numpy, scipy, pytest, networkx)
├── verify_qldpc_certificates.py       # Standalone verifier (GF(2) checks + Tanner isomorphism + HiGHS MILP + BnB)
├── v6_planar_crossing_partition.py    # 4-tile planar chiplet router + exact Sp(2, F_2) 2-design audit
├── .github/workflows/ci.yml           # Cross-platform CI (Ubuntu & macOS)
├── docs/figures/qldpc_pareto_hero.svg # 2-panel hero figure
├── src/                               # C++20 search/prover/BP-OSD + Python MILP/graph tools
├── certificates/                      # 20 self-contained machine-certifiable JSON certificates
├── results/                           # Verified 826-entry corpus, tie matrices, and BP-OSD curves
├── tests/                             # Automated pytest suites
└── web/                               # Interactive React/Vite Explorer at https://qldpc-codes.pages.dev
```

</details>

---

## Citation & License

> Chimdindu Denalex Orakwue (2026). *Exact-Distance-Certified Finite-Length Quantum LDPC Codes: Two-Solver Verification and Non-Abelian High-Rate Lifted Products*. Zenodo. https://doi.org/10.5281/zenodo.24727878

- **Preprint (Concept DOI):** [`https://doi.org/10.5281/zenodo.24727878`](https://doi.org/10.5281/zenodo.24727878).
- **Author ORCID:** [`0009-0003-9851-042X`](https://orcid.org/0009-0003-9851-042X).
- **License:** [MIT License](LICENSE).
