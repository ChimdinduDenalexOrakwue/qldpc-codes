#!/usr/bin/env python3
"""
Standalone Verifier for Exact-Distance-Certified Finite-Length CSS qLDPC Codes.

Deterministically re-verifies every certificate in `certificates/*.json` from scratch,
strictly separating Structural GF(2) Checks from Exact Distance Proofs:

  Part A — Structural GF(2) & Metadata Checks:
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
import os
import subprocess
import sys
import time
import numpy as np

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(REPO_DIR, "src"))

from milp_certifier import gf2_rref, css_logical_bases, certify_css_distance_milp
from hardware_analysis import analyze_tanner_graph
from tanner_isomorphism import check_colored_tanner_isomorphism, load_frontier_tie_comparators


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


def rows_to_dense(rows: list[list[int]], n: int) -> np.ndarray:
    H = np.zeros((len(rows), n), dtype=np.uint8)
    for i, supp in enumerate(rows):
        for c in supp:
            if not (0 <= c < n):
                raise ValueError(f"Column index {c} out of range [0, {n})")
            H[i, c] ^= 1
    return H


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
    dom_all = [
        e for e in pool
        if e["w"] <= w and e["n"] <= n and e["k"] >= k and e["d"] >= d
    ]
    dom_exact = [e for e in dom_all if e["exact_distance"]]
    strict_dom_exact = [
        e for e in dom_exact
        if (e["w"], e["n"], e["k"], e["d"]) != (w, n, k, d)
    ]
    exact_ties = [
        e for e in dom_exact
        if (e["w"], e["n"], e["k"], e["d"]) == (w, n, k, d)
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
        iso_results = [
            {
                "external_code_id": comp["external_code_id"],
                **check_colored_tanner_isomorphism(
                    n, hx_rows, hz_rows, int(comp["n"]), comp["H_X_rows"], comp["H_Z_rows"]
                ),
            }
            for comp in comps
        ]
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
    with open(cert_path, encoding="utf-8") as fh:
        cert = json.load(fh)
    cid = cert["code_id"]
    params = cert["parameters"]
    n = int(params["n"])
    k_claimed = int(params["k"])
    d_claimed = int(params["d"])
    dX_claimed = int(params["d_X"])
    dZ_claimed = int(params["d_Z"])
    w_claimed = int(params["w"])

    mats = cert["parity_check_matrices"]
    if int(mats["n"]) != n:
        raise ValueError(f"{cid}: parity_check_matrices.n={mats['n']} != {n}")
    HX = rows_to_dense(mats["H_X_rows"], n)
    HZ = rows_to_dense(mats["H_Z_rows"], n)
    if HX.shape != (int(mats["m_X"]), n):
        raise ValueError(f"{cid}: HX.shape={HX.shape} != ({int(mats['m_X'])}, {n})")
    if HZ.shape != (int(mats["m_Z"]), n):
        raise ValueError(f"{cid}: HZ.shape={HZ.shape} != ({int(mats['m_Z'])}, {n})")

    # 1. Exact CSS commutativity
    comm = (HX.astype(np.int64) @ HZ.T.astype(np.int64)) & 1
    if np.any(comm):
        raise ValueError(f"{cid}: H_X H_Z^T != 0 (mod 2)!")

    # 2. Exact row weights & connectedness
    hw = analyze_tanner_graph(HX, HZ, check_biplanar=False)
    if hw["max_check_weight"] != w_claimed:
        raise ValueError(f"{cid}: max_w={hw['max_check_weight']} != {w_claimed}")
    if not hw["connected"]:
        raise ValueError(f"{cid}: Tanner graph is NOT connected (components={hw['num_components']})!")

    # 3. Exact GF(2) ranks & k
    k_exact, LX, LZ = css_logical_bases(HX, HZ)
    if k_exact != k_claimed:
        raise ValueError(f"{cid}: k={k_exact} != {k_claimed}")

    # 4. Exact witness verification
    wit_x_supp = cert["exact_witnesses"]["witness_X"]
    wit_z_supp = cert["exact_witnesses"]["witness_Z"]
    vx = np.zeros(n, dtype=np.uint8)
    vz = np.zeros(n, dtype=np.uint8)
    for c in wit_x_supp:
        ci = int(c)
        if not (0 <= ci < n):
            raise ValueError(f"{cid}: witness_X index {ci} out of range [0, {n})")
        vx[ci] = 1
    for c in wit_z_supp:
        ci = int(c)
        if not (0 <= ci < n):
            raise ValueError(f"{cid}: witness_Z index {ci} out of range [0, {n})")
        vz[ci] = 1

    if int(vx.sum()) != dX_claimed:
        raise ValueError(f"{cid}: |witness_X|={int(vx.sum())} != {dX_claimed}")
    if int(vz.sum()) != dZ_claimed:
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

    # 5. Independent two-tier Pareto + colored Tanner-graph isomorphism audit
    if comparator_map is None:
        comparator_map = load_frontier_tie_comparators(REPO_DIR)
    lc = cert["literature_comparison"]
    claimed_all = lc["pareto_status_vs_all_2026"]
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

    # 6a. Exact HiGHS MILP re-certification (with matrix-verified automorphisms)
    milp_sec = None
    milp_proven = False
    if run_milp:
        auts = cert.get("verified_automorphisms", None)
        mres = certify_css_distance_milp(
            HX, HZ, witness_x=vx, witness_z=vz,
            automorphisms=auts,
            time_limit_per_task=time_limit, max_workers=workers, sparsify=True, verbose=False,
        )
        if not mres["exact_proven"]:
            raise ValueError(f"{cid}: HiGHS MILP did NOT prove exact optimality!")
        if mres["d_X"] != dX_claimed:
            raise ValueError(f"{cid}: HiGHS d_X={mres['d_X']} != {dX_claimed}")
        if mres["d_Z"] != dZ_claimed:
            raise ValueError(f"{cid}: HiGHS d_Z={mres['d_Z']} != {dZ_claimed}")
        if mres["d"] != d_claimed:
            raise ValueError(f"{cid}: HiGHS d={mres['d']} != {d_claimed}")
        milp_sec = float(mres["total_elapsed_sec"])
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
        bres = json.loads(out)
        if bres["exact_proven"] is not True:
            raise ValueError(f"{cid}: C++ BnB did not prove exact optimality!")
        if bres["n"] != n:
            raise ValueError(f"{cid}: BnB n={bres['n']} != {n}")
        if bres["k"] != k_claimed:
            raise ValueError(f"{cid}: BnB k={bres['k']} != {k_claimed}")
        if bres["d_X"] != dX_claimed:
            raise ValueError(f"{cid}: BnB d_X={bres['d_X']} != {dX_claimed}")
        if bres["d_Z"] != dZ_claimed:
            raise ValueError(f"{cid}: BnB d_Z={bres['d_Z']} != {dZ_claimed}")
        if bres["d"] != d_claimed:
            raise ValueError(f"{cid}: BnB d={bres['d']} != {d_claimed}")
        bnb_sec = float(bres["elapsed_sec"])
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
    with open(base_path, encoding="utf-8") as fh:
        baseline_codes = json.load(fh)["codes"]
    comparator_map = load_frontier_tie_comparators(REPO_DIR)
    cert_paths = sorted(glob.glob(os.path.join(REPO_DIR, "certificates", "*.json")))
    if args.code:
        cert_paths = [p for p in cert_paths if args.code in os.path.basename(p)]

    if not cert_paths:
        print("ERROR: No certificate files found in certificates/", file=sys.stderr)
        return 1

    print(f"Verifying {len(cert_paths)} qLDPC certificates against {len(baseline_codes)} public baseline entries (scope: n<=300, w in {{6,7,8}}, k>=2, d>=2)...")
    print(f"{'Code ID':42s} {'w':>2s} {'[[n,k,d]]':>14s} {'Q':>7s} {'GF(2)':>6s} {'MILP(s)':>9s} {'BnB(s)':>8s} {'Tier-2 / Tier-1 Status'}")
    print("-" * 120)
    t_all = time.perf_counter()
    results = []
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
