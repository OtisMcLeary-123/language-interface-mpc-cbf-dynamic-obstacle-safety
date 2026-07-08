#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import shutil
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
HARD_SCENARIOS = [
    "fast_crossing_v1",
    "late_crossing_v1",
    "head_on_v1",
    "narrow_gap_v1",
    "noisy_prediction_v1",
]


def collect_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for summary_path in sorted((ROOT / "results").glob("**/summary.json")):
        data = json.loads(summary_path.read_text())
        for label, item in data["results"].items():
            aggregate = item["aggregate"]
            bundle_validity = aggregate.get("fixture_bundle_validity_rate", aggregate.get("language_validity_rate", ""))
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
                    "fixture_bundle_validity_rate": bundle_validity,
                    "selected_payload_valid": aggregate.get("selected_payload_valid", True),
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
        handle.write("| Experiment | Scenario | Method | llm_mode | Runs | Success | Collision | Bundle validity | Selected valid | Feasibility | Clearance | Solve |\n")
        handle.write("|---|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|\n")
        for row in rows:
            handle.write(
                "| {experiment} | {scenario} | {method} | {llm_mode} | {runs} | {success:.3f} | {collision:.3f} | {validity:.3f} | {selected_valid} | {feasible:.3f} | {clearance:.3f} | {solve:.3f} |\n".format(
                    experiment=row["experiment_id"],
                    scenario=row["scenario_id"],
                    method=row["method"],
                    llm_mode=row["llm_mode"],
                    runs=int(row["runs"]),
                    success=float(row["success_rate"]),
                    collision=float(row["collision_rate"]),
                    validity=float(row["fixture_bundle_validity_rate"]),
                    selected_valid=row["selected_payload_valid"],
                    feasible=float(row["optimization_feasibility_rate"]),
                    clearance=float(row["min_obstacle_distance_mean"]),
                    solve=float(row["mean_solve_time_ms"]),
                )
            )

    write_paired_delta_table(out)
    write_scenario_table(out, rows)
    copy_hard_scenario_figures()


def write_paired_delta_table(out: Path) -> None:
    rows: list[dict[str, Any]] = []
    for summary_path in sorted((ROOT / "results").glob("**/summary.json")):
        data = json.loads(summary_path.read_text())
        language_label = next((label for label in data["results"] if label.startswith("Language ")), "")
        if not language_label:
            continue
        if any("seed" not in run for item in data["results"].values() for run in item["runs"]):
            continue
        language_runs = {int(run["seed"]): run for run in data["results"][language_label]["runs"]}
        for baseline in ["Fixed CBF gamma=0.08", "Rule adaptive CBF"]:
            if baseline not in data["results"]:
                continue
            baseline_runs = {int(run["seed"]): run for run in data["results"][baseline]["runs"]}
            seeds = sorted(set(language_runs) & set(baseline_runs))
            row = {
                "experiment_id": data["experiment_id"],
                "scenario_id": data["scenario_id"],
                "language_method": language_label,
                "baseline": baseline,
                "seeds": len(seeds),
                "summary_path": str(summary_path.relative_to(ROOT)),
            }
            for out_key, metric in [
                ("delta_success", "success"),
                ("delta_collision", "collision"),
                ("delta_clearance", "min_obstacle_distance"),
                ("delta_path_length", "path_length"),
                ("delta_solve_time", "mean_solve_time_ms"),
                ("delta_feasibility", "optimization_feasibility_rate"),
            ]:
                values = [float(language_runs[seed][metric]) - float(baseline_runs[seed][metric]) for seed in seeds]
                row.update({f"{out_key}_{k}": v for k, v in mean_std_ci(values).items()})
            rows.append(row)

    fieldnames = list(rows[0].keys()) if rows else []
    with (out / "block_c_paired_delta.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    with (out / "block_c_paired_delta.md").open("w") as handle:
        handle.write("# Block C Paired Delta\n\n")
        handle.write("Deltas are matched by seed and computed as `language method - baseline`.\n\n")
        handle.write("| Experiment | Scenario | Language | Baseline | Seeds | Δsuccess | Δcollision | Δclearance | Δpath | Δsolve | Δfeasibility |\n")
        handle.write("|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|\n")
        for row in rows:
            handle.write(
                "| {experiment} | {scenario} | {language} | {baseline} | {seeds} | {success} | {collision} | {clearance} | {path} | {solve} | {feasibility} |\n".format(
                    experiment=row["experiment_id"],
                    scenario=row["scenario_id"],
                    language=row["language_method"],
                    baseline=row["baseline"],
                    seeds=row["seeds"],
                    success=fmt_mean_ci(row, "delta_success"),
                    collision=fmt_mean_ci(row, "delta_collision"),
                    clearance=fmt_mean_ci(row, "delta_clearance"),
                    path=fmt_mean_ci(row, "delta_path_length"),
                    solve=fmt_mean_ci(row, "delta_solve_time"),
                    feasibility=fmt_mean_ci(row, "delta_feasibility"),
                )
            )


def write_scenario_table(out: Path, rows: list[dict[str, Any]]) -> None:
    scenario_rows = [row for row in rows if "scenario_suite" in row["summary_path"]]
    with (out / "block_c_scenario_summary.md").open("w") as handle:
        handle.write("# Block C Scenario Summary\n\n")
        handle.write("| Experiment | Scenario | Method | Runs | Success | Collision | Clearance | Feasibility |\n")
        handle.write("|---|---|---|---:|---:|---:|---:|---:|\n")
        for row in scenario_rows:
            handle.write(
                "| {experiment} | {scenario} | {method} | {runs} | {success:.3f} | {collision:.3f} | {clearance:.3f} | {feasible:.3f} |\n".format(
                    experiment=row["experiment_id"],
                    scenario=row["scenario_id"],
                    method=row["method"],
                    runs=int(row["runs"]),
                    success=float(row["success_rate"]),
                    collision=float(row["collision_rate"]),
                    clearance=float(row["min_obstacle_distance_mean"]),
                    feasible=float(row["optimization_feasibility_rate"]),
                )
            )


def copy_hard_scenario_figures() -> None:
    out = ROOT / "docs/figures/hard_scenarios"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    for scenario in HARD_SCENARIOS:
        source_dir = ROOT / "results/scenario_suite" / scenario / "exp_e13"
        for source_name, target_name in [
            ("trajectory.png", f"{scenario}_e13_trajectory.png"),
            ("distance_to_obstacle.png", f"{scenario}_e13_clearance.png"),
        ]:
            source = source_dir / source_name
            if source.exists():
                shutil.copy(source, out / target_name)


def mean_std_ci(values: list[float]) -> dict[str, float]:
    if not values:
        return {"mean": 0.0, "std": 0.0, "ci95": 0.0}
    mean = sum(values) / len(values)
    if len(values) == 1:
        return {"mean": mean, "std": 0.0, "ci95": 0.0}
    std = math.sqrt(sum((value - mean) ** 2 for value in values) / (len(values) - 1))
    return {"mean": mean, "std": std, "ci95": 1.96 * std / math.sqrt(len(values))}


def fmt_mean_ci(row: dict[str, Any], prefix: str) -> str:
    return f"{float(row[f'{prefix}_mean']):.3f} +- {float(row[f'{prefix}_ci95']):.3f}"


def main() -> None:
    rows = collect_rows()
    if not rows:
        raise SystemExit("No result summaries found. Run scripts/run_all_block_c_dev.py first.")
    write_tables(rows)
    print(f"Wrote {len(rows)} Block C table rows.")


if __name__ == "__main__":
    main()
