#!/usr/bin/env python3
"""Unit tests for the `qldpc-dist-cert` package (`qldpc_cert` API, CLI, orthogonality, dual certification)."""

from __future__ import annotations

import importlib.metadata
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import sparse

import qldpc_cert
from qldpc_cert import (
    certify_certificate_file,
    certify_css,
    compute_checks_sha256,
    ensure_bnb_binary,
    load_css_file,
    verify_css_orthogonality,
    verify_logical_witness,
)
from qldpc_cert.cli import main as cli_main

REPO_DIR = Path(__file__).resolve().parent.parent


def _steane_7_1_3() -> tuple[np.ndarray, np.ndarray]:
    H = np.array(
        [
            [0, 0, 0, 1, 1, 1, 1],
            [0, 1, 1, 0, 0, 1, 1],
            [1, 0, 1, 0, 1, 0, 1],
        ],
        dtype=np.uint8,
    )
    return H, H.copy()


def _rotated_surface_5() -> tuple[np.ndarray, np.ndarray]:
    """[[25, 1, 5]] rotated surface code (verify via standard construction)."""
    # Use the simple [[9, 1, 3]] Shor / rotated surface d=3 code for ultra-fast tests
    HX = np.array(
        [
            [1, 1, 0, 1, 1, 0, 0, 0, 0],
            [0, 0, 0, 0, 1, 1, 0, 1, 1],
            [0, 1, 1, 0, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 0, 1, 1, 0],
        ],
        dtype=np.uint8,
    )
    HZ = np.array(
        [
            [0, 1, 1, 0, 1, 1, 0, 0, 0],
            [0, 0, 0, 1, 1, 0, 1, 1, 0],
            [1, 0, 0, 1, 0, 0, 0, 0, 0],
            [0, 0, 0, 0, 0, 1, 0, 0, 1],
        ],
        dtype=np.uint8,
    )
    return HX, HZ


def test_package_metadata_and_binary_locator():
    assert qldpc_cert.__version__ == "0.3.0"
    bin_path = ensure_bnb_binary(build_if_missing=True)
    assert bin_path.is_file()


def test_orthogonality_rejects_non_commuting_and_bad_shapes():
    HX, HZ = _steane_7_1_3()
    HX_ok, HZ_ok, k = verify_css_orthogonality(HX, HZ)
    assert k == 1 and HX_ok.shape == (3, 7) and HZ_ok.shape == (3, 7)

    # Flip one entry so H_X @ H_Z^T != 0 (mod 2)
    HX_bad = HX.copy()
    HX_bad[0, 0] ^= 1
    with pytest.raises(ValueError, match="CSS orthogonality failed"):
        verify_css_orthogonality(HX_bad, HZ)
    with pytest.raises(ValueError, match="CSS orthogonality failed"):
        certify_css(HX_bad, HZ, threads=2)

    # Mismatched block lengths
    with pytest.raises(ValueError, match="Block length mismatch"):
        verify_css_orthogonality(HX, HZ[:, :6])

    # Non-binary values
    HX_nonbin = HX.astype(np.int32)
    HX_nonbin[0, 3] = 2
    with pytest.raises(ValueError, match="outside"):
        verify_css_orthogonality(HX_nonbin, HZ)


def test_certify_css_steane_and_dual_milp():
    HX, HZ = _steane_7_1_3()
    res = certify_css(HX, HZ, threads=2, cross_check_milp=True)
    assert res["exact_proven"] is True
    assert res["dual_verified"] is True
    assert (res["n"], res["k"], res["d_X"], res["d_Z"], res["d"], res["w"]) == (7, 1, 3, 3, 3, 4)
    assert res["milp"] is not None
    assert res["milp"]["exact_proven"] is True
    assert res["milp"]["d"] == 3
    assert verify_logical_witness(HX, HZ, res["witness_X"])["valid"]
    assert verify_logical_witness(HZ, HX, res["witness_Z"])["valid"]


def test_certify_css_accepts_sparse_matrix_and_row_lists():
    HX, HZ = _rotated_surface_5()
    res_sparse = certify_css(sparse.csr_matrix(HX), sparse.csr_matrix(HZ), threads=2)
    assert (res_sparse["n"], res_sparse["k"], res_sparse["d"]) == (9, 1, 3)

    hx_rows = [np.flatnonzero(r).tolist() for r in HX]
    hz_rows = [np.flatnonzero(r).tolist() for r in HZ]
    res_rows = certify_css(hx_rows, hz_rows, n=9, threads=2)
    assert (res_rows["n"], res_rows["k"], res_rows["d"]) == (9, 1, 3)
    assert res_rows["checks_sha256"] == compute_checks_sha256(HX, HZ)


def test_sample_certificates_exact_match():
    """Verify exact match against repository sample certificates (BnB + dual MILP on [[72,6,9]])."""
    cert_72 = REPO_DIR / "certificates" / "w6_n72_k6_d9_Coset2BGA_D4xC18.json"
    cert_126 = REPO_DIR / "certificates" / "w6_n126_k14_d8_LP33_Z7rtimesZ3.json"
    assert cert_72.is_file() and cert_126.is_file()

    r72 = certify_certificate_file(cert_72, threads=2, cross_check_milp=True, milp_time_limit=60.0)
    assert r72["exact_proven"] is True and r72["dual_verified"] is True
    assert (r72["n"], r72["k"], r72["d_X"], r72["d_Z"], r72["d"], r72["w"]) == (72, 6, 9, 9, 9, 6)

    r126 = certify_certificate_file(cert_126, threads=2, cross_check_milp=False)
    assert r126["exact_proven"] is True
    assert (r126["n"], r126["k"], r126["d_X"], r126["d_Z"], r126["d"], r126["w"]) == (126, 14, 8, 8, 8, 6)


def test_load_formats_and_cli_roundtrip(tmp_path: Path, capsys):
    HX, HZ = _steane_7_1_3()

    # 1) NPZ format
    npz_path = tmp_path / "steane.npz"
    np.savez(npz_path, hx=HX, hz=HZ)
    HX2, HZ2, meta = load_css_file(npz_path)
    assert meta["source_format"] == "npz"
    assert np.array_equal(HX, HX2) and np.array_equal(HZ, HZ2)

    # 2) qecchallenge CSS JSON format
    qc_path = tmp_path / "steane_qc.json"
    qc_path.write_text(
        json.dumps(
            {
                "n": 7,
                "checks": {
                    "X": [np.flatnonzero(r).tolist() for r in HX],
                    "Z": [np.flatnonzero(r).tolist() for r in HZ],
                },
            }
        ),
        encoding="utf-8",
    )
    out_json = tmp_path / "report.json"
    rc = cli_main([str(qc_path), "--threads", "2", "--cross-check-milp", "--json-out", str(out_json)])
    assert rc == 0
    captured = json.loads(capsys.readouterr().out)
    saved = json.loads(out_json.read_text(encoding="utf-8"))
    assert captured == saved
    assert captured["exact_proven"] is True and captured["dual_verified"] is True
    assert (captured["n"], captured["k"], captured["d"]) == (7, 1, 3)

    # 3) CLI rejects non-commuting CSS input with exit code 1
    bad_path = tmp_path / "bad.json"
    bad_path.write_text(
        json.dumps({"n": 7, "checks": {"X": [[0, 1, 2]], "Z": [[0, 3, 4]]}}),
        encoding="utf-8",
    )
    rc_bad = cli_main([str(bad_path), "--threads", "2"])
    assert rc_bad == 1


def test_installed_console_entrypoint():
    """Verify the `qldpc-dist-cert` console script and distribution metadata in the active environment."""
    meta = importlib.metadata.metadata("qldpc-dist-cert")
    assert meta["Name"] == "qldpc-dist-cert"
    assert meta["Version"] == "0.3.0"

    cert_126 = REPO_DIR / "certificates" / "w6_n126_k14_d8_LP33_Z7rtimesZ3.json"
    cli_bin = Path(sys.executable).parent / "qldpc-dist-cert"
    assert cli_bin.is_file(), f"Expected installed console entrypoint at {cli_bin}"
    ver_proc = subprocess.run(
        [str(cli_bin), "--version"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert ver_proc.stdout.strip() == "qldpc-dist-cert 0.3.0"
    proc = subprocess.run(
        [str(cli_bin), str(cert_126), "--threads", "2", "--compact"],
        capture_output=True,
        text=True,
        check=True,
    )
    res = json.loads(proc.stdout)
    assert res["exact_proven"] is True
    assert (res["n"], res["k"], res["d"]) == (126, 14, 8)


def test_strict_support_validation_rejects_fractional_bool_duplicate_and_oob():
    """External audit repro: fractional support indices, bools, strings, duplicates, and OOB MUST raise."""
    # Exact external auditor repro: certify_css([[1.9, 2]], [[1.9, 2]], n=3)
    with pytest.raises(ValueError, match="strict integer"):
        certify_css([[1.9, 2]], [[1.9, 2]], n=3, threads=2)

    # Whole floats, booleans, strings, None in support rows
    for bad in (1.0, 1.9, True, False, "1", None):
        with pytest.raises(ValueError, match="strict integer"):
            verify_css_orthogonality([[bad, 2]], [[0, 1]], n=3)
        with pytest.raises(ValueError, match="strict integer"):
            certify_css([[bad, 2]], [[0, 1]], n=3, threads=2)

    # Negative and out-of-range indices
    with pytest.raises(ValueError, match="non-negative"):
        verify_css_orthogonality([[-1, 2]], [[0, 1]], n=3)
    with pytest.raises(ValueError, match="out of range"):
        verify_css_orthogonality([[0, 3]], [[0, 1]], n=3)

    # Duplicate indices within a check row MUST raise (never silently XOR!)
    with pytest.raises(ValueError, match="duplicate"):
        verify_css_orthogonality([[0, 0, 1, 2]], [[0, 1, 2, 3]], n=4)

    # Floating-point ndarray rejected
    HX_f = np.array([[0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0]], dtype=np.float64)
    HZ_i = np.array([[0, 0, 0, 1, 1, 1, 1]], dtype=np.uint8)
    with pytest.raises(ValueError, match="dtype"):
        verify_css_orthogonality(HX_f, HZ_i)

    # Non-integral n rejected
    HX, HZ = _steane_7_1_3()
    with pytest.raises(ValueError, match="strict integer"):
        verify_css_orthogonality(HX, HZ, n=7.0)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="strict integer"):
        verify_css_orthogonality(HX, HZ, n=True)  # type: ignore[arg-type]

    # Ambiguous n=2 unique {0,1} row list rejected in auto mode
    with pytest.raises(ValueError, match="ambiguous"):
        verify_css_orthogonality([[0, 1]], [[0, 1]], n=2)


def test_strict_witness_validation_rejects_malformed_and_ambiguous_encodings():
    """Witness validator MUST reject fractional/bool/str/duplicate/malformed/ambiguous witnesses."""
    HX, HZ = _steane_7_1_3()

    # Valid support list and valid dense binary vector both work
    res_sup = verify_logical_witness(HX, HZ, [0, 1, 2])
    assert res_sup["valid"] is True and res_sup["weight"] == 3 and res_sup["support"] == [0, 1, 2]
    dense_vec = np.array([1, 1, 1, 0, 0, 0, 0], dtype=np.uint8)
    res_den = verify_logical_witness(HX, HZ, dense_vec)
    assert res_den["valid"] is True and res_den["weight"] == 3 and res_den["support"] == [0, 1, 2]

    # Malformed length-n vector with non-binary value MUST NOT silently reinterpret as support!
    with pytest.raises(ValueError, match="refusing to silently reinterpret"):
        verify_logical_witness(HX, HZ, [0, 1, 2, 3, 4, 5, 6])
    with pytest.raises(ValueError, match="refusing to silently reinterpret"):
        verify_logical_witness(HX, HZ, np.array([1, 0, 2, 0, 0, 0, 0], dtype=np.int64))
    # Explicit encoding='support' works when full-weight support is genuinely intended
    res_full = verify_logical_witness(HX, HZ, [0, 1, 2, 3, 4, 5, 6], encoding="support")
    assert res_full["weight"] == 7

    # Ambiguous n=2 witness [0, 1] MUST raise in auto mode instead of silently choosing dense vs support
    HX2 = np.array([[1, 1]], dtype=np.uint8)
    HZ2 = np.array([[1, 1]], dtype=np.uint8)
    with pytest.raises(ValueError, match="Ambiguous witness encoding"):
        verify_logical_witness(HX2, HZ2, [0, 1])
    with pytest.raises(ValueError, match="Ambiguous witness encoding"):
        verify_logical_witness(HX2, HZ2, np.array([0, 1], dtype=np.uint8))
    assert verify_logical_witness(HX2, HZ2, [0, 1], encoding="support")["weight"] == 2
    assert verify_logical_witness(HX2, HZ2, [0, 1], encoding="dense")["weight"] == 1

    # Fractional, boolean, string, duplicate, out-of-range, 2D, and wrong-container witnesses MUST fail
    for bad_wit in (
        [0, 1.9, 2],
        [0.0, 1.0, 2.0],
        [True, 1, 2],
        ["0", "1", "2"],
        [0, 0, 1],
        [-1, 2],
        [7, 2],
        np.array([1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0]),
        np.array([True, False, True]),
        np.array([[1, 1, 1, 0, 0, 0, 0]], dtype=np.uint8),
    ):
        with pytest.raises(ValueError):
            verify_logical_witness(HX, HZ, bad_wit)  # type: ignore[arg-type]

    for bad_container in ("012", b"012", {0, 1, 2}, 42):
        with pytest.raises(TypeError):
            verify_logical_witness(HX, HZ, bad_container)  # type: ignore[arg-type]


def test_in_wheel_backends_and_bundled_cpp_source(tmp_path: Path):
    """Verify bundled C++ source matches src/ and pure-SciPy MILP backend runs standalone."""
    pkg_cpp = Path(qldpc_cert.__file__).resolve().parent / "_src" / "exact_dist_bnb.cpp"
    repo_cpp = REPO_DIR / "src" / "exact_dist_bnb.cpp"
    assert pkg_cpp.is_file()
    assert pkg_cpp.read_bytes() == repo_cpp.read_bytes()

    # Pure-SciPy in-wheel HiGHS MILP backend (zero C++ binary needed)
    HX, HZ = _steane_7_1_3()
    res_milp = certify_css(HX, HZ, threads=2, backend="milp")
    assert res_milp["exact_proven"] is True
    assert res_milp["backend_used"] == "milp"
    assert (res_milp["n"], res_milp["k"], res_milp["d_X"], res_milp["d_Z"], res_milp["d"]) == (7, 1, 3, 3, 3)

    # Explicit user-writable cache compilation
    cache_dir = tmp_path / "bnb_cache"
    bin_path = ensure_bnb_binary(build_if_missing=True, cache_dir=cache_dir)
    assert bin_path.is_file()


def test_cross_check_milp_refuses_silent_downgrade_on_n_gt_768(tmp_path: Path):
    """External audit repro: n=769 with backend='auto', cross_check_milp=True MUST NOT silently downgrade dual_verified to False."""
    # Construct valid [[769, 1, 3]] CSS code: Steane [[7,1,3]] on qubits 0..6 + single-qubit X checks on qubits 7..768
    n_big = 769
    HX_st, HZ_st = _steane_7_1_3()
    HX_big = np.zeros((3 + (n_big - 7), n_big), dtype=np.uint8)
    HX_big[:3, :7] = HX_st
    for idx, q in enumerate(range(7, n_big)):
        HX_big[3 + idx, q] = 1
    HZ_big = np.zeros((3, n_big), dtype=np.uint8)
    HZ_big[:, :7] = HZ_st

    # Verify CSS validity and k=1
    _, _, k_big = verify_css_orthogonality(HX_big, HZ_big)
    assert k_big == 1

    # Explicit cross_check_milp=True MUST fail loudly (never return exact_proven=True, dual_verified=False)
    with pytest.raises(ValueError, match="Dual verification"):
        certify_css(HX_big, HZ_big, threads=2, backend="auto", cross_check_milp=True)

    # CLI with --cross-check-milp MUST exit non-zero (1)
    npz_path = tmp_path / "css_769.npz"
    np.savez(npz_path, hx=HX_big, hz=HZ_big)
    rc = cli_main([str(npz_path), "--threads", "2", "--backend", "auto", "--cross-check-milp"])
    assert rc == 1

    # Single-solver fallback (cross_check_milp=False) still works cleanly via in-wheel HiGHS MILP
    res_milp = certify_css(HX_big, HZ_big, threads=2, backend="auto", cross_check_milp=False)
    assert res_milp["exact_proven"] is True
    assert res_milp["dual_verified"] is False
    assert res_milp["backend_used"] == "milp"
    assert (res_milp["n"], res_milp["k"], res_milp["d_X"], res_milp["d_Z"], res_milp["d"]) == (769, 1, 3, 3, 3)
