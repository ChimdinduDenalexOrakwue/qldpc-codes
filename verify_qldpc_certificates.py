#!/usr/bin/env python3
"""
Standalone Verifier for Exact-Distance-Certified Finite-Length CSS qLDPC Codes.

Deterministically re-verifies every certificate in `certificates/*.json` from scratch,
strictly separating Structural GF(2) Checks from Exact Distance Proofs:

  Part A — Structural GF(2) & Metadata Checks:
    0. Canonical portfolio completeness & filename-to-spec binding:
         - Every certificate enforces cert["code_id"] == Path(cert_path).stem
           and, for canonical portfolio filenames, exact (n, k, d, d_X, d_Z, w)
           and two-tier Pareto status match against EXPECTED_PORTFOLIO_SPECS.
         - Unfiltered runs (no --code) require the exact 20-code canonical
           filename set (zero missing, extra, substituted, or duplicate code_ids).
    1. Matrix integrity & CSS commutativity: H_X H_Z^T == 0 (mod 2).
    2. Exact stabilizer weights (max_w == w), qubit degrees, and Tanner connectedness.
    3. Exact GF(2) ranks and code dimension k == n - rank(H_X) - rank(H_Z).
    4. Exact logical operator witnesses:
         - |witness_X| == d_X, H_Z witness_X == 0 (mod 2), witness_X not in rs(H_X).
         - |witness_Z| == d_Z, H_X witness_Z == 0 (mod 2), witness_Z not in rs(H_Z).
    5. Two-tier Pareto reconciliation against `results/literature_baseline.json`
       (scope: n <= 300, w in {6,7,8}, k >= 2, d >= 2; both published/arXiv papers
       alone and the full public corpus including unitaryfoundation/qldpc-challenge),
       including exact 3-colored Tanner-graph isomorphism verification on all
       exact-frontier parameter ties against `results/frontier_tie_comparators.json`
       via `src/tanner_isomorphism.py` (`pynauty` when installed, or zero-dependency
       exact 1-WL Individualization-Refinement fallback).

  Part B — Independent Exact Distance Proofs:
    6a. SciPy HiGHS MILP (mip_rel_gap=0.0, order-1 parity cuts, matrix-verified
        automorphism orbits) proving NO logical operator of weight < d exists.
    6b. Standalone C++20 Exact Branch-and-Bound prover (`src/exact_dist_bnb`,
        zero symmetry reduction across all 2k cosets).

Exit codes:
  0 — All structural checks AND every requested exact distance proof passed
      (with at least one exact distance solver actually executed).
  1 — Verification error, missing C++20 binary when BnB is requested, or invalid input.
  2 — Incomplete verification: structural GF(2) checks passed, but NO exact distance
      proofs were executed (e.g., both --skip-milp and --skip-bnb were set).

Usage:
  python3 verify_qldpc_certificates.py [--workers 4] [--skip-bnb] [--skip-milp] [--code <id>]
"""

from __future__ import annotations
import argparse
import glob
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import numpy as np

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO_DIR, "src"))

from milp_certifier import (
    gf2_rref,
    css_logical_bases,
    certify_css_distance_milp,
    verify_automorphisms,
)
from hardware_analysis import analyze_tanner_graph
from tanner_isomorphism import check_colored_tanner_isomorphism, load_frontier_tie_comparators


# Canonical 20-code certified portfolio specification: binds every canonical
# certificate filename stem to its exact code_id, CSS parameters, and two-tier
# 2021--2026 Pareto status so file substitution, renaming, duplication, or
# silent omission cannot pass verification.
EXPECTED_PORTFOLIO_SPECS: dict[str, dict[str, object]] = {
    "w6_n126_k14_d8_LP33_Z7rtimesZ3": {
        "code_id": "w6_n126_k14_d8_LP33_Z7rtimesZ3",
        "n": 126,
        "k": 14,
        "d": 8,
        "d_X": 8,
        "d_Z": 8,
        "w": 6,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "strictly_undominated_vs_published_arxiv_2026",
    },
    "w6_n160_k36_d6_LP12_Z8rtimesZ4": {
        "code_id": "w6_n160_k36_d6_LP12_Z8rtimesZ4",
        "n": 160,
        "k": 36,
        "d": 6,
        "d_X": 6,
        "d_Z": 6,
        "w": 6,
        "pareto_status_vs_all_2026": "frontier_isomorphic_2026",
        "pareto_status_vs_published_arxiv_2026": "strictly_undominated_vs_published_arxiv_2026",
    },
    "w6_n196_k12_d14_LP22_C7xC7": {
        "code_id": "w6_n196_k12_d14_LP22_C7xC7",
        "n": 196,
        "k": 12,
        "d": 14,
        "d_X": 14,
        "d_Z": 14,
        "w": 6,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
    "w6_n200_k44_d6_LP12_D4xC5": {
        "code_id": "w6_n200_k44_d6_LP12_D4xC5",
        "n": 200,
        "k": 44,
        "d": 6,
        "d_X": 6,
        "d_Z": 6,
        "w": 6,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
    "w6_n240_k16_d14_LP22_C6xC10": {
        "code_id": "w6_n240_k16_d14_LP22_C6xC10",
        "n": 240,
        "k": 16,
        "d": 14,
        "d_X": 14,
        "d_Z": 14,
        "w": 6,
        "pareto_status_vs_all_2026": "frontier_isomorphic_2026",
        "pareto_status_vs_published_arxiv_2026": "frontier_isomorphic_published_arxiv_2026",
    },
    "w6_n240_k52_d6_LP12_Z12rtimesZ4": {
        "code_id": "w6_n240_k52_d6_LP12_Z12rtimesZ4",
        "n": 240,
        "k": 52,
        "d": 6,
        "d_X": 6,
        "d_Z": 6,
        "w": 6,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
    "w6_n252_k20_d10_CosetLP22_Z21x2Z6": {
        "code_id": "w6_n252_k20_d10_CosetLP22_Z21x2Z6",
        "n": 252,
        "k": 20,
        "d": 10,
        "d_X": 10,
        "d_Z": 10,
        "w": 6,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "strictly_undominated_vs_published_arxiv_2026",
    },
    "w6_n280_k60_d6_LP12_Q8xC7": {
        "code_id": "w6_n280_k60_d6_LP12_Q8xC7",
        "n": 280,
        "k": 60,
        "d": 6,
        "d_X": 6,
        "d_Z": 6,
        "w": 6,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
    "w6_n72_k6_d9_Coset2BGA_D4xC18": {
        "code_id": "w6_n72_k6_d9_Coset2BGA_D4xC18",
        "n": 72,
        "k": 6,
        "d": 9,
        "d_X": 9,
        "d_Z": 9,
        "w": 6,
        "pareto_status_vs_all_2026": "frontier_isomorphic_2026",
        "pareto_status_vs_published_arxiv_2026": "frontier_isomorphic_published_arxiv_2026",
    },
    "w7_n150_k33_d6_LP12_S3xC5": {
        "code_id": "w7_n150_k33_d6_LP12_S3xC5",
        "n": 150,
        "k": 33,
        "d": 6,
        "d_X": 6,
        "d_Z": 6,
        "w": 7,
        "pareto_status_vs_all_2026": "frontier_nonisomorphic_tie_2026",
        "pareto_status_vs_published_arxiv_2026": "strictly_undominated_vs_published_arxiv_2026",
    },
    "w7_n192_k16_d13_2BGA_D4xC12": {
        "code_id": "w7_n192_k16_d13_2BGA_D4xC12",
        "n": 192,
        "k": 16,
        "d": 13,
        "d_X": 13,
        "d_Z": 13,
        "w": 7,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
    "w7_n192_k22_d8_LP33_C4wrC2": {
        "code_id": "w7_n192_k22_d8_LP33_C4wrC2",
        "n": 192,
        "k": 22,
        "d": 8,
        "d_X": 8,
        "d_Z": 8,
        "w": 7,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
    "w7_n240_k20_d12_LP22_Z15rtimesZ4": {
        "code_id": "w7_n240_k20_d12_LP22_Z15rtimesZ4",
        "n": 240,
        "k": 20,
        "d": 12,
        "d_X": 12,
        "d_Z": 12,
        "w": 7,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
    "w7_n240_k31_d8_LP23_S3xC5": {
        "code_id": "w7_n240_k31_d8_LP23_S3xC5",
        "n": 240,
        "k": 31,
        "d": 8,
        "d_X": 8,
        "d_Z": 8,
        "w": 7,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
    "w8_n160_k32_d8_LP12_Z16rtimesZ2": {
        "code_id": "w8_n160_k32_d8_LP12_Z16rtimesZ2",
        "n": 160,
        "k": 32,
        "d": 8,
        "d_X": 8,
        "d_Z": 8,
        "w": 8,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
    "w8_n200_k40_d8_LP12_Q8xC5": {
        "code_id": "w8_n200_k40_d8_LP12_Q8xC5",
        "n": 200,
        "k": 40,
        "d": 8,
        "d_X": 8,
        "d_Z": 8,
        "w": 8,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
    "w8_n210_k42_d9_LP12_Z21rtimesZ2": {
        "code_id": "w8_n210_k42_d9_LP12_Z21rtimesZ2",
        "n": 210,
        "k": 42,
        "d": 9,
        "d_X": 9,
        "d_Z": 9,
        "w": 8,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
    "w8_n240_k48_d9_LP12_Z24rtimesZ2": {
        "code_id": "w8_n240_k48_d9_LP12_Z24rtimesZ2",
        "n": 240,
        "k": 48,
        "d": 9,
        "d_X": 9,
        "d_Z": 9,
        "w": 8,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
    "w8_n240_k50_d8_LP12_GL23": {
        "code_id": "w8_n240_k50_d8_LP12_GL23",
        "n": 240,
        "k": 50,
        "d": 8,
        "d_X": 8,
        "d_Z": 8,
        "w": 8,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
    "w8_n270_k58_d9_LP12_Z9rtimesZ6": {
        "code_id": "w8_n270_k58_d9_LP12_Z9rtimesZ6",
        "n": 270,
        "k": 58,
        "d": 9,
        "d_X": 9,
        "d_Z": 9,
        "w": 8,
        "pareto_status_vs_all_2026": "dominated_by_late_2026_exact",
        "pareto_status_vs_published_arxiv_2026": "dominated_by_published_arxiv_exact_2026",
    },
}


def validate_portfolio_completeness(cert_paths: list[str]) -> None:
    """Require exact 20-code canonical certificate filename set on unfiltered runs."""
    stems = [Path(p).stem for p in cert_paths]
    expected_stems = set(EXPECTED_PORTFOLIO_SPECS.keys())
    if len(stems) != len(set(stems)):
        dups = sorted({s for s in stems if stems.count(s) > 1})
        raise ValueError(f"Duplicate certificate filenames detected: {dups}")
    stem_set = set(stems)
    missing = sorted(expected_stems - stem_set)
    extra = sorted(stem_set - expected_stems)
    if missing or extra or len(stems) != len(expected_stems):
        details: list[str] = []
        if missing:
            details.append(f"missing {len(missing)} canonical certificate(s): {missing}")
        if extra:
            details.append(f"unexpected {len(extra)} extra certificate(s): {extra}")
        raise ValueError(
            f"Portfolio completeness check failed (found {len(stems)}/{len(expected_stems)}): "
            + "; ".join(details)
        )


def _reject_json_constant(const: str) -> None:
    raise ValueError(f"Non-standard JSON numeric constant {const!r} is forbidden")


def _load_json_strict(path: str) -> object:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh, parse_constant=_reject_json_constant)


def _require_strict_int(val: object, name: str) -> int:
    """Strictly require a Python int (reject bool, float, str, None, etc.)."""
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(
            f"{name}: expected strict integer, got {type(val).__name__} ({val!r})"
        )
    return val


def _require_strict_pos_int(val: object, name: str) -> int:
    v = _require_strict_int(val, name)
    if v <= 0:
        raise ValueError(f"{name}: expected positive integer, got {v}")
    return v


def _require_strict_nonneg_int(val: object, name: str) -> int:
    v = _require_strict_int(val, name)
    if v < 0:
        raise ValueError(f"{name}: expected non-negative integer, got {v}")
    return v


def _require_strict_bool(val: object, name: str) -> bool:
    if not isinstance(val, bool):
        raise ValueError(
            f"{name}: expected strict boolean, got {type(val).__name__} ({val!r})"
        )
    return val


def _require_strict_number(val: object, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(
            f"{name}: expected finite number, got {type(val).__name__} ({val!r})"
        )
    fval = float(val)
    if not math.isfinite(fval):
        raise ValueError(f"{name}: expected finite number, got {val!r}")
    return fval


def _require_dict(val: object, name: str) -> dict:
    if not isinstance(val, dict):
        raise ValueError(
            f"{name}: expected JSON object, got {type(val).__name__}"
        )
    return val


def _require_list(val: object, name: str) -> list:
    if not isinstance(val, list):
        raise ValueError(
            f"{name}: expected JSON array, got {type(val).__name__}"
        )
    return val


def _require_strict_str(val: object, name: str) -> str:
    if not isinstance(val, str) or not val:
        raise ValueError(
            f"{name}: expected non-empty string, got {type(val).__name__} ({val!r})"
        )
    return val


def _find_bnb_binary(explicit_path: str | None = None) -> str:
    """Resolve C++20 exact_dist_bnb binary in src/exact_dist_bnb or sibling exact_dist_bnb."""
    if explicit_path is not None:
        return explicit_path
    candidates = [
        os.path.join(REPO_DIR, "src", "exact_dist_bnb"),
        os.path.join(REPO_DIR, "exact_dist_bnb"),
    ]
    for cand in candidates:
        if os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return candidates[0]


def rows_to_dense(rows: list[list[int]], n: int, name: str = "matrix") -> np.ndarray:
    n_int = _require_strict_pos_int(n, f"{name}.n")
    row_list = _require_list(rows, name)
    H = np.zeros((len(row_list), n_int), dtype=np.uint8)
    for i, supp in enumerate(row_list):
        supp_list = _require_list(supp, f"{name}[{i}]")
        seen: set[int] = set()
        for j, c in enumerate(supp_list):
            ci = _require_strict_int(c, f"{name}[{i}][{j}]")
            if not (0 <= ci < n_int):
                raise ValueError(f"{name}[{i}][{j}]: column index {ci} out of range [0, {n_int})")
            if ci in seen:
                raise ValueError(f"{name}[{i}]: duplicate column index {ci}")
            seen.add(ci)
            H[i, ci] = 1
    return H


def _parse_witness_support(raw: object, n: int, name: str) -> np.ndarray:
    n_int = _require_strict_pos_int(n, f"{name}.n")
    supp_list = _require_list(raw, name)
    vec = np.zeros(n_int, dtype=np.uint8)
    seen: set[int] = set()
    for idx, c in enumerate(supp_list):
        ci = _require_strict_int(c, f"{name}[{idx}]")
        if not (0 <= ci < n_int):
            raise ValueError(f"{name}[{idx}]: witness index {ci} out of range [0, {n_int})")
        if ci in seen:
            raise ValueError(f"{name}[{idx}]: duplicate witness index {ci}")
        seen.add(ci)
        vec[ci] = 1
    return vec


def _validate_baseline_entry(entry: object, idx: int) -> tuple[int, int, int, int, bool]:
    d_entry = _require_dict(entry, f"baseline_codes[{idx}]")
    ew = _require_strict_pos_int(d_entry["w"], f"baseline_codes[{idx}].w")
    en = _require_strict_pos_int(d_entry["n"], f"baseline_codes[{idx}].n")
    ek = _require_strict_pos_int(d_entry["k"], f"baseline_codes[{idx}].k")
    ed = _require_strict_pos_int(d_entry["d"], f"baseline_codes[{idx}].d")
    eexact = _require_strict_bool(d_entry["exact_distance"], f"baseline_codes[{idx}].exact_distance")
    return ew, en, ek, ed, eexact


def in_rowspace_gf2(vec: np.ndarray, H: np.ndarray) -> bool:
    """Exact check whether vec in rs(H) over GF(2)."""
    R, pivs = gf2_rref(H)
    w = (np.asarray(vec, dtype=np.uint8) & 1).copy()
    for row, pc in zip(R, pivs):
        if w[pc]:
            w ^= row
    return not bool(np.any(w))


def _check_pareto_tier(
    cid: str,
    w: int,
    n: int,
    k: int,
    d: int,
    hx_rows: list[list[int]],
    hz_rows: list[list[int]],
    pool: list[dict],
    claimed_status: str,
    tier_label: str,
    comparator_map: dict[tuple[int, int, int, int], list[dict]],
    source_tier_filter: str | None = None,
) -> dict | None:
    parsed_pool = []
    for idx, e in enumerate(_require_list(pool, f"{cid} [{tier_label}]: baseline pool")):
        ew, en, ek, ed, eexact = _validate_baseline_entry(e, idx)
        parsed_pool.append((ew, en, ek, ed, eexact, e))

    dom_all = [
        e for ew, en, ek, ed, _eexact, e in parsed_pool
        if ew <= w and en <= n and ek >= k and ed >= d
    ]
    dom_exact = [
        e for ew, en, ek, ed, eexact, e in parsed_pool
        if eexact and ew <= w and en <= n and ek >= k and ed >= d
    ]
    strict_dom_exact = [
        e for ew, en, ek, ed, eexact, e in parsed_pool
        if eexact and ew <= w and en <= n and ek >= k and ed >= d and (ew, en, ek, ed) != (w, n, k, d)
    ]
    exact_ties = [
        e for ew, en, ek, ed, eexact, e in parsed_pool
        if eexact and (ew, en, ek, ed) == (w, n, k, d)
    ]

    if claimed_status in (
        "strictly_undominated_vs_all_2026",
        "strictly_undominated_vs_published_arxiv_2026",
    ):
        if len(dom_all) != 0:
            raise ValueError(
                f"{cid} [{tier_label}]: Claimed {claimed_status}, but dominated by {dom_all}!"
            )
        return None
    elif claimed_status in (
        "strictly_undominated_vs_exact_2026",
        "strictly_undominated_vs_published_arxiv_exact_2026",
    ):
        if not (len(dom_exact) == 0 and len(dom_all) > 0):
            raise ValueError(
                f"{cid} [{tier_label}]: Claimed {claimed_status}, but dom_exact={dom_exact}, dom_all={dom_all}!"
            )
        return None
    elif claimed_status in (
        "frontier_isomorphic_2026",
        "frontier_isomorphic_published_arxiv_2026",
        "frontier_nonisomorphic_tie_2026",
        "frontier_nonisomorphic_tie_published_arxiv_2026",
    ):
        if not (len(strict_dom_exact) == 0 and len(exact_ties) > 0):
            raise ValueError(
                f"{cid} [{tier_label}]: Claimed {claimed_status}, but strict_dom_exact={strict_dom_exact}, exact_ties={exact_ties}!"
            )
        comps = comparator_map.get((w, n, k, d), [])
        if source_tier_filter is not None:
            comps = [c for c in comps if c.get("source_tier") == source_tier_filter]
        if len(comps) == 0:
            raise ValueError(
                f"{cid} [{tier_label}]: Claimed tied status {claimed_status}, but no external comparator "
                f"matrix found in results/frontier_tie_comparators.json for {(w, n, k, d)}!"
            )
        iso_results = []
        for comp_idx, comp in enumerate(comps):
            comp_d = _require_dict(comp, f"{cid} [{tier_label}]: comparator[{comp_idx}]")
            comp_id = _require_strict_str(
                comp_d["external_code_id"], f"{cid} [{tier_label}]: comparator[{comp_idx}].external_code_id"
            )
            comp_n = _require_strict_pos_int(
                comp_d["n"], f"{cid} [{tier_label}]: comparator[{comp_idx}].n"
            )
            comp_hx = rows_to_dense(
                comp_d["H_X_rows"], comp_n, name=f"{cid} [{tier_label}]: comparator[{comp_idx}].H_X_rows"
            )
            comp_hz = rows_to_dense(
                comp_d["H_Z_rows"], comp_n, name=f"{cid} [{tier_label}]: comparator[{comp_idx}].H_Z_rows"
            )
            if "m_X" in comp_d:
                comp_mx = _require_strict_pos_int(
                    comp_d["m_X"], f"{cid} [{tier_label}]: comparator[{comp_idx}].m_X"
                )
                if comp_hx.shape[0] != comp_mx:
                    raise ValueError(
                        f"{cid} [{tier_label}]: comparator[{comp_idx}].H_X_rows length {comp_hx.shape[0]} != m_X={comp_mx}"
                    )
            if "m_Z" in comp_d:
                comp_mz = _require_strict_pos_int(
                    comp_d["m_Z"], f"{cid} [{tier_label}]: comparator[{comp_idx}].m_Z"
                )
                if comp_hz.shape[0] != comp_mz:
                    raise ValueError(
                        f"{cid} [{tier_label}]: comparator[{comp_idx}].H_Z_rows length {comp_hz.shape[0]} != m_Z={comp_mz}"
                    )
            iso_results.append(
                {
                    "external_code_id": comp_id,
                    **check_colored_tanner_isomorphism(
                        n, hx_rows, hz_rows, comp_n, comp_d["H_X_rows"], comp_d["H_Z_rows"]
                    ),
                }
            )
        is_any_iso = any(r["isomorphic"] for r in iso_results)
        if claimed_status in (
            "frontier_isomorphic_2026",
            "frontier_isomorphic_published_arxiv_2026",
        ):
            if not is_any_iso:
                raise ValueError(
                    f"{cid} [{tier_label}]: Claimed {claimed_status}, but colored Tanner-graph isomorphism "
                    f"check against bundled comparator(s) returned isomorphic=False ({iso_results})!"
                )
        else:
            if is_any_iso:
                raise ValueError(
                    f"{cid} [{tier_label}]: Claimed {claimed_status}, but colored Tanner-graph isomorphism "
                    f"check found an isomorphic external comparator ({iso_results})!"
                )
        return {
            "tier": tier_label,
            "claimed_status": claimed_status,
            "isomorphic": is_any_iso,
            "engine": iso_results[0]["engine"],
            "comparators": [r["external_code_id"] for r in iso_results],
        }
    elif claimed_status in (
        "dominated_by_late_2026_exact",
        "dominated_by_published_arxiv_exact_2026",
    ):
        if len(strict_dom_exact) == 0:
            raise ValueError(
                f"{cid} [{tier_label}]: Claimed {claimed_status}, but no strictly dominating exact code found!"
            )
        return None
    else:
        raise ValueError(f"{cid} [{tier_label}]: Unknown status {claimed_status!r}")


def verify_single_certificate(
    cert_path: str,
    baseline_codes: list[dict],
    workers: int = 4,
    time_limit: float = 300.0,
    run_milp: bool = True,
    run_bnb: bool = True,
    bnb_bin: str | None = None,
    comparator_map: dict[tuple[int, int, int, int], list[dict]] | None = None,
) -> dict:
    t0 = time.perf_counter()
    cert_path_obj = Path(cert_path)
    file_stem = cert_path_obj.stem
    cert = _require_dict(_load_json_strict(cert_path), cert_path_obj.name)
    cid = _require_strict_str(cert["code_id"], f"{cert_path_obj.name}: code_id")
    if cid != file_stem:
        raise ValueError(
            f"{cert_path_obj.name}: filename stem {file_stem!r} does not match "
            f"certificate code_id {cid!r} (possible file substitution or rename)"
        )
    params = _require_dict(cert["parameters"], f"{cid}: parameters")
    n = _require_strict_pos_int(params["n"], f"{cid}: parameters.n")
    k_claimed = _require_strict_pos_int(params["k"], f"{cid}: parameters.k")
    d_claimed = _require_strict_pos_int(params["d"], f"{cid}: parameters.d")
    dX_claimed = _require_strict_pos_int(params["d_X"], f"{cid}: parameters.d_X")
    dZ_claimed = _require_strict_pos_int(params["d_Z"], f"{cid}: parameters.d_Z")
    w_claimed = _require_strict_pos_int(params["w"], f"{cid}: parameters.w")

    canonical_spec = EXPECTED_PORTFOLIO_SPECS.get(file_stem)
    if canonical_spec is not None:
        if cid != canonical_spec["code_id"]:
            raise ValueError(
                f"{cid}: code_id {cid!r} does not match canonical spec {canonical_spec['code_id']!r}"
            )
        actual_params = (n, k_claimed, d_claimed, dX_claimed, dZ_claimed, w_claimed)
        expected_params = (
            canonical_spec["n"],
            canonical_spec["k"],
            canonical_spec["d"],
            canonical_spec["d_X"],
            canonical_spec["d_Z"],
            canonical_spec["w"],
        )
        if actual_params != expected_params:
            raise ValueError(
                f"{cid}: parameters (n, k, d, d_X, d_Z, w)={actual_params} do not match "
                f"canonical portfolio spec {expected_params} for {file_stem!r}"
            )

    for opt_int_key in ("row_weight", "col_weight", "tanner_automorphism_group_order"):
        if opt_int_key in params:
            _require_strict_pos_int(params[opt_int_key], f"{cid}: parameters.{opt_int_key}")
        if opt_int_key in cert:
            _require_strict_pos_int(cert[opt_int_key], f"{cid}: {opt_int_key}")
    for opt_num_key in ("rate", "kd2_over_n"):
        if opt_num_key in params:
            _require_strict_number(params[opt_num_key], f"{cid}: parameters.{opt_num_key}")

    mats = _require_dict(cert["parity_check_matrices"], f"{cid}: parity_check_matrices")
    mats_n = _require_strict_pos_int(mats["n"], f"{cid}: parity_check_matrices.n")
    if mats_n != n:
        raise ValueError(f"{cid}: parity_check_matrices.n={mats_n} != {n}")
    m_x = _require_strict_pos_int(mats["m_X"], f"{cid}: parity_check_matrices.m_X")
    m_z = _require_strict_pos_int(mats["m_Z"], f"{cid}: parity_check_matrices.m_Z")
    HX = rows_to_dense(mats["H_X_rows"], n, name=f"{cid}: parity_check_matrices.H_X_rows")
    HZ = rows_to_dense(mats["H_Z_rows"], n, name=f"{cid}: parity_check_matrices.H_Z_rows")
    if HX.shape != (m_x, n):
        raise ValueError(f"{cid}: HX.shape={HX.shape} != ({m_x}, {n})")
    if HZ.shape != (m_z, n):
        raise ValueError(f"{cid}: HZ.shape={HZ.shape} != ({m_z}, {n})")

    # 1. Exact CSS commutativity
    comm = (HX.astype(np.int64) @ HZ.T.astype(np.int64)) & 1
    if np.any(comm):
        raise ValueError(f"{cid}: H_X H_Z^T != 0 (mod 2)!")

    # 2. Exact row weights, connectedness & optional hardware_metrics strict validation
    hw = analyze_tanner_graph(HX, HZ, check_biplanar=False)
    if hw["max_check_weight"] != w_claimed:
        raise ValueError(f"{cid}: max_w={hw['max_check_weight']} != {w_claimed}")
    if not hw["connected"]:
        raise ValueError(f"{cid}: Tanner graph is NOT connected (components={hw['num_components']})!")

    if "hardware_metrics" in cert and cert["hardware_metrics"] is not None:
        hm = _require_dict(cert["hardware_metrics"], f"{cid}: hardware_metrics")
        hw_int_keys = (
            "n",
            "m_X",
            "m_Z",
            "max_check_weight",
            "min_check_weight",
            "max_X_check_weight",
            "max_Z_check_weight",
            "max_qubit_degree",
            "min_qubit_degree",
            "num_components",
            "girth_X",
            "girth_Z",
            "four_cycles_X",
            "four_cycles_Z",
            "four_cycles_combined",
            "tanner_vertices",
            "tanner_edges",
            "euler_thickness_lower_bound",
            "row_weight",
            "col_weight",
            "tanner_automorphism_group_order",
        )
        for hk in hw_int_keys:
            if hk in hm:
                hval = _require_strict_nonneg_int(hm[hk], f"{cid}: hardware_metrics.{hk}")
                if hk in hw and hval != hw[hk]:
                    raise ValueError(f"{cid}: hardware_metrics.{hk}={hval} != recomputed {hw[hk]}")
        for bk in ("connected", "biplanar_verified"):
            if bk in hm:
                bval = _require_strict_bool(hm[bk], f"{cid}: hardware_metrics.{bk}")
                if bk == "connected" and bval != hw["connected"]:
                    raise ValueError(f"{cid}: hardware_metrics.connected={bval} != recomputed {hw['connected']}")
        for fk in ("mean_check_weight", "mean_qubit_degree", "planar_2layer_coverage"):
            if fk in hm:
                _require_strict_number(hm[fk], f"{cid}: hardware_metrics.{fk}")

    # 3. Exact GF(2) ranks & k, plus strict automorphism validation (even under --skip-milp)
    k_exact, LX, LZ = css_logical_bases(HX, HZ)
    if k_exact != k_claimed:
        raise ValueError(f"{cid}: k={k_exact} != {k_claimed}")

    auts = cert.get("verified_automorphisms", None)
    if auts is not None:
        aut_list = _require_list(auts, f"{cid}: verified_automorphisms")
        for a_idx, perm in enumerate(aut_list):
            perm_list = _require_list(perm, f"{cid}: verified_automorphisms[{a_idx}]")
            for p_idx, entry in enumerate(perm_list):
                ei = _require_strict_int(entry, f"{cid}: verified_automorphisms[{a_idx}][{p_idx}]")
                if not (0 <= ei < n):
                    raise ValueError(
                        f"{cid}: verified_automorphisms[{a_idx}][{p_idx}]={ei} out of range [0, {n})"
                    )
        verify_automorphisms(HX, HZ, aut_list)

    # 4. Exact witness verification (strict integers, bounds, no duplicates)
    exact_wit = _require_dict(cert["exact_witnesses"], f"{cid}: exact_witnesses")
    wit_x_supp = _require_list(exact_wit["witness_X"], f"{cid}: exact_witnesses.witness_X")
    wit_z_supp = _require_list(exact_wit["witness_Z"], f"{cid}: exact_witnesses.witness_Z")
    vx = _parse_witness_support(wit_x_supp, n, f"{cid}: exact_witnesses.witness_X")
    vz = _parse_witness_support(wit_z_supp, n, f"{cid}: exact_witnesses.witness_Z")

    if len(wit_x_supp) != dX_claimed or int(vx.sum()) != dX_claimed:
        raise ValueError(f"{cid}: |witness_X|={int(vx.sum())} != {dX_claimed}")
    if len(wit_z_supp) != dZ_claimed or int(vz.sum()) != dZ_claimed:
        raise ValueError(f"{cid}: |witness_Z|={int(vz.sum())} != {dZ_claimed}")
    if min(dX_claimed, dZ_claimed) != d_claimed:
        raise ValueError(f"{cid}: d={d_claimed} != min(d_X={dX_claimed}, d_Z={dZ_claimed})")
    if np.any((HZ.astype(np.int64) @ vx.astype(np.int64)) & 1):
        raise ValueError(f"{cid}: H_Z @ witness_X != 0!")
    if np.any((HX.astype(np.int64) @ vz.astype(np.int64)) & 1):
        raise ValueError(f"{cid}: H_X @ witness_Z != 0!")
    if in_rowspace_gf2(vx, HX):
        raise ValueError(f"{cid}: witness_X is a trivial stabilizer in rs(H_X)!")
    if in_rowspace_gf2(vz, HZ):
        raise ValueError(f"{cid}: witness_Z is a trivial stabilizer in rs(H_Z)!")

    # Optional metadata sections: strict integer/boolean validation when present
    if "dual_certification" in cert and cert["dual_certification"] is not None:
        dc = _require_dict(cert["dual_certification"], f"{cid}: dual_certification")
        for solver_key, int_keys, num_keys in (
            (
                "highs_milp",
                ("d", "d_X", "d_Z", "verified_automorphisms_count", "orbit_reps_X", "orbit_reps_Z", "tanner_automorphism_group_order"),
                ("total_elapsed_sec",),
            ),
            (
                "cpp_bnb",
                ("d", "d_X", "d_Z", "nodes_X", "nodes_Z"),
                ("elapsed_sec",),
            ),
        ):
            if solver_key in dc and dc[solver_key] is not None:
                sec = _require_dict(dc[solver_key], f"{cid}: dual_certification.{solver_key}")
                if "exact_proven" in sec:
                    _require_strict_bool(sec["exact_proven"], f"{cid}: dual_certification.{solver_key}.exact_proven")
                for ik in int_keys:
                    if ik in sec and sec[ik] is not None:
                        _require_strict_nonneg_int(sec[ik], f"{cid}: dual_certification.{solver_key}.{ik}")
                for nk in num_keys:
                    if nk in sec and sec[nk] is not None:
                        _require_strict_number(sec[nk], f"{cid}: dual_certification.{solver_key}.{nk}")

    if "bposd_benchmark" in cert and cert["bposd_benchmark"] is not None:
        bp = _require_dict(cert["bposd_benchmark"], f"{cid}: bposd_benchmark")
        if "shots_per_p" in bp and bp["shots_per_p"] is not None:
            _require_strict_pos_int(bp["shots_per_p"], f"{cid}: bposd_benchmark.shots_per_p")
        if "pseudo_threshold_p0" in bp and bp["pseudo_threshold_p0"] is not None:
            _require_strict_number(bp["pseudo_threshold_p0"], f"{cid}: bposd_benchmark.pseudo_threshold_p0")
        if "points" in bp and bp["points"] is not None:
            pts = _require_list(bp["points"], f"{cid}: bposd_benchmark.points")
            for pi, pt in enumerate(pts):
                pt_d = _require_dict(pt, f"{cid}: bposd_benchmark.points[{pi}]")
                for ik in ("block_fails", "x_fails", "z_fails"):
                    if ik in pt_d and pt_d[ik] is not None:
                        _require_strict_nonneg_int(pt_d[ik], f"{cid}: bposd_benchmark.points[{pi}].{ik}")

    # 5. Independent two-tier Pareto + colored Tanner-graph isomorphism audit
    if comparator_map is None:
        comparator_map = load_frontier_tie_comparators(REPO_DIR)
    lc = _require_dict(cert["literature_comparison"], f"{cid}: literature_comparison")
    for count_key in (
        "dominating_published_arxiv_exact_count",
        "strictly_dominating_published_arxiv_exact_count",
        "published_arxiv_exact_tie_count",
        "dominating_published_exact_count",
        "strictly_dominating_published_exact_count",
        "exact_parameter_tie_count",
        "dominating_published_all_count",
    ):
        if count_key in lc and lc[count_key] is not None:
            _require_strict_nonneg_int(lc[count_key], f"{cid}: literature_comparison.{count_key}")
    claimed_all = _require_strict_str(
        lc["pareto_status_vs_all_2026"], f"{cid}: literature_comparison.pareto_status_vs_all_2026"
    )
    iso_all = _check_pareto_tier(
        cid,
        w_claimed,
        n,
        k_claimed,
        d_claimed,
        mats["H_X_rows"],
        mats["H_Z_rows"],
        baseline_codes,
        claimed_all,
        "full_public_2026",
        comparator_map,
        source_tier_filter=None,
    )

    claimed_pub = lc.get("pareto_status_vs_published_arxiv_2026")
    iso_pub = None
    if claimed_pub is not None:
        claimed_pub = _require_strict_str(
            claimed_pub, f"{cid}: literature_comparison.pareto_status_vs_published_arxiv_2026"
        )
        pub_pool = [e for e in baseline_codes if e.get("source_tier", "published_arxiv") == "published_arxiv"]
        iso_pub = _check_pareto_tier(
            cid,
            w_claimed,
            n,
            k_claimed,
            d_claimed,
            mats["H_X_rows"],
            mats["H_Z_rows"],
            pub_pool,
            claimed_pub,
            "published_arxiv_2026",
            comparator_map,
            source_tier_filter="published_arxiv",
        )

    if canonical_spec is not None:
        exp_all = canonical_spec["pareto_status_vs_all_2026"]
        if claimed_all != exp_all:
            raise ValueError(
                f"{cid}: pareto_status_vs_all_2026={claimed_all!r} does not match "
                f"canonical portfolio spec {exp_all!r}"
            )
        exp_pub = canonical_spec["pareto_status_vs_published_arxiv_2026"]
        if claimed_pub != exp_pub:
            raise ValueError(
                f"{cid}: pareto_status_vs_published_arxiv_2026={claimed_pub!r} does not match "
                f"canonical portfolio spec {exp_pub!r}"
            )

    # 6a. Exact HiGHS MILP re-certification (with matrix-verified automorphisms)
    milp_sec = None
    milp_proven = False
    if run_milp:
        mres = certify_css_distance_milp(
            HX, HZ, witness_x=vx, witness_z=vz,
            automorphisms=auts,
            time_limit_per_task=time_limit, max_workers=workers, sparsify=True, verbose=False,
        )
        if mres.get("exact_proven") is not True:
            raise ValueError(f"{cid}: HiGHS MILP did NOT prove exact optimality!")
        m_dx = _require_strict_pos_int(mres["d_X"], f"{cid}: HiGHS d_X")
        m_dz = _require_strict_pos_int(mres["d_Z"], f"{cid}: HiGHS d_Z")
        m_d = _require_strict_pos_int(mres["d"], f"{cid}: HiGHS d")
        if m_dx != dX_claimed:
            raise ValueError(f"{cid}: HiGHS d_X={m_dx} != {dX_claimed}")
        if m_dz != dZ_claimed:
            raise ValueError(f"{cid}: HiGHS d_Z={m_dz} != {dZ_claimed}")
        if m_d != d_claimed:
            raise ValueError(f"{cid}: HiGHS d={m_d} != {d_claimed}")
        milp_sec = _require_strict_number(mres["total_elapsed_sec"], f"{cid}: HiGHS total_elapsed_sec")
        milp_proven = True

    # 6b. Independent C++20 Exact Branch-and-Bound cross-verification
    bnb_sec = None
    bnb_proven = False
    resolved_bnb = _find_bnb_binary(bnb_bin)
    if run_bnb:
        if not (os.path.isfile(resolved_bnb) and os.access(resolved_bnb, os.X_OK)):
            raise FileNotFoundError(
                f"C++20 exact_dist_bnb binary not found or not executable at '{resolved_bnb}'. "
                "Compile it with `make` (or `g++ -O3 -std=c++20 -pthread src/exact_dist_bnb.cpp -o src/exact_dist_bnb`)."
            )
        out = subprocess.check_output([resolved_bnb, "--json", cert_path, str(workers)], text=True)
        bres = _require_dict(json.loads(out, parse_constant=_reject_json_constant), f"{cid}: C++ BnB output")
        if bres.get("exact_proven") is not True:
            raise ValueError(f"{cid}: C++ BnB did not prove exact optimality!")
        b_n = _require_strict_pos_int(bres["n"], f"{cid}: BnB n")
        b_k = _require_strict_pos_int(bres["k"], f"{cid}: BnB k")
        b_dx = _require_strict_pos_int(bres["d_X"], f"{cid}: BnB d_X")
        b_dz = _require_strict_pos_int(bres["d_Z"], f"{cid}: BnB d_Z")
        b_d = _require_strict_pos_int(bres["d"], f"{cid}: BnB d")
        if b_n != n:
            raise ValueError(f"{cid}: BnB n={b_n} != {n}")
        if b_k != k_claimed:
            raise ValueError(f"{cid}: BnB k={b_k} != {k_claimed}")
        if b_dx != dX_claimed:
            raise ValueError(f"{cid}: BnB d_X={b_dx} != {dX_claimed}")
        if b_dz != dZ_claimed:
            raise ValueError(f"{cid}: BnB d_Z={b_dz} != {dZ_claimed}")
        if b_d != d_claimed:
            raise ValueError(f"{cid}: BnB d={b_d} != {d_claimed}")
        bnb_sec = _require_strict_number(bres["elapsed_sec"], f"{cid}: BnB elapsed_sec")
        bnb_proven = True

    return {
        "code_id": cid,
        "w": w_claimed,
        "n": n,
        "k": k_claimed,
        "d": d_claimed,
        "d_X": dX_claimed,
        "d_Z": dZ_claimed,
        "Q": round(k_claimed * d_claimed * d_claimed / n, 3),
        "pareto_status": claimed_all,
        "pareto_status_published_arxiv": claimed_pub,
        "isomorphism_audit_all": iso_all,
        "isomorphism_audit_published_arxiv": iso_pub,
        "structural_passed": True,
        "milp_proven": milp_proven,
        "bnb_proven": bnb_proven,
        "milp_sec": milp_sec,
        "bnb_sec": bnb_sec,
        "total_sec": round(time.perf_counter() - t0, 3),
        "verified": bool(milp_proven or bnb_proven),
    }


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Standalone verifier for finite-length CSS qLDPC certificates (structural GF(2) checks + colored Tanner-graph isomorphism + exact distance proofs)"
    )
    ap.add_argument("--workers", type=int, default=4, help="Parallel workers for HiGHS/BnB cosets")
    ap.add_argument("--time-limit", type=float, default=300.0, help="MILP per-coset time limit (s)")
    ap.add_argument("--skip-bnb", action="store_true", help="Skip C++20 BnB solver (still requires HiGHS MILP for exit 0)")
    ap.add_argument("--skip-milp", action="store_true", help="Skip HiGHS MILP solver (still requires C++20 BnB for exit 0)")
    ap.add_argument("--code", type=str, default=None, help="Verify only certificates matching substring")
    args = ap.parse_args()

    if args.workers < 1:
        print(f"ERROR: --workers must be >= 1, got {args.workers}", file=sys.stderr)
        return 1
    if not math.isfinite(args.time_limit) or args.time_limit <= 0:
        print(f"ERROR: --time-limit must be finite and > 0, got {args.time_limit}", file=sys.stderr)
        return 1

    run_milp = not args.skip_milp
    run_bnb = not args.skip_bnb

    bnb_bin = _find_bnb_binary()
    if run_bnb and not (os.path.isfile(bnb_bin) and os.access(bnb_bin, os.X_OK)):
        print(
            f"ERROR: Requested C++20 exact distance prover binary is missing at '{bnb_bin}'.\n"
            "Build it first with `make` (or `g++ -O3 -std=c++20 -pthread src/exact_dist_bnb.cpp -o src/exact_dist_bnb`), "
            "or pass `--skip-bnb` to run HiGHS MILP only.",
            file=sys.stderr,
        )
        return 1

    base_path = os.path.join(REPO_DIR, "results", "literature_baseline.json")
    try:
        base_doc = _require_dict(_load_json_strict(base_path), os.path.basename(base_path))
        baseline_codes = _require_list(base_doc["codes"], "literature_baseline.json: codes")
        for idx, entry in enumerate(baseline_codes):
            _validate_baseline_entry(entry, idx)
        comparator_map = load_frontier_tie_comparators(REPO_DIR)
    except Exception as exc:
        print(f"ERROR loading reference baseline/comparator data: {exc}", file=sys.stderr)
        return 1
    if args.code is not None and not args.code.strip():
        print("ERROR: --code must be a non-empty string when provided.", file=sys.stderr)
        return 1

    cert_paths = sorted(glob.glob(os.path.join(REPO_DIR, "certificates", "*.json")))
    if args.code is not None:
        cert_paths = [p for p in cert_paths if args.code in os.path.basename(p)]
        if not cert_paths:
            print(f"ERROR: No certificate files matching --code {args.code!r} found in certificates/", file=sys.stderr)
            return 1
    else:
        try:
            validate_portfolio_completeness(cert_paths)
        except Exception as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1

    print(f"Verifying {len(cert_paths)} qLDPC certificates against {len(baseline_codes)} public baseline entries (scope: n<=300, w in {{6,7,8}}, k>=2, d>=2)...")
    print(f"{'Code ID':42s} {'w':>2s} {'[[n,k,d]]':>14s} {'Q':>7s} {'GF(2)':>6s} {'MILP(s)':>9s} {'BnB(s)':>8s} {'Tier-2 / Tier-1 Status'}")
    print("-" * 120)
    t_all = time.perf_counter()
    results = []
    seen_code_ids: dict[str, str] = {}
    for cp in cert_paths:
        try:
            r = verify_single_certificate(
                cp,
                baseline_codes,
                workers=args.workers,
                time_limit=args.time_limit,
                run_milp=run_milp,
                run_bnb=run_bnb,
                bnb_bin=bnb_bin,
                comparator_map=comparator_map,
            )
        except Exception as exc:
            print(f"ERROR verifying {os.path.basename(cp)}: {exc}", file=sys.stderr)
            return 1
        cid = r["code_id"]
        if cid in seen_code_ids:
            print(
                f"ERROR verifying {os.path.basename(cp)}: duplicate code_id {cid!r} "
                f"(already loaded from {seen_code_ids[cid]})",
                file=sys.stderr,
            )
            return 1
        seen_code_ids[cid] = os.path.basename(cp)
        results.append(r)
        ms = f"{r['milp_sec']:.2f}" if r["milp_proven"] else "skip"
        bs = f"{r['bnb_sec']:.3f}" if r["bnb_proven"] else "skip"
        tag_map = {
            "strictly_undominated_vs_all_2026": "FRONTIER-ALL",
            "strictly_undominated_vs_exact_2026": "FRONTIER-EXACT",
            "frontier_nonisomorphic_tie_2026": "FRONTIER-NONISO-TIE",
            "frontier_isomorphic_2026": "FRONTIER-ISO-TIE",
            "dominated_by_late_2026_exact": "BENCHMARK",
        }
        pub_map = {
            "strictly_undominated_vs_published_arxiv_2026": "arXiv:FRONTIER",
            "frontier_isomorphic_published_arxiv_2026": "arXiv:ISO-TIE",
            "dominated_by_published_arxiv_exact_2026": "arXiv:BENCHMARK",
        }
        t2 = tag_map.get(r["pareto_status"], r["pareto_status"])
        t1 = pub_map.get(r["pareto_status_published_arxiv"] or "", "")
        status_col = f"{t2} ({t1})" if t1 else t2
        param_str = f"[[{r['n']},{r['k']},{r['d']}]]"
        print(f"{r['code_id']:42s} {r['w']:2d} {param_str:>14s} {r['Q']:7.2f} {'PASS':>6s} {ms:>9s} {bs:>8s} {status_col}")

    total_n = len(results)
    n_struct = sum(1 for r in results if r["structural_passed"])
    n_milp = sum(1 for r in results if r["milp_proven"])
    n_bnb = sum(1 for r in results if r["bnb_proven"])
    iso_audits = [r["isomorphism_audit_all"] for r in results if r["isomorphism_audit_all"] is not None]
    n_iso_true = sum(1 for a in iso_audits if a["isomorphic"])
    n_iso_false = sum(1 for a in iso_audits if not a["isomorphic"])
    iso_engines = sorted({a["engine"] for a in iso_audits})
    elapsed = time.perf_counter() - t_all

    print("-" * 120)
    print(f"Structural GF(2) Checks:  {n_struct}/{total_n} PASSED (CSS orthogonality, weights, connectedness, k, witnesses, two-tier Pareto)")
    if iso_audits:
        print(
            f"Colored Tanner Isom.:     {len(iso_audits)}/{len(iso_audits)} FRONTIER TIES VERIFIED "
            f"({n_iso_true} isomorphic, {n_iso_false} non-isomorphic; engine={','.join(iso_engines)})"
        )
    milp_label = f"{n_milp}/{total_n} PROVEN" if run_milp else "SKIPPED (--skip-milp)"
    bnb_label = f"{n_bnb}/{total_n} PROVEN" if run_bnb else "SKIPPED (--skip-bnb)"
    print(f"Exact Distance Proofs:    HiGHS MILP {milp_label} | C++20 BnB {bnb_label} (elapsed {elapsed:.2f}s)")

    # Never report exit 0 when NO exact distance proofs ran!
    if not run_milp and not run_bnb:
        print(
            "INCOMPLETE VERIFICATION: Structural GF(2) checks passed, but NO exact distance solver was executed "
            "(both --skip-milp and --skip-bnb were set). Re-run without skipping both solvers to prove exact distances.",
            file=sys.stderr,
        )
        return 2

    if args.code is None:
        expected_ids = set(EXPECTED_PORTFOLIO_SPECS.keys())
        if len(results) != len(expected_ids) or set(seen_code_ids.keys()) != expected_ids:
            print(
                f"ERROR: Portfolio verification incomplete: verified {len(results)}/{len(expected_ids)} "
                f"distinct canonical codes.",
                file=sys.stderr,
            )
            return 1

    if (run_milp and n_milp != total_n) or (run_bnb and n_bnb != total_n):
        print("ERROR: One or more requested exact distance proofs did not complete.", file=sys.stderr)
        return 1

    if run_milp and run_bnb:
        print(f"VERIFICATION COMPLETE: {total_n}/{total_n} certificates passed structural GF(2) checks and independent two-solver exact distance proofs (0 discrepancies).")
    else:
        solver_name = "HiGHS MILP" if run_milp else "C++20 BnB"
        other_name = "C++20 BnB" if run_milp else "HiGHS MILP"
        print(f"SINGLE-SOLVER VERIFICATION COMPLETE: {total_n}/{total_n} certificates passed structural GF(2) checks and exact {solver_name} distance proofs ({other_name} skipped by flag).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
