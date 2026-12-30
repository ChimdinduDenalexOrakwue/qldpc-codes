"""Core exact CSS distance solver bindings and matrix verification helpers."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from scipy import sparse

MAX_BNB_QUBITS = 768

_PKG_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _PKG_DIR.parent


def _require_strict_int(val: Any, name: str) -> int:
    """Validate that `val` is a strict integer (rejects bool, float, str, None, etc.)."""
    if isinstance(val, (bool, np.bool_)):
        raise ValueError(f"{name}: expected strict integer, got bool ({val!r})")
    if isinstance(val, (int, np.integer)):
        return int(val)
    raise ValueError(
        f"{name}: expected strict integer (no floats/bools/strings), "
        f"got {type(val).__name__} ({val!r})"
    )


def _coerce_binary_matrix(
    mat: np.ndarray | sparse.spmatrix | Sequence[Sequence[int]],
    name: str,
    n_hint: int | None = None,
    matrix_format: str = "auto",
) -> np.ndarray:
    """Convert dense 2D array, SciPy sparse matrix, or sparse row-index list to uint8 (m, n).

    Strictly validates all entries: rejects floats, booleans (in support lists), strings,
    negative/out-of-range indices, duplicate support indices within a row, and ambiguous
    encodings instead of silently truncating or reinterpreting them.
    """
    if matrix_format not in ("auto", "dense", "sparse"):
        raise ValueError(f"{name}: matrix_format must be 'auto', 'dense', or 'sparse', got {matrix_format!r}")
    if n_hint is not None:
        n_hint = _require_strict_int(n_hint, "n")
        if n_hint <= 0:
            raise ValueError(f"n must be a positive integer, got {n_hint}")

    if isinstance(mat, (str, bytes, bytearray)):
        raise TypeError(f"{name} must be an ndarray, SciPy sparse matrix, or row sequence, not {type(mat).__name__}")

    if sparse.issparse(mat) or isinstance(mat, np.ndarray):
        if matrix_format == "sparse":
            raise TypeError(f"{name}: expected sparse row-index sequence for matrix_format='sparse'")
        arr = mat.toarray() if sparse.issparse(mat) else mat
        if arr.ndim != 2:
            raise ValueError(f"{name} must be 2-dimensional, got shape {arr.shape}")
        if arr.shape[0] == 0 or arr.shape[1] == 0:
            raise ValueError(f"{name} must have positive dimensions, got shape {arr.shape}")
        if not (np.issubdtype(arr.dtype, np.integer) or arr.dtype == np.bool_):
            raise ValueError(
                f"{name} must have integer or boolean dtype (no floating-point/object arrays), got dtype={arr.dtype}"
            )
        if arr.dtype != np.bool_ and not np.all((arr == 0) | (arr == 1)):
            raise ValueError(f"{name} contains values outside {{0, 1}}")
        if n_hint is not None and arr.shape[1] != n_hint:
            raise ValueError(f"{name} has {arr.shape[1]} columns, expected n={n_hint}")
        return arr.astype(np.uint8, copy=True)

    if not isinstance(mat, Sequence):
        raise TypeError(f"{name} must be an ndarray, SciPy sparse matrix, or row sequence")
    if len(mat) == 0:
        raise ValueError(f"{name} must be non-empty")

    # Strictly validate EVERY element of EVERY row before interpreting dense vs sparse.
    clean_rows: list[list[int]] = []
    for r_idx, row in enumerate(mat):
        if isinstance(row, (str, bytes, bytearray)):
            raise TypeError(f"{name}[{r_idx}] must be an integer sequence, not {type(row).__name__}")
        if isinstance(row, np.ndarray):
            if row.ndim != 1:
                raise ValueError(f"{name}[{r_idx}] must be 1-dimensional, got shape {row.shape}")
            if not np.issubdtype(row.dtype, np.integer):
                raise ValueError(
                    f"{name}[{r_idx}] must have strict integer dtype (no floats/bools), got dtype={row.dtype}"
                )
            row_iter: Sequence[Any] = row.tolist()
        elif isinstance(row, Sequence):
            row_iter = row
        else:
            raise TypeError(f"{name}[{r_idx}] must be a sequence of integers, got {type(row).__name__}")

        clean_row: list[int] = []
        for pos, val in enumerate(row_iter):
            iv = _require_strict_int(val, f"{name}[{r_idx}][{pos}]")
            if iv < 0:
                raise ValueError(f"{name}[{r_idx}][{pos}] index {iv} must be non-negative")
            clean_row.append(iv)
        clean_rows.append(clean_row)

    row_lens = {len(r) for r in clean_rows}
    is_ragged = len(row_lens) > 1
    max_val = max((max(r) if r else -1) for r in clean_rows)

    def _build_sparse(rows_in: list[list[int]]) -> np.ndarray:
        n_cols = n_hint if n_hint is not None else (max_val + 1)
        if n_cols <= 0:
            raise ValueError(f"{name}: cannot infer positive block length n")
        dense = np.zeros((len(rows_in), n_cols), dtype=np.uint8)
        for r_idx, row in enumerate(rows_in):
            seen: set[int] = set()
            for col in row:
                if col < 0 or col >= n_cols:
                    raise ValueError(f"{name}[{r_idx}] index {col} out of range [0, {n_cols})")
                if col in seen:
                    raise ValueError(f"{name}[{r_idx}] contains duplicate qubit index {col}")
                seen.add(col)
                dense[r_idx, col] = 1
        return dense

    def _build_dense(rows_in: list[list[int]]) -> np.ndarray:
        if is_ragged:
            raise ValueError(f"{name}: dense rows must all have identical length")
        row_len = len(rows_in[0])
        if row_len == 0:
            raise ValueError(f"{name}: dense rows must be non-empty")
        if n_hint is not None and row_len != n_hint:
            raise ValueError(f"{name} has {row_len} columns, expected n={n_hint}")
        if max_val > 1:
            raise ValueError(f"{name} contains values outside {{0, 1}}")
        return np.asarray(rows_in, dtype=np.uint8)

    if matrix_format == "sparse":
        return _build_sparse(clean_rows)
    if matrix_format == "dense":
        return _build_dense(clean_rows)

    # matrix_format == "auto"
    if is_ragged or max_val > 1 or (n_hint is not None and len(clean_rows[0]) != n_hint):
        return _build_sparse(clean_rows)

    # Uniform-length rows with all entries in {0, 1} and matching n_hint (if provided).
    row_len = len(clean_rows[0])
    if row_len == 0:
        raise ValueError(f"{name} must have positive dimensions")
    # Reject genuinely ambiguous small-n cases where rows are valid BOTH as dense 0/1
    # vectors AND as duplicate-free support lists (e.g., [[0, 1]] with n=2 or [[0]] with n=1).
    if row_len <= 2 and any(len(set(r)) == len(r) for r in clean_rows):
        raise ValueError(
            f"{name}: ambiguous encoding for row length {row_len} with unique values in {{0, 1}} "
            f"(valid as both dense binary row and sparse support list); pass a NumPy ndarray or "
            f"specify matrix_format='dense' or matrix_format='sparse' explicitly"
        )
    return _build_dense(clean_rows)


def _dense_to_sparse_rows(H: np.ndarray) -> list[list[int]]:
    """Convert binary uint8 matrix to sorted 0-based support lists."""
    return [np.flatnonzero(row).astype(int).tolist() for row in H]


def _gf2_rref(mat: np.ndarray) -> tuple[np.ndarray, list[int]]:
    """Exact Gauss-Jordan RREF over GF(2)."""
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


def _in_rowspace_gf2(mat: np.ndarray, vec: np.ndarray) -> bool:
    """Return True iff binary vector `vec` lies in the GF(2) rowspace of `mat`."""
    R, pivs = _gf2_rref(mat)
    w = (np.asarray(vec, dtype=np.uint8) & 1).copy()
    for row, pc in zip(R, pivs):
        if w[pc]:
            w ^= row
    return not bool(np.any(w))


def verify_css_orthogonality(
    H_X: np.ndarray | sparse.spmatrix | Sequence[Sequence[int]],
    H_Z: np.ndarray | sparse.spmatrix | Sequence[Sequence[int]],
    n: int | None = None,
    *,
    matrix_format: str = "auto",
) -> tuple[np.ndarray, np.ndarray, int]:
    """Validate binary CSS matrices, assert H_X @ H_Z^T == 0 (mod 2), and return (HX, HZ, k)."""
    HX = _coerce_binary_matrix(H_X, "H_X", n_hint=n, matrix_format=matrix_format)
    hz_n_hint = n if (n is not None or isinstance(H_Z, np.ndarray) or sparse.issparse(H_Z)) else HX.shape[1]
    HZ = _coerce_binary_matrix(
        H_Z,
        "H_Z",
        n_hint=hz_n_hint,
        matrix_format=matrix_format,
    )
    if HX.shape[1] != HZ.shape[1]:
        raise ValueError(
            f"Block length mismatch: H_X has {HX.shape[1]} columns, H_Z has {HZ.shape[1]}"
        )
    prod = (HX.astype(np.int64) @ HZ.T.astype(np.int64)) & 1
    if np.any(prod):
        bad = np.argwhere(prod)
        i, j = int(bad[0, 0]), int(bad[0, 1])
        raise ValueError(
            f"CSS orthogonality failed: (H_X @ H_Z^T)[{i}, {j}] = 1 (mod 2) "
            f"({len(bad)} anticommuting check pairs)"
        )
    _, piv_x = _gf2_rref(HX)
    _, piv_z = _gf2_rref(HZ)
    k = int(HX.shape[1] - len(piv_x) - len(piv_z))
    return HX, HZ, k


def verify_logical_witness(
    H_stab: np.ndarray,
    H_dual: np.ndarray,
    witness: Sequence[int] | np.ndarray,
    *,
    encoding: str = "auto",
) -> dict[str, Any]:
    """Verify that `witness` (support indices or dense binary vector) is in ker(H_dual) \\ rs(H_stab).

    Strictly validates witness container types, element types (rejects floats, bools in support
    lists, strings, out-of-range or duplicate indices), and rejects malformed or ambiguous
    encodings instead of silently reinterpreting between dense and support representations.
    """
    if encoding not in ("auto", "support", "dense"):
        raise ValueError(f"encoding must be 'auto', 'support', or 'dense', got {encoding!r}")

    H_stab = _coerce_binary_matrix(H_stab, "H_stab", matrix_format="dense")
    H_dual = _coerce_binary_matrix(H_dual, "H_dual", n_hint=H_stab.shape[1], matrix_format="dense")
    n = H_dual.shape[1]

    if isinstance(witness, (str, bytes, bytearray)):
        raise TypeError(f"Witness must be a 1D ndarray or integer sequence, not {type(witness).__name__}")
    if not isinstance(witness, (np.ndarray, Sequence)):
        raise TypeError(f"Witness must be a 1D ndarray or integer sequence, got {type(witness).__name__}")

    def _build_from_support(indices: Sequence[int]) -> np.ndarray:
        vec = np.zeros(n, dtype=np.uint8)
        for pos, qi in enumerate(indices):
            if qi < 0 or qi >= n:
                raise ValueError(f"Witness qubit index {qi} at position {pos} out of range [0, {n})")
            if vec[qi]:
                raise ValueError(f"Duplicate qubit index {qi} in witness support")
            vec[qi] = 1
        return vec

    if isinstance(witness, np.ndarray):
        if witness.ndim != 1:
            raise ValueError(f"Witness array must be 1-dimensional, got shape {witness.shape}")
        if witness.dtype == np.bool_:
            if encoding == "support":
                raise ValueError("Boolean ndarray cannot be used with encoding='support'")
            if witness.size != n:
                raise ValueError(f"Boolean dense witness length {witness.size} != n={n}")
            vec = witness.astype(np.uint8, copy=True)
        else:
            if not np.issubdtype(witness.dtype, np.integer):
                raise ValueError(
                    f"Witness ndarray must have integer (or boolean dense) dtype, got dtype={witness.dtype}"
                )
            items = [int(x) for x in witness.tolist()]
            if encoding == "dense":
                if len(items) != n:
                    raise ValueError(f"Dense witness length {len(items)} != n={n}")
                if any(x not in (0, 1) for x in items):
                    raise ValueError("Dense witness contains values outside {0, 1}")
                vec = np.asarray(items, dtype=np.uint8)
            elif encoding == "support":
                vec = _build_from_support(items)
            else:
                # encoding == "auto" on integer ndarray
                if len(items) == n:
                    all_bin = all(x in (0, 1) for x in items)
                    if not all_bin:
                        raise ValueError(
                            f"Length-n ({n}) witness contains non-binary values outside {{0, 1}}; "
                            f"refusing to silently reinterpret as support indices "
                            f"(pass encoding='support' explicitly if intending a full-weight support)"
                        )
                    if n <= 2 and len(set(items)) == len(items):
                        raise ValueError(
                            f"Ambiguous witness encoding for n={n} with unique values in {{0, 1}}; "
                            f"pass encoding='dense' or encoding='support' explicitly"
                        )
                    vec = np.asarray(items, dtype=np.uint8)
                elif len(items) > n:
                    raise ValueError(f"Witness length {len(items)} exceeds block length n={n}")
                else:
                    vec = _build_from_support(items)
    else:
        # Python Sequence (list/tuple): strictly require Python/NumPy ints (NO floats, bools, strings)
        items = [_require_strict_int(q, f"witness[{pos}]") for pos, q in enumerate(witness)]
        if encoding == "dense":
            if len(items) != n:
                raise ValueError(f"Dense witness length {len(items)} != n={n}")
            if any(x not in (0, 1) for x in items):
                raise ValueError("Dense witness contains values outside {0, 1}")
            vec = np.asarray(items, dtype=np.uint8)
        elif encoding == "support":
            vec = _build_from_support(items)
        else:
            # encoding == "auto" on Sequence
            if len(items) == n:
                all_bin = all(x in (0, 1) for x in items)
                if not all_bin:
                    raise ValueError(
                        f"Length-n ({n}) witness contains non-binary values outside {{0, 1}}; "
                        f"refusing to silently reinterpret as support indices "
                        f"(pass encoding='support' explicitly if intending a full-weight support)"
                    )
                if n <= 2 and len(set(items)) == len(items):
                    raise ValueError(
                        f"Ambiguous witness encoding for n={n} with unique values in {{0, 1}}; "
                        f"pass encoding='dense' or encoding='support' explicitly"
                    )
                vec = np.asarray(items, dtype=np.uint8)
            elif len(items) > n:
                raise ValueError(f"Witness length {len(items)} exceeds block length n={n}")
            else:
                vec = _build_from_support(items)

    commutes = not bool(np.any((H_dual.astype(np.int64) @ vec.astype(np.int64)) & 1))
    trivial = _in_rowspace_gf2(H_stab, vec)
    return {
        "valid": bool(commutes and not trivial),
        "commutes_with_dual": commutes,
        "non_trivial": not trivial,
        "weight": int(vec.sum()),
        "support": np.flatnonzero(vec).astype(int).tolist(),
    }


def compute_checks_sha256(
    H_X: np.ndarray | Sequence[Sequence[int]],
    H_Z: np.ndarray | Sequence[Sequence[int]],
) -> str:
    """Canonical SHA-256 of sorted sparse X/Z checks matching unitaryfoundation/qldpc-challenge."""
    def _norm_rows(H: np.ndarray | Sequence[Sequence[int]], label: str) -> list[list[int]]:
        if isinstance(H, np.ndarray):
            return _dense_to_sparse_rows(_coerce_binary_matrix(H, label, matrix_format="dense"))
        out: list[list[int]] = []
        for r_idx, row in enumerate(H):
            clean = [_require_strict_int(c, f"{label}[{r_idx}][{pos}]") for pos, c in enumerate(row)]
            if any(c < 0 for c in clean):
                raise ValueError(f"{label}[{r_idx}] contains negative column index")
            if len(clean) != len(set(clean)):
                raise ValueError(f"{label}[{r_idx}] contains duplicate column index")
            out.append(sorted(clean))
        return out

    x_rows = _norm_rows(H_X, "H_X")
    z_rows = _norm_rows(H_Z, "H_Z")
    payload = {"X": sorted(x_rows), "Z": sorted(z_rows)}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _resolve_user_cache_dir(cache_dir: str | os.PathLike[str] | None = None) -> Path:
    """Return a user-writable cache directory for compiled `exact_dist_bnb` binaries."""
    candidates: list[Path] = []
    if cache_dir is not None:
        candidates.append(Path(cache_dir))
    env_cache = os.environ.get("QLDPC_DIST_CERT_CACHE_DIR") or os.environ.get("QLDPC_CERT_CACHE_DIR")
    if env_cache:
        candidates.append(Path(env_cache))
    xdg_cache = os.environ.get("XDG_CACHE_HOME")
    if xdg_cache:
        candidates.append(Path(xdg_cache) / "qldpc-dist-cert")
    try:
        candidates.append(Path.home() / ".cache" / "qldpc-dist-cert")
    except Exception:
        pass
    uid = os.getuid() if hasattr(os, "getuid") else 0
    candidates.append(Path(tempfile.gettempdir()) / f"qldpc-dist-cert-{uid}")

    for cand in candidates:
        try:
            cand.mkdir(parents=True, exist_ok=True)
            probe = cand / f".write_probe_{os.getpid()}"
            probe.write_text("", encoding="utf-8")
            probe.unlink()
            return cand
        except OSError:
            continue
    raise PermissionError("Unable to locate a user-writable cache directory for qldpc-dist-cert")


def _locate_bnb_source() -> Path | None:
    """Locate bundled `exact_dist_bnb.cpp` inside the wheel or repository checkout."""
    src_candidates = [
        _PKG_DIR / "_src" / "exact_dist_bnb.cpp",
        _REPO_ROOT / "src" / "exact_dist_bnb.cpp",
    ]
    return next((p for p in src_candidates if p.is_file()), None)


def ensure_bnb_binary(
    bnb_binary: str | os.PathLike[str] | None = None,
    build_if_missing: bool = True,
    cache_dir: str | os.PathLike[str] | None = None,
) -> Path:
    """Locate or auto-compile the standalone C++20 `exact_dist_bnb` executable.

    When installed from a wheel outside the repository, automatically compiles the
    packaged `qldpc_cert/_src/exact_dist_bnb.cpp` into a user-writable cache directory
    keyed by source SHA-256 on first use.
    """
    candidates: list[Path] = []
    if bnb_binary is not None:
        candidates.append(Path(bnb_binary))
    env_bin = os.environ.get("QLDPC_DIST_CERT_BNB_BIN") or os.environ.get("QLDPC_CERT_BNB_BIN")
    if env_bin:
        candidates.append(Path(env_bin))
    candidates.extend(
        [
            _REPO_ROOT / "src" / "exact_dist_bnb",
            _PKG_DIR / "_bin" / "exact_dist_bnb",
        ]
    )
    for cand in candidates:
        if cand.is_file() and os.access(cand, os.X_OK):
            return cand

    cpp_src = _locate_bnb_source()
    src_hash = (
        hashlib.sha256(cpp_src.read_bytes()).hexdigest()[:12]
        if cpp_src is not None
        else None
    )

    if src_hash is not None:
        try:
            resolved_cache = _resolve_user_cache_dir(cache_dir=cache_dir)
            cached_bin = resolved_cache / f"exact_dist_bnb-{src_hash}"
            if cached_bin.is_file() and os.access(cached_bin, os.X_OK):
                return cached_bin
        except PermissionError:
            resolved_cache = None
    else:
        resolved_cache = None

    if not build_if_missing:
        raise FileNotFoundError(
            "Could not find executable `exact_dist_bnb` binary; compile with `make` or pass `bnb_binary`."
        )

    if cpp_src is None:
        raise FileNotFoundError(
            "Could not locate `exact_dist_bnb` binary or packaged `exact_dist_bnb.cpp` source."
        )

    cxx = os.environ.get("CXX") or shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")
    if not cxx:
        raise RuntimeError("No C++20 compiler found (set CXX or install clang++/g++).")

    if resolved_cache is None:
        resolved_cache = _resolve_user_cache_dir(cache_dir=cache_dir)
    out_bin = resolved_cache / f"exact_dist_bnb-{src_hash}"
    tmp_bin = resolved_cache / f".exact_dist_bnb-{src_hash}.{os.getpid()}.tmp"
    cmd = [cxx, "-std=c++20", "-O3", "-pthread", str(cpp_src), "-o", str(tmp_bin)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        try:
            tmp_bin.unlink(missing_ok=True)
        except OSError:
            pass
        raise RuntimeError(f"Failed to compile exact_dist_bnb.cpp:\n{proc.stderr}")
    os.chmod(tmp_bin, 0o755)
    os.replace(tmp_bin, out_bin)
    return out_bin


def _load_milp_certifier():
    """Load in-wheel spawn-safe `certify_css_distance_milp` from `qldpc_cert._milp`."""
    from . import _milp

    return _milp.certify_css_distance_milp


def load_css_file(path: str | os.PathLike[str]) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """Load a binary CSS code from certificate JSON, qecchallenge JSON, `.npz`, or sparse `.txt`."""
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"Input file not found: {p}")

    suffix = p.suffix.lower()
    if suffix == ".npz":
        data = np.load(p, allow_pickle=False)
        keys = set(data.files)
        if "hx" in keys and "hz" in keys:
            kx, kz = "hx", "hz"
        elif "H_X" in keys and "H_Z" in keys:
            kx, kz = "H_X", "H_Z"
        else:
            raise ValueError(f"NPZ archive {p} must contain ('hx','hz') or ('H_X','H_Z'), found {sorted(keys)}")
        HX = _coerce_binary_matrix(data[kx], kx, matrix_format="dense")
        HZ = _coerce_binary_matrix(data[kz], kz, n_hint=HX.shape[1], matrix_format="dense")
        return HX, HZ, {"source_format": "npz", "path": str(p)}

    text = p.read_text(encoding="utf-8")
    stripped = text.lstrip()
    if suffix == ".json" or stripped.startswith("{"):
        doc = json.loads(text)
        if not isinstance(doc, dict):
            raise ValueError("JSON root must be an object")
        if "parity_check_matrices" in doc and isinstance(doc["parity_check_matrices"], dict):
            pcm = doc["parity_check_matrices"]
            n = _require_strict_int(pcm.get("n"), "parity_check_matrices.n")
            HX = _coerce_binary_matrix(pcm["H_X_rows"], "H_X_rows", n_hint=n, matrix_format="sparse")
            HZ = _coerce_binary_matrix(pcm["H_Z_rows"], "H_Z_rows", n_hint=n, matrix_format="sparse")
            meta = {"source_format": "certificate_json", "code_id": doc.get("code_id"), "path": str(p)}
            return HX, HZ, meta
        if "checks" in doc and isinstance(doc["checks"], dict):
            chk = doc["checks"]
            if "X" not in chk or "Z" not in chk:
                raise ValueError("JSON `checks` must contain both `X` and `Z` (non-CSS stabilizer codes unsupported)")
            n = _require_strict_int(doc.get("n"), "n")
            HX = _coerce_binary_matrix(chk["X"], "checks.X", n_hint=n, matrix_format="sparse")
            HZ = _coerce_binary_matrix(chk["Z"], "checks.Z", n_hint=n, matrix_format="sparse")
            meta = {"source_format": "qecchallenge_json", "name": doc.get("name"), "path": str(p)}
            return HX, HZ, meta
        raise ValueError(
            "JSON must follow certificate schema (`parity_check_matrices.{n,H_X_rows,H_Z_rows}`) "
            "or qecchallenge CSS schema (`{n, checks: {X, Z}}`)."
        )

    # Plain-text sparse matrix format: `n m_x m_z` followed by `weight c_0 ...` lines
    tokens = text.split()
    if len(tokens) < 3:
        raise ValueError("Malformed sparse text matrix header")
    it = iter(tokens)
    n, mx, mz = int(next(it)), int(next(it)), int(next(it))
    if n <= 0 or mx <= 0 or mz <= 0:
        raise ValueError(f"Invalid header dimensions n={n}, m_x={mx}, m_z={mz}")
    HX = np.zeros((mx, n), dtype=np.uint8)
    HZ = np.zeros((mz, n), dtype=np.uint8)
    for mat, label in ((HX, "H_X"), (HZ, "H_Z")):
        for r in range(mat.shape[0]):
            w = int(next(it))
            if w < 0 or w > n:
                raise ValueError(f"Invalid row weight {w} in {label} row {r}")
            seen: set[int] = set()
            for _ in range(w):
                c = int(next(it))
                if c < 0 or c >= n:
                    raise ValueError(f"Out-of-range column {c} in {label} row {r}")
                if c in seen:
                    raise ValueError(f"Duplicate column {c} in {label} row {r}")
                seen.add(c)
                mat[r, c] = 1
    if next(it, None) is not None:
        raise ValueError("Unexpected trailing tokens in sparse text matrix file")
    return HX, HZ, {"source_format": "sparse_text", "path": str(p)}


def certify_css(
    H_X: np.ndarray | sparse.spmatrix | Sequence[Sequence[int]],
    H_Z: np.ndarray | sparse.spmatrix | Sequence[Sequence[int]],
    *,
    n: int | None = None,
    threads: int = 2,
    cross_check_milp: bool = False,
    timeout: float | None = None,
    milp_time_limit: float = 120.0,
    automorphisms: list[list[int]] | None = None,
    bnb_binary: str | os.PathLike[str] | None = None,
    backend: str = "auto",
) -> dict[str, Any]:
    """Compute and certify exact CSS minimum distances (d_X, d_Z, d) and logical witnesses.

    Parameters
    ----------
    H_X, H_Z:
        Binary parity-check matrices (dense 2D array, SciPy sparse matrix, or sparse
        0-based row-support lists). Validated strictly for integral binary/support entries
        and exact CSS orthogonality `H_X @ H_Z.T == 0 (mod 2)`.
    n:
        Optional physical qubit count (useful when passing sparse row-support lists where
        trailing qubits might not appear in any check).
    threads:
        Positive thread/worker cap for C++20 BnB (and HiGHS MILP when enabled). Defaults to 2.
    cross_check_milp:
        When True, independently re-certifies exact distances with SciPy HiGHS MILP
        (`mip_rel_gap=0.0`) and asserts 100% agreement on `(k, d_X, d_Z, d)`.
    timeout:
        Optional wall-clock timeout in seconds for the C++20 BnB subprocess.
    milp_time_limit:
        Per-subproblem time limit (seconds) passed to HiGHS MILP.
    automorphisms:
        Optional qubit permutation automorphisms passed to HiGHS MILP (independently verified).
    bnb_binary:
        Optional explicit path to compiled `exact_dist_bnb` executable.
    backend:
        Solver backend selector: `'auto'` (default: C++20 BnB compiled on demand from in-wheel
        source into a user-writable cache dir, falling back to in-wheel SciPy HiGHS MILP if no
        C++20 compiler is present), `'bnb'`, or `'milp'`.
    """
    if isinstance(threads, bool) or not isinstance(threads, int) or threads < 1:
        raise ValueError(f"threads must be a positive integer, got {threads!r}")
    if backend not in ("auto", "bnb", "milp"):
        raise ValueError(f"backend must be 'auto', 'bnb', or 'milp', got {backend!r}")
    if backend == "milp" and cross_check_milp:
        raise ValueError("cross_check_milp=True requires BnB + MILP; use backend='auto' or backend='bnb'")

    HX, HZ, k = verify_css_orthogonality(H_X, H_Z, n=n)
    n_qubits = int(HX.shape[1])
    if k <= 0:
        raise ValueError(f"CSS code encodes k={k} logical qubits; exact distance requires k >= 1")

    w_x = int(HX.sum(axis=1).max())
    w_z = int(HZ.sum(axis=1).max())
    w_max = max(w_x, w_z)
    hx_rows = _dense_to_sparse_rows(HX)
    hz_rows = _dense_to_sparse_rows(HZ)
    checks_sha = compute_checks_sha256(hx_rows, hz_rows)

    t0 = time.perf_counter()

    # Resolve backend: prefer C++20 BnB when available, fall back to in-wheel HiGHS MILP only when
    # single-solver mode was allowed (NEVER silently downgrade explicit cross_check_milp=True!).
    use_bnb = backend in ("auto", "bnb")
    bin_path: Path | None = None
    if use_bnb:
        if n_qubits > MAX_BNB_QUBITS:
            if backend == "bnb" or cross_check_milp or bnb_binary is not None:
                reason = (
                    "Dual verification (cross_check_milp=True) requires both C++20 BnB and HiGHS MILP; "
                    if cross_check_milp
                    else ""
                )
                raise ValueError(
                    f"{reason}Block length n={n_qubits} exceeds exact_dist_bnb limit "
                    f"MAX_BNB_QUBITS={MAX_BNB_QUBITS} (refusing silent downgrade to single-solver MILP)"
                )
            use_bnb = False
        else:
            try:
                bin_path = ensure_bnb_binary(bnb_binary=bnb_binary, build_if_missing=True)
            except (FileNotFoundError, RuntimeError):
                if backend == "bnb" or cross_check_milp or bnb_binary is not None:
                    raise
                use_bnb = False

    if not use_bnb:
        if cross_check_milp:
            raise ValueError(
                "Dual verification (cross_check_milp=True) requires both C++20 BnB and HiGHS MILP; "
                "refusing silent downgrade to single-solver MILP with dual_verified=False"
            )
        certify_milp = _load_milp_certifier()
        mres = certify_milp(
            HX,
            HZ,
            automorphisms=automorphisms,
            time_limit_per_task=milp_time_limit,
            max_workers=threads,
            sparsify=True,
            verbose=False,
        )
        if not mres.get("exact_proven"):
            raise RuntimeError(
                f"HiGHS MILP failed to prove exactness within {milp_time_limit}s/task "
                f"(status: d_X={mres.get('d_X')}, d_Z={mres.get('d_Z')})"
            )
        wit_x = [int(q) for q in mres["witness_X"]]
        wit_z = [int(q) for q in mres["witness_Z"]]
        vx_chk = verify_logical_witness(HX, HZ, wit_x, encoding="support")
        vz_chk = verify_logical_witness(HZ, HX, wit_z, encoding="support")
        if not vx_chk["valid"] or vx_chk["weight"] != int(mres["d_X"]):
            raise RuntimeError(f"MILP witness_X failed independent verification: {vx_chk}")
        if not vz_chk["valid"] or vz_chk["weight"] != int(mres["d_Z"]):
            raise RuntimeError(f"MILP witness_Z failed independent verification: {vz_chk}")
        d_x = int(mres["d_X"])
        d_z = int(mres["d_Z"])
        d_exact = int(mres["d"])
        return {
            "n": n_qubits,
            "k": k,
            "d_X": d_x,
            "d_Z": d_z,
            "d": d_exact,
            "w": w_max,
            "w_X": w_x,
            "w_Z": w_z,
            "m_X": int(HX.shape[0]),
            "m_Z": int(HZ.shape[0]),
            "exact_proven": True,
            "dual_verified": False,
            "backend_used": "milp",
            "witness_X": sorted(wit_x),
            "witness_Z": sorted(wit_z),
            "checks_sha256": checks_sha,
            "bnb": None,
            "milp": {
                "exact_proven": True,
                "d_X": d_x,
                "d_Z": d_z,
                "d": d_exact,
                "orbit_reps_X": int(mres["orbit_reps_X"]),
                "orbit_reps_Z": int(mres["orbit_reps_Z"]),
                "verified_automorphisms_count": int(mres["verified_automorphisms_count"]),
                "elapsed_sec": float(mres["total_elapsed_sec"]),
                "solver": mres["solver"],
            },
            "total_wall_sec": round(time.perf_counter() - t0, 4),
        }

    if bin_path is None:
        raise RuntimeError("Internal error: exact_dist_bnb binary path not resolved")
    payload = {"n": n_qubits, "checks": {"X": hx_rows, "Z": hz_rows}}
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8", delete=False) as tf:
        json.dump(payload, tf, separators=(",", ":"))
        tmp_path = tf.name

    try:
        proc = subprocess.run(
            [str(bin_path), "--json", tmp_path, str(threads)],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError(
            f"exact_dist_bnb timed out after {timeout}s on [[{n_qubits},{k},?]]"
        ) from exc
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    if proc.returncode != 0:
        raise RuntimeError(
            f"exact_dist_bnb exited with code {proc.returncode}: {proc.stderr.strip()}"
        )

    bnb_res = json.loads(proc.stdout)
    if not bnb_res.get("exact_proven"):
        raise RuntimeError("exact_dist_bnb did not return exact_proven=true")
    if int(bnb_res["k"]) != k or int(bnb_res["n"]) != n_qubits:
        raise RuntimeError(
            f"Dimension mismatch between GF(2) ({n_qubits},{k}) and BnB ({bnb_res['n']},{bnb_res['k']})"
        )

    wit_x = [int(q) for q in bnb_res["witness_X"]]
    wit_z = [int(q) for q in bnb_res["witness_Z"]]
    vx_chk = verify_logical_witness(HX, HZ, wit_x, encoding="support")
    vz_chk = verify_logical_witness(HZ, HX, wit_z, encoding="support")
    if not vx_chk["valid"] or vx_chk["weight"] != int(bnb_res["d_X"]):
        raise RuntimeError(f"BnB witness_X failed independent verification: {vx_chk}")
    if not vz_chk["valid"] or vz_chk["weight"] != int(bnb_res["d_Z"]):
        raise RuntimeError(f"BnB witness_Z failed independent verification: {vz_chk}")

    d_x = int(bnb_res["d_X"])
    d_z = int(bnb_res["d_Z"])
    d_exact = int(bnb_res["d"])
    if d_exact != min(d_x, d_z):
        raise RuntimeError(f"Inconsistent d={d_exact} != min({d_x}, {d_z})")

    milp_summary: dict[str, Any] | None = None
    dual_verified = False
    if cross_check_milp:
        certify_milp = _load_milp_certifier()
        vx_vec = np.zeros(n_qubits, dtype=np.uint8)
        vx_vec[wit_x] = 1
        vz_vec = np.zeros(n_qubits, dtype=np.uint8)
        vz_vec[wit_z] = 1
        mres = certify_milp(
            HX,
            HZ,
            witness_x=vx_vec,
            witness_z=vz_vec,
            automorphisms=automorphisms,
            time_limit_per_task=milp_time_limit,
            max_workers=threads,
            sparsify=True,
            verbose=False,
        )
        if not mres.get("exact_proven"):
            raise RuntimeError(
                f"HiGHS MILP failed to prove exactness within {milp_time_limit}s/task "
                f"(status: d_X={mres.get('d_X')}, d_Z={mres.get('d_Z')})"
            )
        if (
            int(mres["k"]) != k
            or int(mres["d_X"]) != d_x
            or int(mres["d_Z"]) != d_z
            or int(mres["d"]) != d_exact
        ):
            raise RuntimeError(
                f"Solver disagreement! BnB=({k},{d_x},{d_z},{d_exact}) vs "
                f"HiGHS=({mres['k']},{mres['d_X']},{mres['d_Z']},{mres['d']})"
            )
        milp_summary = {
            "exact_proven": True,
            "d_X": int(mres["d_X"]),
            "d_Z": int(mres["d_Z"]),
            "d": int(mres["d"]),
            "orbit_reps_X": int(mres["orbit_reps_X"]),
            "orbit_reps_Z": int(mres["orbit_reps_Z"]),
            "verified_automorphisms_count": int(mres["verified_automorphisms_count"]),
            "elapsed_sec": float(mres["total_elapsed_sec"]),
            "solver": mres["solver"],
        }
        dual_verified = True

    if cross_check_milp and not dual_verified:
        raise RuntimeError(
            "Internal invariant violation: cross_check_milp=True requested but dual_verified is False"
        )

    return {
        "n": n_qubits,
        "k": k,
        "d_X": d_x,
        "d_Z": d_z,
        "d": d_exact,
        "w": w_max,
        "w_X": w_x,
        "w_Z": w_z,
        "m_X": int(HX.shape[0]),
        "m_Z": int(HZ.shape[0]),
        "exact_proven": True,
        "dual_verified": dual_verified,
        "backend_used": "bnb+milp" if dual_verified else "bnb",
        "witness_X": sorted(wit_x),
        "witness_Z": sorted(wit_z),
        "checks_sha256": checks_sha,
        "bnb": {
            "nodes_X": int(bnb_res["nodes_X"]),
            "nodes_Z": int(bnb_res["nodes_Z"]),
            "elapsed_sec": float(bnb_res["elapsed_sec"]),
            "solver": bnb_res["solver"],
            "threads": threads,
        },
        "milp": milp_summary,
        "total_wall_sec": round(time.perf_counter() - t0, 4),
    }


def certify_certificate_file(
    path: str | os.PathLike[str],
    *,
    threads: int = 2,
    cross_check_milp: bool = False,
    timeout: float | None = None,
    milp_time_limit: float = 120.0,
    bnb_binary: str | os.PathLike[str] | None = None,
    backend: str = "auto",
) -> dict[str, Any]:
    """Load a CSS code from disk and certify its exact minimum distance."""
    HX, HZ, meta = load_css_file(path)
    automorphisms = None
    if meta.get("source_format") == "certificate_json":
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
        auts = doc.get("verified_automorphisms")
        if isinstance(auts, list) and len(auts) > 0:
            automorphisms = auts
    res = certify_css(
        HX,
        HZ,
        threads=threads,
        cross_check_milp=cross_check_milp,
        timeout=timeout,
        milp_time_limit=milp_time_limit,
        automorphisms=automorphisms,
        bnb_binary=bnb_binary,
        backend=backend,
    )
    res["source"] = meta
    return res
