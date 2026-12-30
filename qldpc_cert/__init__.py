"""Exact minimum-distance certification for binary CSS quantum LDPC codes.

Published distribution name: ``qldpc-dist-cert`` (Python import module:
``qldpc_cert``, console script: ``qldpc-dist-cert``).

Exposes a clean Python API (`certify_css`, `certify_certificate_file`,
`verify_css_orthogonality`, `verify_logical_witness`, `compute_checks_sha256`,
`load_css_file`, `ensure_bnb_binary`) backed by the standalone C++20
exact branch-and-bound prover (`exact_dist_bnb`) with optional independent
SciPy HiGHS MILP cross-verification (`mip_rel_gap = 0.0`).
"""

from .solver import (
    MAX_BNB_QUBITS,
    certify_certificate_file,
    certify_css,
    compute_checks_sha256,
    ensure_bnb_binary,
    load_css_file,
    verify_css_orthogonality,
    verify_logical_witness,
)

__version__ = "0.3.0"

__all__ = [
    "MAX_BNB_QUBITS",
    "__version__",
    "certify_certificate_file",
    "certify_css",
    "compute_checks_sha256",
    "ensure_bnb_binary",
    "load_css_file",
    "verify_css_orthogonality",
    "verify_logical_witness",
]
