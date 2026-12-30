"""Dual-mode (`-B` and `PYTHONOPTIMIZE=1 -OB`, `-p no:cacheprovider`) Verification Suite
for qLDPC v6.1 PlanarCrossing (`IsThin`) Crossing-Bond Capacity Tile Partitioning.

Verifies:
  - ZERO `ast.Assert` nodes across ALL owned production and test files (`_check()` only),
  - ZERO host-path, username, secret/API-key, or internal jargon raw bytes (incl. JSON receipt),
  - Exact combinatorial bipartite crossing count invariants (K_{2,2}, complete reversals,
    monotone non-crossing sets, shared-endpoint invariance),
  - Exact Greene-Kleitman RSK optimality theorem vs explicit 2-layer min-cost flow seam
    decomposition (0 intra-layer crossings + exact cardinality match across random & real seams),
  - Exact tile partition bijectivity & strict hardware capacity balance on all 10 certified
    non-Abelian CSS codes across all 8 methods (incl. fair Stage-2 baselines `spectral_rsk4`,
    `kl_rsk8`, `kl_rsk8_inits`) for both 2-tile and 4-tile architectures,
  - Exact 2-tile degeneracy (`ac = bd = 0`, `planar_crossing == kl_rsk8_inits`) and honest
    2-tile `[KILL]` (`passes_2tile_criterion: false`),
  - Exact 95% Wilson CI and two-proportion z-score / two-sided p-value statistical helpers,
  - Exact closed-subgroup Rankin-Selberg & char-2 `im cap ker == 0` direct-sum guard
    (exact integer Burnside counts on `Sp(2, F_2)` witnesses, explicit `None` rejection on
    char-2 isotropic `im cap ker > 0` and non-closed truncated inputs),
  - Bit-exact deterministic replay across independent runs,
  - End-to-end `--smoke` benchmark JSON receipt & kill-criteria native-boolean schema audit.
"""

from __future__ import annotations

import ast
import getpass
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import List

import numpy as np

QLDPC_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = QLDPC_DIR.parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from open_problems.experiments_colab_transfers.qldpc_photonic_monodromy import (
    FLAGSHIP_CERT_FILES,
    load_certified_codes,
)
from open_problems.qldpc_codes.v6_planar_crossing_partition import (
    FAIR_BASELINES,
    METHODS_ORDER,
    build_all_method_partitions,
    build_tanner_graph,
    compute_diagonal_crossing_rank,
    compute_rankin_selberg_frame_potential,
    count_bipartite_crossings,
    evaluate_tile_partition,
    exact_2layer_seam_routing_explicit,
    exact_2layer_seam_routing_fast,
    main as run_planar_main,
    rsk_k_lis_size,
    two_proportion_z_test,
    verify_tile_partition_bijective,
    wilson_ci_95,
)


def _check(cond: bool, msg: str = "") -> None:
    """Unconditional assertion helper immune to `PYTHONOPTIMIZE=1 -OB`."""
    if not cond:
        raise AssertionError(msg)


OWNED_PY_FILES = (
    QLDPC_DIR / "v6_planar_crossing_partition.py",
    QLDPC_DIR / "tests" / "test_v6_planar_crossing_partition.py",
)
RECEIPT_JSON_PATH = QLDPC_DIR / "results" / "v6_planar_crossing_partition.json"

_HOST_MARKERS = ("/" + "Users/", "/" + "home/")
_JARGON_PATTERNS = (
    re.compile(r"\b" + "scout" + r"-batch\b", re.IGNORECASE),
    re.compile(r"\b" + "swar" + r"m_wait\b"),
    re.compile(r"\b" + "Kill" + r"[- ]Gate\b", re.IGNORECASE),
    re.compile(r"\b" + "Zero" + r"-Trust\b", re.IGNORECASE),
    re.compile(r"\b" + "Queue" + r" #\d+\b"),
    re.compile(r"\b" + "Rank" + r" #\d+\b"),
    re.compile(r"\b" + "Bet" + r" #\d+\b"),
    re.compile(r"\bBEGIN [A-Z ]*PRIVATE KEY\b"),
    re.compile(r"\bhf_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
)


def _active_usernames() -> List[str]:
    names: List[str] = []
    for cand in (os.environ.get("USER", ""), os.environ.get("LOGNAME", "")):
        if cand and len(cand) >= 4 and cand not in ("root", "user", "colab", "admin"):
            names.append(cand)
    try:
        u = getpass.getuser()
        if u and len(u) >= 4 and u not in ("root", "user", "colab", "admin") and u not in names:
            names.append(u)
    except Exception:
        pass
    return names


# ===========================================================================
# 1. Static AST Hygiene & Privacy Audits
# ===========================================================================

def test_zero_ast_assert_across_owned_files() -> None:
    for fpath in OWNED_PY_FILES:
        _check(fpath.exists(), f"Missing owned file: {fpath.name}")
        tree = ast.parse(fpath.read_text(encoding="utf-8"), filename=fpath.name)
        asserts = [node.lineno for node in ast.walk(tree) if isinstance(node, ast.Assert)]
        _check(len(asserts) == 0, f"Found ast.Assert in {fpath.name} at lines {asserts}")


def test_zero_host_path_username_secret_jargon_bytes() -> None:
    usernames = _active_usernames()
    files_to_scan = list(OWNED_PY_FILES)
    if RECEIPT_JSON_PATH.exists():
        files_to_scan.append(RECEIPT_JSON_PATH)
    for fpath in files_to_scan:
        raw = fpath.read_bytes()
        for hm in _HOST_MARKERS:
            _check(hm.encode("utf-8") not in raw, f"Host path marker leak in {fpath.name}")
        for u in usernames:
            _check(u.encode("utf-8") not in raw, f"Username raw-byte leak in {fpath.name}")
        txt = raw.decode("utf-8")
        for rx in _JARGON_PATTERNS:
            _check(rx.search(txt) is None, f"Forbidden secret/jargon pattern {rx.pattern} in {fpath.name}")


# ===========================================================================
# 2. Exact Crossing-Count & Greene-Kleitman RSK 2-Layer Routing Invariants
# ===========================================================================

def test_exact_bipartite_crossing_count_invariants() -> None:
    monotone = [(i, i) for i in range(10)]
    _check(count_bipartite_crossings(monotone) == 0, "Monotone matching must have 0 crossings")

    for m in (2, 5, 11):
        rev = [(i, m - 1 - i) for i in range(m)]
        _check(
            count_bipartite_crossings(rev) == m * (m - 1) // 2,
            f"Reversal of size {m} expected {m*(m-1)//2} crossings",
        )

    star_left = [(0, j) for j in range(8)]
    star_right = [(i, 0) for i in range(8)]
    _check(count_bipartite_crossings(star_left) == 0, "Left star must have 0 crossings")
    _check(count_bipartite_crossings(star_right) == 0, "Right star must have 0 crossings")

    a_sz, b_sz = 4, 5
    kab = [(i, j) for i in range(a_sz) for j in range(b_sz)]
    expected_kab = (a_sz * (a_sz - 1) // 2) * (b_sz * (b_sz - 1) // 2)
    _check(
        count_bipartite_crossings(kab) == expected_kab,
        f"K_{{4,5}} crossings mismatch: got {count_bipartite_crossings(kab)}, expected {expected_kab}",
    )


def test_rsk_greene_kleitman_and_explicit_2layer_flow_invariants() -> None:
    _check(rsk_k_lis_size([3, 6, 4, 5, 1, 2], k=2) == 5, "RSK failed on classic greedy counterexample")
    _check(rsk_k_lis_size([5, 4, 3, 2, 1], k=2) == 2, "Strictly decreasing sequence has 2-LIS == 2")
    _check(rsk_k_lis_size([1, 2, 2, 3, 3], k=2) == 5, "Weakly increasing sequence fits completely")

    rng = np.random.default_rng(123)
    for trial in range(12):
        n_a = int(rng.integers(6, 16))
        n_b = int(rng.integers(6, 16))
        edges_set = set()
        for _ in range(int(rng.integers(12, 40))):
            edges_set.add((int(rng.integers(0, n_a)), 100 + int(rng.integers(0, n_b))))
        elist = sorted(edges_set)
        exp = exact_2layer_seam_routing_explicit(elist)
        cr_f, ov_f = exact_2layer_seam_routing_fast(elist)
        _check(exp["crossings"] == cr_f, f"Trial {trial}: crossing mismatch fast vs explicit")
        _check(len(exp["overflow"]) == ov_f, f"Trial {trial}: overflow mismatch fast vs explicit")
        _check(
            len(exp["layer1"]) + len(exp["layer2"]) + len(exp["overflow"]) == len(elist),
            f"Trial {trial}: explicit partition lost edges",
        )
        _check(
            len(exp["layer1"]) + len(exp["layer2"]) == exp["rsk_optimal_planar_count"],
            f"Trial {trial}: explicit flow did not hit RSK optimum",
        )


# ===========================================================================
# 3. Exact Tile Partition Bijectivity, Fair Baselines & 2-Tile Degeneracy
# ===========================================================================

def test_tile_partition_bijectivity_fair_baselines_and_2tile_degeneracy() -> None:
    codes = load_certified_codes(REPO_ROOT, smoke=False)
    _check(len(codes) == len(FLAGSHIP_CERT_FILES), f"Expected 10 codes, got {len(codes)}")
    tier0_cnt = sum(1 for c in codes if c.native_gate_tier.startswith("tier0"))
    _check(tier0_cnt == 4, f"Expected 4 tier0 codes, got {tier0_cnt}")

    for req_method in ("spectral_rsk4", "kl_rsk8", "kl_rsk8_inits", "planar_crossing"):
        _check(req_method in METHODS_ORDER, f"Missing required method {req_method} in METHODS_ORDER")

    for idx, code in enumerate(codes):
        tg = build_tanner_graph(code)
        for num_tiles in (2, 4):
            parts = build_all_method_partitions(tg, num_tiles=num_tiles, seed=42 + idx)
            _check(tuple(parts.keys()) == METHODS_ORDER, "Missing method key")
            if num_tiles == 2:
                # On 2 tiles ac=bd=0: planar_crossing reduces identically to kl_rsk8_inits
                _check(
                    np.array_equal(parts["planar_crossing"], parts["kl_rsk8_inits"]),
                    f"{code.code_id}: 2-tile planar_crossing must equal kl_rsk8_inits",
                )
            for m_name, part in parts.items():
                bal = verify_tile_partition_bijective(part, tg.n, tg.v_tot, num_tiles)
                _check(bal["bijective_and_balanced"] is True, f"{code.code_id}/{m_name} not balanced")
                if idx < 2:
                    ev = evaluate_tile_partition(tg, part, num_tiles=num_tiles, include_arrays=True)
                    _check(
                        ev["crossing_bond_capacity_ac_bd"] == ev["ac_edges"] * ev["bd_edges"],
                        "ac*bd identity violated",
                    )
                    _check(
                        ev["diag_links"] == ev["ac_edges"] + ev["bd_edges"],
                        "diag_links identity violated",
                    )
                    _check(
                        ev["exact_crossing_count"] == ev["crossing_bond_capacity_ac_bd"] + ev["seam_crossings"],
                        "exact_crossing_count identity violated",
                    )
                    _check(
                        ev["nonplanar_photonic_links"]
                        == ev["diag_links"] + ev["seam_overflow_2layer"] + ev["intra_tile_overflow_2layer"],
                        "nonplanar_photonic_links decomposition violated",
                    )
                    _check(
                        int(ev["loc_deg"].sum() + ev["nl_deg"].sum()) == ev["total_edges"],
                        "Per-qubit local + nonplanar degree sum != total_edges",
                    )
                    _check(ev["cut_rank"] >= 0, "Negative cut_rank")
                    if num_tiles == 2:
                        _check(
                            ev["ac_edges"] == 0 and ev["bd_edges"] == 0 and ev["crossing_bond_capacity_ac_bd"] == 0,
                            "2-tile must have ac=bd=0",
                        )
                    else:
                        r_ac = compute_diagonal_crossing_rank(code, part, 0, 2)
                        r_bd = compute_diagonal_crossing_rank(code, part, 1, 3)
                        _check(
                            r_ac == ev["alg_crossing_rank_r_AC"] and r_bd == ev["alg_crossing_rank_r_BD"],
                            "Diagonal algebraic crossing-rank mismatch",
                        )


def test_deterministic_replay_partition_and_evaluation() -> None:
    codes = load_certified_codes(REPO_ROOT, smoke=True)
    tg = build_tanner_graph(codes[0])
    p_run1 = build_all_method_partitions(tg, num_tiles=4, seed=77)
    p_run2 = build_all_method_partitions(tg, num_tiles=4, seed=77)
    for m_name in METHODS_ORDER:
        _check(np.array_equal(p_run1[m_name], p_run2[m_name]), f"Non-deterministic partition for {m_name}")
        ev1 = evaluate_tile_partition(tg, p_run1[m_name], num_tiles=4, include_arrays=False)
        ev2 = evaluate_tile_partition(tg, p_run2[m_name], num_tiles=4, include_arrays=False)
        _check(ev1 == ev2, f"Non-deterministic evaluation for {m_name}")


# ===========================================================================
# 4. Exact 95% Wilson CI & Two-Proportion Z-Test Statistical Invariants
# ===========================================================================

def test_wilson_ci_and_two_proportion_z_test() -> None:
    # Audited 4-tile pooled PC vs spectral numbers: 693/20000 vs 981/20000
    ci_pc = wilson_ci_95(693, 20000)
    _check(abs(ci_pc[0] - 0.032203) < 1e-5 and abs(ci_pc[1] - 0.037276) < 1e-5, f"Wilson CI PC mismatch: {ci_pc}")
    ci_spec = wilson_ci_95(981, 20000)
    _check(
        abs(ci_spec[0] - 0.046141) < 1e-5 and abs(ci_spec[1] - 0.052132) < 1e-5,
        f"Wilson CI spectral mismatch: {ci_spec}",
    )

    st = two_proportion_z_test(693, 20000, 981, 20000)
    _check(abs(st["z_score"] - (-7.1911)) < 1e-3, f"z_score mismatch: {st}")
    _check(abs(st["p_value_two_sided"] - 6.426e-13) < 2e-14, f"p_value mismatch: {st}")
    _check(st["significant_better_p_lt_005"] is True, "Must flag significant better")
    _check(st["significant_worse_p_lt_005"] is False, "Must not flag significant worse")

    # Symmetry check
    st_rev = two_proportion_z_test(981, 20000, 693, 20000)
    _check(abs(st_rev["z_score"] + st["z_score"]) < 1e-9, "Swapped z_score must negate")
    _check(abs(st_rev["p_value_two_sided"] - st["p_value_two_sided"]) < 1e-18, "Swapped p must match")
    _check(st_rev["significant_worse_p_lt_005"] is True, "Swapped must flag worse")

    # Zero-variance degenerate cases
    st_zero = two_proportion_z_test(0, 100, 0, 100)
    _check(st_zero["z_score"] == 0.0 and st_zero["p_value_two_sided"] == 1.0, f"Zero-var failed: {st_zero}")
    st_one = two_proportion_z_test(100, 100, 100, 100)
    _check(st_one["z_score"] == 0.0 and st_one["p_value_two_sided"] == 1.0, f"One-var failed: {st_one}")


# ===========================================================================
# 5. Exact Closed-Subgroup Rankin-Selberg & Char-2 im cap ker == 0 Guard
# ===========================================================================

def test_rankin_selberg_exact_sp2_and_char2_isotropic_and_nonclosed_guards() -> None:
    # 1) Trivial subgroup {I} on k=2 (dim=4): global F2 = 16 (log2=4), RS = 225; active blocked as trivial
    eye4 = np.eye(4, dtype=np.uint8)
    m_triv = compute_rankin_selberg_frame_potential([eye4], k=2, closure_exact=True)
    _check(abs(m_triv["log2_frame_potential_F2"] - 4.0) < 1e-6, f"Trivial F2 mismatch: {m_triv}")
    _check(abs(m_triv["log2_rankin_selberg_RS"] - math.log2(225.0)) < 1e-4, f"Trivial RS mismatch: {m_triv}")
    _check(m_triv["active_symplectic_dim"] == 0 and m_triv["im_cap_ker_dim"] == 0, "Trivial dims mismatch")
    _check(m_triv["active_subspace_status"] == "trivial_subgroup", f"Bad trivial status: {m_triv}")
    _check(m_triv["F2_active_subspace"] is None and m_triv["RS_active_subspace"] is None, "Trivial active must be None")

    # 2) Full Sp(2, F_2) = S_3 (order 6) on k=1: EXACT integer F2 = 2, RS = 2, im cap ker == 0!
    s_mat = np.array([[1, 1], [0, 1]], dtype=np.uint8)
    v_mat = np.array([[1, 0], [1, 1]], dtype=np.uint8)
    sp2_elems = [
        np.eye(2, dtype=np.uint8),
        s_mat,
        v_mat,
        (s_mat @ v_mat) & 1,
        (v_mat @ s_mat) & 1,
        (s_mat @ v_mat @ s_mat) & 1,
    ]
    m_sp2 = compute_rankin_selberg_frame_potential(sp2_elems, k=1, closure_exact=True)
    _check(m_sp2["im_dim"] == 2 and m_sp2["im_cap_ker_dim"] == 0 and m_sp2["symplectic_gram_rank"] == 2, f"Bad Sp2 dims: {m_sp2}")
    _check(m_sp2["active_subspace_direct_sum_valid"] is True, "Sp(2) direct sum must be valid")
    _check(m_sp2["F2_active_subspace"] == 2 and isinstance(m_sp2["F2_active_subspace"], int), f"Sp(2) F2 != int 2: {m_sp2}")
    _check(m_sp2["RS_active_subspace"] == 2 and isinstance(m_sp2["RS_active_subspace"], int), f"Sp(2) RS != int 2: {m_sp2}")
    _check(m_sp2["exact_active_2design"] is True and m_sp2["exact_sp2_active_2design"] is True, "Sp(2) 2-design flag failed")

    # 3) Embedded Sp(2) x {I_4} inside Sp(6, F_2) (k=3): im cap ker == 0, exact integer F2=2, RS=2!
    emb_elems = []
    for g in sp2_elems:
        big = np.eye(6, dtype=np.uint8)
        big[0, 0] = g[0, 0]
        big[0, 3] = g[0, 1]
        big[3, 0] = g[1, 0]
        big[3, 3] = g[1, 1]
        emb_elems.append(big)
    m_emb = compute_rankin_selberg_frame_potential(emb_elems, k=3, closure_exact=True)
    _check(m_emb["im_dim"] == 2 and m_emb["im_cap_ker_dim"] == 0, f"Embedded Sp(2) dims mismatch: {m_emb}")
    _check(m_emb["F2_active_subspace"] == 2 and m_emb["RS_active_subspace"] == 2, f"Embedded Sp(2) active != 2: {m_emb}")
    _check(m_emb["exact_sp2_active_2design"] is True, "Embedded Sp(2) must pass exact_sp2_active_2design")
    _check(abs(m_emb["log2_frame_potential_F2"] - 5.0) < 1e-6, "Global log2(F2) must be 4 + 1 = 5.0")

    # 4) Char-2 isotropic Borel transvection subgroup {I, S} on k=1: im == ker (im_cap_ker_dim == 1 > 0)!
    # MUST refuse active-subspace division instead of emitting bogus fraction 3/2!
    m_iso = compute_rankin_selberg_frame_potential([np.eye(2, dtype=np.uint8), s_mat], k=1, closure_exact=True)
    _check(m_iso["im_dim"] == 1 and m_iso["im_cap_ker_dim"] == 1 and m_iso["symplectic_gram_rank"] == 0, f"Isotropic dims wrong: {m_iso}")
    _check(m_iso["active_subspace_direct_sum_valid"] is False, "Char-2 isotropic subgroup must fail direct-sum guard")
    _check(m_iso["active_subspace_status"] == "char2_isotropic_overlap_im_cap_ker_gt_0", f"Wrong status: {m_iso}")
    _check(m_iso["F2_active_subspace"] is None and m_iso["RS_active_subspace"] is None, "Must NOT emit fractional active counts")
    _check(m_iso["exact_active_2design"] is False, "Isotropic subgroup is not a 2-design")

    # 5) Non-closed truncated subgroup guard (`closure_exact=False`): MUST block all F2/RS values!
    m_trunc = compute_rankin_selberg_frame_potential(sp2_elems[:4], k=1, closure_exact=False)
    _check(m_trunc["closure_exact"] is False, "closure_exact flag mismatch")
    _check(m_trunc["active_subspace_status"] == "non_closed_truncated", f"Bad truncated status: {m_trunc}")
    _check(m_trunc["log2_frame_potential_F2"] is None and m_trunc["log2_rankin_selberg_RS"] is None, "Truncated global must be None")
    _check(m_trunc["F2_active_subspace"] is None and m_trunc["RS_active_subspace"] is None, "Truncated active must be None")
    _check(m_trunc["exact_active_2design"] is False, "Truncated group cannot be certified 2-design")


# ===========================================================================
# 6. End-to-End `--smoke` CLI & JSON Receipt Schema + Honest 2-Tile [KILL] Audit
# ===========================================================================

def test_end_to_end_smoke_cli_fair_ablation_and_honest_2tile_kill(tmp_path: Path) -> None:
    out_json = tmp_path / "smoke_v6_planar_crossing_partition.json"
    rc = run_planar_main([
        "--smoke",
        "--seed", "42",
        "--shots-4tile", "80",
        "--shots-2tile", "60",
        "--osd-lambda", "10",
        "--out-json", str(out_json),
    ])
    _check(rc == 0, f"Smoke CLI exited with rc={rc}")
    _check(out_json.exists() and out_json.stat().st_size > 2000, "Smoke JSON receipt missing or too small")

    raw = out_json.read_text(encoding="utf-8")
    payload = json.loads(raw)
    _check(payload["smoke"] is True, "smoke must be native Python bool True")
    _check(len(payload["codes_evaluated"]) == 4, "Smoke run must evaluate 4 codes")
    _check(len(payload["arch_4tile"]["per_code"]) == 4, "4-tile per_code count mismatch")
    _check(len(payload["arch_2tile"]["per_code"]) == 4, "2-tile per_code count mismatch")

    # Verify all 8 methods including fair Stage-2 baselines have paired BP-OSD & Wilson CIs
    for arch_key, expected_shots in (("arch_4tile", 80), ("arch_2tile", 60)):
        arch = payload[arch_key]
        for m_name in METHODS_ORDER:
            _check(m_name in arch["method_totals"], f"{arch_key}: missing {m_name} in method_totals")
            mt = arch["method_totals"][m_name]
            _check(mt["total_syndrome_verified_shots"] == 4 * expected_shots, f"{arch_key}/{m_name}: shot count mismatch")
            _check(len(mt["pooled_block_ler_ci95"]) == 2, f"{arch_key}/{m_name}: missing pooled Wilson CI")
        for b_key in list(FAIR_BASELINES) + ["per_code_best_classic_baseline", "per_code_best_stage2_baseline"]:
            _check(b_key in arch["pooled_stats_pc_vs_baselines"], f"{arch_key}: missing pooled stat {b_key}")
            ps = arch["pooled_stats_pc_vs_baselines"][b_key]
            _check("z_score" in ps and "p_value_two_sided" in ps and "ci95_a" in ps and "ci95_b" in ps,
                   f"{arch_key}/{b_key}: missing statistical test keys")
        for row in arch["per_code"]:
            for m_name in METHODS_ORDER:
                _check(row["methods"][m_name]["bposd"]["syndrome_verified_shots"] == expected_shots,
                       f"{arch_key}/{row['code_id']}/{m_name}: per-code shot mismatch")
            for b_key in list(FAIR_BASELINES) + ["per_code_best_classic_baseline", "per_code_best_stage2_baseline"]:
                _check(b_key in row["stats_pc_vs_baselines"], f"{arch_key}/{row['code_id']}: missing stat {b_key}")

    # Honest 2-tile [KILL] verification
    kc = payload["kill_criteria"]
    for bool_key in (
        "photonic_link_reduction_ge_10pct_4tile",
        "crossing_count_reduction_ge_10pct_4tile",
        "bposd_ler_equal_or_better_4tile",
        "strict_both_nl_and_crossing_and_ler_pass_4tile",
        "passes_2tile_criterion",
        "overall_pass",
    ):
        _check(isinstance(kc[bool_key], bool), f"Kill criterion {bool_key} is not native bool")
    _check(kc["passes_2tile_criterion"] is False, "2-tile MUST honestly fail (passes_2tile_criterion: false)")
    _check(kc["verdict_2tile"] == "KILL", f"2-tile verdict must be KILL, got {kc['verdict_2tile']}")
    _check(kc["verdict"] in ("PASS", "KILL"), f"Unexpected verdict: {kc['verdict']}")

    # Exact Rankin-Selberg audit: no truncated combined closure, 2 exact Sp(2) witnesses, no invalid fractions
    rs = payload["rankin_selberg_v61_ergodicity"]
    _check(rs["audited_v61_total_noncommuting_pairs"] == 112102, "Expected 112,102 audited v6.1 pairs")
    _check(rs["truncated_combined_closure_omitted"] is True, "Must mark truncated combined closure omitted")
    _check("mean_log2_RS_drop_v61_vs_v6" not in rs["summary"], "Broken -4.607 truncated RS drop must be removed")
    _check(rs["summary"]["exact_sp2_active_2design_witness_count"] == 2, f"Expected 2 Sp(2) witnesses: {rs['summary']}")
    _check(
        rs["summary"]["exact_sp2_active_2design_witness_codes"]
        == ["w6_n72_k6_d9_Coset2BGA_D4xC18", "w7_n192_k22_d8_LP33_C4wrC2"],
        f"Unexpected Sp(2) witness codes: {rs['summary']}",
    )
    for row in rs["per_code"]:
        _check("v61_nonabelian_combined" not in row, "Truncated v61_nonabelian_combined must be removed")
        for grp_k in ("v5_static", "v6_abelian_SV", "v61_witness_L1_L2"):
            g_rec = row[grp_k]
            if g_rec["active_subspace_direct_sum_valid"]:
                _check(g_rec["closure_exact"] is True and g_rec["im_cap_ker_dim"] == 0, f"Invalid direct sum in {grp_k}")
                if g_rec["F2_active_subspace"] is not None:
                    _check(isinstance(g_rec["F2_active_subspace"], int), f"Non-integer F2_active in {grp_k}")
                if g_rec["RS_active_subspace"] is not None:
                    _check(isinstance(g_rec["RS_active_subspace"], int), f"Non-integer RS_active in {grp_k}")
            else:
                _check(
                    g_rec["F2_active_subspace"] is None and g_rec["RS_active_subspace"] is None,
                    f"Blocked group {grp_k} must emit None for active F2/RS",
                )

    # Zero host-path or username leaks in smoke JSON receipt
    for hm in _HOST_MARKERS:
        _check(hm not in raw, "Host path leak in smoke JSON receipt")
    for u in _active_usernames():
        _check(u not in raw, "Username leak in smoke JSON receipt")


def test_regenerated_full_receipt_fair_ablation_and_honest_2tile_kill() -> None:
    _check(RECEIPT_JSON_PATH.exists(), f"Missing full receipt: {RECEIPT_JSON_PATH.name}")
    raw = RECEIPT_JSON_PATH.read_text(encoding="utf-8")
    payload = json.loads(raw)

    _check(payload["smoke"] is False, "Full receipt must have smoke=False")
    _check(len(payload["codes_evaluated"]) == 10, "Full receipt must evaluate all 10 certified codes")
    _check(len(payload["tier0_codes_evaluated"]) == 4, "Full receipt must evaluate all 4 tier0 codes")

    # 4-tile: 2,000 shots/code = 20,000 pooled across all 8 methods incl. kl_rsk8 & spectral_rsk4
    a4 = payload["arch_4tile"]
    _check(a4["shots_per_code_method"] == 2000, "4-tile must use 2,000 shots/code")
    for m_name in METHODS_ORDER:
        mt = a4["method_totals"][m_name]
        _check(mt["total_syndrome_verified_shots"] == 20000, f"4-tile/{m_name}: expected 20,000 verified shots")
        _check(len(mt["pooled_block_ler_ci95"]) == 2, f"4-tile/{m_name}: missing Wilson CI")
    _check(a4["method_totals"]["planar_crossing"]["total_nonplanar_photonic_links"] == 218, "4-tile PC NL != 218")
    _check(a4["method_totals"]["kl_rsk8"]["total_nonplanar_photonic_links"] == 365, "4-tile kl_rsk8 NL != 365")
    _check(a4["method_totals"]["kl_rsk8_inits"]["total_nonplanar_photonic_links"] == 317, "4-tile kl_rsk8_inits NL != 317")
    _check(a4["method_totals"]["spectral_rsk4"]["total_nonplanar_photonic_links"] == 386, "4-tile spectral_rsk4 NL != 386")

    # 2-tile: honest [KILL] (ac=bd=0, kl_rsk8=309 vs PC=308 -> 0.32% diff)
    a2 = payload["arch_2tile"]
    _check(a2["shots_per_code_method"] == 1000, "2-tile must use 1,000 shots/code")
    _check(a2["method_totals"]["kl_rsk8"]["total_nonplanar_photonic_links"] == 309, "2-tile kl_rsk8 NL != 309")
    _check(a2["method_totals"]["planar_crossing"]["total_nonplanar_photonic_links"] == 308, "2-tile PC NL != 308")
    _check(payload["kill_criteria"]["passes_2tile_criterion"] is False, "2-tile criterion must be False")
    _check(payload["kill_criteria"]["verdict_2tile"] == "KILL", "2-tile verdict must be KILL")

    # Rankin-Selberg: exact 2 Sp(2, F_2) witnesses, zero truncated combined closure, zero invalid fractions
    rs = payload["rankin_selberg_v61_ergodicity"]
    _check(rs["truncated_combined_closure_omitted"] is True, "Truncated closure must be omitted")
    _check("mean_log2_RS_drop_v61_vs_v6" not in rs["summary"], "Broken -4.607 drop must be absent")
    _check(rs["summary"]["exact_sp2_active_2design_witness_count"] == 2, "Expected exactly 2 Sp(2) witnesses")
    _check(rs["summary"]["char2_isotropic_overlap_witness_count"] == 7, "Expected 7 char-2 isotropic witnesses")
    _check(rs["summary"]["exact_nondegenerate_non_2design_witness_count"] == 1, "Expected 1 non-2-design nondeg witness")
    for row in rs["per_code"]:
        _check("v61_nonabelian_combined" not in row, "Truncated v61_nonabelian_combined must be absent")
        w = row["v61_witness_L1_L2"]
        if w["exact_sp2_active_2design"]:
            _check(w["subgroup_order"] == 6 and w["im_cap_ker_dim"] == 0, "Bad Sp(2) witness metadata")
            _check(w["F2_active_subspace"] == 2 and w["RS_active_subspace"] == 2, "Sp(2) witness must have F2=RS=2")
        elif w["im_cap_ker_dim"] > 0:
            _check(w["F2_active_subspace"] is None and w["RS_active_subspace"] is None, "Isotropic witness must emit None")

    # Zero PII/path leaks
    for hm in _HOST_MARKERS:
        _check(hm not in raw, "Host path leak in full JSON receipt")
    for u in _active_usernames():
        _check(u not in raw, "Username leak in full JSON receipt")
