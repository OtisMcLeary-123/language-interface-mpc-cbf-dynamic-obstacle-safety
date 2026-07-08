#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from block_c.runner import run_experiment_config


EXPERIMENTS = ["e9", "e10", "e13", "e14"]
BASE_SCENARIO = ROOT / "configs/scenario_point_mass_2d.json"
SCENARIO_DIR = ROOT / "configs/scenarios"


def slug(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", value).strip("_").lower()


def scenario_paths() -> list[Path]:
    return [BASE_SCENARIO] + sorted(SCENARIO_DIR.glob("*.json"))


def scenario_id(path: Path) -> str:
    return json.loads(path.read_text())["scenario_id"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Block C across base and hard scenarios.")
    parser.add_argument("--seeds", type=int, default=50)
    args = parser.parse_args()

    for scenario_path in scenario_paths():
        sid = scenario_id(scenario_path)
        for exp in EXPERIMENTS:
            out = ROOT / "results/scenario_suite" / slug(sid) / f"exp_{exp}"
            run_experiment_config(
                ROOT / f"configs/exp_{exp}.json",
                seeds=args.seeds,
                output_dir=out,
                scenario_path_override=scenario_path.relative_to(ROOT),
                write_doc_report=False,
            )
            print(f"Wrote {exp.upper()} scenario={sid} seeds={args.seeds}")


if __name__ == "__main__":
    main()
