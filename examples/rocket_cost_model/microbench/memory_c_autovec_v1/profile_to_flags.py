#!/usr/bin/env python3
"""Format one validated memory profile as GCC --param arguments."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
CANDIDATE = ROOT / "candidates/saturn-memory-cost-profile-v1"
sys.path.insert(0, str(CANDIDATE))
from profile import gcc_param_args, load_profile


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--tune", default="saturn-refv256d128")
    args = parser.parse_args()
    print(" ".join(gcc_param_args(load_profile(args.profile), args.tune)))


if __name__ == "__main__":
    main()
