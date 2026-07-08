#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from block_c.runner import run_experiment_config


EXPERIMENTS = ["e9", "e10", "e13", "e14"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run all Block C dev experiments without external LLM APIs.")
    parser.add_argument("--seeds", type=int, default=10)
    args = parser.parse_args()
    for exp in EXPERIMENTS:
        run_experiment_config(
            ROOT / f"configs/exp_{exp}.json",
            seeds=args.seeds,
            output_dir=ROOT / f"results/exp_{exp}",
        )
        print(f"Wrote {exp.upper()} results")


if __name__ == "__main__":
    main()
