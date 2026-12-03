# Proven Quantum LDPC Error-Correcting Codes (`qLDPC`)

[![Live Explorer](https://img.shields.io/badge/Live_Explorer-qldpc--codes.pages.dev-16735B.svg)](https://qldpc-codes.pages.dev)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24727878.svg)](https://doi.org/10.5281/zenodo.24727878)
[![CI](https://github.com/ChimdinduDenalexOrakwue/qldpc-codes/actions/workflows/ci.yml/badge.svg)](https://github.com/ChimdinduDenalexOrakwue/qldpc-codes/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0003--9851--042X-A6CE39.svg)](https://orcid.org/0009-0003-9851-042X)

> **Try the Live Explorer:** [qldpc-codes.pages.dev](https://qldpc-codes.pages.dev). Inspect all 20 proven quantum LDPC codes and compare them with 826 public codes. You can also test simulated noise curves and check every parity table in your browser (source in [`web/`](web/)).

## Why This Matters

Quantum bits (qubits) lose data fast from stray heat and noise. Quantum error-correcting codes fix this by spreading `k` safe logical qubits across `n` physical qubits. Each parity check touches at most `w` qubits (called **check weight**). Standard 2D surface codes guard only `k = 1` logical qubit per block. Quantum LDPC (`qLDPC`) codes pack `6` to `60` logical qubits into a compact block (`72 <= n <= 280`, `w in {6, 7, 8}`).

A code's **distance (`d`)** is the fewest single-qubit flips that can sneak past every check and corrupt stored data. A code with distance `d` can always fix up to `(d - 1) / 2` errors at once. Finding exact distance is hard. Many papers use random search instead, which can only guess an upper limit. A guess can never prove that no shorter hidden error exists.

This repo gives you **20 connected CSS quantum LDPC codes** whose exact distance (`d_X = d_Z = d`) is proven by **two separate math solvers**. Both SciPy HiGHS MILP (`0%` gap) and our standalone C++20 branch-and-bound prover check every code and agree `20 / 20`. We never report a heuristic guess as an exact distance.

## Key Results at a Glance

- **Checked against 826 public codes (`n <= 300`, `w = 6–8`, `k >= 2`, `d >= 2`):**
  - **Tier 1 — Published & arXiv papers (`584` codes from `20` primary 2021–2026 papers):** **`4 / 20`** codes are strictly undominated (`w = 6` `[[126, 14, 8]]`, `[[160, 36, 6]]`, `[[252, 20, 10]]`, and `w = 7` `[[150, 33, 6]]`). Two more (`[[72, 6, 9]]`, `[[240, 16, 14]]`) tie paper codes with matching graphs. The other `14 / 20` act as exact-proven benchmarks.
  - **Tier 2 — Full public corpus (all `826` codes, adding `qecchallenge.com`):** **`0 / 20`** stand alone once late-2026 community entries join. One code (`w = 7` `[[150, 33, 6]]`) is a **non-isomorphic exact frontier tie**: it matches `@FarLab`'s parameters, yet graph checks prove it has a distinct check graph. Three codes (`[[72, 6, 9]]`, `[[160, 36, 6]]`, `[[240, 16, 14]]`) are exact graph ties, and `16 / 20` are exact benchmarks.
- **Simulated noise test (code-capacity only):**
  - Under `5%` **code-capacity** simulated noise (`10,000` runs per point, BP-OSD decoding), our weight-6 `[[240, 16, 14]]` code logs **`10 / 10,000`** block errors vs. **`74 / 10,000`** for IBM's Gross code `[[144, 12, 12]]`. That is **`7.4×` fewer block errors** and **`9.9×` lower per-logical error rate** (`6.25e-05` vs. `6.19e-04`), and `28.8×` lower than Surface-121 (`1.80e-03`).
  - Through `3%` noise, `[[240, 16, 14]]` has `0 / 10,000` observed failures (95% upper bound `< 3.0 × 10^-4`). All noise tests here use ideal checks (code-capacity noise), not full circuit-level hardware noise.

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

# Standalone 3-colored Tanner-graph isomorphism check on all 4 frontier ties:
make verify-iso

# Run the standalone C++20 exact distance prover on any JSON certificate:
./src/exact_dist_bnb certificates/w6_n126_k14_d8_LP33_Z7rtimesZ3.json

# Run both HiGHS MILP and C++20 BnB on one code:
python3 verify_qldpc_certificates.py --workers 4 --code w6_n160_k36_d6

# Note: passing BOTH --skip-milp and --skip-bnb exits non-zero (code 2).
# Missing the compiled C++20 binary when BnB is requested exits non-zero (code 1).

# Re-run all 26 code-capacity BP-OSD noise curves (10,000 shots/point):
python3 src/run_bposd_benchmarks.py 10000 8
```

---

## All 20 Proven Codes (`certificates/*.json`)

Every number below matches `certificates/*.json` and `results/certified_records_summary.json` verbatim. All 20 codes have connected check graphs, `d_X = d_Z = d`, and `20 / 20` exact agreement between HiGHS MILP (`1,278.43s` total) and C++20 BnB (`5.02s` total across all `1,304` cosets).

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

- **Two-tier public check:** Against `20` published and arXiv papers (`584` codes), `4 / 20` of our codes are strictly undominated and `2 / 20` tie paper codes. Adding the full `qecchallenge.com` community board (`826` codes total) leaves `0 / 20` strictly solo, `1 / 20` non-isomorphic frontier tie (`w = 7 [[150, 33, 6]]`), `3 / 20` isomorphic ties, and `16 / 20` exact benchmarks.
- **Two solvers vs. peer review:** Two separate solver programs agree `20 / 20` on every exact distance. Software cross-checks catch bugs well, yet they do not replace external peer review.
- **Code-capacity vs. hardware noise:** Our BP-OSD error curves test single-round code-capacity noise with ideal checks. Full circuit-level gate noise, hook errors, and chip routing depend on the target quantum hardware.
- **2-layer chip routing:** Greedy 2-layer planar packing packs `95.5%–97.4%` of edges for our sparse weight-6 `LP12` codes (vs. `90.9%` for IBM Gross). None reaches `100%` under that greedy pass, so exact 2-layer wiring needs a custom layout or non-local links.

---

## Technical Details & Full Tables

<details>
<summary>How the exact distance solvers, non-Abelian group lifts, and 826-code audit work</summary>

### 1. Why Random Guesses Are Not Proofs
Across `584` codes from `20` primary 2021–2026 papers (`22,546+` surveyed codes), **`140 / 584` (`24.0%`)** started with heuristic upper bounds (`QDistRnd`/`DistRandCSS`) only, including `78 / 270` (`28.9%`) at weight `8` (`78 / 264 = 29.5%` before adding six exact Okada–Kasai codes). Even after adding `62` exact backfills and `242` community frontier codes (`826` total), **`78 / 826` (`9.4%`)** remain unproven—including `50 / 374` (`13.4%`) at weight `8`.

- **SciPy HiGHS MILP (`src/milp_certifier.py`):** Minimizes `sum_j v_j` over binary vectors `v` with `H_Z v = 2 y` and `<l, v> = 2 z + 1`. It uses order-1 parity cuts, root branching, and matrix-verified symmetry orbits (`mip_rel_gap = 0.0`, `398 / 1,304` orbit reps in `1,278.43s`).
- **Standalone C++20 Branch-and-Bound (`src/exact_dist_bnb.cpp`):** Has zero external libraries and reads certificate JSON directly (`./src/exact_dist_bnb certificates/<id>.json`). It checks all `1,304 / 1,304` X/Z cosets with zero symmetry tricks in **`5.02s`** total (`255×` faster than HiGHS, `20 / 20` exact match).

### 2. Why Non-Abelian Groups Break the Weight-6 Rate Ceiling
Our search builds `1,274` exact commuting left/right permutation actions (`194` regular group actions + `1,080` non-normal coset actions `G/H`). For the high-rate `LP(1x2, 2x1)` layout (`n = 5m`, rate `k/n >= 20%`), any Abelian group ring caps out at distance `d <= 4` because commuting blocks create weight-4 syzygies. Non-Abelian lifts dodge that cap down to check weight `w = 6`, producing `[[160, 36, 6]]` through `[[280, 60, 6]]` (girths `(8,8)`, `(8,8)`, `(4,4)`, `(6,6)`), plus the distinct frontier tie `w = 7 [[150, 33, 6]]` over `S_3 × C_5` and the coset code `w = 6 [[252, 20, 10]]`.

### 3. Exact 826-Code Corpus Breakdown (`results/literature_baseline.json`, v3.0)

Exact scope filter: `n <= 300`, `w in {6, 7, 8}`, `k >= 2`, `d >= 2`. We omit `14` trivial `d = 1` tuples in `unitaryfoundation/qldpc-challenge` (`7` at `w = 6`, `3` at `w = 7`, `4` at `w = 8`) so all `242` community frontier additions and `62` exact backfills reproduce cleanly from commit `719d99facf6f`.

| Weight `w` | Papers (`20`) | Paper Heur. UB (orig.) | `qecchallenge.com` Added | Combined Total | Exact-Proven Now | Still Heur. UB |
|---:|---:|---:|---:|---:|---:|---:|
| 6 | 145 | 37 (25.5%) | 115 | 260 | 243 | 17 (6.5%) |
| 7 | 169 | 25 (14.8%) | 23 | 192 | 181 | 11 (5.7%) |
| 8 | 270 | 78 (28.9%) | 104 | 374 | 324 | 50 (13.4%) |
| **Total** | **584** | **140 (24.0%)** | **242** | **826** | **748** | **78 (9.4%)** |

</details>

<details>
<summary>Full code-capacity BP-OSD noise table (20 proven codes + 6 baselines)</summary>

All 26 codes were tested under identical single-round **code-capacity** depolarizing noise (`src/bposd_bench.cpp`: Normalized Min-Sum BP with `alpha = 0.625`, `50` steps + `OSD-CS2` with `lambda = 40`, `10,000` runs/point across `14` noise points `p in [0.005, 0.22]`). We report raw block failure rates `P_block(p)` and per-logical rates `p_L(p) = 1 - (1 - P_block(p))^{1/k}`. For `0 / 10,000` failures, the one-sided 95% upper bound on `P_block` is `3.00e-04`.

| Code / Baseline | `w` | `[[n, k, d]]` | `p_0` (per-logical) | `P_block(2%)` | `p_L(2%)` | `P_block(5%)` (fails/10k) | `p_L(5%)` |
|---|---:|---|---:|---:|---:|---:|---:|
| `Bravyi2024_BB_72_12_6` | 6 | `[[72, 12, 6]]` | 15.88% | 0.0048 | 4.01e-04 | 0.0897 (897) | 7.80e-03 |
| `Bravyi2024_BB_144_12_12` | 6 | `[[144, 12, 12]]` | 16.49% | 0.0009 | 7.50e-05 | 0.0074 (74) | 6.19e-04 |
| `Surface_25_1_5` | 4 | `[[25, 1, 5]]` | 9.76% | 0.0013 | 1.30e-03 | 0.0154 (154) | 1.54e-02 |
| `Surface_49_1_7` | 4 | `[[49, 1, 7]]` | 11.03% | 0.0002 | 2.00e-04 | 0.0073 (73) | 7.30e-03 |
| `Surface_81_1_9` | 4 | `[[81, 1, 9]]` | 11.67% | 0.0000 | 0.00e+00 | 0.0040 (40) | 4.00e-03 |
| `Surface_121_1_11` | 4 | `[[121, 1, 11]]` | 12.06% | 0.0000 | 0.00e+00 | 0.0018 (18) | 1.80e-03 |
| `w6_n72_k6_d9_Coset2BGA_D4xC18` | 6 | `[[72, 6, 9]]` | 14.49% | 0.0006 | 1.00e-04 | 0.0205 (205) | 3.45e-03 |
| `w6_n126_k14_d8_LP33_Z7rtimesZ3` | 6 | `[[126, 14, 8]]` | 16.74% | 0.0022 | 1.57e-04 | 0.0267 (267) | 1.93e-03 |
| `w6_n160_k36_d6_LP12_Z8rtimesZ4` | 6 | `[[160, 36, 6]]` | 19.04% | 0.0156 | 4.37e-04 | 0.2235 (2235) | 7.00e-03 |
| `w6_n196_k12_d14_LP22_C7xC7` | 6 | `[[196, 12, 14]]` | 16.34% | 0.0000 | 0.00e+00 | 0.0014 (14) | 1.17e-04 |
| `w6_n200_k44_d6_LP12_D4xC5` | 6 | `[[200, 44, 6]]` | 19.01% | 0.0165 | 3.78e-04 | 0.2328 (2328) | 6.00e-03 |
| `w6_n240_k16_d14_LP22_C6xC10` | 6 | `[[240, 16, 14]]` | 17.08% | 0.0000 | 0.00e+00 | 0.0010 (10) | 6.25e-05 |
| `w6_n240_k52_d6_LP12_Z12rtimesZ4` | 6 | `[[240, 52, 6]]` | 17.05% | 0.0214 | 4.16e-04 | 0.2938 (2938) | 6.67e-03 |
| `w6_n252_k20_d10_CosetLP22_Z21x2Z6` | 6 | `[[252, 20, 10]]` | 17.32% | 0.0001 | 5.00e-06 | 0.0036 (36) | 1.80e-04 |
| `w6_n280_k60_d6_LP12_Q8xC7` | 6 | `[[280, 60, 6]]` | 17.18% | 0.0186 | 3.13e-04 | 0.2848 (2848) | 5.57e-03 |
| `w7_n150_k33_d6_LP12_S3xC5` | 7 | `[[150, 33, 6]]` | 18.39% | 0.0109 | 3.32e-04 | 0.1811 (1811) | 6.04e-03 |
| `w7_n192_k16_d13_2BGA_D4xC12` | 7 | `[[192, 16, 13]]` | 16.65% | 0.0000 | 0.00e+00 | 0.0023 (23) | 1.44e-04 |
| `w7_n192_k22_d8_LP33_C4wrC2` | 7 | `[[192, 22, 8]]` | 17.28% | 0.0003 | 1.36e-05 | 0.0193 (193) | 8.85e-04 |
| `w7_n240_k20_d12_LP22_Z15rtimesZ4` | 7 | `[[240, 20, 12]]` | 17.23% | 0.0000 | 0.00e+00 | 0.0017 (17) | 8.51e-05 |
| `w7_n240_k31_d8_LP23_S3xC5` | 7 | `[[240, 31, 8]]` | 17.06% | 0.0008 | 2.58e-05 | 0.0548 (548) | 1.82e-03 |
| `w8_n160_k32_d8_LP12_Z16rtimesZ2` | 8 | `[[160, 32, 8]]` | 19.43% | 0.0009 | 2.81e-05 | 0.0600 (600) | 1.93e-03 |
| `w8_n200_k40_d8_LP12_Q8xC5` | 8 | `[[200, 40, 8]]` | 19.30% | 0.0012 | 3.00e-05 | 0.0579 (579) | 1.49e-03 |
| `w8_n210_k42_d9_LP12_Z21rtimesZ2` | 8 | `[[210, 42, 9]]` | 19.06% | 0.0001 | 2.38e-06 | 0.0453 (453) | 1.10e-03 |
| `w8_n240_k48_d9_LP12_Z24rtimesZ2` | 8 | `[[240, 48, 9]]` | 19.26% | 0.0005 | 1.04e-05 | 0.0456 (456) | 9.72e-04 |
| `w8_n240_k50_d8_LP12_GL23` | 8 | `[[240, 50, 8]]` | 19.32% | 0.0026 | 5.21e-05 | 0.1004 (1004) | 2.11e-03 |
| `w8_n270_k58_d9_LP12_Z9rtimesZ6` | 8 | `[[270, 58, 9]]` | 17.29% | 0.0002 | 3.45e-06 | 0.0579 (579) | 1.03e-03 |

</details>

<details>
<summary>Hardware wiring & Tanner-graph metrics (20 codes, <code>src/hardware_analysis.py</code>)</summary>

All 20 codes have connected Tanner graphs (`num_components == 1`) and pass the Euler bipartite thickness-2 bound (`euler_thickness_lower_bound == 2`). The rightmost column lists greedy 2-layer planar edge coverage from `networkx.check_planarity`.

| Code ID | `w` | `[[n, k, d]]` | Check Weight `(min/mean/max)` | Qubit Deg `(min/mean/max)` | Girth `(X, Z)` | 4-Cycles `(X, Z, comb)` | Euler Thick LB | 2-Layer Planar Cov |
|---|---:|---|---|---|---|---|---:|---:|
| `w6_n72_k6_d9_Coset2BGA_D4xC18` | 6 | `[[72, 6, 9]]` | `6/6.00/6` | `6/6.00/6` | `(6, 6)` | `(0, 0, 288)` | 2 | 88.7% |
| `w6_n126_k14_d8_LP33_Z7rtimesZ3` | 6 | `[[126, 14, 8]]` | `6/6.00/6` | `6/6.00/6` | `(6, 6)` | `(0, 0, 567)` | 2 | 87.6% |
| `w6_n160_k36_d6_LP12_Z8rtimesZ4` | 6 | `[[160, 36, 6]]` | `6/6.00/6` | `4/4.80/8` | `(8, 8)` | `(0, 0, 512)` | 2 | 96.9% |
| `w6_n196_k12_d14_LP22_C7xC7` | 6 | `[[196, 12, 14]]` | `6/6.00/6` | `6/6.00/6` | `(6, 6)` | `(0, 0, 882)` | 2 | 88.4% |
| `w6_n200_k44_d6_LP12_D4xC5` | 6 | `[[200, 44, 6]]` | `6/6.00/6` | `4/4.80/8` | `(8, 8)` | `(0, 0, 640)` | 2 | 97.1% |
| `w6_n240_k16_d14_LP22_C6xC10` | 6 | `[[240, 16, 14]]` | `6/6.00/6` | `6/6.00/6` | `(6, 6)` | `(0, 0, 1080)` | 2 | 86.2% |
| `w6_n240_k52_d6_LP12_Z12rtimesZ4` | 6 | `[[240, 52, 6]]` | `6/6.00/6` | `4/4.80/8` | `(4, 4)` | `(24, 24, 912)` | 2 | 97.4% |
| `w6_n252_k20_d10_CosetLP22_Z21x2Z6` | 6 | `[[252, 20, 10]]` | `6/6.00/6` | `6/6.00/6` | `(6, 6)` | `(0, 0, 1134)` | 2 | 89.5% |
| `w6_n280_k60_d6_LP12_Q8xC7` | 6 | `[[280, 60, 6]]` | `6/6.00/6` | `4/4.80/8` | `(6, 6)` | `(0, 0, 896)` | 2 | 95.5% |
| `w7_n150_k33_d6_LP12_S3xC5` | 7 | `[[150, 33, 6]]` | `6/6.75/7` | `4/5.40/9` | `(4, 4)` | `(50, 35, 765)` | 2 | 90.6% |
| `w7_n192_k16_d13_2BGA_D4xC12` | 7 | `[[192, 16, 13]]` | `7/7.00/7` | `7/7.00/7` | `(6, 6)` | `(0, 0, 1152)` | 2 | 77.3% |
| `w7_n192_k22_d8_LP33_C4wrC2` | 7 | `[[192, 22, 8]]` | `7/7.00/7` | `7/7.00/7` | `(4, 4)` | `(48, 48, 1248)` | 2 | 79.5% |
| `w7_n240_k20_d12_LP22_Z15rtimesZ4` | 7 | `[[240, 20, 12]]` | `7/7.00/7` | `7/7.00/7` | `(4, 4)` | `(24, 24, 1584)` | 2 | 77.5% |
| `w7_n240_k31_d8_LP23_S3xC5` | 7 | `[[240, 31, 8]]` | `5/6.14/7` | `4/5.38/8` | `(6, 6)` | `(0, 0, 900)` | 2 | 91.5% |
| `w8_n160_k32_d8_LP12_Z16rtimesZ2` | 8 | `[[160, 32, 8]]` | `7/7.50/8` | `4/6.00/10` | `(4, 4)` | `(48, 64, 1040)` | 2 | 85.1% |
| `w8_n200_k40_d8_LP12_Q8xC5` | 8 | `[[200, 40, 8]]` | `7/7.50/8` | `4/6.00/10` | `(4, 4)` | `(20, 20, 1120)` | 2 | 83.9% |
| `w8_n210_k42_d9_LP12_Z21rtimesZ2` | 8 | `[[210, 42, 9]]` | `7/7.50/8` | `4/6.00/10` | `(4, 4)` | `(14, 14, 1134)` | 2 | 83.2% |
| `w8_n240_k48_d9_LP12_Z24rtimesZ2` | 8 | `[[240, 48, 9]]` | `7/7.50/8` | `4/6.00/10` | `(4, 4)` | `(48, 48, 1488)` | 2 | 84.6% |
| `w8_n240_k50_d8_LP12_GL23` | 8 | `[[240, 50, 8]]` | `7/7.50/8` | `4/6.00/10` | `(4, 4)` | `(152, 128, 1608)` | 2 | 84.9% |
| `w8_n270_k58_d9_LP12_Z9rtimesZ6` | 8 | `[[270, 58, 9]]` | `7/7.50/8` | `4/6.00/10` | `(4, 4)` | `(18, 18, 1458)` | 2 | 82.0% |

</details>

<details>
<summary>All 20 primary 2021–2026 baseline papers + Unitary Foundation qLDPC Challenge</summary>

1. **Panteleev2021**: P. Panteleev & G. Kalachev, *Degenerate Quantum LDPC Codes With Good Finite Length Performance*, Quantum 5, 585 (2021), arXiv:1904.02703, DOI: `10.22331/q-2021-11-22-585`.
2. **Lin2024**: H.-K. Lin & L. P. Pryadko, *Quantum two-block group algebra codes*, Phys. Rev. A 109, 022407 (2024), arXiv:2306.16400, DOI: `10.1103/PhysRevA.109.022407` (+ `QEC-pages/2BGA-codes`; 57 entries later exact-certified in `UnitaryQLDPC2026`, including `w = 6 [[192, 12, 14]]`).
3. **Bravyi2024**: S. Bravyi et al., *High-threshold and low-overhead fault-tolerant quantum memory*, Nature 627, 778–782 (2024), arXiv:2308.07915, DOI: `10.1038/s41586-024-07107-7`.
4. **Voss2025**: L. Voss et al., *Multivariate Bicycle Codes*, Phys. Rev. A 111, L060401 (2025), arXiv:2406.19151, DOI: `10.1103/PhysRevA.111.L060401`.
5. **Eberhardt2024**: J. N. Eberhardt & V. Steffan, *Logical Operators and Fold-Transversal Gates of Bivariate Bicycle Codes*, arXiv:2407.03973 (2024).
6. **Wang2025**: M. Wang & F. Mueller, *Coprime Bivariate Bicycle Codes and Their Layouts on Cold Atoms*, Quantum (2025), arXiv:2408.10001.
7. **Liang2025**: Z. Liang et al., *Generalized Toric Codes on Twisted Tori for Quantum Error Correction*, PRX Quantum (2025), arXiv:2503.03827.
8. **Symons2025**: Symons et al., *Sequences of Bivariate Bicycle Codes from Covering Graphs*, arXiv:2511.13560 (2025).
9. **Khesin2026**: A. B. Khesin & J. Z. Lu, *Mirror codes: High-threshold quantum LDPC codes beyond the CSS regime*, arXiv:2603.05496 (2026).
10. **Galimova2026**: Galimova, *Independent Trivariate Bicycle Codes*, arXiv:2603.17703 (2026).
11. **CruzBenito2026**: Cruz-Benito et al., *Evolutionary Discovery of Bivariate Bicycle Codes with LLM-Guided Search*, arXiv:2606.02418 (2026).
12. **Aydin2026**: A. Aydin, I. Tamo & A. Barg, *Breaking the bicycle frame: Coset-based quantum LDPC codes*, arXiv:2606.17268 (2026).
13. **Okada2026PP**: K. Okada & K. Kasai, *Pair-Partition Constructions for CPM-Based Quantum LDPC Codes*, arXiv:2607.14091 (2026).
14. **Hirasaki2026**: Y. Hirasaki & J. Y. Lee, *Lifting Lifted Product Codes*, arXiv:2607.28621 (2026).
15. **Lu2026w8**: L. Lu, R. Yang & G. Guo, *Quantum bivariate bicycle codes with weight-8 checks surpassing the BB benchmark*, arXiv:2609.06572 (2026).
16. **Lee2026PP**: J. Y. Lee, K. Okada, N. Maskara, K. Kasai & H. Zhou, *Design Principles for Ultra-High-Rate Quantum Codes*, arXiv:2609.30069 (2026).
17. **LiftedSurgery2026**: Tushar Pandey, *Lifted surgery for non-Abelian two-block group-algebra codes*, arXiv:2610.05307 (2026).
18. **Rajpurohit2026**: R. P. Rajpurohit, V. Lalitha & S. S. Garani, *Coset Lifted Product Codes: Constructing Quantum LDPC Codes from Non-Normal Subgroup Actions*, arXiv:2610.12782 (2026).
19. **Lee2026BR**: G. Lee, *Bicycle Race: small two-block codes on the Pareto frontier*, arXiv:2610.13880 (2026).
20. **Nourozi2026**: V. Nourozi, R. Smarandache & D. G. M. Mitchell, *High-Girth QLDPC Codes from Circulant and Affine Permutation Matrices*, arXiv:2610.19451 (2026).
21. **UnitaryQLDPC2026**: Unitary Foundation QEC Challenge (`unitaryfoundation/qldpc-challenge` @ `719d99facf6f` / `qecchallenge.com`, Dec 2026; `4,158` public codes surveyed, `242` exact frontier additions and `62` exact backfills).

Related work outside the `w in {6, 7, 8}` CSS table scope: **Mitten2026** (A. Bhardwaj et al., arXiv:2607.28795, weight-9 `LP12`) and **QEDist2026** (J. Y. Lee, arXiv:2611.21709).

</details>

<details>
<summary>Repository file map</summary>

```text
qldpc-codes/
├── LICENSE                            # MIT License
├── Makefile                           # Zero-warning C++20 build, test, verify-all, verify-fast, and verify-iso targets
├── README.md                          # Documentation & two-tier 2026 benchmark reference
├── requirements.txt                   # Python dependencies (numpy, scipy, pytest, networkx)
├── verify_qldpc_certificates.py       # Standalone verifier (GF(2) checks + colored Tanner isomorphism + HiGHS MILP + C++20 BnB)
├── .github/workflows/ci.yml           # Cross-platform CI (Ubuntu & macOS: C++20 build, pytest, BnB 20/20, HiGHS MILP spot-check, web)
├── docs/figures/
│   └── qldpc_pareto_hero.svg          # 2-panel hero figure: 2026 corpus (826 baselines vs. 20 certified) & code-capacity BP-OSD curves
├── src/
│   ├── group_actions.py               # Exact commuting left/right permutation action generator (1,274 regular & coset actions)
│   ├── qldpc_search.cpp               # High-throughput 16-core C++20 lifted-product & 2BGA search engine
│   ├── exact_dist_bnb.cpp             # Standalone C++20 exact branch-and-bound prover (direct JSON + sparse text, strict parser)
│   ├── milp_certifier.py              # Exact SciPy HiGHS MILP certifier (order-1 cuts + Level-1/2 root branching + verified Aut orbits)
│   ├── hardware_analysis.py           # Exact Tanner-graph weights, degrees, girth, 4-cycles, Euler bound & Brandes 2-layer packing
│   ├── tanner_isomorphism.py          # Exact 3-colored Tanner-graph isomorphism verifier (pynauty + zero-dependency 1-WL IR fallback)
│   ├── build_certificates.py          # Dual-certification pipeline & certificate JSON builder
│   ├── bposd_bench.cpp                # C++20 Normalized Min-Sum BP + OSD-CS2 code-capacity depolarizing simulator
│   └── run_bposd_benchmarks.py        # Benchmark driver comparing certified codes vs. Bravyi2024 & Surface codes
├── certificates/                      # 20 self-contained machine-certifiable JSON certificates (two-tier reconciled)
├── results/
│   ├── literature_baseline.json       # Verified 826-entry 2021–2026 CSS corpus (n<=300, w<=8, k>=2, d>=2; 14 d=1 tuples omitted)
│   ├── frontier_tie_comparators.json  # Bundled external comparator parity-check matrices for all 4 exact-frontier ties
│   ├── certified_records_summary.json # Machine-readable summary of all 20 certified codes & two-tier 2026 classification
│   └── bposd_benchmarks.json          # Full 14-point code-capacity depolarizing BP-OSD curves with Wilson 95% CIs (26 codes)
├── tests/
│   └── test_qldpc.py                  # 22-test automated pytest suite
└── web/                               # Static React/Vite Explorer deployed to https://qldpc-codes.pages.dev
```

</details>

---

## Citation & License

If you use these proven quantum LDPC codes, exact solvers, or benchmarks, please cite the Zenodo preprint (this Concept DOI always links to the latest version):

> Chimdindu Denalex Orakwue (2026). *Exact-Distance-Certified Finite-Length Quantum LDPC Codes: Two-Solver Verification and Non-Abelian High-Rate Lifted Products*. Zenodo. https://doi.org/10.5281/zenodo.24727878

- **Preprint (Concept DOI):** [`https://doi.org/10.5281/zenodo.24727878`](https://doi.org/10.5281/zenodo.24727878)
- **Author ORCID:** [`0009-0003-9851-042X`](https://orcid.org/0009-0003-9851-042X)

```bibtex
@misc{orakwue_2026_qldpc,
  author       = {Orakwue, Chimdindu Denalex},
  title        = {Exact-Distance-Certified Finite-Length Quantum LDPC Codes:
                  Two-Solver Verification and Non-Abelian High-Rate Lifted
                  Products},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  doi          = {10.5281/zenodo.24727878},
  url          = {https://doi.org/10.5281/zenodo.24727878}
}
```

Released under the [MIT License](LICENSE).
