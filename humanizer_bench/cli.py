"""Command-line interface for humanizer-bench.

Installed as the ``humanizer-bench`` console script. Repeat ``--detector`` /
``--attack`` to evaluate a full detector × attack matrix; a single pair prints
the detailed before/after table instead.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import List, Optional

from . import __version__
from .datasets.saved import SavedCorpusDataset
from .registry import ATTACKS, DATASETS, DETECTORS, get_attack, get_dataset, get_detector
from .runner import format_matrix, format_result, run_matrix


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="humanizer-bench",
        description="Benchmark the robustness of AI-text detectors against humanizer attacks.",
    )
    parser.add_argument(
        "-d",
        "--detector",
        action="append",
        metavar="NAME",
        help="detector to evaluate; repeat for a matrix (default: heuristic)",
    )
    parser.add_argument(
        "-a",
        "--attack",
        action="append",
        metavar="NAME",
        help="attack to apply to AI texts; repeat for a matrix (default: sentence_merge)",
    )
    parser.add_argument(
        "--dataset",
        default=None,
        metavar="NAME",
        help="registered dataset (or supply --input and --input-sha256)",
    )
    parser.add_argument("--input", type=Path, help="hash-verified user corpus in JSONL format")
    parser.add_argument("--input-sha256", help="expected SHA256 of the complete input file")
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="decision threshold on the AI score (default: 0.5)",
    )
    parser.add_argument(
        "--ci",
        action="store_true",
        help="also report 95%% bootstrap confidence intervals",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit results as JSON on stdout instead of a text table",
    )
    parser.add_argument(
        "--list", action="store_true", help="list registered components and exit"
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    return parser


def _list_components() -> str:
    lines = ["detectors:"]
    lines += [f"  {name}" for name in sorted(DETECTORS)]
    lines.append("attacks:")
    lines += [f"  {name}" for name in sorted(ATTACKS)]
    lines.append("datasets:")
    lines += [f"  {name}" for name in sorted(DATASETS)]
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)

    if args.list:
        print(_list_components())
        return 0

    detector_names = args.detector or ["heuristic"]
    attack_names = args.attack or ["sentence_merge"]

    try:
        detectors = [get_detector(name) for name in detector_names]
        attacks = [get_attack(name) for name in attack_names]
        if args.input is not None:
            if args.dataset is not None or args.input_sha256 is None:
                raise ValueError("--input requires --input-sha256 and cannot be combined with --dataset")
            dataset = SavedCorpusDataset(str(args.input), args.input_sha256)
        elif args.dataset is not None and args.input_sha256 is None:
            dataset = get_dataset(args.dataset)
        else:
            raise ValueError("Supply --input with --input-sha256, or an explicit --dataset")
        results = run_matrix(
            detectors,
            attacks,
            dataset=dataset,
            threshold=args.threshold,
            with_ci=args.ci,
        )
    except (ValueError, OSError) as err:  # unknown component name
        print(f"error: {err}", file=sys.stderr)
        return 2
    except NotImplementedError as err:  # a not-yet-implemented component
        print(f"error: {err}", file=sys.stderr)
        return 2
    except ImportError as err:  # a model-backed component without the extra
        print(f"error: {err}", file=sys.stderr)
        return 2

    if args.json:
        print(
            json.dumps(
                {
                    "dataset": str(args.input) if args.input else args.dataset,
                    "threshold": args.threshold,
                    "results": [r.as_dict() for r in results],
                },
                indent=2,
            )
        )
    elif len(results) == 1:
        print(format_result(results[0]))
    else:
        print(format_matrix(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
