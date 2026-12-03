#!/usr/bin/env python3
"""
Automated Test Suite for Machine-Certifiable Finite-Length CSS qLDPC Codes.

Covers:
  1. GF(2) RREF, nullspace, CSS commutativity, and canonical logical basis invariants.
  2. Exact agreement between BOTH independent exact certifiers (SciPy HiGHS MILP
     and C++20 Exact Branch-and-Bound) on published benchmarks (Steane [[7,1,3]],
     Bravyi et al. Nature 2024 BB [[72,12,6]]) AND on all 20 certified codes.
  3. Direct C++20 JSON certificate parsing (`--json` & auto-detect) and strict
     rejection of malformed JSON / malformed sparse text (non-zero exit).
  4. Verifier CLI non-zero exit guards when both solvers are skipped or when
     the C++20 binary is missing (no false-success path).
  5. Negative/adversarial tests: tampering with H_X/H_Z, corrupting a witness,
     injecting a trivial stabilizer as a witness, overclaiming d by +1, or
     overclaiming two-tier Pareto status MUST fail!
  6. Literature baseline integrity: 20 primary papers + UnitaryQLDPC2026
     (826 deduplicated entries), valid citations, zero duplicates.
  7. Hardware analyzer invariants: exact weights, connectedness, girth.
  8. Portfolio mutual Pareto optimality across all 20 certificates.
"""

from __future__ import annotations
import glob
import json
import os
import subprocess
import sys
import tempfile
import numpy as np
import pytest

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_DIR, "src"))
sys.path.insert(0, REPO_DIR)

from milp_certifier import gf2_rref, css_logical_bases, certify_css_distance_milp, verify_automorphisms
from hardware_analysis import analyze_tanner_graph
from verify_qldpc_certificates import (
    EXPECTED_PORTFOLIO_SPECS,
    rows_to_dense,
    in_rowspace_gf2,
    validate_portfolio_completeness,
    verify_single_certificate,
)


def make_steane_7_1_3():
    H = np.array([
        [0, 0, 0, 1, 1, 1, 1],
        [0, 1, 1, 0, 0, 1, 1],
        [1, 0, 1, 0, 1, 0, 1],
    ], dtype=np.uint8)
    return H, H.copy()


def make_bb(l: int, m: int, A_terms, B_terms):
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


def test_steane_exact_dual_certification():
    HX, HZ = make_steane_7_1_3()
    mres = certify_css_distance_milp(HX, HZ, max_workers=1, sparsify=False)
    assert mres["exact_proven"]
    assert (mres["n"], mres["k"], mres["d_X"], mres["d_Z"], mres["d"]) == (7, 1, 3, 3, 3)

    bnb_bin = os.path.join(REPO_DIR, "src", "exact_dist_bnb")
    assert os.path.isfile(bnb_bin), "Compile src/exact_dist_bnb via `make` before running tests"
    with tempfile.NamedTemporaryFile("w", suffix=".txt") as tf:
        tf.write("7 3 3\n")
        for H in (HX, HZ):
            for row in H:
                s = np.flatnonzero(row)
                tf.write(f"{len(s)} " + " ".join(map(str, s)) + "\n")
        tf.flush()
        bres = json.loads(subprocess.check_output([bnb_bin, tf.name, "2"], text=True))
        assert bres["exact_proven"] and bres["d"] == 3 and bres["k"] == 1


def test_bravyi_72_12_6_dual_certification():
    HX, HZ = make_bb(6, 6, [(3, 0), (0, 1), (0, 2)], [(0, 3), (1, 0), (2, 0)])
    mres = certify_css_distance_milp(HX, HZ, max_workers=4, sparsify=True)
    assert mres["exact_proven"]
    assert (mres["n"], mres["k"], mres["d_X"], mres["d_Z"], mres["d"]) == (72, 12, 6, 6, 6)

    bnb_bin = os.path.join(REPO_DIR, "src", "exact_dist_bnb")
    assert os.path.isfile(bnb_bin), "Compile src/exact_dist_bnb via `make` before running tests"
    with tempfile.NamedTemporaryFile("w", suffix=".txt") as tf:
        tf.write(f"72 {HX.shape[0]} {HZ.shape[0]}\n")
        for H in (HX, HZ):
            for row in H:
                s = np.flatnonzero(row)
                tf.write(f"{len(s)} " + " ".join(map(str, s)) + "\n")
        tf.flush()
        bres = json.loads(subprocess.check_output([bnb_bin, tf.name, "4"], text=True))
        assert bres["exact_proven"] and (bres["n"], bres["k"], bres["d"]) == (72, 12, 6)


def test_cpp_bnb_direct_json_and_malformed_rejection():
    bnb_bin = os.path.join(REPO_DIR, "src", "exact_dist_bnb")
    assert os.path.isfile(bnb_bin)
    cert_126 = os.path.join(REPO_DIR, "certificates", "w6_n126_k14_d8_LP33_Z7rtimesZ3.json")

    # Direct JSON path (as advertised in explorer UI) and explicit --json flag
    for cmd in ([bnb_bin, cert_126, "4"], [bnb_bin, "--json", cert_126, "4"]):
        res = json.loads(subprocess.check_output(cmd, text=True))
        assert res["exact_proven"] is True
        assert (res["n"], res["k"], res["d_X"], res["d_Z"], res["d"]) == (126, 14, 8, 8, 8)

    # Malformed inputs MUST exit non-zero and never claim exact_proven
    bad_cases = [
        ("", ".txt"),
        ("not numbers\n", ".txt"),
        ("0 0 0\n", ".txt"),
        ("{}", ".json"),
        ("{invalid json", ".json"),
        ('{"foo": 1}', ".json"),
        ('{"parity_check_matrices": {"n": 0, "H_X_rows": [], "H_Z_rows": []}}', ".json"),
    ]
    for payload, suffix in bad_cases:
        with tempfile.NamedTemporaryFile("w", suffix=suffix) as tf:
            tf.write(payload)
            tf.flush()
            proc = subprocess.run([bnb_bin, tf.name], capture_output=True, text=True)
            assert proc.returncode != 0, f"Malformed payload {payload!r} unexpectedly exited 0"
            assert "exact_proven" not in proc.stdout


def test_verifier_rejects_skipped_both_solvers_and_missing_binary():
    verifier = os.path.join(REPO_DIR, "verify_qldpc_certificates.py")
    # Skipping BOTH solvers must exit non-zero (code 2) and never report full verification
    proc = subprocess.run(
        [sys.executable, verifier, "--skip-milp", "--skip-bnb", "--code", "w6_n72_k6_d9"],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 2
    assert "zero-trust" not in proc.stdout.lower()
    assert "INCOMPLETE VERIFICATION" in proc.stderr

    # Requesting BnB with a non-existent binary must raise FileNotFoundError
    base_codes = json.load(open(os.path.join(REPO_DIR, "results", "literature_baseline.json")))["codes"]
    cert_72 = os.path.join(REPO_DIR, "certificates", "w6_n72_k6_d9_Coset2BGA_D4xC18.json")
    with pytest.raises(FileNotFoundError):
        verify_single_certificate(
            cert_72, base_codes, workers=2, run_milp=False, run_bnb=True, bnb_bin="/nonexistent/exact_dist_bnb"
        )


def test_adversarial_non_commuting_rejected():
    HX, HZ = make_steane_7_1_3()
    HZ_bad = HZ.copy()
    HZ_bad[0, 0] ^= 1
    with pytest.raises(ValueError, match="commutativity"):
        css_logical_bases(HX, HZ_bad)


def test_adversarial_trivial_stabilizer_witness_detected():
    HX, HZ = make_steane_7_1_3()
    assert in_rowspace_gf2(HX[0], HX)
    logical = np.array([1, 1, 1, 0, 0, 0, 0], dtype=np.uint8)
    assert not np.any((HZ @ logical) & 1)
    assert not in_rowspace_gf2(logical, HX)


def test_adversarial_tampered_automorphism_rejected():
    HX, HZ = make_steane_7_1_3()
    with pytest.raises(ValueError, match="bijection"):
        verify_automorphisms(HX, HZ, [[0, 0, 2, 3, 4, 5, 6]])
    with pytest.raises(ValueError, match="preserve"):
        verify_automorphisms(HX, HZ, [[3, 1, 2, 0, 4, 5, 6]])


def test_adversarial_overclaimed_distance_rejected():
    base_codes = json.load(open(os.path.join(REPO_DIR, "results", "literature_baseline.json")))["codes"]
    cert_paths = sorted(glob.glob(os.path.join(REPO_DIR, "certificates", "*.json")))
    assert len(cert_paths) >= 1
    cert = json.load(open(cert_paths[0]))
    cert["parameters"]["d"] += 1
    cert["parameters"]["d_X"] += 1
    with tempfile.TemporaryDirectory() as td:
        # Canonical filename rejects via canonical spec binding
        cpath = os.path.join(td, f"{cert['code_id']}.json")
        with open(cpath, "w", encoding="utf-8") as fh:
            json.dump(cert, fh)
        with pytest.raises(ValueError, match="canonical portfolio spec"):
            verify_single_certificate(cpath, base_codes, workers=2, run_milp=False, run_bnb=True)

        # Non-canonical custom code_id matching filename still rejects via witness/BnB check
        custom = json.loads(json.dumps(cert))
        custom["code_id"] = "custom_overclaimed_d_test"
        custom_path = os.path.join(td, "custom_overclaimed_d_test.json")
        with open(custom_path, "w", encoding="utf-8") as fh:
            json.dump(custom, fh)
        with pytest.raises(ValueError, match="witness_X"):
            verify_single_certificate(custom_path, base_codes, workers=2, run_milp=False, run_bnb=True)


def test_hardware_analyzer_surface_code():
    HX = np.array([
        [1, 1, 0, 1, 1, 0, 0, 0, 0],
        [0, 0, 0, 0, 1, 1, 0, 1, 1],
        [0, 1, 1, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 1, 1, 0],
    ], dtype=np.uint8)
    HZ = np.array([
        [0, 1, 1, 0, 1, 1, 0, 0, 0],
        [0, 0, 0, 1, 1, 0, 1, 1, 0],
        [1, 0, 0, 1, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 1, 0, 0, 1],
    ], dtype=np.uint8)
    hw = analyze_tanner_graph(HX, HZ, check_biplanar=False)
    assert hw["max_check_weight"] == 4
    assert hw["connected"] is True
    assert hw["girth_X"] == 0 and hw["girth_Z"] == 0
    assert hw["four_cycles_combined"] > 0

    HX_s, HZ_s = make_steane_7_1_3()
    hw_s = analyze_tanner_graph(HX_s, HZ_s, check_biplanar=False)
    assert hw_s["max_check_weight"] == 4
    assert hw_s["girth_X"] == 4 and hw_s["girth_Z"] == 4


def test_literature_baseline_integrity():
    base_path = os.path.join(REPO_DIR, "results", "literature_baseline.json")
    data = json.load(open(base_path))
    assert data["schema_version"] == "3.0"
    assert len(data["citations"]) == 21
    assert data["corpus_summary"]["primary_papers"] == 20
    assert len(data["codes"]) == 826
    assert data["corpus_summary"]["published_arxiv_codes"] == 584
    assert data["corpus_summary"]["community_leaderboard_codes"] == 242
    assert data["corpus_summary"]["omitted_trivial_d1_challenge_pareto_tuples"] == 14
    sf = data["corpus_summary"]["scope_filter"]
    assert sf["n_max"] == 300 and sf["w_max"] == 8 and sf["k_min"] == 2 and sf["d_min"] == 2
    assert "d >= 2" in data["scope"] and "14 trivial d = 1" in data["scope"]
    seen = set()
    for c in data["codes"]:
        assert c["citation"] in data["citations"]
        assert c["source_tier"] in ("published_arxiv", "community_leaderboard")
        assert c["w"] in (6, 7, 8)
        assert c["n"] <= 300 and c["k"] >= 2 and c["d"] >= 2
        key = (c["w"], c["n"], c["k"], c["d"])
        assert key not in seen, f"Duplicate baseline tuple {key}"
        seen.add(key)
    # Confirm Lin2024 [[192,12,14]] is now recorded as exact_distance=True
    matches_192 = [c for c in data["codes"] if (c["w"], c["n"], c["k"], c["d"]) == (6, 192, 12, 14)]
    assert len(matches_192) == 1 and matches_192[0]["exact_distance"] is True


def test_adversarial_overclaimed_pareto_status_rejected():
    """Overclaiming Pareto frontier status or flipping Tanner-graph isomorphism status MUST fail."""
    base_codes = json.load(open(os.path.join(REPO_DIR, "results", "literature_baseline.json")))["codes"]
    dom_cert_path = os.path.join(REPO_DIR, "certificates", "w6_n196_k12_d14_LP22_C7xC7.json")
    cert = json.load(open(dom_cert_path))
    assert cert["literature_comparison"]["pareto_status_vs_all_2026"] == "dominated_by_late_2026_exact"
    assert cert["literature_comparison"]["pareto_status_vs_published_arxiv_2026"] == "dominated_by_published_arxiv_exact_2026"
    cert["literature_comparison"]["pareto_status_vs_all_2026"] = "strictly_undominated_vs_all_2026"
    with tempfile.TemporaryDirectory() as td:
        cpath = os.path.join(td, f"{cert['code_id']}.json")
        with open(cpath, "w", encoding="utf-8") as fh:
            json.dump(cert, fh)
        with pytest.raises(ValueError, match="dominated"):
            verify_single_certificate(cpath, base_codes, workers=2, run_milp=False, run_bnb=False)

    # Flipping non-isomorphic frontier tie w7 [[150,33,6]] -> frontier_isomorphic_2026 MUST fail
    noniso_cert = json.load(open(os.path.join(REPO_DIR, "certificates", "w7_n150_k33_d6_LP12_S3xC5.json")))
    noniso_cert["literature_comparison"]["pareto_status_vs_all_2026"] = "frontier_isomorphic_2026"
    with tempfile.TemporaryDirectory() as td:
        cpath = os.path.join(td, f"{noniso_cert['code_id']}.json")
        with open(cpath, "w", encoding="utf-8") as fh:
            json.dump(noniso_cert, fh)
        with pytest.raises(ValueError, match="isomorphic=False"):
            verify_single_certificate(cpath, base_codes, workers=2, run_milp=False, run_bnb=False)

    # Flipping isomorphic frontier tie w6 [[160,36,6]] -> frontier_nonisomorphic_tie_2026 MUST fail
    iso_cert = json.load(open(os.path.join(REPO_DIR, "certificates", "w6_n160_k36_d6_LP12_Z8rtimesZ4.json")))
    iso_cert["literature_comparison"]["pareto_status_vs_all_2026"] = "frontier_nonisomorphic_tie_2026"
    with tempfile.TemporaryDirectory() as td:
        cpath = os.path.join(td, f"{iso_cert['code_id']}.json")
        with open(cpath, "w", encoding="utf-8") as fh:
            json.dump(iso_cert, fh)
        with pytest.raises(ValueError, match="isomorphic external comparator"):
            verify_single_certificate(cpath, base_codes, workers=2, run_milp=False, run_bnb=False)


def test_verifier_python_OB_rejects_tie_swaps_and_tampering():
    """
    Running the standalone verifier under `python -OB` (which strips `assert`)
    MUST still validate valid codes (RC=0) AND reject swapped frontier-tie
    isomorphism labels on BOTH w7_n150 and w6_n160 as well as tampered distances (RC=1).
    """
    import shutil

    with tempfile.TemporaryDirectory() as tmpdir:
        shutil.copy2(
            os.path.join(REPO_DIR, "verify_qldpc_certificates.py"),
            os.path.join(tmpdir, "verify_qldpc_certificates.py"),
        )
        shutil.copytree(os.path.join(REPO_DIR, "src"), os.path.join(tmpdir, "src"))
        shutil.copytree(os.path.join(REPO_DIR, "results"), os.path.join(tmpdir, "results"))
        cert_dir = os.path.join(tmpdir, "certificates")
        os.makedirs(cert_dir)

        tie_files = [
            ("w7_n150_k33_d6_LP12_S3xC5.json", "w7_n150", "frontier_isomorphic_2026"),
            ("w6_n160_k36_d6_LP12_Z8rtimesZ4.json", "w6_n160", "frontier_nonisomorphic_tie_2026"),
        ]
        for fname, _, _ in tie_files:
            shutil.copy2(os.path.join(REPO_DIR, "certificates", fname), os.path.join(cert_dir, fname))

        verifier = os.path.join(tmpdir, "verify_qldpc_certificates.py")

        # 1. Valid tie certificates MUST pass under python -OB
        for _, code_sub, _ in tie_files:
            proc = subprocess.run(
                [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "2", "--code", code_sub],
                capture_output=True,
                text=True,
            )
            assert proc.returncode == 0, f"Valid {code_sub} failed under -OB: {proc.stderr}"

        # 2. Swapping tie isomorphism labels on BOTH w7_n150 and w6_n160 MUST exit 1 under -OB
        for fname, code_sub, swapped_status in tie_files:
            cpath = os.path.join(cert_dir, fname)
            with open(cpath, encoding="utf-8") as fh:
                orig = json.load(fh)
            tampered = json.loads(json.dumps(orig))
            tampered["literature_comparison"]["pareto_status_vs_all_2026"] = swapped_status
            with open(cpath, "w", encoding="utf-8") as fh:
                json.dump(tampered, fh)

            proc = subprocess.run(
                [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "2", "--code", code_sub],
                capture_output=True,
                text=True,
            )
            assert proc.returncode == 1, (
                f"Swapped tie label on {code_sub} unexpectedly returned {proc.returncode} under -OB!\n"
                f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
            )
            assert "ERROR verifying" in proc.stderr

            # Restore original before next case
            with open(cpath, "w", encoding="utf-8") as fh:
                json.dump(orig, fh)

        # 3. Overclaiming distance MUST also exit 1 under -OB
        cpath = os.path.join(cert_dir, tie_files[0][0])
        with open(cpath, encoding="utf-8") as fh:
            tampered = json.load(fh)
        tampered["parameters"]["d"] += 1
        tampered["parameters"]["d_X"] += 1
        with open(cpath, "w", encoding="utf-8") as fh:
            json.dump(tampered, fh)
        proc = subprocess.run(
            [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "2", "--code", "w7_n150"],
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 1, f"Overclaimed d unexpectedly passed under -OB: {proc.stdout}"


def test_verifier_python_OB_rejects_non_integer_and_invalid_witnesses():
    """
    Running the standalone verifier under `python -OB` MUST reject non-integer
    (float/bool/string), out-of-range, and duplicate witness support coordinates
    (including the external audit case `w6_n126` witness coordinate `13 -> 13.5`).
    """
    import shutil

    fname = "w6_n126_k14_d8_LP33_Z7rtimesZ3.json"
    with tempfile.TemporaryDirectory() as tmpdir:
        shutil.copy2(
            os.path.join(REPO_DIR, "verify_qldpc_certificates.py"),
            os.path.join(tmpdir, "verify_qldpc_certificates.py"),
        )
        shutil.copytree(os.path.join(REPO_DIR, "src"), os.path.join(tmpdir, "src"))
        shutil.copytree(os.path.join(REPO_DIR, "results"), os.path.join(tmpdir, "results"))
        cert_dir = os.path.join(tmpdir, "certificates")
        os.makedirs(cert_dir)
        cpath = os.path.join(cert_dir, fname)
        shutil.copy2(os.path.join(REPO_DIR, "certificates", fname), cpath)
        verifier = os.path.join(tmpdir, "verify_qldpc_certificates.py")

        with open(cpath, encoding="utf-8") as fh:
            orig = json.load(fh)
        assert orig["exact_witnesses"]["witness_X"][0] == 13

        # Baseline valid w6_n126 MUST pass under python -OB
        proc_ok = subprocess.run(
            [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "2", "--code", "w6_n126"],
            capture_output=True,
            text=True,
        )
        assert proc_ok.returncode == 0, f"Valid w6_n126 failed under -OB: {proc_ok.stderr}"

        def mut_wit_x(new_list):
            d = json.loads(json.dumps(orig))
            d["exact_witnesses"]["witness_X"] = new_list
            return d

        def mut_wit_z(new_list):
            d = json.loads(json.dumps(orig))
            d["exact_witnesses"]["witness_Z"] = new_list
            return d

        wx = list(orig["exact_witnesses"]["witness_X"])
        wz = list(orig["exact_witnesses"]["witness_Z"])
        bad_cases = [
            ("float_13_5", mut_wit_x([13.5] + wx[1:])),
            ("float_13_0", mut_wit_x([13.0] + wx[1:])),
            ("bool_True", mut_wit_x([True] + wx[1:])),
            ("bool_False", mut_wit_x([False] + wx[1:])),
            ("str_13", mut_wit_x(["13"] + wx[1:])),
            ("none_entry", mut_wit_x([None] + wx[1:])),
            ("neg_index", mut_wit_x([-1] + wx[1:])),
            ("oob_index_n", mut_wit_x([126] + wx[1:])),
            ("dup_witness_same_len", mut_wit_x([13, 13] + wx[2:])),
            ("dup_witness_appended", mut_wit_x([13] + wx)),
            ("wit_z_float_15_5", mut_wit_z([15.5] + wz[1:])),
            ("wit_x_not_list", mut_wit_x("13")),
        ]
        for label, payload in bad_cases:
            with open(cpath, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            proc = subprocess.run(
                [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "2", "--code", "w6_n126"],
                capture_output=True,
                text=True,
            )
            assert proc.returncode == 1, (
                f"Adversarial witness case {label!r} unexpectedly exited {proc.returncode} under -OB!\n"
                f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
            )
            assert "ERROR verifying" in proc.stderr


def test_verifier_python_OB_rejects_non_integer_params_matrices_and_automorphisms():
    """
    Strict integer validation under `python -OB` MUST reject floats, booleans,
    strings, out-of-range indices, and duplicate matrix entries across parameters,
    parity-check matrices, hardware metrics, and automorphisms.
    """
    import shutil

    fname = "w6_n126_k14_d8_LP33_Z7rtimesZ3.json"
    with tempfile.TemporaryDirectory() as tmpdir:
        shutil.copy2(
            os.path.join(REPO_DIR, "verify_qldpc_certificates.py"),
            os.path.join(tmpdir, "verify_qldpc_certificates.py"),
        )
        shutil.copytree(os.path.join(REPO_DIR, "src"), os.path.join(tmpdir, "src"))
        shutil.copytree(os.path.join(REPO_DIR, "results"), os.path.join(tmpdir, "results"))
        cert_dir = os.path.join(tmpdir, "certificates")
        os.makedirs(cert_dir)
        cpath = os.path.join(cert_dir, fname)
        shutil.copy2(os.path.join(REPO_DIR, "certificates", fname), cpath)
        verifier = os.path.join(tmpdir, "verify_qldpc_certificates.py")

        with open(cpath, encoding="utf-8") as fh:
            orig = json.load(fh)

        def clone():
            return json.loads(json.dumps(orig))

        cases = []
        for field, bad_val in [
            ("n", 126.0),
            ("k", "14"),
            ("d", 8.5),
            ("d_X", True),
            ("d_Z", "8"),
            ("w", 6.0),
            ("row_weight", 6.5),
            ("col_weight", True),
            ("tanner_automorphism_group_order", "1"),
        ]:
            d = clone()
            d["parameters"][field] = bad_val
            cases.append((f"param_{field}_{bad_val!r}", d))

        d = clone()
        d["parity_check_matrices"]["n"] = 126.0
        cases.append(("pcm_n_float", d))

        d = clone()
        d["parity_check_matrices"]["m_X"] = "63"
        cases.append(("pcm_mX_str", d))

        d = clone()
        d["parity_check_matrices"]["H_X_rows"][0][2] = 13.5
        cases.append(("hx_float_entry", d))

        d = clone()
        d["parity_check_matrices"]["H_X_rows"][0][0] = False
        cases.append(("hx_bool_entry", d))

        d = clone()
        d["parity_check_matrices"]["H_Z_rows"][0][0] = "0"
        cases.append(("hz_str_entry", d))

        d = clone()
        d["parity_check_matrices"]["H_X_rows"][0].append(d["parity_check_matrices"]["H_X_rows"][0][0])
        cases.append(("hx_duplicate_entry", d))

        d = clone()
        d["verified_automorphisms"][0][0] = False
        cases.append(("aut_bool_entry", d))

        d = clone()
        d["verified_automorphisms"][0][1] = 1.0
        cases.append(("aut_float_entry", d))

        d = clone()
        d["hardware_metrics"]["max_check_weight"] = 6.0
        cases.append(("hw_float_weight", d))

        d = clone()
        d["hardware_metrics"]["girth_X"] = True
        cases.append(("hw_bool_girth", d))

        for label, payload in cases:
            with open(cpath, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            proc = subprocess.run(
                [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "2", "--code", "w6_n126"],
                capture_output=True,
                text=True,
            )
            assert proc.returncode == 1, (
                f"Adversarial case {label!r} unexpectedly exited {proc.returncode} under -OB!\n"
                f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
            )
            assert "ERROR verifying" in proc.stderr


def test_strict_int_helpers_in_verifier_and_src():
    """Unit-check strict int guards in rows_to_dense, verify_automorphisms, and tanner_isomorphism."""
    from tanner_isomorphism import check_colored_tanner_isomorphism
    from verify_qldpc_certificates import _require_strict_int

    for bad in (13.5, 13.0, True, False, "13", None):
        with pytest.raises(ValueError):
            _require_strict_int(bad, "test_val")
        with pytest.raises(ValueError):
            rows_to_dense([[bad, 1]], 4)
    with pytest.raises(ValueError, match="duplicate"):
        rows_to_dense([[0, 0, 1]], 4)

    HX, HZ = make_steane_7_1_3()
    for bad_perm in ([False, 1, 2, 3, 4, 5, 6], [0.0, 1, 2, 3, 4, 5, 6], ["0", 1, 2, 3, 4, 5, 6]):
        with pytest.raises(ValueError):
            verify_automorphisms(HX, HZ, [bad_perm])

    with pytest.raises(ValueError):
        check_colored_tanner_isomorphism(4, [[0.5, 1]], [[2, 3]], 4, [[0, 1]], [[2, 3]])
    with pytest.raises(ValueError):
        check_colored_tanner_isomorphism(4, [[True, 1]], [[2, 3]], 4, [[0, 1]], [[2, 3]])
    with pytest.raises(ValueError, match="duplicate"):
        check_colored_tanner_isomorphism(4, [[0, 0, 1]], [[2, 3]], 4, [[0, 1]], [[2, 3]])


def test_milp_certifier_uses_spawn_context():
    """Ensure parallel HiGHS MILP explicitly uses 'spawn' to avoid Linux fork deadlock."""
    import inspect

    src = inspect.getsource(certify_css_distance_milp)
    assert 'multiprocessing.get_context("spawn")' in src or "multiprocessing.get_context('spawn')" in src


def test_colored_tanner_isomorphism_frontier_ties():
    """Verify exact 3-colored Tanner-graph isomorphism on all 4 frontier ties (3 iso, 1 non-iso)."""
    from tanner_isomorphism import check_colored_tanner_isomorphism, load_frontier_tie_comparators

    comp_map = load_frontier_tie_comparators(REPO_DIR)
    expected = {
        "w6_n72_k6_d9_Coset2BGA_D4xC18.json": True,
        "w6_n160_k36_d6_LP12_Z8rtimesZ4.json": True,
        "w6_n240_k16_d14_LP22_C6xC10.json": True,
        "w7_n150_k33_d6_LP12_S3xC5.json": False,
    }
    for fn, exp_iso in expected.items():
        cert = json.load(open(os.path.join(REPO_DIR, "certificates", fn)))
        p = cert["parameters"]
        mats = cert["parity_check_matrices"]
        comps = comp_map[(int(p["w"]), int(p["n"]), int(p["k"]), int(p["d"]))]
        assert len(comps) == 1
        comp = comps[0]
        res_ir = check_colored_tanner_isomorphism(
            int(p["n"]),
            mats["H_X_rows"],
            mats["H_Z_rows"],
            int(comp["n"]),
            comp["H_X_rows"],
            comp["H_Z_rows"],
            prefer_pynauty=False,
        )
        assert res_ir["engine"] == "exact_1wl_ir"
        assert res_ir["isomorphic"] is exp_iso
        assert res_ir["verified_qubit_bijection"] is exp_iso
        res_auto = check_colored_tanner_isomorphism(
            int(p["n"]),
            mats["H_X_rows"],
            mats["H_Z_rows"],
            int(comp["n"]),
            comp["H_X_rows"],
            comp["H_Z_rows"],
            prefer_pynauty=True,
        )
        assert res_auto["isomorphic"] is exp_iso


def test_all_certificates_algebraic_and_bnb():
    base_codes = json.load(open(os.path.join(REPO_DIR, "results", "literature_baseline.json")))["codes"]
    cert_paths = sorted(glob.glob(os.path.join(REPO_DIR, "certificates", "*.json")))
    assert len(cert_paths) == 20, "Expected 20 certified qLDPC code certificates in certificates/"
    for cp in cert_paths:
        r = verify_single_certificate(cp, base_codes, workers=4, run_milp=False, run_bnb=True)
        assert r["verified"] and r["bnb_proven"] and r["structural_passed"]
        cert = json.load(open(cp))
        milp_rec = cert["dual_certification"]["highs_milp"]
        assert milp_rec["exact_proven"] is True
        assert milp_rec["d_X"] == r["d_X"]
        assert milp_rec["d_Z"] == r["d_Z"]
        assert milp_rec["d"] == r["d"]
        HX = rows_to_dense(cert["parity_check_matrices"]["H_X_rows"], r["n"])
        HZ = rows_to_dense(cert["parity_check_matrices"]["H_Z_rows"], r["n"])
        auts = cert.get("verified_automorphisms", [])
        if auts:
            vauts = verify_automorphisms(HX, HZ, auts)
            assert len(vauts) == milp_rec["verified_automorphisms_count"]


def test_portfolio_mutual_pareto_optimality():
    """Verify NO certified code dominates another certified code across (w, n, k, d)."""
    cert_paths = sorted(glob.glob(os.path.join(REPO_DIR, "certificates", "*.json")))
    certs = [json.load(open(cp)) for cp in cert_paths]
    assert len(certs) == 20
    for a in certs:
        pa = a["parameters"]
        for b in certs:
            if a["code_id"] == b["code_id"]:
                continue
            pb = b["parameters"]
            dominated = (
                pb["w"] <= pa["w"]
                and pb["n"] <= pa["n"]
                and pb["k"] >= pa["k"]
                and pb["d"] >= pa["d"]
            )
            assert not dominated, f"{a['code_id']} is dominated by {b['code_id']}!"


def test_expected_portfolio_specs_matches_all_20_certificates():
    """Verify EXPECTED_PORTFOLIO_SPECS binds all 20 canonical filenames to exact specs."""
    from pathlib import Path

    cert_paths = sorted(glob.glob(os.path.join(REPO_DIR, "certificates", "*.json")))
    assert len(EXPECTED_PORTFOLIO_SPECS) == 20
    assert len(cert_paths) == 20
    validate_portfolio_completeness(cert_paths)

    for cp in cert_paths:
        stem = Path(cp).stem
        assert stem in EXPECTED_PORTFOLIO_SPECS
        spec = EXPECTED_PORTFOLIO_SPECS[stem]
        cert = json.load(open(cp, encoding="utf-8"))
        p = cert["parameters"]
        lc = cert["literature_comparison"]
        assert cert["code_id"] == stem == spec["code_id"]
        assert (p["n"], p["k"], p["d"], p["d_X"], p["d_Z"], p["w"]) == (
            spec["n"],
            spec["k"],
            spec["d"],
            spec["d_X"],
            spec["d_Z"],
            spec["w"],
        )
        assert lc["pareto_status_vs_all_2026"] == spec["pareto_status_vs_all_2026"]
        assert lc["pareto_status_vs_published_arxiv_2026"] == spec["pareto_status_vs_published_arxiv_2026"]

    with pytest.raises(ValueError, match="missing 1"):
        validate_portfolio_completeness(cert_paths[:-1])
    with pytest.raises(ValueError, match="missing 20"):
        validate_portfolio_completeness([])
    with pytest.raises(ValueError, match="Duplicate"):
        validate_portfolio_completeness(cert_paths + [cert_paths[0]])
    with pytest.raises(ValueError, match="unexpected 1"):
        validate_portfolio_completeness(cert_paths + ["/tmp/extra_noncanonical_code.json"])


def test_verifier_python_OB_rejects_file_substitution_and_spec_mismatch():
    """
    Replacing w6_n126_k14_d8_LP33_Z7rtimesZ3.json with w6_n200_k44_d6_LP12_D4xC5.json
    MUST exit 1 under `python3 -OB` on BOTH unfiltered portfolio runs AND `--code w6_n126`,
    even if an attacker also rewrites `code_id` inside the substituted file.
    """
    import shutil

    src_200 = "w6_n200_k44_d6_LP12_D4xC5.json"
    dst_126 = "w6_n126_k14_d8_LP33_Z7rtimesZ3.json"
    with tempfile.TemporaryDirectory() as tmpdir:
        shutil.copy2(
            os.path.join(REPO_DIR, "verify_qldpc_certificates.py"),
            os.path.join(tmpdir, "verify_qldpc_certificates.py"),
        )
        shutil.copytree(os.path.join(REPO_DIR, "src"), os.path.join(tmpdir, "src"))
        shutil.copytree(os.path.join(REPO_DIR, "results"), os.path.join(tmpdir, "results"))
        cert_dir = os.path.join(tmpdir, "certificates")
        shutil.copytree(os.path.join(REPO_DIR, "certificates"), cert_dir)
        verifier = os.path.join(tmpdir, "verify_qldpc_certificates.py")

        # Baseline: valid unfiltered 20/20 portfolio passes under python3 -OB
        proc_valid = subprocess.run(
            [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "4"],
            capture_output=True,
            text=True,
        )
        assert proc_valid.returncode == 0, f"Valid 20/20 failed under -OB: {proc_valid.stderr}"
        assert "20/20 PASSED" in proc_valid.stdout
        assert "4/4 FRONTIER TIES VERIFIED" in proc_valid.stdout

        # 1. Direct file substitution: cp w6_n200...json w6_n126...json
        shutil.copy2(os.path.join(cert_dir, src_200), os.path.join(cert_dir, dst_126))

        proc_unfiltered = subprocess.run(
            [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "4"],
            capture_output=True,
            text=True,
        )
        assert proc_unfiltered.returncode == 1, (
            f"Substituted file unexpectedly exited {proc_unfiltered.returncode} unfiltered under -OB!\n"
            f"stdout:\n{proc_unfiltered.stdout}\nstderr:\n{proc_unfiltered.stderr}"
        )
        assert "does not match certificate code_id" in proc_unfiltered.stderr

        proc_filtered = subprocess.run(
            [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "4", "--code", "w6_n126"],
            capture_output=True,
            text=True,
        )
        assert proc_filtered.returncode == 1, (
            f"Substituted file unexpectedly exited {proc_filtered.returncode} with --code w6_n126 under -OB!\n"
            f"stdout:\n{proc_filtered.stdout}\nstderr:\n{proc_filtered.stderr}"
        )
        assert "does not match certificate code_id" in proc_filtered.stderr

        # 2. Forged code_id substitution: overwrite code_id inside copied w6_n200 to match w6_n126 stem
        forged = json.load(open(os.path.join(cert_dir, src_200), encoding="utf-8"))
        forged["code_id"] = "w6_n126_k14_d8_LP33_Z7rtimesZ3"
        with open(os.path.join(cert_dir, dst_126), "w", encoding="utf-8") as fh:
            json.dump(forged, fh)

        for extra_args in ([], ["--code", "w6_n126"]):
            proc_forged = subprocess.run(
                [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "4", *extra_args],
                capture_output=True,
                text=True,
            )
            assert proc_forged.returncode == 1, (
                f"Forged code_id substitution ({extra_args}) unexpectedly exited {proc_forged.returncode}!\n"
                f"stdout:\n{proc_forged.stdout}\nstderr:\n{proc_forged.stderr}"
            )
            assert "canonical portfolio spec" in proc_forged.stderr

        # 3. Non-canonical renamed file with mismatched code_id under --code MUST also exit 1
        renamed_path = os.path.join(cert_dir, "w6_custom_renamed.json")
        shutil.copy2(os.path.join(cert_dir, src_200), renamed_path)
        proc_renamed = subprocess.run(
            [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "2", "--code", "w6_custom_renamed"],
            capture_output=True,
            text=True,
        )
        assert proc_renamed.returncode == 1
        assert "does not match certificate code_id" in proc_renamed.stderr


def test_verifier_python_OB_rejects_incomplete_empty_and_extra_portfolio():
    """
    Unfiltered verifier runs under `python3 -OB` MUST reject:
      - 19-of-20 missing certificate directory (RC=1),
      - 21-of-20 extra certificate directory (RC=1),
      - 0-of-20 empty certificate directory (RC=1),
      - empty `--code ""` bypass attempt (RC=1).
    """
    import shutil

    with tempfile.TemporaryDirectory() as tmpdir:
        shutil.copy2(
            os.path.join(REPO_DIR, "verify_qldpc_certificates.py"),
            os.path.join(tmpdir, "verify_qldpc_certificates.py"),
        )
        shutil.copytree(os.path.join(REPO_DIR, "src"), os.path.join(tmpdir, "src"))
        shutil.copytree(os.path.join(REPO_DIR, "results"), os.path.join(tmpdir, "results"))
        cert_dir = os.path.join(tmpdir, "certificates")
        shutil.copytree(os.path.join(REPO_DIR, "certificates"), cert_dir)
        verifier = os.path.join(tmpdir, "verify_qldpc_certificates.py")

        # 1. Missing 19-of-20 portfolio MUST exit 1 under python3 -OB
        missing_target = os.path.join(cert_dir, "w6_n126_k14_d8_LP33_Z7rtimesZ3.json")
        os.remove(missing_target)
        proc_19 = subprocess.run(
            [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "2"],
            capture_output=True,
            text=True,
        )
        assert proc_19.returncode == 1, f"19/20 portfolio unexpectedly exited {proc_19.returncode}: {proc_19.stdout}"
        assert "found 19/20" in proc_19.stderr
        assert "w6_n126_k14_d8_LP33_Z7rtimesZ3" in proc_19.stderr

        # Empty --code "" MUST NOT bypass portfolio completeness
        proc_empty_flag = subprocess.run(
            [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "2", "--code", ""],
            capture_output=True,
            text=True,
        )
        assert proc_empty_flag.returncode == 1
        assert "non-empty" in proc_empty_flag.stderr

        # 2. Extra 21-of-20 portfolio MUST exit 1 under python3 -OB
        shutil.copy2(os.path.join(REPO_DIR, "certificates", "w6_n126_k14_d8_LP33_Z7rtimesZ3.json"), missing_target)
        extra_path = os.path.join(cert_dir, "w6_extra_unlisted.json")
        shutil.copy2(os.path.join(cert_dir, "w6_n200_k44_d6_LP12_D4xC5.json"), extra_path)
        proc_21 = subprocess.run(
            [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "2"],
            capture_output=True,
            text=True,
        )
        assert proc_21.returncode == 1, f"21/20 portfolio unexpectedly exited {proc_21.returncode}: {proc_21.stdout}"
        assert "found 21/20" in proc_21.stderr
        assert "w6_extra_unlisted" in proc_21.stderr

        # 3. Empty 0-of-20 certificate directory MUST exit 1 under python3 -OB
        for fp in glob.glob(os.path.join(cert_dir, "*.json")):
            os.remove(fp)
        proc_0 = subprocess.run(
            [sys.executable, "-OB", verifier, "--skip-milp", "--workers", "2"],
            capture_output=True,
            text=True,
        )
        assert proc_0.returncode == 1, f"Empty cert dir unexpectedly exited {proc_0.returncode}: {proc_0.stdout}"
        assert "found 0/20" in proc_0.stderr
