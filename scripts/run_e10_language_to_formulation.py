#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from block_c.runner import run_experiment_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Run E10 language-to-formulation experiment.")
    parser.add_argument("--seeds", type=int, default=None)
    parser.add_argument("--output", type=Path, default=ROOT / "results/exp_e10")
    args = parser.parse_args()
    run_experiment_config(ROOT / "configs/exp_e10.json", seeds=args.seeds, output_dir=args.output)
    print(f"Wrote E10 results to {args.output}")


if __name__ == "__main__":
    main()
