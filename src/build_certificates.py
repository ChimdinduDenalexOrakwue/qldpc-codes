#!/usr/bin/env python3
"""
Dual Exact Certification & Certificate Builder for Pareto-Optimal CSS qLDPC Codes.

For each candidate code:
  1. Runs exact C++20 Branch-and-Bound certification (`src/exact_dist_bnb`) over ALL k
     X- and Z-cosets (zero symmetry assumptions!).
  2. Extracts exact verified qubit-permutation automorphisms from the group action
     and verifies every permutation preserves exact row sets of H_X and H_Z.
  3. Runs exact SciPy HiGHS MILP certification (`src/milp_certifier.py`,
     mip_rel_gap=0.0, order-1 parity polytope cuts, exact root-branching on supp(l),
     verified automorphism orbit reduction).
  4. Verifies 100% agreement between BOTH independent exact solvers.
  5. Runs exact hardware & bi-planarity analysis (`src/hardware_analysis.py`).
  6. Audits Pareto dominance against `results/literature_baseline.json`.
  7. Emits self-contained, zero-PII JSON certificate to `certificates/<code_id>.json`.
"""

from __future__ import annotations
import glob
import json
import os
import subprocess
import sys
import numpy as np

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_DIR, "src"))

from milp_certifier import load_sparse_matrix_file, certify_css_distance_milp


def sparse_rows(H: np.ndarray) -> list[list[int]]:
    return [np.flatnonzero(row).tolist() for row in H]


def load_action_perms(action_files: list[str]) -> dict[str, tuple[int, list[list[int]], list[list[int]]]]:
    acts = {}
    for af in action_files:
        if not os.path.exists(af):
            continue
        with open(af) as f:
            cnt = int(f.readline())
            for _ in range(cnt):
                parts = f.readline().split()
                name = parts[0]
                m, nL, nR = int(parts[5]), int(parts[6]), int(parts[7])
                Ls = [list(map(int, f.readline().split())) for _ in range(nL)]
                Rs = [list(map(int, f.readline().split())) for _ in range(nR)]
                if name not in acts:
                    acts[name] = (m, Ls, Rs)
    return acts


def find_verified_automorphisms(HX: np.ndarray, HZ: np.ndarray, m: int, Ls: list[list[int]], Rs: list[list[int]]) -> list[list[int]]:
    n = HX.shape[1]
    if n % m != 0:
        raise ValueError(f"Block length n={n} is not divisible by orbit size m={m}")
    nb = n // m
    hx_set = {tuple(np.flatnonzero(r).tolist()) for r in HX}
    hz_set = {tuple(np.flatnonzero(r).tolist()) for r in HZ}
    auts = []
    seen = set()
    for p in Ls + Rs:
        pt = tuple(p)
        if pt in seen:
            continue
        seen.add(pt)
        full = [b * m + p[x] for b in range(nb) for x in range(m)]
        ok = True
        for r in hx_set:
            if tuple(sorted(full[j] for j in r)) not in hx_set:
                ok = False
                break
        if not ok:
            continue
        for r in hz_set:
            if tuple(sorted(full[j] for j in r)) not in hz_set:
                ok = False
                break
        if ok:
            auts.append(full)
    return auts


def compute_lit_comparison(w: int, n: int, k: int, d: int, base_codes: list[dict]) -> dict:
    dom_all = [
        e for e in base_codes
        if e["w"] <= w and e["n"] <= n and e["k"] >= k and e["d"] >= d
    ]
    dom_exact = [e for e in dom_all if e["exact_distance"]]
    strict_dom_exact = [e for e in dom_exact if (e["w"], e["n"], e["k"], e["d"]) != (w, n, k, d)]
    exact_ties = [e for e in dom_exact if (e["w"], e["n"], e["k"], e["d"]) == (w, n, k, d)]

    if len(dom_all) == 0:
        status = "strictly_undominated_vs_all_2026"
    elif len(dom_exact) == 0:
        status = "strictly_undominated_vs_exact_2026"
    elif len(strict_dom_exact) == 0 and len(exact_ties) > 0:
        status = "frontier_isomorphic_2026"
    else:
        status = "dominated_by_late_2026_exact"

    dominates_same_w = []
    for e in base_codes:
        if e["w"] == w and e["n"] >= n and e["k"] <= k and e["d"] <= d:
            if e["n"] > n or e["k"] < k or e["d"] < d:
                dominates_same_w.append({
                    "code": f"[[{e['n']},{e['k']},{e['d']}]]",
                    "w": e["w"],
                    "kd2_over_n": e["kd2_over_n"],
                    "exact_distance": e["exact_distance"],
                    "citation": e["citation"],
                    "family": e["family"],
                })
    dominates_same_w.sort(key=lambda x: (-x["kd2_over_n"], x["code"]))

    same_w_ex = [e for e in base_codes if e["w"] == w and e["exact_distance"]]
    same_w_ex.sort(key=lambda e: abs(e["n"] - n) + 3 * abs(e["k"] - k) + 5 * abs(e["d"] - d))
    nearest = [
        {
            "code": f"[[{e['n']},{e['k']},{e['d']}]]",
            "w": e["w"],
            "kd2_over_n": e["kd2_over_n"],
            "citation": e["citation"],
            "family": e["family"],
        }
        for e in same_w_ex[:5]
    ]

    return {
        "pareto_status_vs_all_2026": status,
        "dominating_published_exact_count": len(dom_exact),
        "dominating_published_all_count": len(dom_all),
        "dominating_heuristic_entries": [
            {
                "code": f"[[{e['n']},{e['k']},{e['d']}]]",
                "w": e["w"],
                "citation": e["citation"],
                "note": e.get("note", ""),
            }
            for e in dom_all if not e["exact_distance"]
        ],
        "strictly_dominates_same_weight_literature": dominates_same_w[:8],
        "nearest_exact_benchmarks": nearest,
    }


def main():
    scratch_dir = sys.argv[1]
    workers = int(sys.argv[2]) if len(sys.argv) >= 3 else 8
    milp_timeout = float(sys.argv[3]) if len(sys.argv) >= 4 else 60.0

    scratch_cands = os.path.join(scratch_dir, "cands")
    acts = load_action_perms([
        os.path.join(scratch_dir, "actions_focused.txt"),
        os.path.join(scratch_dir, "actions_lib.txt"),
    ])
    base_codes = json.load(open(os.path.join(REPO_DIR, "results", "literature_baseline.json")))["codes"]

    meta_by_file = {}
    for jf in sorted(glob.glob(os.path.join(scratch_cands, "hits_*.jsonl"))):
        for line in open(jf):
            if not line.strip():
                continue
            h = json.loads(line)
            meta_by_file[h["matrix_file"]] = h

    # Curated mutually Pareto-optimal flagship portfolio (20 codes across w=6, w=7, w=8)
    targets = [
        # --- w = 6 (9 codes) ---
        ("w6_n72_k6_d9_Coset2BGA_D4xC18",    6,  72,  6,  9, "2BGA_w6",   "D4xC18"),
        ("w6_n126_k14_d8_LP33_Z7rtimesZ3",   6, 126, 14,  8, "LP33x11",   "Z7x2Z3"),
        ("w6_n160_k36_d6_LP12_Z8rtimesZ4",   6, 160, 36,  6, "LP12x21",   "Z8x5Z4"),
        ("w6_n196_k12_d14_LP22_C7xC7",       6, 196, 12, 14, "LP22x11",   "C7xC7"),
        ("w6_n200_k44_d6_LP12_D4xC5",        6, 200, 44,  6, "LP12x21",   "D4xC5"),
        ("w6_n240_k16_d14_LP22_C6xC10",      6, 240, 16, 14, "LP22x11",   "C6xC10"),
        ("w6_n240_k52_d6_LP12_Z12rtimesZ4",  6, 240, 52,  6, "LP12x21",   "Z12x7Z4"),
        ("w6_n252_k20_d10_CosetLP22_Z21x2Z6",6, 252, 20, 10, "LP22x11",   "Z21x2Z6_mod"),
        ("w6_n280_k60_d6_LP12_Q8xC7",        6, 280, 60,  6, "LP12x21",   "Q8xC7"),
        # --- w = 7 (5 codes) ---
        ("w7_n150_k33_d6_LP12_S3xC5",        7, 150, 33,  6, "LP12x21",   "S3xC5"),
        ("w7_n192_k16_d13_2BGA_D4xC12",      7, 192, 16, 13, "2BGA_w7",   "D4xC12"),
        ("w7_n192_k22_d8_LP33_C4wrC2",       7, 192, 22,  8, "LP33x11",   "C4wrC2"),
        ("w7_n240_k20_d12_LP22_Z15rtimesZ4", 7, 240, 20, 12, "LP22x11",   "Z15x2Z4"),
        ("w7_n240_k31_d8_LP23_S3xC5",        7, 240, 31,  8, "LP23x21",   "S3xC5"),
        # --- w = 8 (6 codes) ---
        ("w8_n160_k32_d8_LP12_Z16rtimesZ2",  8, 160, 32,  8, "LP12x21",   "Z16x9Z2"),
        ("w8_n200_k40_d8_LP12_Q8xC5",        8, 200, 40,  8, "LP12x21",   "Q8xC5"),
        ("w8_n210_k42_d9_LP12_Z21rtimesZ2",  8, 210, 42,  9, "LP12x21",   "Z21x8Z2"),
        ("w8_n240_k48_d9_LP12_Z24rtimesZ2",  8, 240, 48,  9, "LP12x21",   "Z24x7Z2"),
        ("w8_n240_k50_d8_LP12_GL23",         8, 240, 50,  8, "LP12x21",   "GL2_3"),
        ("w8_n270_k58_d9_LP12_Z9rtimesZ6",   8, 270, 58,  9, "LP12x21",   "Z9x4Z6"),
    ]

    os.makedirs(os.path.join(REPO_DIR, "certificates"), exist_ok=True)
    summary_rows = []

    for cid, tw, tn, tk, td, tmpl_pre, act_pre in targets:
        out_path = os.path.join(REPO_DIR, "certificates", f"{cid}.json")
        if os.path.exists(out_path):
            cert = json.load(open(out_path))
            if "verified_automorphisms" in cert:
                print(f"[REUSE] Already dual-certified: {cid}", flush=True)
                p = cert["parameters"]
                hw = cert["hardware_metrics"]
                lit = cert["literature_comparison"]
                summary_rows.append({
                    "code_id": cid, "w": p["w"], "n": p["n"], "k": p["k"], "d": p["d"],
                    "d_X": p["d_X"], "d_Z": p["d_Z"], "kd2_over_n": p["kd2_over_n"],
                    "rate": p["rate"], "pareto_status": lit["pareto_status_vs_all_2026"],
                    "milp_sec": cert["dual_certification"]["highs_milp"]["total_elapsed_sec"],
                    "bnb_sec": cert["dual_certification"]["cpp_bnb"]["elapsed_sec"],
                    "biplanar": hw["biplanar_verified"], "girth": [hw["girth_X"], hw["girth_Z"]],
                    "template": cert["construction"]["template"],
                    "group": cert["construction"]["group"], "subgroup": cert["construction"]["subgroup"],
                })
                continue

        match = None
        for mf, h in meta_by_file.items():
            if (
                h["w"] == tw and h["n"] == tn and h["k"] == tk and h["d_ub"] == td
                and h["template"].startswith(tmpl_pre) and h["action"].startswith(act_pre)
                and os.path.exists(mf)
            ):
                match = h
                break
        if match is None:
            print(f"[SKIP] No matching file for {cid}", flush=True)
            continue

        mf = match["matrix_file"]
        print(f"\n>>> Dual-certifying {cid} (w={tw} [[{tn},{tk},{td}]]) ...", flush=True)

        # 1. Exact C++20 BnB (ALL k cosets, zero symmetry assumptions!)
        bnb_out = subprocess.check_output(
            [os.path.join(REPO_DIR, "src", "exact_dist_bnb"), mf, str(workers)], text=True
        )
        bnb = json.loads(bnb_out)
        if not (bnb["exact_proven"] is True and bnb["n"] == tn and bnb["k"] == tk and bnb["d"] == td):
            raise ValueError(f"BnB mismatch: {bnb}")
        print(f"    C++20 BnB EXACT (all {tk} X + {tk} Z cosets): d_X={bnb['d_X']}, d_Z={bnb['d_Z']}, d={bnb['d']} in {bnb['elapsed_sec']:.3f}s", flush=True)

        # 2. Extract exact verified qubit permutation automorphisms
        HX, HZ = load_sparse_matrix_file(mf)
        m, Ls, Rs = acts[match["action"]]
        auts = find_verified_automorphisms(HX, HZ, m, Ls, Rs)
        print(f"    Verified exact Aut(H_X, H_Z) permutations: {len(auts)}", flush=True)

        # 3. Exact SciPy HiGHS MILP (root-branched + verified Aut orbits + order-1 parity cuts)
        vx = np.zeros(tn, dtype=np.uint8)
        vz = np.zeros(tn, dtype=np.uint8)
        for c in bnb["witness_X"]:
            vx[c] = 1
        for c in bnb["witness_Z"]:
            vz[c] = 1

        mres = certify_css_distance_milp(
            HX, HZ, witness_x=vx, witness_z=vz,
            automorphisms=auts,
            time_limit_per_task=milp_timeout, max_workers=workers, sparsify=True, verbose=False
        )
        if not mres["exact_proven"]:
            print(f"    [MILP TIMEOUT] {cid} timed out at {milp_timeout}s/task (total {mres['total_elapsed_sec']}s) — skipping from MILP-certified set", flush=True)
            continue
        if not (mres["d_X"] == bnb["d_X"] and mres["d_Z"] == bnb["d_Z"] and mres["d"] == bnb["d"]):
            raise ValueError(
                f"SOLVER DISAGREEMENT on {cid}: MILP={mres['d_X']},{mres['d_Z']} vs BnB={bnb['d_X']},{bnb['d_Z']}"
            )
        print(
            f"    HiGHS MILP EXACT ({mres['orbit_reps_X']}/{tk} X-orbits, {mres['orbit_reps_Z']}/{tk} Z-orbits): "
            f"d_X={mres['d_X']}, d_Z={mres['d_Z']}, d={mres['d']} in {mres['total_elapsed_sec']:.2f}s  [100% DUAL-CERTIFIED!]",
            flush=True
        )

        # 4. Exact Hardware & Bi-Planarity Analysis
        hw_out = subprocess.check_output(
            [sys.executable, os.path.join(REPO_DIR, "src", "hardware_analysis.py"), mf], text=True
        )
        hw = json.loads(hw_out)
        print(f"    Hardware: w_max={hw['max_check_weight']}, w_mean={hw['mean_check_weight']}, deg_max={hw['max_qubit_degree']}, girth=({hw['girth_X']},{hw['girth_Z']}), biplanar={hw['biplanar_verified']} (cov={hw['planar_2layer_coverage']})", flush=True)

        # 5. Literature Pareto comparison
        lit = compute_lit_comparison(tw, tn, tk, bnb["d"], base_codes)
        if lit["pareto_status_vs_all_2026"] == "dominated":
            raise ValueError(f"{cid} is dominated!")

        cert = {
            "schema_version": "1.1",
            "code_id": cid,
            "parameters": {
                "n": int(tn), "k": int(tk), "d": int(bnb["d"]),
                "d_X": int(bnb["d_X"]), "d_Z": int(bnb["d_Z"]),
                "w": int(tw), "rate": round(tk / tn, 5),
                "kd2_over_n": round(tk * bnb["d"] * bnb["d"] / tn, 4),
            },
            "construction": {
                "template": match["template"],
                "action_name": match["action"],
                "group": match["group"],
                "subgroup": match["subgroup"],
                "algebraic_spec": match["spec"],
            },
            "parity_check_matrices": {
                "n": int(tn), "m_X": int(HX.shape[0]), "m_Z": int(HZ.shape[0]),
                "H_X_rows": sparse_rows(HX),
                "H_Z_rows": sparse_rows(HZ),
            },
            "verified_automorphisms": auts,
            "exact_witnesses": {
                "witness_X": mres["witness_X"],
                "witness_Z": mres["witness_Z"],
            },
            "dual_certification": {
                "highs_milp": {
                    "exact_proven": True,
                    "d_X": mres["d_X"], "d_Z": mres["d_Z"], "d": mres["d"],
                    "verified_automorphisms_count": mres["verified_automorphisms_count"],
                    "orbit_reps_X": mres["orbit_reps_X"],
                    "orbit_reps_Z": mres["orbit_reps_Z"],
                    "total_elapsed_sec": mres["total_elapsed_sec"],
                    "solver": mres["solver"],
                },
                "cpp_bnb": {
                    "exact_proven": True,
                    "d_X": bnb["d_X"], "d_Z": bnb["d_Z"], "d": bnb["d"],
                    "nodes_X": bnb["nodes_X"], "nodes_Z": bnb["nodes_Z"],
                    "elapsed_sec": bnb["elapsed_sec"],
                    "solver": bnb["solver"],
                },
            },
            "hardware_metrics": hw,
            "literature_comparison": lit,
        }

        with open(out_path, "w") as f:
            json.dump(cert, f, indent=2)
        summary_rows.append({
            "code_id": cid, "w": tw, "n": tn, "k": tk, "d": bnb["d"],
            "d_X": bnb["d_X"], "d_Z": bnb["d_Z"],
            "kd2_over_n": cert["parameters"]["kd2_over_n"],
            "rate": cert["parameters"]["rate"],
            "pareto_status": lit["pareto_status_vs_all_2026"],
            "milp_sec": mres["total_elapsed_sec"], "bnb_sec": bnb["elapsed_sec"],
            "biplanar": hw["biplanar_verified"], "girth": [hw["girth_X"], hw["girth_Z"]],
            "template": match["template"], "group": match["group"], "subgroup": match["subgroup"],
        })

    sum_path = os.path.join(REPO_DIR, "results", "certified_records_summary.json")
    with open(sum_path, "w") as f:
        json.dump({"certified_codes": summary_rows}, f, indent=2)
    print(f"\n=== DONE! Dual-certified {len(summary_rows)}/{len(targets)} flagship codes -> {sum_path} ===", flush=True)


if __name__ == "__main__":
    main()
