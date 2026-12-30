#!/usr/bin/env python3
r"""
Exact CSS Quantum LDPC Distance Certifier using HiGHS MILP (via SciPy).

Matrix-verified exact certification pipeline:
  1. Independently verifies H_X @ H_Z^T == 0 (mod 2).
  2. Computes exact GF(2) ranks and k = n - rank(H_X) - rank(H_Z).
  3. Constructs canonical logical bases (L_X, L_Z) with L_X L_Z^T = I_k (mod 2),
     and sparsifies them modulo rs(H_X), rs(H_Z) while re-verifying full rank k.
  4. Optional Matrix-Verified Automorphism Orbit Reduction:
     Given candidate qubit permutations pi in S_n, independently verifies that
     EVERY pi is a bijection preserving exact row sets of H_X and H_Z. Then selects
     a minimal subset of orbit representatives S_Z (resp. S_X) and verifies by exact
     GF(2) RREF that Orbit_Aut(S_Z) spans the FULL k-dimensional logical space
     ker(H_X)/rs(H_Z) (rank([H_Z; Orbit(S_Z)]) == rank(H_Z) + k).
     By weight-preservation of permutations, proving no logical of weight <= d-1
     anticommutes with any representative in S_Z mathematically proves d_X >= d!
  5. Exact HiGHS MILP (mip_rel_gap = 0.0, exact binary/integer parity variables +
     order-1 parity polytope cuts v_{j0} - sum_{j in C\{j0}} v_j <= 0):
     For cutoff >= 8, applies exact root-branching partition on supp(l):
       Branch i fixes v_{l_0} = ... = v_{l_{i-1}} = 0, v_{l_i} = 1 (i = 0..|l|-1).
     Since <l, v> = 1 (mod 2) requires at least one v_{l_i} = 1, these |l| branches
     form an exact mutually exclusive exhaustive partition solved in parallel!
"""

from __future__ import annotations
import argparse
import concurrent.futures
import json
import multiprocessing
import sys
import time
import warnings
import numpy as np
from scipy import sparse
from scipy.optimize import milp, LinearConstraint, Bounds

warnings.filterwarnings("ignore", message="Unrecognized options detected")


def gf2_rref(mat: np.ndarray) -> tuple[np.ndarray, list[int]]:
    """Exact Gauss-Jordan RREF over GF(2). Returns (rref_matrix, pivot_cols)."""
    A = (np.asarray(mat, dtype=np.uint8) & 1).copy()
    m, n = A.shape
    pivots: list[int] = []
    r = 0
    for c in range(n):
        if r >= m:
            break
        nz = np.flatnonzero(A[r:, c])
        if len(nz) == 0:
            continue
        piv = r + int(nz[0])
        if piv != r:
            A[[r, piv]] = A[[piv, r]]
        mask = A[:, c].astype(bool)
        mask[r] = False
        if np.any(mask):
            A[mask] ^= A[r]
        pivots.append(c)
        r += 1
    return A[:r], pivots


def gf2_nullspace(mat: np.ndarray) -> np.ndarray:
    """Exact nullspace basis over GF(2). Returns (n - rank) x n uint8 matrix."""
    R, pivots = gf2_rref(mat)
    n = mat.shape[1]
    piv_set = set(pivots)
    free_cols = [c for c in range(n) if c not in piv_set]
    basis = np.zeros((len(free_cols), n), dtype=np.uint8)
    for idx, fc in enumerate(free_cols):
        basis[idx, fc] = 1
        for row_i, pc in enumerate(pivots):
            if R[row_i, fc]:
                basis[idx, pc] = 1
    return basis


def css_logical_bases(H_X: np.ndarray, H_Z: np.ndarray) -> tuple[int, np.ndarray, np.ndarray]:
    """Validate CSS commutativity and compute exact canonical (L_X, L_Z) with L_X L_Z^T = I_k."""
    HX = np.asarray(H_X, dtype=np.uint8) & 1
    HZ = np.asarray(H_Z, dtype=np.uint8) & 1
    n = HX.shape[1]
    if HZ.shape[1] != n:
        raise ValueError("H_X and H_Z column count mismatch")
    if np.any((HX.astype(np.int64) @ HZ.T.astype(np.int64)) & 1):
        raise ValueError("CSS commutativity FAILED: H_X H_Z^T != 0 (mod 2)")

    RX, pivX = gf2_rref(HX)
    RZ, pivZ = gf2_rref(HZ)
    k = n - len(pivX) - len(pivZ)
    if k <= 0:
        return k, np.zeros((0, n), dtype=np.uint8), np.zeros((0, n), dtype=np.uint8)

    def extract_quotient(ker: np.ndarray, R_stab: np.ndarray, piv_stab: list[int]) -> np.ndarray:
        cur_rows = list(R_stab)
        cur_pivs = list(piv_stab)
        out = []
        for v in ker:
            w = v.copy()
            for row, pc in zip(cur_rows, cur_pivs):
                if w[pc]:
                    w ^= row
            nz = np.flatnonzero(w)
            if len(nz) > 0:
                out.append(v.copy())
                cur_rows.append(w)
                cur_pivs.append(int(nz[0]))
                if len(out) == k:
                    break
        return np.array(out, dtype=np.uint8)

    LX = extract_quotient(gf2_nullspace(HZ), RX, pivX)
    LZ = extract_quotient(gf2_nullspace(HX), RZ, pivZ)

    M = (LX.astype(np.int64) @ LZ.T.astype(np.int64)) & 1
    aug = np.concatenate([M.astype(np.uint8), np.eye(k, dtype=np.uint8)], axis=1)
    aug_rref, pivM = gf2_rref(aug)
    if len(pivM) != k or pivM[-1] >= k:
        raise RuntimeError("Logical pairing matrix LX LZ^T is singular over GF(2)!")
    M_inv = aug_rref[:, k:]
    LZ = ((M_inv.T.astype(np.int64) @ LZ.astype(np.int64)) & 1).astype(np.uint8)

    if np.any((HZ.astype(np.int64) @ LX.T.astype(np.int64)) & 1):
        raise RuntimeError("Canonical logical basis LX failed H_Z orthogonality!")
    if np.any((HX.astype(np.int64) @ LZ.T.astype(np.int64)) & 1):
        raise RuntimeError("Canonical logical basis LZ failed H_X orthogonality!")
    if not np.array_equal((LX.astype(np.int64) @ LZ.T.astype(np.int64)) & 1, np.eye(k, dtype=np.int64)):
        raise RuntimeError("Canonical logical pairing LX LZ^T != I_k!")
    return k, LX, LZ


def _require_strict_int(val: object, name: str) -> int:
    """Strictly validate that val is a Python int (reject bool, float, str, None, etc.)."""
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(
            f"{name}: expected strict integer, got {type(val).__name__} ({val!r})"
        )
    return val


def verify_automorphisms(H_X: np.ndarray, H_Z: np.ndarray, perms: list[list[int]]) -> list[list[int]]:
    """
    Matrix-level verification of qubit permutation automorphisms pi in S_n.
    Every returned permutation is proven to be a bijection preserving the exact
    row sets of BOTH H_X and H_Z.
    """
    if not isinstance(perms, (list, tuple)):
        raise ValueError(
            f"verified_automorphisms must be a list of permutations, got {type(perms).__name__}"
        )
    n = H_X.shape[1]
    hx_set = {tuple(np.flatnonzero(r).tolist()) for r in H_X}
    hz_set = {tuple(np.flatnonzero(r).tolist()) for r in H_Z}
    verified = []
    ident = list(range(n))
    seen = set()
    clean_perms: list[list[int]] = [ident]
    for p_idx, p in enumerate(perms):
        if not isinstance(p, (list, tuple)):
            raise ValueError(
                f"verified_automorphisms[{p_idx}] must be a list of integers, got {type(p).__name__}"
            )
        p_clean = [
            _require_strict_int(val, f"verified_automorphisms[{p_idx}][{pos}]")
            for pos, val in enumerate(p)
        ]
        clean_perms.append(p_clean)
    for p in clean_perms:
        if len(p) != n or sorted(p) != ident:
            raise ValueError("Invalid permutation: not a bijection on 0..n-1")
        pt = tuple(p)
        if pt in seen:
            continue
        for r in hx_set:
            if tuple(sorted(p[j] for j in r)) not in hx_set:
                raise ValueError("Supplied permutation does NOT preserve H_X row set!")
        for r in hz_set:
            if tuple(sorted(p[j] for j in r)) not in hz_set:
                raise ValueError("Supplied permutation does NOT preserve H_Z row set!")
        seen.add(pt)
        verified.append(list(p))
    return verified


def select_verified_orbit_reps(
    H_stab: np.ndarray,
    L_rows: np.ndarray,
    verified_auts: list[list[int]],
) -> np.ndarray:
    """
    Select minimal subset of L_rows whose orbit under `verified_auts` spans
    the FULL k-dimensional logical space modulo rs(H_stab).
    Independently verifies rank([H_stab; Orbit(reps)]) == rank(H_stab) + k!
    """
    k, n = L_rows.shape
    R_stab, piv_stab = gf2_rref(H_stab)
    rank_stab = len(piv_stab)
    cur_rows = list(R_stab)
    cur_pivs = list(piv_stab)
    added = 0
    reps = []
    orbit_vectors = []
    order = np.argsort(L_rows.sum(axis=1))
    for r in order:
        if added == k:
            break
        v = L_rows[r]
        w = v.copy()
        for row, pc in zip(cur_rows, cur_pivs):
            if w[pc]:
                w ^= row
        if not np.any(w):
            continue
        reps.append(v.copy())
        for perm in verified_auts:
            pv = np.zeros(n, dtype=np.uint8)
            for j in np.flatnonzero(v):
                pv[perm[j]] = 1
            orbit_vectors.append(pv)
            w2 = pv.copy()
            for row, pc in zip(cur_rows, cur_pivs):
                if w2[pc]:
                    w2 ^= row
            nz = np.flatnonzero(w2)
            if len(nz) > 0:
                cur_rows.append(w2)
                cur_pivs.append(int(nz[0]))
                added += 1
                if added == k:
                    break
    if added != k:
        raise ValueError(f"Automorphism orbits failed to span k={k} logicals (got {added})!")
    # Independent GF(2) rank verification of [H_stab; orbit_vectors]
    _, piv_full = gf2_rref(np.vstack([H_stab, np.array(orbit_vectors, dtype=np.uint8)]))
    if len(piv_full) != rank_stab + k:
        raise ValueError("Orbit spanning verification FAILED!")
    return np.array(reps, dtype=np.uint8)


def sparsify_logicals_and_witness(
    H_stab: np.ndarray,
    H_dual: np.ndarray,
    L_same: np.ndarray,
    L_dual: np.ndarray,
    n_rounds: int = 120,
    seed: int = 12345,
) -> tuple[np.ndarray, np.ndarray]:
    """Find a sparse logical basis and low-weight witness via randomized information-set RREFs."""
    k, n = L_same.shape
    rng = np.random.default_rng(seed)
    G_base, _ = gf2_rref(np.vstack([H_stab, L_same]))
    pool = [v.copy() for v in L_same]
    best_wit = min(pool, key=lambda v: int(v.sum())).copy()
    best_wt = int(best_wit.sum())

    for _ in range(n_rounds):
        perm = rng.permutation(n)
        M = G_base[:, perm].copy()
        R, _ = gf2_rref(M)
        inv_perm = np.argsort(perm)
        R_orig = R[:, inv_perm]
        wts = R_orig.sum(axis=1)
        order = np.argsort(wts)
        for idx in order[: min(len(order), 32)]:
            wt = int(wts[idx])
            if wt > best_wt + 6 and len(pool) > 4 * k:
                break
            v = R_orig[idx]
            if np.any((L_dual.astype(np.int64) @ v.astype(np.int64)) & 1):
                pool.append(v.copy())
                if wt < best_wt:
                    best_wt = wt
                    best_wit = v.copy()

    pool.sort(key=lambda v: int(v.sum()))
    R_stab, piv_stab = gf2_rref(H_stab)
    cur_rows = list(R_stab)
    cur_pivs = list(piv_stab)
    sparse_L = []
    for v in pool:
        w = v.copy()
        for row, pc in zip(cur_rows, cur_pivs):
            if w[pc]:
                w ^= row
        nz = np.flatnonzero(w)
        if len(nz) > 0:
            sparse_L.append(v.copy())
            cur_rows.append(w)
            cur_pivs.append(int(nz[0]))
            if len(sparse_L) == k:
                break
    L_out = np.array(sparse_L, dtype=np.uint8)
    if L_out.shape != (k, n):
        raise ValueError(f"Sparsified logical basis has invalid shape {L_out.shape} != ({k}, {n})")
    if np.any((H_dual.astype(np.int64) @ L_out.T.astype(np.int64)) & 1):
        raise ValueError("Sparsified logical basis violates H_dual orthogonality!")
    return L_out, best_wit


def _solve_branch_task(args):
    """Worker for a single exact MILP task (full coset, level-1, or level-2 parity branch)."""
    H_check, log_row, r_idx, branch_idx, fix_ones, fix_zeros, upper_bound, time_limit = args
    t0 = time.perf_counter()
    H = np.asarray(H_check, dtype=np.uint8) & 1
    l = np.asarray(log_row, dtype=np.uint8) & 1
    m, n = H.shape
    num_vars = n + m + 1
    c = np.zeros(num_vars, dtype=np.float64)
    c[:n] = 1.0
    integrality = np.ones(num_vars, dtype=np.int8)
    lb = np.zeros(num_vars, dtype=np.float64)
    ub = np.ones(num_vars, dtype=np.float64)

    rows_idx, cols_idx, vals, con_lb, con_ub = [], [], [], [], []
    con_row = 0

    for i in range(m):
        supp = np.flatnonzero(H[i])
        w = len(supp)
        if w == 0:
            ub[n + i] = 0.0
            continue
        ub[n + i] = float(w // 2)
        for j in supp:
            rows_idx.append(con_row); cols_idx.append(int(j)); vals.append(1.0)
        rows_idx.append(con_row); cols_idx.append(n + i); vals.append(-2.0)
        con_lb.append(0.0); con_ub.append(0.0); con_row += 1
        # Exact order-1 parity polytope cuts: v_{j0} - sum_{j != j0} v_j <= 0
        if w >= 2:
            for j0 in supp:
                for j in supp:
                    rows_idx.append(con_row); cols_idx.append(int(j))
                    vals.append(1.0 if j == j0 else -1.0)
                con_lb.append(-np.inf); con_ub.append(0.0); con_row += 1

    lsupp = np.flatnonzero(l)
    ub[n + m] = float((len(lsupp) - 1) // 2)
    for j in lsupp:
        rows_idx.append(con_row); cols_idx.append(int(j)); vals.append(1.0)
    rows_idx.append(con_row); cols_idx.append(n + m); vals.append(-2.0)
    con_lb.append(1.0); con_ub.append(1.0); con_row += 1

    if upper_bound is not None:
        for j in range(n):
            rows_idx.append(con_row); cols_idx.append(j); vals.append(1.0)
        con_lb.append(1.0); con_ub.append(float(upper_bound)); con_row += 1

    # Apply exact parity-partition variable fixings
    for j1 in fix_ones:
        lb[j1] = 1.0
    for j0 in fix_zeros:
        ub[j0] = 0.0

    A = sparse.csc_matrix((vals, (rows_idx, cols_idx)), shape=(con_row, num_vars))
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected")
        res = milp(
            c=c, integrality=integrality,
            bounds=Bounds(lb, ub),
            constraints=LinearConstraint(A, np.array(con_lb), np.array(con_ub)),
            options={"mip_rel_gap": 0.0, "time_limit": float(time_limit), "presolve": True, "threads": 1},
        )
    dt = time.perf_counter() - t0
    if res.status == 0:
        v = np.rint(res.x[:n]).astype(np.uint8)
        if not np.all((v == 0) | (v == 1)):
            raise ValueError("HiGHS MILP returned non-binary solution vector!")
        if np.any((H.astype(np.int64) @ v.astype(np.int64)) & 1):
            raise ValueError("HiGHS MILP solution violates stabilizer parity H @ v == 0 (mod 2)!")
        if int((l.astype(np.int64) @ v.astype(np.int64)) & 1) != 1:
            raise ValueError("HiGHS MILP solution fails logical anticommutation l @ v == 1 (mod 2)!")
        return r_idx, branch_idx, int(len(lsupp)), upper_bound, "optimal", int(v.sum()), v, dt
    elif res.status == 2:
        return r_idx, branch_idx, int(len(lsupp)), upper_bound, "infeasible", None, None, dt
    else:
        return r_idx, branch_idx, int(len(lsupp)), upper_bound, f"status_{res.status}", None, None, dt


def certify_css_distance_milp(
    H_X: np.ndarray,
    H_Z: np.ndarray,
    witness_x: np.ndarray | None = None,
    witness_z: np.ndarray | None = None,
    automorphisms: list[list[int]] | None = None,
    time_limit_per_task: float = 120.0,
    max_workers: int = 2,
    sparsify: bool = True,
    root_branch_min_cutoff: int = 8,
    verbose: bool = False,
) -> dict:
    """
    100% EXACT certification of CSS distances d_X and d_Z using HiGHS MILP.
    """
    t_total = time.perf_counter()
    HX = np.asarray(H_X, dtype=np.uint8) & 1
    HZ = np.asarray(H_Z, dtype=np.uint8) & 1
    n = HX.shape[1]

    k, LX, LZ = css_logical_bases(HX, HZ)
    if k <= 0:
        raise ValueError(f"Code has k={k} <= 0")

    verified_auts = verify_automorphisms(HX, HZ, automorphisms) if automorphisms else [list(range(n))]

    if sparsify:
        LX_sp, wit_x_auto = sparsify_logicals_and_witness(HX, HZ, LX, LZ, n_rounds=120, seed=11)
        LZ_sp, wit_z_auto = sparsify_logicals_and_witness(HZ, HX, LZ, LX, n_rounds=120, seed=29)
        M = (LX_sp.astype(np.int64) @ LZ_sp.T.astype(np.int64)) & 1
        _, pivM = gf2_rref(M.astype(np.uint8))
        if len(pivM) != k:
            raise ValueError(f"Sparsified logical bases lost rank ({len(pivM)} != {k})!")
        LX, LZ = LX_sp, LZ_sp
    else:
        wit_x_auto = min(LX, key=lambda v: int(v.sum())).copy()
        wit_z_auto = min(LZ, key=lambda v: int(v.sum())).copy()

    def pick_best_witness(supplied: np.ndarray | None, auto: np.ndarray, H_dual: np.ndarray, L_dual: np.ndarray):
        best = auto.copy()
        if supplied is not None:
            v = np.asarray(supplied, dtype=np.uint8) & 1
            if v.shape != (n,):
                raise ValueError(f"Supplied witness shape {v.shape} != ({n},)")
            if np.any((H_dual.astype(np.int64) @ v.astype(np.int64)) & 1):
                raise ValueError("Supplied witness violates H_dual!")
            if not np.any((L_dual.astype(np.int64) @ v.astype(np.int64)) & 1):
                raise ValueError("Supplied witness is trivial!")
            if int(v.sum()) < int(best.sum()):
                best = v.copy()
        return best

    wit_x = pick_best_witness(witness_x, wit_x_auto, HZ, LZ)
    wit_z = pick_best_witness(witness_z, wit_z_auto, HX, LX)

    # Matrix-verified orbit reduction (reduces k cosets to orbit reps whose orbit spans full rank k!)
    if len(verified_auts) > 1:
        LZ_reps = select_verified_orbit_reps(HZ, LZ, verified_auts)
        LX_reps = select_verified_orbit_reps(HX, LX, verified_auts)
    else:
        LZ_reps = LZ
        LX_reps = LX

    def certify_side(H_check: np.ndarray, L_anti_reps: np.ndarray, cur_wit: np.ndarray, label: str):
        cur_d = int(cur_wit.sum())
        all_logs = []
        while True:
            cutoff = cur_d - 1
            if cutoff <= 0:
                return True, cur_d, cur_wit, all_logs
            use_rb = (cutoff >= root_branch_min_cutoff)
            use_lvl2 = (cutoff >= 13)
            tasks = []
            for r in range(L_anti_reps.shape[0]):
                lrow = L_anti_reps[r]
                if use_rb:
                    lsupp = np.flatnonzero(lrow).tolist()
                    for bi, j_fix in enumerate(lsupp):
                        zeros_l1 = lsupp[:bi]
                        if use_lvl2:
                            # Pick check in H_check containing j_fix with fewest remaining free vars
                            zero_set = set(zeros_l1)
                            best_free = None
                            for ci in np.flatnonzero(H_check[:, j_fix]):
                                free_c = [int(u) for u in np.flatnonzero(H_check[ci]) if u != j_fix and u not in zero_set]
                                if best_free is None or len(free_c) < len(best_free):
                                    best_free = free_c
                            if best_free:
                                for b2, u_fix in enumerate(best_free):
                                    tasks.append((
                                        H_check, lrow, r, bi * 16 + b2,
                                        [j_fix, u_fix], zeros_l1 + best_free[:b2],
                                        cutoff, time_limit_per_task,
                                    ))
                            elif best_free is None:
                                tasks.append((H_check, lrow, r, bi, [j_fix], zeros_l1, cutoff, time_limit_per_task))
                            # If best_free == [], this check has 0 free vars with parity 1 -> trivially infeasible!
                        else:
                            tasks.append((H_check, lrow, r, bi, [j_fix], zeros_l1, cutoff, time_limit_per_task))
                else:
                    tasks.append((H_check, lrow, r, -1, [], [], cutoff, time_limit_per_task))

            improved = False
            all_infeasible = True
            round_logs = []
            if max_workers > 1 and len(tasks) > 1:
                # Always use "spawn" rather than Linux's default "fork":
                # HiGHS (C++ inside scipy.optimize.milp) initializes internal
                # thread-pool locks on its first call, so forking after any
                # in-process solve deadlocks child workers on Linux.
                mp_ctx = multiprocessing.get_context("spawn")
                with concurrent.futures.ProcessPoolExecutor(
                    max_workers=min(max_workers, len(tasks)),
                    mp_context=mp_ctx,
                ) as ex:
                    futs = [ex.submit(_solve_branch_task, t) for t in tasks]
                    for fut in concurrent.futures.as_completed(futs):
                        r_idx, bi, lw, co, status, wt, vec, dt = fut.result()
                        round_logs.append({
                            "rep_index": r_idx, "branch_index": bi, "logical_weight": lw,
                            "cutoff": co, "status": status, "found_weight": wt, "elapsed_sec": round(dt, 4),
                        })
                        if verbose:
                            print(f"  [{label} rep={r_idx} br={bi} |l|={lw}] cutoff={co} -> {status} wt={wt} ({dt:.2f}s)", flush=True)
                        if status == "optimal" and wt is not None and wt < cur_d:
                            cur_d = wt
                            cur_wit = vec
                            improved = True
                            all_infeasible = False
                            for f2 in futs:
                                f2.cancel()
                            break
                        elif status != "infeasible":
                            all_infeasible = False
                            for f2 in futs:
                                f2.cancel()
                            break
            else:
                for t in tasks:
                    r_idx, bi, lw, co, status, wt, vec, dt = _solve_branch_task(t)
                    round_logs.append({
                        "rep_index": r_idx, "branch_index": bi, "logical_weight": lw,
                        "cutoff": co, "status": status, "found_weight": wt, "elapsed_sec": round(dt, 4),
                    })
                    if status == "optimal" and wt is not None and wt < cur_d:
                        cur_d = wt; cur_wit = vec; improved = True; all_infeasible = False; break
                    elif status != "infeasible":
                        all_infeasible = False; break
            all_logs.extend(round_logs)
            if all_infeasible:
                return True, cur_d, cur_wit, all_logs
            if not improved:
                return False, cur_d, cur_wit, all_logs

    ok_x, d_x, v_x, logs_x = certify_side(HZ, LZ_reps, wit_x, "d_X")
    if not ok_x:
        return {
            "n": int(n), "k": int(k), "exact_proven": False,
            "d_X": int(d_x), "d_Z": None, "d": None,
            "verified_automorphisms_count": len(verified_auts),
            "orbit_reps_X": int(LZ_reps.shape[0]), "orbit_reps_Z": int(LX_reps.shape[0]),
            "coset_logs_X": logs_x, "coset_logs_Z": [],
            "total_elapsed_sec": round(time.perf_counter() - t_total, 4),
            "solver": "SciPy HiGHS MILP (exact, mip_rel_gap=0.0, order-1 parity cuts + root branching)",
        }

    ok_z, d_z, v_z, logs_z = certify_side(HX, LX_reps, wit_z, "d_Z")
    return {
        "n": int(n),
        "k": int(k),
        "exact_proven": bool(ok_x and ok_z),
        "d_X": int(d_x),
        "d_Z": int(d_z),
        "d": int(min(d_x, d_z)),
        "witness_X": np.flatnonzero(v_x).tolist(),
        "witness_Z": np.flatnonzero(v_z).tolist(),
        "verified_automorphisms_count": len(verified_auts),
        "orbit_reps_X": int(LZ_reps.shape[0]),
        "orbit_reps_Z": int(LX_reps.shape[0]),
        "coset_logs_X": logs_x,
        "coset_logs_Z": logs_z,
        "total_elapsed_sec": round(time.perf_counter() - t_total, 4),
        "solver": "SciPy HiGHS MILP (exact, mip_rel_gap=0.0, order-1 parity cuts + root branching + verified Aut orbits)",
    }


def load_sparse_matrix_file(path: str) -> tuple[np.ndarray, np.ndarray]:
    with open(path) as f:
        header = f.readline().split()
        n, mx, mz = int(header[0]), int(header[1]), int(header[2])
        HX = np.zeros((mx, n), dtype=np.uint8)
        HZ = np.zeros((mz, n), dtype=np.uint8)
        for i in range(mx):
            parts = list(map(int, f.readline().split()))
            for c in parts[1 : 1 + parts[0]]:
                HX[i, c] = 1
        for i in range(mz):
            parts = list(map(int, f.readline().split()))
            for c in parts[1 : 1 + parts[0]]:
                HZ[i, c] = 1
    return HX, HZ


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Exact HiGHS MILP CSS Distance Certifier")
    ap.add_argument("matrix_file", nargs="?")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--time-limit", type=float, default=120.0)
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()
    if args.matrix_file:
        HX, HZ = load_sparse_matrix_file(args.matrix_file)
        res = certify_css_distance_milp(
            HX, HZ, time_limit_per_task=args.time_limit, max_workers=args.workers, verbose=args.verbose
        )
        print(json.dumps(res, indent=2))
        sys.exit(0 if res["exact_proven"] else 2)
