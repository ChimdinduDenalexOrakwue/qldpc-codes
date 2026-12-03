# Exact-Distance-Certified Finite-Length Quantum LDPC Codes (`qLDPC`)

[![Live Explorer](https://img.shields.io/badge/Live_Explorer-qldpc--codes.pages.dev-16735B.svg)](https://qldpc-codes.pages.dev)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24727878.svg)](https://doi.org/10.5281/zenodo.24727878)
[![CI](https://github.com/ChimdinduDenalexOrakwue/qldpc-codes/actions/workflows/ci.yml/badge.svg)](https://github.com/ChimdinduDenalexOrakwue/qldpc-codes/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0003--9851--042X-A6CE39.svg)](https://orcid.org/0009-0003-9851-042X)

> **Interactive Explorer:** [qldpc-codes.pages.dev](https://qldpc-codes.pages.dev) — explore all 20 exact-distance-certified finite-length Calderbank–Shor–Steane (**CSS**) quantum LDPC codes reconciled against `826` public 2021–2026 baselines (`20` primary papers [`22,546+` surveyed codes] + `unitaryfoundation/qldpc-challenge` / `qecchallenge.com` [`4,158` public codes]), inspect code-capacity Belief Propagation + Ordered Statistics Decoding (**BP-OSD**) curves, and verify GF(2) `H_X`/`H_Z` check matrices & Tanner graphs directly in the browser (source in [`web/`](web/)).

## Overview

Physical quantum bits (**qubits**) decohere rapidly under noise. Fault-tolerant quantum memories spread `k` protected logical qubits across `n` physical qubits using a quantum error-correcting code `[[n, k, d]]`, where any error hitting fewer than `d/2` qubits can be corrected while each stabilizer check acts on at most `w` qubits (**check weight**). Unlike 2D surface codes (`k = 1`), finite-length **quantum LDPC (`qLDPC`) codes** pack `6–60` logical qubits into compact blocks (`72 <= n <= 280`, `w in {6, 7, 8}`).

This repository provides a **two-solver exact minimum-distance verification suite**, a systematic **non-Abelian and non-normal coset lifted-product structural study**, and a curated, **mutually Pareto-optimal open benchmark database of 20 connected CSS qLDPC codes** (`72 <= n <= 280`, `w in {6, 7, 8}`, `d_X = d_Z = d`). Every code's exact minimum distance is proven with **zero MILP optimality gap** by two independent solver implementations (SciPy HiGHS MILP + standalone zero-symmetry C++20 branch-and-bound; note that two-solver algorithmic cross-verification is distinct from external peer review).

### Honest Two-Tier 2026 Corpus Reconciliation (`results/literature_baseline.json`, v3.0)

Every code is deterministically audited across `(w, n, k, d)` against **`826` deduplicated public CSS baselines** (exact scope filter: **`n <= 300`, `w <= 8` (`w in {6, 7, 8}`), `k >= 2`, `d >= 2`**, explicitly omitting `14` trivial `d = 1` Pareto tuples in `unitaryfoundation/qldpc-challenge` — `7` at `w = 6`, `3` at `w = 7`, `4` at `w = 8` — so all `242/242` exact-certified community Pareto-frontier additions and `62` exact-certification backfills reproduce identically from commit `719d99facf6f`):
- **Tier 1 — Published & arXiv Preprints (`584` curated entries across `20` primary 2021–2026 papers, drawn from `22,546+` surveyed codes, including `Nourozi2026` `arXiv:2610.19451`, `Okada2026PP` `arXiv:2607.14091` contributed catalogue, `Lee2026BR` `arXiv:2610.13880`, and exact-certified `Lin2024` `[[192,12,14]]`):**
  - **`4 / 20` strictly undominated vs. published/arXiv papers:** `w = 6` `[[126, 14, 8]]` (`LP33` over `Z_7 ⋊_2 Z_3`), `w = 6` `[[160, 36, 6]]` (`LP12` over `Z_8 ⋊_5 Z_4`, exact girth `(8, 8)`), `w = 6` `[[252, 20, 10]]` (`Coset-LP22` over `(Z_21 ⋊_2 Z_6)/H_2`), and `w = 7` `[[150, 33, 6]]` (`LP12` over `S_3 × C_5`).
  - **`2 / 20` Tanner-graph isomorphic frontier ties (`pynauty`):** `w = 6` `[[240, 16, 14]]` (Abelian `LP(2x2, 1x1)` over `C_6 × C_10` ≡ `Lee2026BR` non-Abelian 2BGA over `SG(120,20)`) and `w = 6` `[[72, 6, 9]]` (`Coset-2BGA` over `(D_4 × C_18)/H_4_11` ≡ `Khesin2026`/`Lin2024` `[[72, 6, 9]]`).
  - **`14 / 20` exact-certified benchmarks superseded by exact published/arXiv codes** (the `9` previously known `w = 7, 8` codes dominated by `Lee2026BR`/`Okada2026PP`/`Lee2026PP`, plus `w = 6` `[[196, 12, 14]]` superseded by exact-certified `Lin2024` `[[192, 12, 14]]`, `w = 6` `[[200, 44, 6]]`/`[[240, 52, 6]]`/`[[280, 60, 6]]` superseded by `Nourozi2026` girth-12 `[[186, 64, 6]]`–`[[258, 88, 6]]`, and `w = 8` `[[160, 32, 8]]` superseded by `Okada2026PP` `PPS136 [[136, 38, 8]]` / `PPS152 [[152, 42, 8]]`).
- **Tier 2 — Full Public Exact-Certified Corpus (Tier 1 + `242` exact-certified Pareto-frontier community submissions from [`unitaryfoundation/qldpc-challenge`](https://github.com/unitaryfoundation/qldpc-challenge) / [`qecchallenge.com`](https://qecchallenge.com), commit `719d99facf6f`, Dec 2026; `4,158` public repository entries surveyed):**
  - **`0 / 20` strictly undominated** once Oct–Nov 2026 community leaderboard submissions are included.
  - **`1 / 20` non-isomorphic exact-frontier tie (`DISTINCT TIE`):** `w = 7` `[[150, 33, 6]]` (`LP12` over `S_3 × C_5`) — `pynauty` canonical isomorphism (`direct=False, swap=False`) and distinct real `H H^T` spectra confirm a distinct Tanner graph realizing the undominated exact frontier tuple shared with `@FarLab` `codes/150-33-6.json` (`2026-10-17`).
  - **`3 / 20` Tanner-graph isomorphic exact-frontier ties (`KNOWN EQUIV.`):** `w = 6` `[[72, 6, 9]]`, `w = 6` `[[160, 36, 6]]` (`pynauty=True` vs. `@FarLab` `codes/160-36-6.json`, `2026-10-17`), and `w = 6` `[[240, 16, 14]]`.
  - **`16 / 20` exact-certified benchmarks superseded on the Dec 2026 public frontier** (the `14` arXiv-superseded codes plus `w = 6` `[[126, 14, 8]]` superseded by `codes/120-24-8-b.json` `[[120, 24, 8]]` [`2026-11-30`] and `w = 6` `[[252, 20, 10]]` superseded by `codes/196-28-10.json` [`2026-11-21`] and `codes/228-38-10.json`/`codes/240-40-10.json` [`2026-11-30`], all independently cross-verified by our own C++20 `exact_dist_bnb`).

![Exact-Distance-Certified Finite-Length CSS qLDPC Codes: 2026 Corpus and Code-Capacity Benchmarks](docs/figures/qldpc_pareto_hero.svg)

---

## Core Technical Contributions

1. **Closing the Exact-Certification Gap (`src/milp_certifier.py`, `src/exact_dist_bnb.cpp`):**
   Computing the exact minimum distance `d = min(d_X, d_Z)` of a CSS code is NP-hard. Across the `584` curated entries compiled from `20` primary 2021–2026 papers (`22,546+` surveyed codes), **`140 / 584` (`24.0%`)** — including **`78 / 270` (`28.9%`)** of weight-8 paper entries (`78 / 264 = 29.5%` prior to adding six exact Okada–Kasai contributed entries) — were originally published with randomized heuristic upper bounds (`QDistRnd`/`DistRandCSS`) only. Even after incorporating `62` exact certification backfills and `242` exact Pareto-frontier entries from `unitaryfoundation/qldpc-challenge` (`826` entries total), **`78 / 826` (`9.4%`)** — including **`50 / 374` (`13.4%`)** at weight 8 — remain uncertified. **No heuristic upper bound is ever reported as an exact distance in this repository.**
   - **Exact HiGHS MILP (`src/milp_certifier.py`):** Minimizes `sum_j v_j` over `v in {0, 1}^n` subject to `H_Z v = 2 y`, `<l, v> = 2 z + 1`, exact order-1 parity polytope cuts, Level-1/Level-2 root branching, and matrix-verified automorphism orbits (`mip_rel_gap = 0.0`, `398 / 1,304` orbit representatives in `1,278.4s` cumulative).
   - **Standalone C++20 Exact Branch-and-Bound (`src/exact_dist_bnb.cpp`):** Zero external dependencies; accepts certificate JSON directly (`./src/exact_dist_bnb certificates/<id>.json` or `--json`) as well as sparse text; exhaustively proves all `1,304 / 1,304` X/Z cosets with zero symmetry reduction in **`5.02s` cumulative** (`255×` faster than HiGHS, `20 / 20` exact agreement, strict parser rejecting malformed inputs with non-zero exit).

2. **Non-Abelian & Non-Normal Coset Lifted-Product Mechanism (`src/group_actions.py`, `src/qldpc_search.cpp`):**
   - Generates `1,274` exact commuting left/right permutation actions (`194` regular group actions + `1,080` non-normal coset actions `G/H` with nontrivial `N_G(H)/H`).
   - Proves that the high-rate `LP(1x2, 2x1)` template (`n = 5m`, `R = k/n >= 20%`) collapses to `d <= 4` over any Abelian group ring for weight-2 block entries due to commuting syzygies, and demonstrates how non-Abelian group lifts evade this ceiling down to stabilizer weight `w = 6` — yielding four `w = 6` codes (`[[160, 36, 6]]`, `[[200, 44, 6]]`, `[[240, 52, 6]]`, `[[280, 60, 6]]`, `R = 21.4%–22.5%`) with exact Tanner girths **`(8, 8)`, `(8, 8)`, `(4, 4)`, and `(6, 6)`** respectively — alongside `w = 7` `[[150, 33, 6]]` (distinct non-isomorphic frontier tie over `S_3 × C_5`) and `w = 6` non-normal `Coset-LP(2x2)` `[[252, 20, 10]]`.

3. **Matched Code-Capacity Depolarizing BP-OSD Benchmark Suite (`src/bposd_bench.cpp`, `results/bposd_benchmarks.json`):**
   - Evaluates all `20` certified codes alongside `6` standard baselines (`Bravyi2024` Half-Gross `[[72, 12, 6]]`, Gross `[[144, 12, 12]]`, and Rotated Surface Codes `[[25, 1, 5]]`–`[[121, 1, 11]]`) under identical code-capacity depolarizing noise (`10,000` shots/point, `14` grid points `p in [0.005, 0.22]`).
   - At `p = 5%`, Abelian `LP(2x2)` `[[240, 16, 14]]` (isomorphic to `Lee2026BR`) records **`10 / 10,000`** block errors vs. **`74 / 10,000`** for IBM Gross `[[144, 12, 12]]` (**`7.4×`** lower raw block error ratio; **`9.9×`** lower transformed per-logical error estimate `p_L(5%) = 6.25e-05` vs. `6.19e-04`, and **`28.8×`** lower than Surface-121 `1.80e-03`), with `0 / 10,000` observed failures through `p = 3%` (one-sided 95% binomial upper bound `1 - 0.05^{1/10000} = 3.00e-04`, i.e., `< 3.0 × 10^-4`). All decoding claims are strictly restricted to code-capacity noise.

---

### Complete Exact-Distance-Certified Portfolio (`20` Codes, Two-Tier Reconciled)

Every number below matches `certificates/*.json` and `results/certified_records_summary.json` verbatim. All 20 codes are mutually Pareto-optimal with each other, satisfy `d_X = d_Z = d`, have connected Tanner graphs, and achieve `20 / 20` exact agreement between SciPy HiGHS MILP and zero-symmetry C++20 BnB.

| Code ID | `w` | `[[n, k, d]]` | Girth `(X,Z)` | `k/n` | `kd^2/n` | Algebraic Family & Group | HiGHS MILP (orbits) | C++20 BnB | Tier 1 (arXiv) | Tier 2 (Full Public incl. `qecchallenge`) |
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

Cumulative certification totals across all `20` codes (`1,304` X/Z cosets): **`1,278.43s`** HiGHS MILP (`398` verified orbit reps) and **`5.02s`** C++20 Exact BnB (`1,304/1,304` zero-symmetry cosets, `20/20` exact match).

### Code-Capacity Depolarizing BP-OSD Benchmarks (`results/bposd_benchmarks.json`)

All 20 certified codes and 6 published baselines were evaluated under identical single-round **code-capacity** depolarizing noise (`src/bposd_bench.cpp`: Normalized Min-Sum BP with `alpha = 0.625`, `50` iterations + `OSD-CS2` with `lambda = 40`, `10,000` independent shots/point across `14` grid points `p in [0.005, 0.22]`). Both raw block error counts/rates `P_block(p)` and transformed per-logical error estimates `p_L(p) = 1 - (1 - P_block(p))^{1/k}` are reported; for `0 / 10,000` observed failures, the one-sided 95% binomial upper bound on `P_block` is `1 - 0.05^{1/10000} = 2.995e-04` (`< 3.0 × 10^-4`).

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

### Hardware Practicality & Tanner-Graph Structure (`src/hardware_analysis.py`)

All 20 codes have **connected** Tanner graphs (`num_components == 1`) and pass the **Euler bipartite thickness-2 necessary bound** (`|E| <= 2(2|V| - 4)`, so `euler_thickness_lower_bound == 2`), alongside exact check-weight distributions, qubit degrees, exact girths of `H_X` and `H_Z`, exact 4-cycle counts, and greedy **Brandes left–right planarity** (`networkx.check_planarity`) 2-layer planar edge coverage (`planar_2layer_coverage`):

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

### Verified 2021–2026 Public CSS Corpus (`results/literature_baseline.json`, v3.0)

| Weight `w` | Published/arXiv (`20` papers) | Paper Heur. UB (orig.) | `qecchallenge.com` Frontier Added | Combined Public Total | Current Exact-Certified | Remaining Heur. UB |
|---:|---:|---:|---:|---:|---:|---:|
| 6 | 145 | 37 (25.5%) | 115 | 260 | 243 | 17 (6.5%) |
| 7 | 169 | 25 (14.8%) | 23 | 192 | 181 | 11 (5.7%) |
| 8 | 270 | 78 (28.9%) | 104 | 374 | 324 | 50 (13.4%) |
| **Total** | **584** | **140 (24.0%)** | **242** | **826** | **748** | **78 (9.4%)** |

*(Exact scope filter: `n <= 300`, `w <= 8` (`w in {6, 7, 8}`), `k >= 2`, `d >= 2`, explicitly omitting `14` trivial `d = 1` Pareto tuples in `unitaryfoundation/qldpc-challenge` so all `242` community Pareto-frontier additions and `62` exact-certification backfills reproduce identically from commit `719d99facf6f`. In the original 19-paper 572-entry corpus prior to adding 6 exact `Nourozi2026` entries and 6 exact `Okada2026PP` contributed entries, weight-8 heuristic-only entries stood at `78 / 264 = 29.5%`. Sixty-two originally heuristic paper entries — including `Lin2024 [[192, 12, 14]]` — have since been certified exact in `unitaryfoundation/qldpc-challenge`.)*

<details>
<summary>20 primary 2021–2026 CSS baseline papers + Unitary Foundation qLDPC Challenge indexed in <code>results/literature_baseline.json</code></summary>

1. **Panteleev2021**: P. Panteleev & G. Kalachev, *Degenerate Quantum LDPC Codes With Good Finite Length Performance*, Quantum 5, 585 (2021), arXiv:1904.02703, DOI: `10.22331/q-2021-11-22-585`.
2. **Lin2024**: H.-K. Lin & L. P. Pryadko, *Quantum two-block group algebra codes*, Phys. Rev. A 109, 022407 (2024), arXiv:2306.16400, DOI: `10.1103/PhysRevA.109.022407` (+ `QEC-pages/2BGA-codes`; 57 entries later exact-certified in `UnitaryQLDPC2026`, including `w = 6 [[192, 12, 14]]`).
3. **Bravyi2024**: S. Bravyi et al., *High-threshold and low-overhead fault-tolerant quantum memory*, Nature 627, 778–782 (2024), arXiv:2308.07915, DOI: `10.1038/s41586-024-07107-7`.
4. **Voss2025**: L. Voss et al., *Multivariate Bicycle Codes*, Phys. Rev. A 111, L060401 (2025), arXiv:2406.19151, DOI: `10.1103/PhysRevA.111.L060401`.
5. **Eberhardt2024**: J. N. Eberhardt & V. Steffan, *Logical Operators and Fold-Transversal Gates of Bivariate Bicycle Codes*, arXiv:2407.03973 (2024).
6. **Wang2025**: M. Wang & F. Mueller, *Coprime Bivariate Bicycle Codes and Their Layouts on Cold Atoms*, Quantum (2025), arXiv:2408.10001.
7. **Liang2025**: Z. Liang et al., *Generalized Toric Codes on Twisted Tori for Quantum Error Correction*, PRX Quantum (2025), arXiv:2503.03827.
8. **Symons2025**: Symons et al., *Sequences of Bivariate Bicycle Codes from Covering Graphs*, arXiv:2511.13560 (2025).
9. **Khesin2026**: A. B. Khesin & J. Z. Lu, *Mirror codes: High-threshold quantum LDPC codes beyond the CSS regime*, arXiv:2603.05496 (2026) — CSS-equivalent Abelian mirror codes including exact `[[72, 6, 9]]` over `Z_8 × Z_9`.
10. **Galimova2026**: Galimova, *Independent Trivariate Bicycle Codes*, arXiv:2603.17703 (2026).
11. **CruzBenito2026**: Cruz-Benito et al., *Evolutionary Discovery of Bivariate Bicycle Codes with LLM-Guided Search*, arXiv:2606.02418 (2026).
12. **Aydin2026**: A. Aydin, I. Tamo & A. Barg, *Breaking the bicycle frame: Coset-based quantum LDPC codes*, arXiv:2606.17268 (2026).
13. **Okada2026PP**: K. Okada & K. Kasai, *Pair-Partition Constructions for CPM-Based Quantum LDPC Codes*, arXiv:2607.14091 (2026) — exact `w = 8` CPM pair-partition codes including contributed `[[104, 30, 8]]`, `[[136, 38, 8]]`, `[[152, 42, 8]]`, `[[184, 50, 10]]`, `[[232, 62, 12]]`, `[[248, 66, 12]]`, `[[296, 78, 12]]`.
14. **Hirasaki2026**: Y. Hirasaki & J. Y. Lee, *Lifting Lifted Product Codes*, arXiv:2607.28621 (2026) — exact `w = 6` `[[216, 12, 14]]`.
15. **Lu2026w8**: L. Lu, R. Yang & G. Guo, *Quantum bivariate bicycle codes with weight-8 checks surpassing the BB benchmark*, arXiv:2609.06572 (2026).
16. **Lee2026PP**: J. Y. Lee, K. Okada, N. Maskara, K. Kasai & H. Zhou, *Design Principles for Ultra-High-Rate Quantum Codes*, arXiv:2609.30069 (2026) — CSS `w = 8` `[[176, 48, 10]]` (plus non-CSS symplectically halved codes outside the CSS table scope).
17. **LiftedSurgery2026**: Tushar Pandey, *Lifted surgery for non-Abelian two-block group-algebra codes*, arXiv:2610.05307 (2026).
18. **Rajpurohit2026**: R. P. Rajpurohit, V. Lalitha & S. S. Garani, *Coset Lifted Product Codes: Constructing Quantum LDPC Codes from Non-Normal Subgroup Actions*, arXiv:2610.12782 (2026).
19. **Lee2026BR**: G. Lee, *Bicycle Race: small two-block codes on the Pareto frontier*, arXiv:2610.13880 (2026) — complete 262-tuple exact Pareto frontier in `w in {6, 7, 8}, n <= 300` from the 19,935-code `gideonlsx/bicycle-race` database.
20. **Nourozi2026**: V. Nourozi, R. Smarandache & D. G. M. Mitchell, *High-Girth QLDPC Codes from Circulant and Affine Permutation Matrices*, arXiv:2610.19451 (2026) — Construction I weight-6 girth-12 `[[6N, 2N+2, 6]]` exact-distance CSS family (`[[186, 64, 6]]`, `[[222, 76, 6]]`, `[[240, 82, 6]]`, `[[246, 84, 6]]`, `[[258, 88, 6]]`, `[[282, 96, 6]]`).
21. **UnitaryQLDPC2026**: Unitary Foundation QEC Challenge (`unitaryfoundation/qldpc-challenge` @ `719d99facf6f` / `qecchallenge.com`, Dec 2026; `4,158` public entries surveyed, `242` additional exact-certified Pareto-frontier community submissions and `62` exact-certification backfills).

**Related work outside `w in {6, 7, 8}` CSS table scope:**
- **Mitten2026**: A. Bhardwaj et al., *High-rate qLDPC processors*, arXiv:2607.28795 (2026) — weight-9 non-Abelian `LP(1x2, 2x1)` Mitten codes (`R = 20%`).
- **QEDist2026**: J. Y. Lee, *QEDist: Practical Exact Distance Certification for Stabilizer Codes*, arXiv:2611.21709 (2026).

</details>

---

## Limitations & Scope

- **Two-Tier 2026 Corpus Reconciliation (`v3.0`):** Reconciling against all `20` primary 2021–2026 papers (`584` curated entries from `22,546+` surveyed codes) yields `4 / 20` strictly undominated codes (`w=6 [[126,14,8]], [[160,36,6]], [[252,20,10]]`, `w=7 [[150,33,6]]`), `2 / 20` isomorphic frontier ties (`[[72,6,9]]`, `[[240,16,14]]`), and `14 / 20` superseded benchmarks. Reconciling further against the full `unitaryfoundation/qldpc-challenge` (`qecchallenge.com`, commit `719d99facf6f`, Dec 2026) community leaderboard (`4,158` public codes) yields `0 / 20` strictly undominated codes, `1 / 20` non-isomorphic exact-frontier tie (`w=7 [[150,33,6]]`), `3 / 20` isomorphic frontier ties (`[[72,6,9]]`, `[[160,36,6]]`, `[[240,16,14]]`), and `16 / 20` exact-certified benchmarks.
- **Independent Two-Solver Cross-Check vs. Peer Review:** Exact distance proofs are cross-verified across two independent algorithmic implementations (SciPy HiGHS MILP and zero-symmetry C++20 branch-and-bound); software self-consistency does not substitute for external peer review.
- **Bi-Planarity & Physical Routing:** Generic greedy Brandes left–right 2-layer packing (`networkx.check_planarity`) does not establish exact thickness-2 (`biplanar_verified = false` across all 20 codes; for reference, the same greedy heuristic packs `88.4%` of Bravyi `[[72, 12, 6]]` and `90.9%` of Bravyi `[[144, 12, 12]]`, whereas our sparser `LP12` `w = 6` codes reach `95.5%–97.4%`). Exact thickness-2 requires an explicit algebraic layout or non-local connectivity.
- **Code-Capacity vs. Circuit-Level Noise:** Our BP-OSD benchmarks evaluate single-round code-capacity depolarizing noise (`10,000` shots/point); full circuit-level syndrome-extraction depth, hook-error scheduling, and logical gate compilations depend on the target hardware platform.

---

## Verify & Run Locally

Build all three C++20 binaries with zero compiler warnings, run the 22-test automated suite, and verify all 20 certificates from scratch via exact C++20 Branch-and-Bound + structural GF(2) + 3-colored Tanner-graph isomorphism (`~5–7s` on 4–8 threads):

```bash
pip install -r requirements.txt
make clean && make all && make test && make verify-fast
```

Additional verification and standalone solver commands:

```bash
# Full independent two-solver verification (HiGHS MILP + C++20 BnB + colored Tanner isomorphism, all 20 codes, ~21–30 min):
make verify-all

# Standalone 3-colored Tanner-graph isomorphism audit on all 4 exact-frontier ties (pynauty or zero-dependency 1-WL IR):
make verify-iso

# Direct standalone C++20 exact distance proof on any JSON certificate (auto-detect or --json):
./src/exact_dist_bnb certificates/w6_n126_k14_d8_LP33_Z7rtimesZ3.json

# Exact HiGHS MILP + C++20 BnB spot-check on a single code:
python3 verify_qldpc_certificates.py --workers 4 --code w6_n160_k36_d6

# Note: passing BOTH --skip-milp and --skip-bnb runs structural GF(2) + isomorphism checks only and exits non-zero (code 2).
# Missing the compiled C++20 binary when BnB is requested also exits non-zero (code 1).

# Re-run all 26-code code-capacity BP-OSD depolarizing curves (10,000 shots/point):
python3 src/run_bposd_benchmarks.py 10000 8
```

### Repository Map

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
│   └── test_qldpc.py                  # 22-test automated pytest suite (dual solver parity, Tanner isomorphism, strict-int, portfolio-binding, -OB & spawn guards)
└── web/                               # Static React/Vite Explorer deployed to https://qldpc-codes.pages.dev
```

---

## Citation & License

If you use these certified quantum LDPC codes, dual exact distance provers, or benchmark artifacts, please cite the Zenodo preprint (concept DOI always resolves to the latest version):

> Chimdindu Denalex Orakwue (2026). *Exact-Distance-Certified Finite-Length Quantum LDPC Codes: Two-Solver Verification and Non-Abelian High-Rate Lifted Products*. Zenodo. https://doi.org/10.5281/zenodo.24727878

- **Preprint (Concept DOI — resolves to latest version):** [`https://doi.org/10.5281/zenodo.24727878`](https://doi.org/10.5281/zenodo.24727878) (v1 archive: [`10.5281/zenodo.24727879`](https://doi.org/10.5281/zenodo.24727879))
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
