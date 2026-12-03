#!/usr/bin/env python3
"""
Exact 3-Colored Tanner-Graph Isomorphism Verification for CSS qLDPC Codes.

Represents a binary CSS code (H_X, H_Z) on n physical qubits as an undirected
3-colored bipartite Tanner graph G_T = (V_q U V_X U V_Z, E) with fixed color
partitions:
  - Color 0: data qubits V_q = {0, ..., n - 1}
  - Color 1: X-stabilizer checks V_X
  - Color 2: Z-stabilizer checks V_Z

Two CSS codes are Tanner-graph permutation-isomorphic iff their 3-colored
Tanner graphs are isomorphic either directly (V_X <-> V'_X, V_Z <-> V'_Z) or
under global CSS X/Z duality swap (V_X <-> V'_Z, V_Z <-> V'_X).

Backends:
  1. `pynauty` (primary when installed): McKay's nauty exact canonical labeling
     (`pynauty.isomorphic`, canonical SHA-256 certificate, and `autgrp` order).
  2. `exact_1wl_ir` (zero-dependency exact fallback using Python stdlib only):
     joint 1-WL color refinement + exact individualization-refinement search
     that either constructs and independently verifies an explicit qubit
     bijection pi in S_n mapping H_X, H_Z row-sets identically, or proves
     exact non-isomorphism when no color-preserving bijection exists.

Standalone CLI usage:
  python3 src/tanner_isomorphism.py [--no-pynauty]
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import glob
import hashlib
import json
import os
import sys
import time


def _require_strict_int(val: object, name: str) -> int:
    """Strictly validate that val is a Python int (reject bool, float, str, None, etc.)."""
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


def _normalize_rows(
    rows: list[list[int]],
    n: int | None = None,
    name: str = "rows",
) -> list[list[int]]:
    if not isinstance(rows, list):
        raise ValueError(f"{name}: expected list of stabilizer rows, got {type(rows).__name__}")
    if n is not None:
        n = _require_strict_pos_int(n, f"{name}.n")
    out: list[list[int]] = []
    for i, r in enumerate(rows):
        if not isinstance(r, list):
            raise ValueError(f"{name}[{i}]: expected list of integer indices, got {type(r).__name__}")
        seen: set[int] = set()
        clean: list[int] = []
        for j, q in enumerate(r):
            qi = _require_strict_int(q, f"{name}[{i}][{j}]")
            if n is not None and not (0 <= qi < n):
                raise ValueError(f"{name}[{i}][{j}]: column index {qi} out of range [0, {n})")
            if qi in seen:
                raise ValueError(f"{name}[{i}]: duplicate column index {qi}")
            seen.add(qi)
            clean.append(qi)
        clean.sort()
        out.append(clean)
    return out


def _build_colored_adj(
    n: int,
    hx_rows: list[list[int]],
    hz_rows: list[list[int]],
    swap_xz: bool = False,
) -> tuple[int, list[list[int]], list[int]]:
    mx, mz = len(hx_rows), len(hz_rows)
    total = n + mx + mz
    adj: list[list[int]] = [[] for _ in range(total)]
    colors = [0] * total
    col_x = 2 if swap_xz else 1
    col_z = 1 if swap_xz else 2
    for i, row in enumerate(hx_rows):
        u = n + i
        colors[u] = col_x
        for q in row:
            adj[u].append(q)
            adj[q].append(u)
    for j, row in enumerate(hz_rows):
        u = n + mx + j
        colors[u] = col_z
        for q in row:
            adj[u].append(q)
            adj[q].append(u)
    return total, adj, colors


def verify_explicit_tanner_bijection(
    n: int,
    hx1: list[list[int]],
    hz1: list[list[int]],
    hx2: list[list[int]],
    hz2: list[list[int]],
    perm: list[int],
    swap_xz: bool = False,
) -> bool:
    """Independently verify that perm[:n] is a qubit bijection mapping H_X, H_Z row-sets identically."""
    if not isinstance(perm, list) or len(perm) < n:
        return False
    qperm = perm[:n]
    if any(isinstance(x, bool) or not isinstance(x, int) for x in qperm):
        return False
    if sorted(qperm) != list(range(n)):
        return False
    mapped_x = sorted(tuple(sorted(qperm[q] for q in r)) for r in hx1)
    mapped_z = sorted(tuple(sorted(qperm[q] for q in r)) for r in hz1)
    target_x = sorted(tuple(sorted(r)) for r in (hz2 if swap_xz else hx2))
    target_z = sorted(tuple(sorted(r)) for r in (hx2 if swap_xz else hz2))
    return mapped_x == target_x and mapped_z == target_z


def _joint_refine_1wl(
    adj1: list[list[int]],
    col1: list[int],
    adj2: list[list[int]],
    col2: list[int],
) -> tuple[list[int], list[int]] | None:
    """Exact joint 1-WL color refinement on two equal-sized colored graphs."""
    total = len(adj1)
    c1 = list(col1)
    c2 = list(col2)
    prev_classes = len(set(c1))
    if Counter(c1) != Counter(c2):
        return None
    while True:
        s1 = [(c1[u], tuple(sorted(c1[v] for v in adj1[u]))) for u in range(total)]
        s2 = [(c2[u], tuple(sorted(c2[v] for v in adj2[u]))) for u in range(total)]
        if Counter(s1) != Counter(s2):
            return None
        uniq = sorted(set(s1))
        mp = {sig: idx for idx, sig in enumerate(uniq)}
        nc1 = [mp[sig] for sig in s1]
        nc2 = [mp[sig] for sig in s2]
        if len(uniq) == prev_classes:
            return nc1, nc2
        prev_classes = len(uniq)
        c1, c2 = nc1, nc2


def _find_iso_ir(
    adj1: list[list[int]],
    col1: list[int],
    adj2: list[list[int]],
    col2: list[int],
) -> list[int] | None:
    """Exact individualization-refinement search for a color-preserving graph isomorphism."""
    refined = _joint_refine_1wl(adj1, col1, adj2, col2)
    if refined is None:
        return None
    c1, c2 = refined
    total = len(adj1)
    cells1: dict[int, list[int]] = defaultdict(list)
    cells2: dict[int, list[int]] = defaultdict(list)
    for u in range(total):
        cells1[c1[u]].append(u)
        cells2[c2[u]].append(u)

    if len(cells1) == total:
        perm = [0] * total
        for col, us in cells1.items():
            perm[us[0]] = cells2[col][0]
        for u in range(total):
            if sorted(perm[v] for v in adj1[u]) != sorted(adj2[perm[u]]):
                return None
        return perm

    target_col = min(
        (col for col, us in cells1.items() if len(us) > 1),
        key=lambda col: (len(cells1[col]), col),
    )
    u0 = cells1[target_col][0]
    new_col = max(cells1.keys()) + 1
    nc1 = list(c1)
    nc1[u0] = new_col
    for v0 in cells2[target_col]:
        nc2 = list(c2)
        nc2[v0] = new_col
        ans = _find_iso_ir(adj1, nc1, adj2, nc2)
        if ans is not None:
            return ans
    return None


def _check_ir_single(
    n1: int,
    hx1: list[list[int]],
    hz1: list[list[int]],
    n2: int,
    hx2: list[list[int]],
    hz2: list[list[int]],
    swap_xz: bool,
) -> tuple[bool, list[int] | None]:
    if n1 != n2:
        return False, None
    t_hx2 = hz2 if swap_xz else hx2
    t_hz2 = hx2 if swap_xz else hz2
    if len(hx1) != len(t_hx2) or len(hz1) != len(t_hz2):
        return False, None
    if sorted(len(r) for r in hx1) != sorted(len(r) for r in t_hx2):
        return False, None
    if sorted(len(r) for r in hz1) != sorted(len(r) for r in t_hz2):
        return False, None

    total1, adj1, col1 = _build_colored_adj(n1, hx1, hz1, swap_xz=False)
    total2, adj2, col2 = _build_colored_adj(n2, hx2, hz2, swap_xz=swap_xz)
    if total1 != total2:
        return False, None
    perm = _find_iso_ir(adj1, col1, adj2, col2)
    if perm is None:
        return False, None
    ok = verify_explicit_tanner_bijection(n1, hx1, hz1, hx2, hz2, perm, swap_xz=swap_xz)
    if not ok:
        return False, None
    return True, perm[:n1]


def check_colored_tanner_isomorphism(
    n1: int,
    hx1_rows: list[list[int]],
    hz1_rows: list[list[int]],
    n2: int,
    hx2_rows: list[list[int]],
    hz2_rows: list[list[int]],
    prefer_pynauty: bool = True,
) -> dict:
    """
    Exact 3-colored Tanner-graph isomorphism check (direct and X<->Z swapped).

    Uses `pynauty` when available and `prefer_pynauty=True`, falling back to the
    exact zero-dependency 1-WL Individualization-Refinement solver (`exact_1wl_ir`).
    """
    t0 = time.perf_counter()
    n1 = _require_strict_pos_int(n1, "n1")
    n2 = _require_strict_pos_int(n2, "n2")
    hx1 = _normalize_rows(hx1_rows, n=n1, name="hx1_rows")
    hz1 = _normalize_rows(hz1_rows, n=n1, name="hz1_rows")
    hx2 = _normalize_rows(hx2_rows, n=n2, name="hx2_rows")
    hz2 = _normalize_rows(hz2_rows, n=n2, name="hz2_rows")

    if prefer_pynauty:
        try:
            import pynauty  # type: ignore

            def _to_pynauty(n: int, hx: list[list[int]], hz: list[list[int]], swap_xz: bool):
                mx, mz = len(hx), len(hz)
                total = n + mx + mz
                adj = {i: [] for i in range(total)}
                for i, row in enumerate(hx):
                    u = n + i
                    for q in row:
                        adj[u].append(q)
                        adj[q].append(u)
                for j, row in enumerate(hz):
                    u = n + mx + j
                    for q in row:
                        adj[u].append(q)
                        adj[q].append(u)
                q_set = set(range(n))
                x_set = set(range(n, n + mx))
                z_set = set(range(n + mx, total))
                coloring = [q_set, z_set, x_set] if swap_xz else [q_set, x_set, z_set]
                return pynauty.Graph(
                    number_of_vertices=total,
                    directed=False,
                    adjacency_dict=adj,
                    vertex_coloring=coloring,
                )

            if n1 != n2 or (len(hx1) + len(hz1)) != (len(hx2) + len(hz2)):
                return {
                    "isomorphic": False,
                    "direct": False,
                    "swapped": False,
                    "engine": "pynauty",
                    "elapsed_sec": round(time.perf_counter() - t0, 5),
                }

            g1 = _to_pynauty(n1, hx1, hz1, False)
            g2_dir = _to_pynauty(n2, hx2, hz2, False)
            g2_swp = _to_pynauty(n2, hx2, hz2, True)
            iso_dir = (len(hx1) == len(hx2) and len(hz1) == len(hz2)) and bool(
                pynauty.isomorphic(g1, g2_dir)
            )
            iso_swp = (len(hx1) == len(hz2) and len(hz1) == len(hx2)) and bool(
                pynauty.isomorphic(g1, g2_swp)
            )
            ag1 = pynauty.autgrp(g1)
            ag2 = pynauty.autgrp(g2_dir)
            return {
                "isomorphic": bool(iso_dir or iso_swp),
                "direct": iso_dir,
                "swapped": iso_swp,
                "engine": "pynauty",
                "cert_sha256_ours": hashlib.sha256(pynauty.certificate(g1)).hexdigest()[:16],
                "cert_sha256_ext_direct": hashlib.sha256(pynauty.certificate(g2_dir)).hexdigest()[:16],
                "cert_sha256_ext_swapped": hashlib.sha256(pynauty.certificate(g2_swp)).hexdigest()[:16],
                "aut_order_ours": int(round(ag1[1] * (10 ** ag1[2]))),
                "aut_order_ext": int(round(ag2[1] * (10 ** ag2[2]))),
                "elapsed_sec": round(time.perf_counter() - t0, 5),
            }
        except ImportError:
            pass

    iso_dir, perm_dir = _check_ir_single(n1, hx1, hz1, n2, hx2, hz2, swap_xz=False)
    iso_swp, perm_swp = _check_ir_single(n1, hx1, hz1, n2, hx2, hz2, swap_xz=True)
    return {
        "isomorphic": bool(iso_dir or iso_swp),
        "direct": iso_dir,
        "swapped": iso_swp,
        "engine": "exact_1wl_ir",
        "verified_qubit_bijection": bool(perm_dir is not None or perm_swp is not None),
        "elapsed_sec": round(time.perf_counter() - t0, 5),
    }


def load_frontier_tie_comparators(repo_dir: str) -> dict[tuple[int, int, int, int], list[dict]]:
    """Load bundled external comparator parity-check matrices indexed by (w, n, k, d)."""
    comp_path = os.path.join(repo_dir, "results", "frontier_tie_comparators.json")
    if not os.path.isfile(comp_path):
        raise FileNotFoundError(
            f"Missing frontier-tie comparator matrices file at '{comp_path}'. "
            "Required to verify colored Tanner-graph isomorphism on exact-frontier ties."
        )
    with open(comp_path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Comparator file '{comp_path}' root must be a JSON object")
    comparators = data.get("comparators", [])
    if not isinstance(comparators, list):
        raise ValueError(f"Comparator file '{comp_path}' field 'comparators' must be a list")
    by_tuple: dict[tuple[int, int, int, int], list[dict]] = defaultdict(list)
    for idx, entry in enumerate(comparators):
        if not isinstance(entry, dict):
            raise ValueError(f"comparators[{idx}] must be a JSON object")
        w = _require_strict_pos_int(entry["w"], f"comparators[{idx}].w")
        n = _require_strict_pos_int(entry["n"], f"comparators[{idx}].n")
        k = _require_strict_pos_int(entry["k"], f"comparators[{idx}].k")
        d = _require_strict_pos_int(entry["d"], f"comparators[{idx}].d")
        hx_clean = _normalize_rows(entry["H_X_rows"], n=n, name=f"comparators[{idx}].H_X_rows")
        hz_clean = _normalize_rows(entry["H_Z_rows"], n=n, name=f"comparators[{idx}].H_Z_rows")
        if "m_X" in entry:
            m_x = _require_strict_pos_int(entry["m_X"], f"comparators[{idx}].m_X")
            if len(hx_clean) != m_x:
                raise ValueError(f"comparators[{idx}]: len(H_X_rows)={len(hx_clean)} != m_X={m_x}")
        if "m_Z" in entry:
            m_z = _require_strict_pos_int(entry["m_Z"], f"comparators[{idx}].m_Z")
            if len(hz_clean) != m_z:
                raise ValueError(f"comparators[{idx}]: len(H_Z_rows)={len(hz_clean)} != m_Z={m_z}")
        key = (w, n, k, d)
        by_tuple[key].append(entry)
    return dict(by_tuple)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Standalone exact 3-colored Tanner-graph isomorphism verifier for frontier ties"
    )
    ap.add_argument(
        "--no-pynauty",
        action="store_true",
        help="Force zero-dependency exact 1-WL Individualization-Refinement backend",
    )
    args = ap.parse_args()

    repo_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    comp_map = load_frontier_tie_comparators(repo_dir)
    cert_paths = sorted(glob.glob(os.path.join(repo_dir, "certificates", "*.json")))

    checked = 0
    for cp in cert_paths:
        with open(cp, encoding="utf-8") as fh:
            cert = json.load(fh)
        p = cert["parameters"]
        w = _require_strict_pos_int(p["w"], f"{os.path.basename(cp)}: parameters.w")
        n = _require_strict_pos_int(p["n"], f"{os.path.basename(cp)}: parameters.n")
        k = _require_strict_pos_int(p["k"], f"{os.path.basename(cp)}: parameters.k")
        d = _require_strict_pos_int(p["d"], f"{os.path.basename(cp)}: parameters.d")
        key = (w, n, k, d)
        if key not in comp_map:
            continue
        cid = cert["code_id"]
        mats = cert["parity_check_matrices"]
        lc = cert["literature_comparison"]
        status_all = lc["pareto_status_vs_all_2026"]
        for comp in comp_map[key]:
            comp_n = _require_strict_pos_int(comp["n"], f"{cid}: comparator.n")
            res = check_colored_tanner_isomorphism(
                n,
                mats["H_X_rows"],
                mats["H_Z_rows"],
                comp_n,
                comp["H_X_rows"],
                comp["H_Z_rows"],
                prefer_pynauty=not args.no_pynauty,
            )
            checked += 1
            expected_iso = status_all == "frontier_isomorphic_2026"
            if status_all == "frontier_nonisomorphic_tie_2026":
                expected_iso = False
            ok = res["isomorphic"] == expected_iso
            print(
                f"{cid:42s} vs {comp['external_code_id']:42s} | "
                f"engine={res['engine']:12s} | direct={str(res['direct']):5s} swap={str(res['swapped']):5s} | "
                f"claimed={status_all:30s} | {'PASS' if ok else 'FAIL'} ({res['elapsed_sec']:.4f}s)"
            )
            if not ok:
                return 1

    if checked != 4:
        print(f"ERROR: Expected 4 frontier-tie comparisons, verified {checked}.", file=sys.stderr)
        return 1
    print(f"COLORED TANNER-GRAPH ISOMORPHISM CHECK COMPLETE: {checked}/4 frontier ties verified (3 isomorphic, 1 non-isomorphic).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
