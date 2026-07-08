#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from block_c.runner import run_experiment_config


EXPERIMENTS = ["e9", "e10", "e13", "e14"]


def main() -> None:
    for exp in EXPERIMENTS:
        run_experiment_config(
            ROOT / f"configs/exp_{exp}.json",
            seeds=50,
            output_dir=ROOT / f"results/paper_main/exp_{exp}",
        )
        print(f"Wrote paper-main {exp.upper()} results")


if __name__ == "__main__":
    main()
