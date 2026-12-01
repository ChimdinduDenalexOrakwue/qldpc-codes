# Machine-Certifiable Finite-Length Quantum LDPC Codes (`qLDPC`)

[![Live Explorer](https://img.shields.io/badge/Live_Explorer-qldpc--codes.pages.dev-16735B.svg)](https://qldpc-codes.pages.dev)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24727879.svg)](https://doi.org/10.5281/zenodo.24727879)
[![CI](https://github.com/ChimdinduDenalexOrakwue/qldpc-codes/actions/workflows/ci.yml/badge.svg)](https://github.com/ChimdinduDenalexOrakwue/qldpc-codes/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0003--9851--042X-A6CE39.svg)](https://orcid.org/0009-0003-9851-042X)

> **Interactive Explorer:** [qldpc-codes.pages.dev](https://qldpc-codes.pages.dev) — explore all 20 dual-certified Pareto-optimal codes over 379 published 2021–2026 baselines, simulate BP-OSD logical failure rates, and inspect exact GF(2) `H_X`/`H_Z` check matrices & Tanner graphs directly in the browser (source in [`web/`](web/)).

## The Problem in Plain English

Physical quantum bits (**qubits**) are extraordinarily fragile: stray microwave noise, thermal fluctuations, and imperfect control pulses corrupt quantum states thousands of times per second. To run a useful fault-tolerant calculation, quantum computers must spread reliable "logical" qubits across many physical backup qubits using a quantum error-correcting code `[[n, k, d]]` — packing `k` protected logical qubits into `n` physical qubits so that any error hitting fewer than `d/2` qubits can be detected and repaired, while each error check measures at most `w` qubits at once (the **stabilizer weight**).

Today's workhorse, the 2D **surface code**, protects only **one** logical qubit per block (`k = 1`). Scaling a real machine to hundreds of dependable logical qubits with surface codes can consume tens to hundreds of thousands of physical qubits. **Quantum Low-Density Parity-Check (`qLDPC`) codes** break that overhead wall by weaving dozens of logical qubits into compact blocks of `72–280` physical qubits while keeping every check sparse (`w ∈ {6, 7, 8}`).

This repository discovers, benchmarks, and **100% machine-certifies** a curated, **mutually Pareto-optimal portfolio of 20 finite-length CSS qLDPC codes** (`72 <= n <= 280`, `w in {6, 7, 8}`) whose exact minimum distances are proved with **zero gap** by two completely independent exact solvers — led by our weight-6 crown jewel **`[[240, 16, 14]]`** (`Q = k d^2 / n = 13.07`), which achieves **`9.9×` lower per-logical error rate than IBM's Bravyi Gross code** and **`28.8×` lower than Rotated Surface-121** at `p = 5%` under identical depolarizing BP-OSD decoding.

![Machine-Certifiable Finite-Length CSS qLDPC Codes: 2026 Pareto Frontier and BP-OSD Decoding Gains](docs/figures/qldpc_pareto_hero.svg)

---

## Why Standard Approaches Fall Short

Two bottlenecks have slowed the leap from surface codes to practical finite-length qLDPC hardware:

1. **The surface-code tax and abelian symmetry walls.** Surface codes pay a steep qubit overhead (`k = 1`). Moving to algebraic bivariate bicycle or abelian lifted-product codes helps, yet commuting (abelian) symmetries hit a hard mathematical ceiling at high encoding rates (`k / n >= 20%`): weight-2 commuting blocks automatically create weight-4 logical operators (`d <= 4`), capping error suppression before codes get truly dense.
2. **Uncertified distance "guesses" masquerading as exact numbers.** Proving the exact minimum distance `d = min(d_X, d_Z)` of a quantum code is NP-hard. Before searching, we compiled `379` published finite-length CSS qLDPC codes (`w in {6, 7, 8}`, `n <= 300`, `k >= 2`) across **14 primary 2021–2026 papers** (`results/literature_baseline.json`) and audited how each distance was established: **more than half (`196 / 379`) rely solely on randomized heuristic upper bounds** (`QDistRnd` / `DistRandCSS`), while only `183 / 379` carry exact proofs. If a randomized search misses even one hidden low-weight logical operator, a code's advertised error floor collapses.

**In this repository, no heuristic upper bound (`QDistRnd`, BP-OSD, or Monte Carlo) is ever claimed as an exact distance.**

---

## How It Works (The Core Idea)

### The Intuition: Non-Commuting Symmetries + Zero-Trust Dual Proof

Think of a qLDPC code as a woven check-mesh built from a group of symmetries. Standard grid-based codes use *abelian* symmetries where the order of moves does not matter (going East then North lands on the same spot as going North then East). That exact commutativity is what spawns tiny undetectable error loops (`d <= 4`) whenever you try to pack many logical qubits into a small block.

We replace those commuting grids with **non-abelian finite groups** and **non-normal coset actions** — symmetry structures where moving `A` then `B` lands somewhere different from `B` then `A`. Breaking commutativity destroys those short commuting syzygies, unlocking girth-8 `w = 6` codes (`[[160, 36, 6]]`, `[[200, 44, 6]]`) at `>22%` encoding rate and `w = 8` codes up to `[[270, 58, 9]]` (`Q = 17.40`).

To make every claimed distance unimpeachable, every surviving code in `certificates/*.json` is proved independently by **two unrelated exact solvers** with zero gap: one algebraic optimizer using verified symmetry reduction, and a second C++20 exhaustive solver that trusts **no symmetry assumptions whatsoever** and re-verifies all 20 codes from scratch in **`~11.4 seconds`**.

### Technical Architecture

1. **High-Throughput Non-Abelian & Coset Algebraic Search (`src/group_actions.py`, `src/qldpc_search.cpp`)**
   - Generates `1,274` exact pairs of commuting left/right permutation actions `(L, R)` (`L_a R_b = R_b L_a` for all `a, b`) from `194` non-abelian & abelian regular group actions (`D_m`, `Dic_m`, `Z_a ⋊ Z_b`, `Q_8 x C_m`, `D_4 x C_m`, `S_3 x C_m`, `C_4 wr C_2`, `GL(2, 3)`, `SL(2, 5)`, `PSL(2, 7)`, `AGL(1, 8)`, Heisenberg `H_3(p)`, etc.) and `1,080` non-normal coset actions `G / H` with nontrivial right-action group `N_G(H) / H`.
   - Our 16-core C++20 engine (`src/qldpc_search.cpp`) instantiates lifted-product CSS codes
     `H_X = [I_{r_A} ⊗ B | A ⊗ I_{r_B}]`, `H_Z = [A^T ⊗ I_{c_B} | I_{c_A} ⊗ B^T]`
     across 7 block-matrix shapes (`2BGA`, `LP(1x2, 2x1)`, `LP(2x2, 1x1)`, `LP(2x3, 1x1)`, `LP(3x3, 1x1)`, `LP(2x2, 2x2)`, `LP(2x3, 2x1)`), screening up to ~276k algebraic codes/sec via exact GF(2) rank, exact Tanner connectedness, and multi-stage randomized information-set distance killers before promoting Pareto-beating candidates to dual exact certification.
   - **Key Structural Mechanism (`LP(1x2, 2x1)`):** With `n = 5m` and `m_X = m_Z = 2m`, rank counting guarantees `k / n >= 20%`. Non-abelian base rings eliminate the weight-4 abelian syzygies that previously crippled this family.

2. **Zero-Trust Dual Exact Distance Certification (`src/milp_certifier.py`, `src/exact_dist_bnb.cpp`)**
   For a CSS code `(H_X, H_Z)` with `H_X H_Z^T = 0 (mod 2)` and canonical logical bases `(L_X, L_Z)` (`L_X L_Z^T = I_k (mod 2)`), every nontrivial X-logical `v in ker(H_Z) \ rs(H_X)` must satisfy `<l_i, v> = 1 (mod 2)` for at least one basis row `l_i` of `L_Z`:
   - **Exact HiGHS MILP (`src/milp_certifier.py`):** Minimizes `sum_j v_j` over `v in {0, 1}^n` subject to `H_Z v = 2 y` (`y in Z^{m_Z}`), `<l, v> = 2 z + 1` (`z in Z`), exact order-1 parity polytope cuts `v_{j_0} - sum_{j in C \ {j_0}} v_j <= 0`, and upper bound `sum_j v_j <= d_ub - 1` (`mip_rel_gap = 0.0`). Candidate qubit permutations `pi in S_n` are independently verified as exact bijections preserving the exact row sets of BOTH `H_X` and `H_Z`, with exact GF(2) RREF proving `rank([H_Z; Orbit(S_Z)]) == rank(H_Z) + k`. Exact Level-1 (`cutoff >= 8`) and Level-2 (`cutoff >= 13`) parity root-branching makes exact `d = 14` HiGHS proofs tractable in 3–4 minutes.
   - **Independent C++20 Exact Branch-and-Bound (`src/exact_dist_bnb.cpp`):** Exhaustively proves **every single one of the `k` X-cosets and `k` Z-cosets** with **zero automorphism assumptions**, using sparse bitset parity propagation and disjoint/max-degree unsatisfied-check lower bounds — verifying all 20 certificates from scratch in **`~11.4 seconds` total** (including `1.05s–2.91s` for the `d = 14` crown jewels).

---

## Real-World Impact & Key Verified Results

Across all `379` published 2021–2026 benchmarks (`results/literature_baseline.json`):

- **100% Exact-Literature Pareto Frontier (`20 / 20`):** Every certified code is strictly undominated against all `183` exact-certified published codes (`w in {6, 7, 8}`, `n <= 300`), AND the 20 codes are **100% mutually Pareto-optimal** across `(w, n, k, d)`.
- **18 / 20 Strictly Undominated vs. ALL 379 Published Entries (`BEAT-ALL-2026`, Exact + Heuristic `QDistRnd`):**
  - **`w = 6` Crown Jewel — `[[240, 16, 14]]`** (`LP22` over `C_6 x C_10`, `Q = 13.07`, girth `(6, 6)`): **BEAT-ALL-2026**. Strictly dominates `Symons2025` `[[288, 16, 12]]` (saving 48 qubits and gaining `+2` distance) and `[[252, 14, 12]]` in all 3 parameters. Under identical code-capacity depolarizing BP-OSD (`10,000` shots/point), it achieves **`p_L(2%) = 0`** (`0/10,000` block errors up to `p = 3%`) and **`p_L(5%) = 6.25e-05`** (`P_block(5%) = 0.0010`) — **`9.9×` lower per-logical LER** (and **`7.4×` lower raw block LER**) than Bravyi et al. Nature 2024 Gross code `[[144, 12, 12]]` (`p_L(5%) = 6.19e-04`, `P_block(5%) = 0.0074`) and **`28.8×` lower** than Rotated Surface `[[121, 1, 11]]` (`p_L(5%) = 1.80e-03`).
  - **`w = 6` Compact High-Distance — `[[196, 12, 14]]`** (`LP22` over `C_7 x C_7`, `Q = 12.00`, girth `(6, 6)`): **BEAT-EXACT-2026** (strictly dominates `Symons2025` `[[216, 12, 12]]`). Achieves **`p_L(5%) = 1.17e-04`** (**`5.3×` lower** than Bravyi Gross code at identical `k = 12`).
  - **`w = 6` First Machine-Certified `[[72, 6, 9]]`** (`Coset-2BGA` over `(D_4 x C_18) / H_4`, `Q = 6.75`, girth `(6, 6)`): **BEAT-EXACT-2026** — proves exact `d = 9`, beating `Bravyi2024` `[[72, 12, 6]]` by `+3` distance and `Wang2025` `[[70, 6, 8]]` by `+1` distance.
  - **`w = 6` High-Rate Girth-8 Family (`R = 21.4%–22.5%`) — `[[160, 36, 6]]`, `[[200, 44, 6]]`, `[[240, 52, 6]]`, `[[280, 60, 6]]`** (`LP(1x2, 2x1)` over non-abelian `Z_8⋊Z_4`, `D_4 x C_5`, `Z_12⋊Z_4`, `Q_8 x C_7`): **BEAT-ALL-2026**. `[[160, 36, 6]]` and `[[200, 44, 6]]` have **exact girth 8** (zero 4-cycles and zero 6-cycles in both `H_X` and `H_Z`), mean qubit degree `4.80`, and **lower per-logical LER at `p = 5%` than Bravyi `[[72, 12, 6]]`** (`7.00e-03` and `6.00e-03` vs. `7.80e-03`) while encoding **`3×–3.7×` more logical qubits** at `22%+` encoding rate.
  - **`w = 7` Crown Jewel — `[[192, 16, 13]]`** (`2BGA` over `D_4 x C_12`, `Q = 14.08`, girth `(6, 6)`): **BEAT-ALL-2026**. Strictly dominates `Rajpurohit2026` (Oct 2026) `[[240, 16, 13]]` by **48 physical qubits** and `LiftedSurgery2026` `[[216, 12, 12]]` in all 3 parameters, with **`p_L(5%) = 1.44e-04`** (`4.3×` lower than Bravyi Gross code). Also `[[240, 20, 12]]` (`LP22` over `Z_15⋊Z_4`, `Q = 12.00`) achieves **`p_L(5%) = 8.51e-05`** (`7.3×` lower than Gross code with 20 logical qubits).
  - **`w = 8` High-Rate `Q = 16.20–17.40` Family (`R = 20.0%–21.5%`) — `[[160, 32, 8]]`, `[[200, 40, 8]]`, `[[210, 42, 9]]`, `[[240, 48, 9]]`, `[[240, 50, 8]]`, `[[270, 58, 9]]`** (`LP(1x2, 2x1)` over non-abelian `Z_16⋊Z_2`, `Q_8 x C_5`, `Z_21⋊Z_2`, `Z_24⋊Z_2`, `GL(2, 3)`, `Z_9⋊Z_6`): **BEAT-ALL-2026**. `[[270, 58, 9]]` (`Q = 17.40`) strictly dominates `CruzBenito2026` (June 2026) `[[288, 50, 8]]` in **all three parameters** (`270 < 288`, `58 > 50`, `9 > 8`), and `[[210, 42, 9]]` achieves **`p_L(2%) = 2.38e-06`** (**`31.5×` lower** than Bravyi Gross code at `p = 2%`, at `2.4×` higher rate).

### Complete Dual-Certified Pareto-Optimal Portfolio (20 Codes)

Every number below matches `certificates/*.json` and `results/certified_records_summary.json` verbatim. All 20 codes have `d_X == d_Z == d`, exact connected Tanner graphs, and 100% agreement between HiGHS MILP and C++20 BnB.

| Code ID | `w` | `[[n, k, d]]` | `(d_X, d_Z)` | `k/n` | `kd^2/n` | Algebraic Family & Group | HiGHS MILP (orbits) | C++20 BnB | 2026 Pareto Status |
|---|---:|---|---|---:|---:|---|---:|---:|---|
| `w6_n72_k6_d9_Coset2BGA_D4xC18` | 6 | `[[72, 6, 9]]` | `(9, 9)` | 0.0833 | 6.75 | `2BGA_w6_42` over `D4xC18 / H4_11` | 7.22s (3+3/12) | 0.020s | **BEAT-EXACT-2026** |
| `w6_n126_k14_d8_LP33_Z7rtimesZ3` | 6 | `[[126, 14, 8]]` | `(8, 8)` | 0.1111 | 7.11 | `LP33x11_w6_111_3` over `Z7x2Z3 / 1` | 11.03s (14+14/28) | 0.033s | **BEAT-ALL-2026** |
| `w6_n160_k36_d6_LP12_Z8rtimesZ4` | 6 | `[[160, 36, 6]]` | `(6, 6)` | 0.2250 | 8.10 | `LP12x21_w6_22_22` over `Z8x5Z4 / 1` | 5.96s (12+10/72) | 0.050s | **BEAT-ALL-2026** |
| `w6_n196_k12_d14_LP22_C7xC7` | 6 | `[[196, 12, 14]]` | `(14, 14)` | 0.0612 | 12.00 | `LP22x11_w6_21_3` over `C7xC7 / 1` | 171.34s (2+2/24) | 1.116s | **BEAT-EXACT-2026** |
| `w6_n200_k44_d6_LP12_D4xC5` | 6 | `[[200, 44, 6]]` | `(6, 6)` | 0.2200 | 7.92 | `LP12x21_w6_22_22` over `D4xC5 / 1` | 7.30s (10+12/88) | 0.078s | **BEAT-ALL-2026** |
| `w6_n240_k16_d14_LP22_C6xC10` | 6 | `[[240, 16, 14]]` | `(14, 14)` | 0.0667 | 13.07 | `LP22x11_w6_12_3` over `C6xC10 / 1` | 238.46s (2+3/32) | 1.050s | **BEAT-ALL-2026** |
| `w6_n240_k52_d6_LP12_Z12rtimesZ4` | 6 | `[[240, 52, 6]]` | `(6, 6)` | 0.2167 | 7.80 | `LP12x21_w6_22_22` over `Z12x7Z4 / 1` | 8.47s (10+10/104) | 0.084s | **BEAT-ALL-2026** |
| `w6_n252_k20_d10_CosetLP22_Z21x2Z6` | 6 | `[[252, 20, 10]]` | `(10, 10)` | 0.0794 | 7.94 | `LP22x11_w6_12_3` over `Z21x2Z6 / H2_2` | 168.10s (20+20/40) | 0.078s | **BEAT-ALL-2026** |
| `w6_n280_k60_d6_LP12_Q8xC7` | 6 | `[[280, 60, 6]]` | `(6, 6)` | 0.2143 | 7.71 | `LP12x21_w6_22_22` over `Q8xC7 / 1` | 8.75s (10+8/120) | 0.145s | **BEAT-ALL-2026** |
| `w7_n150_k33_d6_LP12_S3xC5` | 7 | `[[150, 33, 6]]` | `(6, 6)` | 0.2200 | 7.92 | `LP12x21_w7_32_22` over `S3xC5 / 1` | 4.34s (9+9/66) | 0.041s | **BEAT-ALL-2026** |
| `w7_n192_k16_d13_2BGA_D4xC12` | 7 | `[[192, 16, 13]]` | `(13, 13)` | 0.0833 | 14.08 | `2BGA_w7_43` over `D4xC12 / 1` | 78.30s (2+2/32) | 0.858s | **BEAT-ALL-2026** |
| `w7_n192_k22_d8_LP33_C4wrC2` | 7 | `[[192, 22, 8]]` | `(8, 8)` | 0.1146 | 7.33 | `LP33x11_w7_111_4` over `C4wrC2 / 1` | 16.76s (16+20/44) | 0.070s | **BEAT-ALL-2026** |
| `w7_n240_k20_d12_LP22_Z15rtimesZ4` | 7 | `[[240, 20, 12]]` | `(12, 12)` | 0.0833 | 12.00 | `LP22x11_w7_21_4` over `Z15x2Z4 / 1` | 178.32s (9+11/40) | 0.262s | **BEAT-ALL-2026** |
| `w7_n240_k31_d8_LP23_S3xC5` | 7 | `[[240, 31, 8]]` | `(8, 8)` | 0.1292 | 8.27 | `LP23x21_w7_111_32` over `S3xC5 / 1` | 18.70s (8+10/62) | 0.097s | **BEAT-ALL-2026** |
| `w8_n160_k32_d8_LP12_Z16rtimesZ2` | 8 | `[[160, 32, 8]]` | `(8, 8)` | 0.2000 | 12.80 | `LP12x21_w8_32_32` over `Z16x9Z2 / 1` | 12.65s (6+6/64) | 0.100s | **BEAT-ALL-2026** |
| `w8_n200_k40_d8_LP12_Q8xC5` | 8 | `[[200, 40, 8]]` | `(8, 8)` | 0.2000 | 12.80 | `LP12x21_w8_32_32` over `Q8xC5 / 1` | 27.91s (6+6/80) | 0.112s | **BEAT-ALL-2026** |
| `w8_n210_k42_d9_LP12_Z21rtimesZ2` | 8 | `[[210, 42, 9]]` | `(9, 9)` | 0.2000 | 16.20 | `LP12x21_w8_32_32` over `Z21x8Z2 / 1` | 50.16s (7+8/84) | 0.222s | **BEAT-ALL-2026** |
| `w8_n240_k48_d9_LP12_Z24rtimesZ2` | 8 | `[[240, 48, 9]]` | `(9, 9)` | 0.2000 | 16.20 | `LP12x21_w8_32_32` over `Z24x7Z2 / 1` | 72.21s (9+8/96) | 0.238s | **BEAT-ALL-2026** |
| `w8_n240_k50_d8_LP12_GL23` | 8 | `[[240, 50, 8]]` | `(8, 8)` | 0.2083 | 13.33 | `LP12x21_w8_32_32` over `GL2_3 / 1` | 86.20s (27+26/100) | 0.147s | **BEAT-ALL-2026** |
| `w8_n270_k58_d9_LP12_Z9rtimesZ6` | 8 | `[[270, 58, 9]]` | `(9, 9)` | 0.2148 | 17.40 | `LP12x21_w8_32_32` over `Z9x4Z6 / 1` | 106.26s (15+13/116) | 0.217s | **BEAT-ALL-2026** |

### Code-Capacity Depolarizing BP-OSD Benchmarks (`results/bposd_benchmarks.json`)

All 20 certified codes and 6 published baselines (`Bravyi2024` Half-Gross `[[72, 12, 6]]`, Gross `[[144, 12, 12]]`, and Rotated Surface Codes `[[25, 1, 5]]` through `[[121, 1, 11]]`) were evaluated with the **exact same decoder** (`src/bposd_bench.cpp`: Normalized Min-Sum BP with `alpha = 0.625`, `50` iterations + `OSD-CS2` with `lambda = 40`) over `10,000` independent depolarizing shots (`X, Y, Z` each with probability `p/3`) across `14` physical error rates `p in [0.005, 0.22]`. Both raw block logical error rate `P_block(p)` and per-logical-qubit error rate `p_L(p) = 1 - (1 - P_block(p))^{1/k}` are reported alongside the per-logical break-even point `p_0` (`p_L(p_0) = p_0`):

| Code / Baseline | `w` | `[[n, k, d]]` | `p_0` (per-logical) | `P_block(2%)` | `p_L(2%)` | `P_block(5%)` | `p_L(5%)` |
|---|---:|---|---:|---:|---:|---:|---:|
| `Bravyi2024_BB_72_12_6` | 6 | `[[72, 12, 6]]` | 15.88% | 0.0048 | 4.01e-04 | 0.0897 | 7.80e-03 |
| `Bravyi2024_BB_144_12_12` | 6 | `[[144, 12, 12]]` | 16.49% | 0.0009 | 7.50e-05 | 0.0074 | 6.19e-04 |
| `Surface_25_1_5` | 4 | `[[25, 1, 5]]` | 9.76% | 0.0013 | 1.30e-03 | 0.0154 | 1.54e-02 |
| `Surface_49_1_7` | 4 | `[[49, 1, 7]]` | 11.03% | 0.0002 | 2.00e-04 | 0.0073 | 7.30e-03 |
| `Surface_81_1_9` | 4 | `[[81, 1, 9]]` | 11.67% | 0.0000 | 0.00e+00 | 0.0040 | 4.00e-03 |
| `Surface_121_1_11` | 4 | `[[121, 1, 11]]` | 12.06% | 0.0000 | 0.00e+00 | 0.0018 | 1.80e-03 |
| `w6_n72_k6_d9_Coset2BGA_D4xC18` | 6 | `[[72, 6, 9]]` | 14.49% | 0.0006 | 1.00e-04 | 0.0205 | 3.45e-03 |
| `w6_n126_k14_d8_LP33_Z7rtimesZ3` | 6 | `[[126, 14, 8]]` | 16.74% | 0.0022 | 1.57e-04 | 0.0267 | 1.93e-03 |
| `w6_n160_k36_d6_LP12_Z8rtimesZ4` | 6 | `[[160, 36, 6]]` | 19.04% | 0.0156 | 4.37e-04 | 0.2235 | 7.00e-03 |
| `w6_n196_k12_d14_LP22_C7xC7` | 6 | `[[196, 12, 14]]` | 16.34% | 0.0000 | 0.00e+00 | 0.0014 | 1.17e-04 |
| `w6_n200_k44_d6_LP12_D4xC5` | 6 | `[[200, 44, 6]]` | 19.01% | 0.0165 | 3.78e-04 | 0.2328 | 6.00e-03 |
| `w6_n240_k16_d14_LP22_C6xC10` | 6 | `[[240, 16, 14]]` | 17.08% | 0.0000 | 0.00e+00 | 0.0010 | 6.25e-05 |
| `w6_n240_k52_d6_LP12_Z12rtimesZ4` | 6 | `[[240, 52, 6]]` | 17.05% | 0.0214 | 4.16e-04 | 0.2938 | 6.67e-03 |
| `w6_n252_k20_d10_CosetLP22_Z21x2Z6` | 6 | `[[252, 20, 10]]` | 17.32% | 0.0001 | 5.00e-06 | 0.0036 | 1.80e-04 |
| `w6_n280_k60_d6_LP12_Q8xC7` | 6 | `[[280, 60, 6]]` | 17.18% | 0.0186 | 3.13e-04 | 0.2848 | 5.57e-03 |
| `w7_n150_k33_d6_LP12_S3xC5` | 7 | `[[150, 33, 6]]` | 18.39% | 0.0109 | 3.32e-04 | 0.1811 | 6.04e-03 |
| `w7_n192_k16_d13_2BGA_D4xC12` | 7 | `[[192, 16, 13]]` | 16.65% | 0.0000 | 0.00e+00 | 0.0023 | 1.44e-04 |
| `w7_n192_k22_d8_LP33_C4wrC2` | 7 | `[[192, 22, 8]]` | 17.28% | 0.0003 | 1.36e-05 | 0.0193 | 8.85e-04 |
| `w7_n240_k20_d12_LP22_Z15rtimesZ4` | 7 | `[[240, 20, 12]]` | 17.23% | 0.0000 | 0.00e+00 | 0.0017 | 8.51e-05 |
| `w7_n240_k31_d8_LP23_S3xC5` | 7 | `[[240, 31, 8]]` | 17.06% | 0.0008 | 2.58e-05 | 0.0548 | 1.82e-03 |
| `w8_n160_k32_d8_LP12_Z16rtimesZ2` | 8 | `[[160, 32, 8]]` | 19.43% | 0.0009 | 2.81e-05 | 0.0600 | 1.93e-03 |
| `w8_n200_k40_d8_LP12_Q8xC5` | 8 | `[[200, 40, 8]]` | 19.30% | 0.0012 | 3.00e-05 | 0.0579 | 1.49e-03 |
| `w8_n210_k42_d9_LP12_Z21rtimesZ2` | 8 | `[[210, 42, 9]]` | 19.06% | 0.0001 | 2.38e-06 | 0.0453 | 1.10e-03 |
| `w8_n240_k48_d9_LP12_Z24rtimesZ2` | 8 | `[[240, 48, 9]]` | 19.26% | 0.0005 | 1.04e-05 | 0.0456 | 9.72e-04 |
| `w8_n240_k50_d8_LP12_GL23` | 8 | `[[240, 50, 8]]` | 19.32% | 0.0026 | 5.21e-05 | 0.1004 | 2.11e-03 |
| `w8_n270_k58_d9_LP12_Z9rtimesZ6` | 8 | `[[270, 58, 9]]` | 17.29% | 0.0002 | 3.45e-06 | 0.0579 | 1.03e-03 |

### Hardware Practicality & Tanner-Graph Structure (`src/hardware_analysis.py`)

All 20 codes have **connected** Tanner graphs (`num_components == 1`) and pass the **Euler bipartite thickness-2 necessary bound** (`|E| <= 2(2|V| - 4)`, so `euler_thickness_lower_bound == 2`), alongside exact check-weight distributions, qubit degrees, exact girths of `H_X` and `H_Z`, exact 4-cycle counts, and generic greedy Hopcroft-Tarjan 2-layer planar coverage (`planar_2layer_coverage`):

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

### Verified 2026 Literature Baseline (`results/literature_baseline.json`)

| Weight `w` | Total Published (`n <= 300`) | Exact-Certified | Heuristic (`QDistRnd` / UB) |
|---:|---:|---:|---:|
| 6 | 128 | 86 | 42 |
| 7 | 78 | 17 | 61 |
| 8 | 173 | 80 | 93 |
| **Total** | **379** | **183** | **196** |

<details>
<summary>14 primary 2021–2026 papers indexed in <code>results/literature_baseline.json</code></summary>

1. **Panteleev2021**: P. Panteleev & G. Kalachev, *Degenerate Quantum LDPC Codes With Good Finite Length Performance*, Quantum 5, 585 (2021), arXiv:1904.02703, DOI: `10.22331/q-2021-11-22-585`.
2. **Lin2024**: H.-K. Lin & L. P. Pryadko, *Quantum two-block group algebra codes*, Phys. Rev. A 109, 022407 (2024), arXiv:2306.16400, DOI: `10.1103/PhysRevA.109.022407` (+ `QEC-pages/2BGA-codes` `abelian.zip` / `nonabelian.zip`, flagged `exact_distance = false` due to `DistRandCSS`).
3. **Bravyi2024**: S. Bravyi et al., *High-threshold and low-overhead fault-tolerant quantum memory*, Nature 627, 778–782 (2024), arXiv:2308.07915, DOI: `10.1038/s41586-024-07107-7`.
4. **Voss2025**: L. Voss et al., *Multivariate Bicycle Codes*, Phys. Rev. A 111, L060401 (2025), arXiv:2406.19151, DOI: `10.1103/PhysRevA.111.L060401`.
5. **Eberhardt2024**: J. N. Eberhardt & V. Steffan, *Logical Operators and Fold-Transversal Gates of Bivariate Bicycle Codes*, arXiv:2407.03973 (2024).
6. **Wang2025**: M. Wang & F. Mueller, *Coprime Bivariate Bicycle Codes and Their Layouts on Cold Atoms*, Quantum (2025), arXiv:2408.10001.
7. **Liang2025**: Z. Liang et al., *Generalized Toric Codes on Twisted Tori for Quantum Error Correction*, PRX Quantum (2025), arXiv:2503.03827.
8. **Symons2025**: Symons et al., *Sequences of Bivariate Bicycle Codes from Covering Graphs*, arXiv:2511.13560 (2025).
9. **Galimova2026**: Galimova, *Independent Trivariate Bicycle Codes*, arXiv:2603.17703 (2026).
10. **CruzBenito2026**: Cruz-Benito et al., *Evolutionary Discovery of Bivariate Bicycle Codes with LLM-Guided Search*, arXiv:2606.02418 (2026).
11. **Aydin2026**: A. Aydin, I. Tamo & A. Barg, *Breaking the bicycle frame: Coset-based quantum LDPC codes*, arXiv:2606.17268 (2026).
12. **Lu2026w8**: L. Lu, R. Yang & G. Guo, *Quantum bivariate bicycle codes with weight-8 checks surpassing the BB benchmark*, arXiv:2609.06572 (2026).
13. **LiftedSurgery2026**: Tushar Pandey, *Lifted surgery for non-Abelian two-block group-algebra codes*, arXiv:2610.05307 (2026).
14. **Rajpurohit2026**: R. P. Rajpurohit, V. Lalitha & S. S. Garani, *Coset Lifted Product Codes: Constructing Quantum LDPC Codes from Non-Normal Subgroup Actions*, arXiv:2610.12782 (2026).

</details>

---

## Honest Limitations & Scope

- **Transparency on `BEAT-EXACT-2026` vs. `BEAT-ALL-2026`:** `18 / 20` codes are **BEAT-ALL-2026** (zero dominating entries across all `379` exact and heuristic published codes). The remaining `2 / 20` are **BEAT-EXACT-2026** (zero dominating exact-certified codes): `w6_n72_k6_d9_Coset2BGA_D4xC18` matches `Lin2024`'s uncertified `QDistRnd` `[[72, 6, 9]]` (`SG(36, 2)`), and `w6_n196_k12_d14_LP22_C7xC7` has one stronger uncertified `QDistRnd` entry (`Lin2024` `[[192, 12, 14]]`, `SG(96, 17)`).
- **Bi-Planarity & Physical Routing:** Generic greedy Hopcroft-Tarjan 2-layer packing does not establish exact thickness-2 (`biplanar_verified = false` across all 20 codes; for reference, the same greedy heuristic packs `88.4%` of Bravyi `[[72, 12, 6]]` and `90.9%` of Bravyi `[[144, 12, 12]]`, whereas our sparser `LP12` `w = 6` codes reach `95.5%–97.4%`). Exact thickness-2 on planar superconducting chips requires an explicit algebraic/Cayley layer assignment (left open for hardware-specific layout compilation), or non-local neutral-atom, photonic, or trapped-ion connectivity.
- **Code-Capacity vs. Circuit-Level Noise:** Our BP-OSD benchmarks evaluate code-capacity depolarizing noise (`10,000` shots/point) for apples-to-apples code comparison; full circuit-level syndrome-extraction depth, hook-error scheduling, and logical gate compilations depend on the target hardware platform.
- **Statistical Note on `p_0`:** `p_0` measures the finite-block per-logical break-even point `P_block(p_0) = 1 - (1 - p_0)^k` (not an asymptotic family threshold). For high-`k` codes (`k >= 32`), `1 - (1 - p)^k` approaches `0.999` near `p ~ 0.19`, placing `p_0` in the finite-shot tail; sub-threshold performance should be compared at `p = 2%` and `p = 5%` (full 14-point Wilson 95% CIs live in `results/bposd_benchmarks.json`).

---

## Verify & Run Locally

Build all three C++20 binaries with zero compiler warnings, run the 10-test adversarial & dual-solver parity suite, and independently verify all 20 certificates from scratch via exact C++20 Branch-and-Bound (`~12s` total):

```bash
pip install -r requirements.txt
make clean && make all && make test && python3 verify_qldpc_certificates.py --skip-milp --workers 4
```

Additional zero-trust verification and benchmark targets:

```bash
# Exact HiGHS MILP + C++20 BnB dual spot-check on any single code:
python3 verify_qldpc_certificates.py --workers 4 --code w6_n160_k36_d6

# Full HiGHS MILP + C++20 BnB re-certification across all 20 certificates (~21 min on 8 cores):
make verify
# (or: python3 verify_qldpc_certificates.py --workers 8)

# Re-run all 26-code BP-OSD depolarizing curves (10,000 shots/point):
python3 src/run_bposd_benchmarks.py 10000 8
```

### Repository Map

```text
qldpc-codes/
├── LICENSE                            # MIT License
├── Makefile                           # Zero-warning C++20 build, test, and verify targets
├── README.md                          # This article & benchmark reference
├── requirements.txt                   # Python dependencies (numpy, scipy, pytest, networkx)
├── verify_qldpc_certificates.py       # Standalone zero-trust verifier (algebraic + witnesses + HiGHS MILP + C++20 BnB + Pareto)
├── .github/workflows/ci.yml           # Cross-platform CI (Ubuntu & macOS: C++20 build, pytest, BnB 20/20, HiGHS MILP spot-check)
├── docs/figures/
│   └── qldpc_pareto_hero.svg          # 2-panel hero figure: 2026 Pareto landscape (379 published vs. 20 certified) & BP-OSD p_L(p) curves
├── src/
│   ├── group_actions.py               # Exact commuting left/right permutation action generator (1,274 regular & coset actions)
│   ├── qldpc_search.cpp               # High-throughput 16-core C++20 lifted-product & 2BGA search engine
│   ├── exact_dist_bnb.cpp             # Independent C++20 exact branch-and-bound CSS distance prover (all k cosets)
│   ├── milp_certifier.py              # Exact SciPy HiGHS MILP certifier (order-1 cuts + Level-1/2 root branching + verified Aut orbits)
│   ├── hardware_analysis.py           # Exact Tanner-graph weights, degrees, girth, 4-cycles, Euler bound & Hopcroft-Tarjan 2-layer packing
│   ├── build_certificates.py          # Dual-certification pipeline & certificate JSON builder
│   ├── bposd_bench.cpp                # C++20 Normalized Min-Sum BP + OSD-CS2 depolarizing simulator
│   └── run_bposd_benchmarks.py        # Benchmark driver comparing certified codes vs. Bravyi2024 & Surface codes
├── certificates/                      # 20 self-contained machine-certifiable JSON certificates (matrices, witnesses, auts, logs, benchmarks)
├── results/
│   ├── literature_baseline.json       # Verified 379-entry 2021–2026 baseline with 14 primary DOIs/arXiv IDs
│   ├── certified_records_summary.json # Machine-readable summary of all 20 dual-certified Pareto-optimal codes
│   └── bposd_benchmarks.json          # Full 14-point depolarizing BP-OSD curves with Wilson 95% CIs (26 codes)
└── tests/
    └── test_qldpc.py                  # Automated pytest suite (dual solver agreement, adversarial tamper tests, mutual Pareto checks)
```

---

## Citation & License

If you use these certified quantum LDPC codes, dual exact distance provers, or benchmark artifacts, please cite the Zenodo preprint:

> Chimdindu Denalex Orakwue (2026). *Machine-Certifiable Finite-Length Quantum LDPC Codes: Dual Exact Distance Proofs and Non-Abelian High-Rate Families*. Zenodo. https://doi.org/10.5281/zenodo.24727879

- **Preprint (18 pp, PDF + LaTeX source & ancillary verification bundle):** [`https://doi.org/10.5281/zenodo.24727879`](https://doi.org/10.5281/zenodo.24727879) ([Zenodo Record 24727879](https://zenodo.org/records/24727879))
- **Author ORCID:** [`0009-0003-9851-042X`](https://orcid.org/0009-0003-9851-042X)

```bibtex
@misc{orakwue_2026_24727879,
  author       = {Orakwue, Chimdindu Denalex},
  title        = {Machine-Certifiable Finite-Length Quantum LDPC Codes:
                  Dual Exact Distance Proofs and Non-Abelian High-Rate
                  Families},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  version      = {1.0},
  doi          = {10.5281/zenodo.24727879},
  url          = {https://doi.org/10.5281/zenodo.24727879}
}
```

Released under the [MIT License](LICENSE).
