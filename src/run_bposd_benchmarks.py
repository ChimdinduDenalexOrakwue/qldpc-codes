#!/usr/bin/env python3
"""
Code-Capacity Depolarizing BP-OSD Benchmark Suite.

Evaluates our dual-certified Pareto-record CSS qLDPC codes head-to-head against:
  - Bravyi et al. Nature 2024 Bivariate Bicycle [[72, 12, 6]] (Half-Gross)
  - Bravyi et al. Nature 2024 Bivariate Bicycle [[144, 12, 12]] (Gross)
  - Rotated Surface Codes [[25, 1, 5]], [[49, 1, 7]], [[81, 1, 9]], [[121, 1, 11]]

Uses the identical C++20 Normalized Min-Sum BP (alpha=0.625, 50 iters) + OSD-CS2
decoder (`src/bposd_bench`) across all codes under independent depolarizing noise
(X, Y, Z each with probability p/3). Computes block LER, per-logical LER
p_L = 1 - (1 - P_L)^(1/k), Wilson 95% confidence intervals, and code-capacity
pseudo-threshold p_0 where p_L(p_0) = p_0.
"""

from __future__ import annotations
import glob
import json
import math
import os
import subprocess
import sys
import tempfile
import numpy as np

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_bb_matrices(l: int, m: int, A_terms, B_terms) -> tuple[np.ndarray, np.ndarray]:
    N = l * m
    def shift(a, b):
        M = np.zeros((N, N), dtype=np.uint8)
        for i in range(l):
            for j in range(m):
                M[i * m + j, ((i + a) % l) * m + ((j + b) % m)] = 1
        return M
    A = np.zeros((N, N), dtype=np.uint8)
    for a, b in A_terms:
        A ^= shift(a, b)
    B = np.zeros((N, N), dtype=np.uint8)
    for a, b in B_terms:
        B ^= shift(a, b)
    return np.concatenate([A, B], axis=1), np.concatenate([B.T, A.T], axis=1)


def make_rotated_surface_code(d: int) -> tuple[np.ndarray, np.ndarray]:
    """
    Standard rotated planar surface code [[d^2, 1, d]] (odd d >= 3).
    Data qubits live on (r, c) in {0..d-1}^2.
    Interior plaquettes at (r, c) in {0..d-2}^2 alternate X (r+c even) and Z (r+c odd).
    Boundary weight-2 checks complete the checkerboard on top/bottom (X) and left/right (Z).
    """
    if not (d >= 3 and d % 2 == 1):
        raise ValueError(f"Rotated surface code distance d must be odd >= 3, got {d}")
    n = d * d
    def q(r, c):
        return r * d + c

    hx_rows = []
    hz_rows = []
    # Interior weight-4 plaquettes
    for r in range(d - 1):
        for c in range(d - 1):
            supp = [q(r, c), q(r, c + 1), q(r + 1, c), q(r + 1, c + 1)]
            if (r + c) % 2 == 0:
                hx_rows.append(supp)
            else:
                hz_rows.append(supp)
    # Boundary weight-2 checks
    for c in range(0, d - 1, 2):
        # Top boundary Z check? Check parity with interior: interior (0, c) is X when c even -> top boundary above (0, c+1) is X!
        # Wait: verify exact commutativity!
        # Interior (0, 0) is X (r+c=0). Interior (0, 1) is Z (r+c=1).
        # A top boundary check on {(0,1), (0,2)} shares 1 qubit with (0,0)? No, shares (0,1) with (0,0) and (0,1),(0,2) with (0,1)!
        # So {(0,1),(0,2)} shares 2 qubits with Z-plaquette (0,1) and 1 with X-plaquettes (0,0),(0,2) -> it MUST be an X check!
        hx_rows.append([q(0, c + 1), q(0, c + 2)] if c + 2 < d else [])
    hx_rows = [r for r in hx_rows if r]
    for c in range(0, d - 1, 2):
        # Bottom boundary r=d-1 (even): interior (d-2, c) has (d-2+c) = odd+c -> Z when c even, X when c odd!
        # So {(d-1, c), (d-1, c+1)} shares 2 qubits with Z-plaquette (d-2, c) -> X check!
        hx_rows.append([q(d - 1, c), q(d - 1, c + 1)])
    for r in range(0, d - 1, 2):
        # Left boundary c=0: interior (r, 0) is X when r even -> {(r,0),(r+1,0)} shares 2 qubits with X-plaquette (r,0) -> Z check!
        hz_rows.append([q(r, 0), q(r + 1, 0)])
    for r in range(1, d - 1, 2):
        # Right boundary c=d-1 (even): interior (r, d-2) has r+(d-2) = odd+odd = even -> X!
        # So {(r, d-1), (r+1, d-1)} shares 2 qubits with X-plaquette (r, d-2) -> Z check!
        hz_rows.append([q(r, d - 1), q(r + 1, d - 1)])

    HX = np.zeros((len(hx_rows), n), dtype=np.uint8)
    for i, supp in enumerate(hx_rows):
        for j in supp:
            HX[i, j] = 1
    HZ = np.zeros((len(hz_rows), n), dtype=np.uint8)
    for i, supp in enumerate(hz_rows):
        for j in supp:
            HZ[i, j] = 1
    if np.any((HX.astype(np.int64) @ HZ.T.astype(np.int64)) & 1):
        raise ValueError("Surface code commutativity failed!")
    if HX.shape[0] + HZ.shape[0] != n - 1:
        raise ValueError(f"Surface code check count {HX.shape[0]}+{HZ.shape[0]} != {n-1}")
    return HX, HZ


def run_bposd_on_matrices(HX: np.ndarray, HZ: np.ndarray, ps: list[float], shots: int, threads: int) -> dict:
    bench_bin = os.path.join(REPO_DIR, "src", "bposd_bench")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=True) as tf:
        tf.write(f"{HX.shape[1]} {HX.shape[0]} {HZ.shape[0]}\n")
        for row in HX:
            s = np.flatnonzero(row)
            tf.write(f"{len(s)} " + " ".join(map(str, s)) + "\n")
        for row in HZ:
            s = np.flatnonzero(row)
            tf.write(f"{len(s)} " + " ".join(map(str, s)) + "\n")
        tf.flush()
        cmd = [bench_bin, tf.name, str(shots), str(threads), "depol"] + [f"{p:.6f}" for p in ps]
        out = subprocess.check_output(cmd, text=True)
        return json.loads(out)


def estimate_pseudo_threshold(points: list[dict]) -> float | None:
    """
    Estimate depolarizing code-capacity pseudo-threshold p_0 where per_logical_ler(p_0) == p_0
    by log-linear interpolation between the crossing bracket.
    """
    pts = sorted(points, key=lambda x: x["p"])
    for i in range(len(pts) - 1):
        p1, y1 = pts[i]["p"], pts[i]["per_logical_ler"]
        p2, y2 = pts[i + 1]["p"], pts[i + 1]["per_logical_ler"]
        if y1 <= p1 and y2 >= p2 and y2 > 0:
            if y1 == 0:
                # Linear fallback on ratio y/p
                r1, r2 = 0.0, y2 / p2
                t = (1.0 - r1) / max(1e-12, r2 - r1)
                return round(p1 + t * (p2 - p1), 5)
            # Log-log linear interpolation of y(p) = a * p^b crossing y = p
            lp1, lp2 = math.log(p1), math.log(p2)
            ly1, ly2 = math.log(y1), math.log(y2)
            # Solve ly1 + t*(ly2 - ly1) = lp1 + t*(lp2 - lp1)
            denom = (ly2 - ly1) - (lp2 - lp1)
            if abs(denom) < 1e-12:
                return round(0.5 * (p1 + p2), 5)
            t = (lp1 - ly1) / denom
            t = max(0.0, min(1.0, t))
            return round(math.exp(lp1 + t * (lp2 - lp1)), 5)
    return None


def main():
    shots = int(sys.argv[1]) if len(sys.argv) >= 2 else 10000
    threads = int(sys.argv[2]) if len(sys.argv) >= 3 else 8
    ps = [0.005, 0.01, 0.02, 0.03, 0.04, 0.05, 0.07, 0.09, 0.11, 0.13, 0.15, 0.17, 0.19, 0.22]

    results = {"channel": "code_capacity_depolarizing", "decoder": "Normalized Min-Sum BP (alpha=0.625, 50 iter) + OSD-CS2 (lambda=40)", "shots_per_p": shots, "p_grid": ps, "baselines": [], "certified_codes": []}

    # 1. Baseline references: Bravyi et al. Nature 2024 + Rotated Surface Codes
    baselines = [
        ("Bravyi2024_BB_72_12_6", 6, 72, 12, 6, *make_bb_matrices(6, 6, [(3,0),(0,1),(0,2)], [(0,3),(1,0),(2,0)])),
        ("Bravyi2024_BB_144_12_12", 6, 144, 12, 12, *make_bb_matrices(12, 6, [(3,0),(0,1),(0,2)], [(0,3),(1,0),(2,0)])),
        ("Surface_25_1_5", 4, 25, 1, 5, *make_rotated_surface_code(5)),
        ("Surface_49_1_7", 4, 49, 1, 7, *make_rotated_surface_code(7)),
        ("Surface_81_1_9", 4, 81, 1, 9, *make_rotated_surface_code(9)),
        ("Surface_121_1_11", 4, 121, 1, 11, *make_rotated_surface_code(11)),
    ]
    print("=== Benchmarking Literature Baselines (Depolarizing Code-Capacity BP-OSD) ===", flush=True)
    for name, w, n, k, d, HX, HZ in baselines:
        res = run_bposd_on_matrices(HX, HZ, ps, shots, threads)
        p0 = estimate_pseudo_threshold(res["points"])
        pt_02 = next(pt for pt in res["points"] if abs(pt["p"] - 0.02) < 1e-6)
        pt_05 = next(pt for pt in res["points"] if abs(pt["p"] - 0.05) < 1e-6)
        print(f"  {name:26s} w={w} [[{n:3d},{k:2d},{d:2d}]] p0={p0}  pL(2%)={pt_02['per_logical_ler']:.2e}  pL(5%)={pt_05['per_logical_ler']:.2e}", flush=True)
        results["baselines"].append({
            "name": name, "w": w, "n": n, "k": k, "d": d,
            "pseudo_threshold_p0": p0,
            "points": res["points"],
        })

    # 2. All dual-certified codes in certificates/
    cert_paths = sorted(glob.glob(os.path.join(REPO_DIR, "certificates", "*.json")))
    print(f"\n=== Benchmarking {len(cert_paths)} Certified Pareto-Record Codes ===", flush=True)
    for cp in cert_paths:
        cert = json.load(open(cp))
        cid = cert["code_id"]
        p = cert["parameters"]
        n = p["n"]
        HX = np.zeros((cert["parity_check_matrices"]["m_X"], n), dtype=np.uint8)
        for i, supp in enumerate(cert["parity_check_matrices"]["H_X_rows"]):
            for c in supp:
                HX[i, c] = 1
        HZ = np.zeros((cert["parity_check_matrices"]["m_Z"], n), dtype=np.uint8)
        for i, supp in enumerate(cert["parity_check_matrices"]["H_Z_rows"]):
            for c in supp:
                HZ[i, c] = 1
        res = run_bposd_on_matrices(HX, HZ, ps, shots, threads)
        p0 = estimate_pseudo_threshold(res["points"])
        pt_02 = next(pt for pt in res["points"] if abs(pt["p"] - 0.02) < 1e-6)
        pt_05 = next(pt for pt in res["points"] if abs(pt["p"] - 0.05) < 1e-6)
        print(f"  {cid:38s} w={p['w']} [[{n:3d},{p['k']:2d},{p['d']:2d}]] p0={p0}  pL(2%)={pt_02['per_logical_ler']:.2e}  pL(5%)={pt_05['per_logical_ler']:.2e}", flush=True)

        # Save benchmark directly into certificate JSON AND master benchmark JSON
        b_rec = {
            "channel": results["channel"],
            "decoder": results["decoder"],
            "shots_per_p": shots,
            "pseudo_threshold_p0": p0,
            "points": res["points"],
        }
        cert["bposd_benchmark"] = b_rec
        with open(cp, "w") as f:
            json.dump(cert, f, indent=2)

        results["certified_codes"].append({
            "code_id": cid, "w": p["w"], "n": n, "k": p["k"], "d": p["d"],
            "kd2_over_n": p["kd2_over_n"],
            "pseudo_threshold_p0": p0,
            "points": res["points"],
        })

    out_path = os.path.join(REPO_DIR, "results", "bposd_benchmarks.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved full BP-OSD benchmark suite -> {out_path}", flush=True)


if __name__ == "__main__":
    main()
