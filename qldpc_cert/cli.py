"""Command-line interface for `qldpc-dist-cert` (import module: `qldpc_cert`)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .solver import certify_certificate_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qldpc-dist-cert",
        description=(
            "Exact minimum-distance certifier for binary CSS quantum LDPC codes "
            "(C++20 Branch-and-Bound + optional independent SciPy HiGHS MILP cross-check)."
        ),
    )
    parser.add_argument(
        "input_file",
        help="Path to CSS code file (.json certificate/qecchallenge, .npz, or sparse .txt).",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=2,
        help="Maximum threads / workers (default: 2).",
    )
    parser.add_argument(
        "--cross-check-milp",
        action="store_true",
        help="Independently cross-verify exact distances with SciPy HiGHS MILP (mip_rel_gap=0.0).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=None,
        help="Optional timeout in seconds for the C++20 BnB solver.",
    )
    parser.add_argument(
        "--milp-time-limit",
        type=float,
        default=120.0,
        help="Per-subproblem time limit (seconds) for HiGHS MILP cross-check (default: 120).",
    )
    parser.add_argument(
        "--bnb-binary",
        type=str,
        default=None,
        help="Optional explicit path to compiled exact_dist_bnb executable.",
    )
    parser.add_argument(
        "--backend",
        choices=["auto", "bnb", "milp"],
        default="auto",
        help="Solver backend: 'auto' (C++20 BnB with HiGHS MILP fallback), 'bnb', or 'milp'.",
    )
    parser.add_argument(
        "--json-out",
        type=str,
        default=None,
        help="Optional file path to write JSON certification report.",
    )
    parser.add_argument(
        "--compact",
        action="store_true",
        help="Emit compact single-line JSON on stdout.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        res = certify_certificate_file(
            args.input_file,
            threads=args.threads,
            cross_check_milp=args.cross_check_milp,
            timeout=args.timeout,
            milp_time_limit=args.milp_time_limit,
            bnb_binary=args.bnb_binary,
            backend=args.backend,
        )
    except TimeoutError as exc:
        print(f"ERROR (timeout): {exc}", file=sys.stderr)
        return 2
    except (FileNotFoundError, ValueError, TypeError, json.JSONDecodeError) as exc:
        print(f"ERROR (invalid input): {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    text = json.dumps(res, indent=None if args.compact else 2)
    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
