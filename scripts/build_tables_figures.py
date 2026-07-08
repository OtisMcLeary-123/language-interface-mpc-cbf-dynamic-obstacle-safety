#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def collect_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for summary_path in sorted((ROOT / "results").glob("exp_*/summary.json")):
        data = json.loads(summary_path.read_text())
        for label, item in data["results"].items():
            aggregate = item["aggregate"]
            rows.append(
                {
                    "experiment_id": data["experiment_id"],
                    "scenario_id": data["scenario_id"],
                    "method": label,
                    "llm_mode": aggregate.get("llm_mode", ""),
                    "prompt_id": aggregate.get("prompt_id", ""),
                    "fixture_id": aggregate.get("fixture_id", ""),
                    "runs": aggregate["runs"],
                    "success_rate": aggregate["success_rate"],
                    "collision_rate": aggregate["collision_rate"],
                    "min_obstacle_distance_mean": aggregate["min_obstacle_distance_mean"],
                    "path_length_mean": aggregate["path_length_mean"],
                    "completion_time_mean": aggregate["completion_time_mean"],
                    "mean_solve_time_ms": aggregate["mean_solve_time_ms"],
                    "solver_failure_rate": aggregate["solver_failure_rate"],
                    "language_validity_rate": aggregate.get("language_validity_rate", ""),
                    "optimization_feasibility_rate": aggregate.get("optimization_feasibility_rate", ""),
                    "feedback_latency_ms": aggregate.get("feedback_latency_ms", ""),
                    "gamma_before": aggregate.get("gamma_before", ""),
                    "gamma_after": aggregate.get("gamma_after", ""),
                    "risk_class": aggregate.get("risk_class", ""),
                    "objective_id": aggregate.get("objective_id", ""),
                    "trajectory_edit_id": aggregate.get("trajectory_edit_id", ""),
                    "summary_path": str(summary_path.relative_to(ROOT)),
                }
            )
    return rows


def write_tables(rows: list[dict[str, Any]]) -> None:
    out = ROOT / "docs/tables"
    out.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys()) if rows else []
    with (out / "block_c_summary.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    with (out / "block_c_summary.md").open("w") as handle:
        handle.write("# Block C Summary\n\n")
        handle.write("| Experiment | Method | llm_mode | Runs | Success | Collision | Validity | Feasibility | Clearance | Solve |\n")
        handle.write("|---|---|---|---:|---:|---:|---:|---:|---:|---:|\n")
        for row in rows:
            handle.write(
                "| {experiment} | {method} | {llm_mode} | {runs} | {success:.3f} | {collision:.3f} | {validity:.3f} | {feasible:.3f} | {clearance:.3f} | {solve:.3f} |\n".format(
                    experiment=row["experiment_id"],
                    method=row["method"],
                    llm_mode=row["llm_mode"],
                    runs=int(row["runs"]),
                    success=float(row["success_rate"]),
                    collision=float(row["collision_rate"]),
                    validity=float(row["language_validity_rate"]),
                    feasible=float(row["optimization_feasibility_rate"]),
                    clearance=float(row["min_obstacle_distance_mean"]),
                    solve=float(row["mean_solve_time_ms"]),
                )
            )


def main() -> None:
    rows = collect_rows()
    if not rows:
        raise SystemExit("No result summaries found. Run scripts/run_all_block_c_dev.py first.")
    write_tables(rows)
    print(f"Wrote {len(rows)} Block C table rows.")


if __name__ == "__main__":
    main()
