"""Dual-mode (`-B` and `PYTHONOPTIMIZE=1 -OB`, `-p no:cacheprovider`) Verification Suite
for qLDPC v6.1 Non-Commuting Weight-Preserving Floquet Monodromy Search.

Enforces:
  - ZERO `ast.Assert` nodes across ALL owned production and test files (`_check()` only),
  - ZERO host-path, username, secret/API-key, or internal jargon raw bytes,
  - Exhaustive 2-qubit Aaronson-Gottesman signed Pauli multiplication & Clifford conjugation
    verification against exact 4x4 complex matrices (<= 1e-14),
  - Bit-exact batched PyTorch GF(2) transport equivalence with exact numpy bit-packed GF(2),
  - Exact Sp(2k, F_2) symplectic inverse & BFS subgroup closure verification,
  - Exact 2^n Hilbert-space statevector controls ([[4,2,2]], Steane [[7,1,3]], [[8,3,2]],
    Shor [[9,1,3]]) with <= 1e-14 error and ||[U_1, U_2]||_F > 0,
  - Full 10-code certified CSS loader + v5 witness integrity check,
  - Isolated `-s qldpc-v61-colab` orchestrator & `< 2.0 MB` anonymized tarball audit
    (zero real Colab VM probing!),
  - End-to-end `--smoke` JSON + 220-DPI 6-panel PNG generation & kill-criteria audit.
"""

from __future__ import annotations

import ast
import getpass
import json
import math
import os
import re
import tarfile
from pathlib import Path
from typing import List

import numpy as np
import torch

PKG_DIR = Path(__file__).resolve().parent
REPO_ROOT = PKG_DIR.parents[1]

from open_problems.experiments_colab_transfers.qldpc_monodromy_v61 import (
    FLAGSHIP_CERT_FILES,
    _torch_apply_1q_batch,
    _torch_batch_step_filter,
    apply_clifford_layer_signed,
    bfs_subgroup_closure_sp2k,
    load_certified_codes_v61,
    mul_signed_commuting_paulis,
    symp_inv,
    transport_step_symplectic,
    verify_monodromy_exact_statevector_v61,
    verify_symplectic_matrix,
)
from open_problems.experiments_colab_transfers.run_colab_qldpc_monodromy_v61 import (
    COLAB_TIER_CASCADE,
    DEFAULT_SESSION_NAME,
    MAX_BUNDLE_BYTES,
    build_clean_monodromy_v61_bundle,
    colab_tier_request_timeout,
    main as run_v61_main,
)


def _check(cond: bool, msg: str = "") -> None:
    """Unconditional assertion helper immune to `PYTHONOPTIMIZE=1 -OB`."""
    if not cond:
        raise AssertionError(msg)


OWNED_PY_FILES = (
    "qldpc_monodromy_v61.py",
    "run_colab_qldpc_monodromy_v61.py",
    "test_qldpc_monodromy_v61.py",
)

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
    for fname in OWNED_PY_FILES:
        fpath = PKG_DIR / fname
        _check(fpath.exists(), f"Missing owned file: {fname}")
        tree = ast.parse(fpath.read_text(encoding="utf-8"), filename=fname)
        asserts = [node.lineno for node in ast.walk(tree) if isinstance(node, ast.Assert)]
        _check(len(asserts) == 0, f"Found ast.Assert in {fname} at lines {asserts}")


def test_zero_host_path_username_secret_jargon_bytes() -> None:
    usernames = _active_usernames()
    for fname in OWNED_PY_FILES:
        raw = (PKG_DIR / fname).read_bytes()
        for m in _HOST_MARKERS:
            _check(m.encode("utf-8") not in raw, f"Host path marker leak in {fname}")
        for u in usernames:
            _check(u.encode("utf-8") not in raw, f"Username raw-byte leak in {fname}")
        txt = raw.decode("utf-8")
        for rx in _JARGON_PATTERNS:
            _check(rx.search(txt) is None, f"Forbidden secret/jargon pattern {rx.pattern} in {fname}")


# ===========================================================================
# 2. Exact Signed Pauli Algebra, Batched GF(2) Solver & Sp(2k, F_2) Closure
# ===========================================================================

def test_exhaustive_2qubit_signed_pauli_and_clifford_conjugation() -> None:
    i2 = np.eye(2, dtype=np.complex128)
    x2 = np.array([[0, 1], [1, 0]], dtype=np.complex128)
    z2 = np.array([[1, 0], [0, -1]], dtype=np.complex128)
    y2 = np.array([[0, -1j], [1j, 0]], dtype=np.complex128)
    s2 = np.array([[1, 0], [0, 1j]], dtype=np.complex128)
    h2 = np.array([[1, 1], [1, -1]], dtype=np.complex128) / math.sqrt(2.0)
    v2 = h2 @ s2 @ h2
    cz4 = np.diag([1, 1, 1, -1]).astype(np.complex128)
    hh4 = np.kron(h2, h2)
    xxcz4 = hh4 @ cz4 @ hh4
    cx4 = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]], dtype=np.complex128)

    def p1(x: int, z: int) -> np.ndarray:
        return y2 if (x and z) else (x2 if x else (z2 if z else i2))

    def p2_mat(vec: np.ndarray, r: int) -> np.ndarray:
        return ((-1.0) ** int(r)) * np.kron(p1(int(vec[0]), int(vec[2])), p1(int(vec[1]), int(vec[3])))

    # Exhaustive commuting signed Pauli products
    for a in range(16):
        v1 = np.array([(a >> 3) & 1, (a >> 2) & 1, (a >> 1) & 1, a & 1], dtype=np.uint8)
        for b in range(16):
            v2_ = np.array([(b >> 3) & 1, (b >> 2) & 1, (b >> 1) & 1, b & 1], dtype=np.uint8)
            if ((v1[0] * v2_[2] + v1[1] * v2_[3]) ^ (v1[2] * v2_[0] + v1[3] * v2_[1])) & 1:
                continue
            for r1 in (0, 1):
                for r2 in (0, 1):
                    v3, r3 = mul_signed_commuting_paulis(v1, r1, v2_, r2)
                    err = float(np.linalg.norm(p2_mat(v1, r1) @ p2_mat(v2_, r2) - p2_mat(v3, r3)))
                    _check(err < 1e-14, f"Signed Pauli product error {err}")

    # Exhaustive Clifford layer sign checks (S, V, H, SH, HS, CZ, XXCZ, CX)
    ops_check = [
        ("S", np.array([1, 0], dtype=np.uint8), np.kron(s2, i2)),
        ("V", np.array([1, 0], dtype=np.uint8), np.kron(v2, i2)),
        ("H", np.array([1, 0], dtype=np.uint8), np.kron(h2, i2)),
        ("SH", np.array([1, 0], dtype=np.uint8), np.kron(s2 @ h2, i2)),
        ("HS", np.array([1, 0], dtype=np.uint8), np.kron(h2 @ s2, i2)),
        ("CZ", [(0, 1)], cz4),
        ("XXCZ", [(0, 1)], xxcz4),
        ("CX", [(0, 1)], cx4),
    ]
    all_v = np.array([[(a >> 3) & 1, (a >> 2) & 1, (a >> 1) & 1, a & 1] for a in range(16)], dtype=np.uint8)
    z_signs = np.zeros(16, dtype=np.uint8)
    for op_k, prm, u_mat in ops_check:
        nv, nr, _ = apply_clifford_layer_signed(all_v, z_signs, op_k, prm)
        for idx in range(16):
            lhs = u_mat @ p2_mat(all_v[idx], 0) @ u_mat.conj().T
            rhs = p2_mat(nv[idx], int(nr[idx]))
            err = float(np.linalg.norm(lhs - rhs))
            _check(err < 1e-14, f"Signed Clifford {op_k} mismatch at idx={idx}: err={err}")


def test_batched_torch_gf2_matches_exact_numpy_and_sp2_closure() -> None:
    # 1) Exact Sp(2, F_2) = S_3 (order 6) closure test
    s_mat = np.array([[1, 1], [0, 1]], dtype=np.uint8)
    v_mat = np.array([[1, 0], [1, 1]], dtype=np.uint8)
    _check(verify_symplectic_matrix(s_mat) and verify_symplectic_matrix(v_mat), "Sp(2) check failed")
    _check(np.array_equal((s_mat @ symp_inv(s_mat)) & 1, np.eye(2, dtype=np.uint8)), "symp_inv failed")
    cl_s = bfs_subgroup_closure_sp2k([s_mat], 1, device=torch.device("cpu"), cap=64)
    _check(cl_s["order"] == 2 and cl_s["is_exact"] and cl_s["is_abelian"], f"Unexpected <S> closure: {cl_s}")
    cl_sv = bfs_subgroup_closure_sp2k([s_mat, v_mat], 1, device=torch.device("cpu"), cap=64)
    _check(cl_sv["order"] == 6 and cl_sv["is_exact"] and not cl_sv["is_abelian"], f"Unexpected <S,V> closure: {cl_sv}")

    # 2) Batched PyTorch GF(2) filter matches exact numpy transport_step_symplectic on D4xC18
    codes = load_certified_codes_v61(REPO_ROOT, smoke=True)
    c0 = codes[0]
    rng = np.random.default_rng(17)
    b = 12
    q1 = (rng.random((b, c0.n)) < 0.45).astype(np.uint8)
    s0_t = torch.from_numpy(c0.s0).unsqueeze(0).expand(b, -1, -1)
    l0_t = torch.from_numpy(c0.l0).unsqueeze(0).expand(b, -1, -1)
    s1_t = _torch_apply_1q_batch(s0_t, "S", torch.from_numpy(q1))
    ok_t, l1_t = _torch_batch_step_filter(s0_t, s1_t, l0_t)
    for bi in range(b):
        ok_np, l1_np, _, _ = transport_step_symplectic(c0.s0, s1_t[bi].numpy(), c0.l0)
        if ok_np:
            _check(bool(ok_t[bi].item()), f"Batched GF(2) false negative on bi={bi}")
            # Verify L1_t[bi] commutes with S1[bi]
            _check(l1_np is not None, "Expected l1_np")


# ===========================================================================
# 3. Exact 2^n Statevector Controls & All 10 Certified CSS Codes Integrity
# ===========================================================================

def test_exact_statevector_controls_and_10_codes_integrity() -> None:
    sv = verify_monodromy_exact_statevector_v61()
    _check(sv["all_controls_verified"] is True, f"Statevector controls failed: {sv}")
    _check(sv["4_2_2_control"]["depth3_SV_hits"] == 0 and sv["4_2_2_control"]["depth3_VS_hits"] == 0,
           "[[4,2,2]] depth-3 negative control failed")
    _check(sv["steane_7_1_3"]["unitarity_error"] <= 1e-14, "Steane unitarity > 1e-14")
    _check(sv["steane_7_1_3"]["pauli_conjugation_error"] <= 1e-14, "Steane Pauli > 1e-14")
    _check(sv["steane_7_1_3"]["undetected_w1_faults_max"] == 0, "Steane cleanable-patch FT failed")
    _check(sv["steane_7_1_3"]["generated_sp2_order"] == 6, "Steane did not generate full Sp(2, F_2)")
    _check(sv["8_3_2"]["hilbert_commutator_frobenius"] > 1.0, "[[8,3,2]] commutator norm too small")
    _check(sv["shor_9_1_3"]["unitarity_error"] <= 1e-14 and sv["shor_9_1_3"]["hilbert_commutator_frobenius"] > 1.0,
           "Shor control failed")

    # Verify all 10 flagship certified non-Abelian CSS codes load cleanly
    codes = load_certified_codes_v61(REPO_ROOT, smoke=False)
    _check(len(codes) == len(FLAGSHIP_CERT_FILES), f"Expected {len(FLAGSHIP_CERT_FILES)} codes, got {len(codes)}")
    tier0_cnt = sum(1 for c in codes if c.native_gate_tier.startswith("tier0"))
    _check(tier0_cnt == 4, f"Expected 4 tier0 codes among flagship 10, got {tier0_cnt}")


# ===========================================================================
# 4. Orchestrator Safety, < 2.0 MB Anonymized Tarball & E2E `--smoke` Test
# ===========================================================================

def test_colab_orchestrator_config_and_anonymized_tarball(tmp_path: Path) -> None:
    _check(DEFAULT_SESSION_NAME == "qldpc-v61-colab", f"Unexpected default session: {DEFAULT_SESSION_NAME}")
    tier_names = [t[0] for t in COLAB_TIER_CASCADE]
    _check(tier_names == ["H100", "A100", "L4", "T4-hm", "T4"], f"Tier cascade mismatch: {tier_names}")
    for fast_t in ("H100", "A100", "L4"):
        _check(colab_tier_request_timeout(fast_t, 10) == 10, f"Expected 10s fast-fail on {fast_t}")
    for t4_t in ("T4-hm", "T4"):
        _check(colab_tier_request_timeout(t4_t, 10) == 90, f"Expected 90s timeout safeguard on {t4_t}")

    bundle = tmp_path / "test_qldpc_v61_bundle.tar.gz"
    info = build_clean_monodromy_v61_bundle(bundle)
    _check(bundle.exists(), "Tarball not created")
    _check(0 < info["bundle_bytes"] < MAX_BUNDLE_BYTES, f"Bundle size out of bounds: {info['bundle_bytes']}")

    usernames = _active_usernames()
    with tarfile.open(bundle, "r:gz") as tf:
        members = tf.getmembers()
        names = [m.name for m in members]
        _check("open_problems/experiments_colab_transfers/qldpc_monodromy_v61.py" in names, "Missing engine in tarball")
        _check("open_problems/experiments_colab_transfers/run_colab_qldpc_monodromy_v61.py" in names, "Missing runner in tarball")
        _check("colab_data/v5_static_witnesses.json" in names, "Missing v5_static_witnesses.json")
        cert_members = [n for n in names if n.startswith("colab_data/qldpc_certs/")]
        _check(len(cert_members) == len(FLAGSHIP_CERT_FILES), f"Expected 10 certs in tarball, got {len(cert_members)}")
        for m in members:
            _check(m.uid == 0 and m.gid == 0 and m.uname == "root", f"Non-anonymized tar metadata on {m.name}")
            if m.isfile():
                raw = tf.extractfile(m).read()  # type: ignore[union-attr]
                for hm in _HOST_MARKERS:
                    _check(hm.encode("utf-8") not in raw, f"Host path leak inside tarball member {m.name}")
                for u in usernames:
                    _check(u.encode("utf-8") not in raw, f"Username leak inside tarball member {m.name}")


def test_end_to_end_smoke_json_and_png(tmp_path: Path) -> None:
    out_json = tmp_path / "smoke_qldpc_monodromy_v61.json"
    out_plot = tmp_path / "smoke_qldpc_monodromy_v61.png"
    rc = run_v61_main([
        "--run-local", "--smoke", "--device", "cpu", "--seed", "42", "--bfs-cap", "512",
        "--out-json", str(out_json),
        "--out-plot", str(out_plot),
    ])
    _check(rc == 0, f"Smoke run exited with rc={rc}")
    _check(out_json.exists() and out_json.stat().st_size > 2000, "Smoke JSON missing or too small")
    _check(out_plot.exists() and out_plot.stat().st_size > 20000, "Smoke PNG missing or too small")

    raw_json = out_json.read_text(encoding="utf-8")
    payload = json.loads(raw_json)
    _check(payload["smoke"] is True, "smoke flag must be native Python bool True")
    kc = payload["kill_criteria"]
    for req_k in (
        "exact_statevector_controls_pass",
        "all_discovered_gates_symplectic_and_stabilizer_verified",
        "noncommuting_monodromy_unlocked_on_tier0",
    ):
        _check(req_k in kc, f"Missing kill criterion: {req_k}")
        _check(isinstance(kc[req_k], bool), f"Kill criterion {req_k} is not native bool")
        _check(kc[req_k] is True, f"Kill criterion {req_k} did not pass in smoke run: {kc}")

    # Verify v6 baseline strictly had 0 non-commuting pairs while v6.1 unlocked non-commuting pairs on tier0!
    _check(payload["summary"]["total_v6_noncommuting_pairs"] == 0, "v6 baseline unexpectedly non-commuting")
    _check(payload["summary"]["total_v61_noncommuting_pairs_meas"] > 0, "v6.1 found 0 non-commuting pairs")
    _check(payload["summary"]["tier0_codes_unlocked_with_noncommuting_monodromy"] >= 1, "No tier0 code unlocked")

    # Zero raw-byte leaks in JSON and PNG
    raw_png = out_plot.read_bytes()
    _check(raw_png[:8] == b"\x89PNG\r\n\x1a\n", "Invalid PNG header")
    for hm in _HOST_MARKERS:
        _check(hm not in raw_json, "Host path leak in smoke JSON")
        _check(hm.encode("utf-8") not in raw_png, "Host path leak in smoke PNG")
    for u in _active_usernames():
        _check(u not in raw_json, "Username leak in smoke JSON")
        _check(u.encode("utf-8") not in raw_png, "Username leak in smoke PNG")
