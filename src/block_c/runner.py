from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from .controllers import SamplingMPCController
from .dynamics import step_state
from .io import ensure_dir, write_json, write_trace_csv
from .language.fixtures import select_first_valid
from .metrics import aggregate_runs_with_ci, json_ready, summarize_trace
from .plots import plot_distance, plot_trajectory
from .scenario import Scenario, load_scenario, obstacle_position, scenario_for_seed


EXPERIMENT_LABELS = {
    "E9": "Language objective weights",
    "E10": "Language formulation constraints",
    "E13": "Language risk prediction",
    "E14": "Language trajectory edit",
}


def run_experiment_config(
    config_path: str | Path,
    seeds: int | None = None,
    output_dir: str | Path | None = None,
    scenario_path_override: str | Path | None = None,
    write_doc_report: bool = True,
) -> dict[str, Any]:
    root = Path(config_path).resolve().parents[1]
    config = json.loads(Path(config_path).read_text())
    experiment_id = config["experiment_id"]
    scenario_path = root / scenario_path_override if scenario_path_override else root / config["scenario_path"]
    fixture_path = root / config["fixture_path"]
    scenario = load_scenario(scenario_path)
    seed_count = int(seeds or config.get("dev_seeds", scenario.simulation.dev_seeds))
    out = ensure_dir(output_dir or (root / "results" / f"exp_{experiment_id.lower()}"))

    language_payload, language_validation = select_first_valid(fixture_path)
    groups = _method_groups(experiment_id, float(config.get("fixed_gamma", 0.08)), language_payload, language_validation)

    all_trace_rows: list[dict[str, Any]] = []
    result_groups: dict[str, dict[str, Any]] = {}
    seed_zero_traces: dict[str, list[dict[str, Any]]] = {}
    for group in groups:
        runs: list[dict[str, Any]] = []
        for seed in range(seed_count):
            seeded_scenario = scenario_for_seed(scenario, seed)
            trace = simulate_run(seeded_scenario, seed, group)
            summary = summarize_trace(trace)
            summary.update(
                {
                    "seed": seed,
                    "scenario_id": scenario.scenario_id,
                    "method": group["label"],
                    "controller_method": group["controller_method"],
                }
            )
            summary.update(_run_language_summary(trace, group))
            runs.append(json_ready(summary))
            all_trace_rows.extend(trace)
            if seed == 0:
                seed_zero_traces[group["label"]] = trace
        aggregate = aggregate_runs_with_ci(runs)
        aggregate.update(_aggregate_language_metrics(runs))
        result_groups[group["label"]] = {
            "method": group["controller_method"],
            "description": group["description"],
            "language_payload": group.get("language_payload"),
            "aggregate": json_ready(aggregate),
            "runs": json_ready(runs),
        }

    summary_doc = {
        "experiment_id": experiment_id,
        "experiment_name": config.get("name", experiment_id),
        "scenario_id": scenario.scenario_id,
        "scenario_path": str(scenario_path.relative_to(root)),
        "fixture_path": str(fixture_path.relative_to(root)),
        "seeds": seed_count,
        "controller_backend": "random_shooting",
        "llm_mode_policy": ["mock", "rule", "openai", "local"],
        "language_validation": json_ready(language_validation),
        "invalid_language_outputs_rejected": len(language_validation["rejected"]),
        "results": result_groups,
    }

    write_json(out / "summary.json", summary_doc)
    write_trace_csv(out / "trace.csv", all_trace_rows)
    plot_trajectory(out / "trajectory.png", scenario, seed_zero_traces)
    plot_distance(out / "distance_to_obstacle.png", seed_zero_traces)
    if write_doc_report:
        write_report(root / "docs" / f"exp_{experiment_id.lower()}_report.md", summary_doc)
    return summary_doc


def simulate_run(scenario: Scenario, seed: int, group: dict[str, Any]) -> list[dict[str, Any]]:
    controller = SamplingMPCController(
        scenario=scenario,
        method=group["controller_method"],
        seed=seed,
        gamma=group.get("gamma_after"),
        obstacle_enabled=True,
        prediction_mode="true_velocity",
        objective_weights=group.get("objective_weights"),
        safety_margin_scale=float(group.get("safety_margin_scale", 1.0)),
        obstacle_inflation=float(group.get("obstacle_inflation", 0.0)),
        reference_waypoints=group.get("reference_waypoints"),
    )
    state = scenario.robot.start.copy()
    rows: list[dict[str, Any]] = []
    for step in range(scenario.simulation.max_steps):
        result = controller.solve(state, step)
        state = step_state(state, result.control, scenario)
        obs = obstacle_position(scenario, step + 1)
        distance = float(np.linalg.norm(state[:2] - obs))
        clearance = distance - controller.safe_radius
        reached = bool(np.linalg.norm(state[:2] - scenario.robot.target) <= scenario.robot.target_tolerance)
        row = {
            "experiment_id": group["experiment_id"],
            "seed": seed,
            "step": step + 1,
            "time": (step + 1) * scenario.simulation.dt,
            "method": group["label"],
            "controller_method": group["controller_method"],
            "backend": "random_shooting",
            "x": float(state[0]),
            "y": float(state[1]),
            "vx": float(state[2]),
            "vy": float(state[3]),
            "obstacle_x": float(obs[0]),
            "obstacle_y": float(obs[1]),
            "distance_to_obstacle": distance,
            "clearance": clearance,
            "reached_target": reached,
            "obstacle_enabled": True,
            "solve_time_ms": result.solve_time_ms,
            "solver_success": result.solver_success,
            "predicted_violation": result.predicted_violation,
            "gamma_used": "" if result.gamma_used is None else result.gamma_used,
            "infeasible": result.infeasible,
            "fallback_used": result.fallback_used,
            "solver_status": result.solver_status,
            **_language_trace_fields(group),
        }
        rows.append(json_ready(row))
        if reached or clearance < 0.0:
            break
    return rows


def write_report(path: str | Path, summary_doc: dict[str, Any]) -> None:
    lines = [
        f"# {summary_doc['experiment_id']} Report",
        "",
        f"- Scenario: `{summary_doc['scenario_id']}`",
        f"- Seeds: `{summary_doc['seeds']}`",
        "- Backend: `random_shooting`",
        f"- Rejected language outputs: `{summary_doc['invalid_language_outputs_rejected']}`",
        "",
        "| Method | llm_mode | Runs | Success | Collision | Bundle validity | Selected valid | Feasibility | Clearance | Solve time |",
        "|---|---|---:|---:|---:|---:|---|---:|---:|---:|",
    ]
    for label, item in summary_doc["results"].items():
        aggregate = item["aggregate"]
        lines.append(
            "| {label} | {llm_mode} | {runs} | {success:.3f} | {collision:.3f} | {bundle_validity:.3f} | {selected_valid} | {feasible:.3f} | {clearance:.3f} | {solve:.3f} |".format(
                label=label,
                llm_mode=aggregate.get("llm_mode", ""),
                runs=int(aggregate["runs"]),
                success=float(aggregate["success_rate"]),
                collision=float(aggregate["collision_rate"]),
                bundle_validity=float(aggregate["fixture_bundle_validity_rate"]),
                selected_valid=str(bool(aggregate["selected_payload_valid"])),
                feasible=float(aggregate["optimization_feasibility_rate"]),
                clearance=float(aggregate["min_obstacle_distance_mean"]),
                solve=float(aggregate["mean_solve_time_ms"]),
            )
        )
    lines.extend(
        [
            "",
            "## Rejected Language Outputs",
            "",
        ]
    )
    rejected = summary_doc["language_validation"]["rejected"]
    if rejected:
        for item in rejected:
            payload = item["payload"]
            lines.append(f"- `{payload.get('fixture_id', 'unknown')}` rejected: {'; '.join(item['errors'])}")
    else:
        lines.append("- None.")
    Path(path).write_text("\n".join(lines) + "\n")


def _method_groups(
    experiment_id: str,
    fixed_gamma: float,
    payload: dict[str, Any],
    validation: dict[str, Any],
) -> list[dict[str, Any]]:
    base = {
        "experiment_id": experiment_id,
        "gamma_before": fixed_gamma,
        "language_validity_rate": 1.0,
        "fixture_bundle_validity_rate": 1.0,
        "selected_payload_valid": True,
        "feedback_latency_ms": 0.0,
        "prompt_id": "",
        "fixture_id": "",
        "objective_id": "",
        "risk_class": "",
        "trajectory_edit_id": "",
    }
    groups = [
        {
            **base,
            "label": "Fixed CBF gamma=0.08",
            "description": "Fixed non-language CBF baseline.",
            "controller_method": "cbf",
            "llm_mode": "rule",
            "gamma_after": fixed_gamma,
        },
        {
            **base,
            "label": "Rule adaptive CBF",
            "description": "Block B non-language adaptive CBF baseline.",
            "controller_method": "adaptive_cbf",
            "llm_mode": "rule",
            "gamma_after": None,
        },
    ]
    language = {
        **base,
        "label": EXPERIMENT_LABELS[experiment_id],
        "description": "Validated mock-language interface output.",
        "controller_method": "cbf",
        "llm_mode": payload["llm_mode"],
        "prompt_id": payload["prompt_id"],
        "fixture_id": payload["fixture_id"],
        "language_validity_rate": validation["validity_rate"],
        "fixture_bundle_validity_rate": validation["validity_rate"],
        "selected_payload_valid": True,
        "language_payload": payload,
    }
    if experiment_id == "E9":
        language.update(
            {
                "gamma_after": fixed_gamma,
                "objective_id": payload["objective_id"],
                "objective_weights": payload["objective_weights"],
            }
        )
    elif experiment_id == "E10":
        language.update(
            {
                "gamma_after": float(payload["gamma"]),
                "safety_margin_scale": float(payload["safety_margin_scale"]),
            }
        )
    elif experiment_id == "E13":
        language.update(
            {
                "gamma_after": float(payload["gamma"]),
                "risk_class": payload["risk_class"],
                "obstacle_inflation": float(payload["obstacle_inflation"]),
            }
        )
    elif experiment_id == "E14":
        language.update(
            {
                "gamma_after": fixed_gamma,
                "trajectory_edit_id": payload["trajectory_edit_id"],
                "reference_waypoints": payload["waypoints"],
                "objective_weights": {"terminal": 18.0, "target": 0.9},
            }
        )
    groups.append(language)
    return groups


def _language_trace_fields(group: dict[str, Any]) -> dict[str, Any]:
    return {
        "llm_mode": group["llm_mode"],
        "prompt_id": group.get("prompt_id", ""),
        "fixture_id": group.get("fixture_id", ""),
        "language_validity_rate": group.get("language_validity_rate", 1.0),
        "fixture_bundle_validity_rate": group.get("fixture_bundle_validity_rate", 1.0),
        "selected_payload_valid": group.get("selected_payload_valid", True),
        "feedback_latency_ms": group.get("feedback_latency_ms", 0.0),
        "gamma_before": group.get("gamma_before", ""),
        "gamma_after": "" if group.get("gamma_after") is None else group.get("gamma_after"),
        "risk_class": group.get("risk_class", ""),
        "objective_id": group.get("objective_id", ""),
        "trajectory_edit_id": group.get("trajectory_edit_id", ""),
    }


def _run_language_summary(rows: list[dict[str, Any]], group: dict[str, Any]) -> dict[str, Any]:
    gamma_values = [float(row["gamma_used"]) for row in rows if row.get("gamma_used") != ""]
    gamma_after = group.get("gamma_after")
    if gamma_after is None and gamma_values:
        gamma_after = float(np.mean(gamma_values))
    return {
        "llm_mode": group["llm_mode"],
        "prompt_id": group.get("prompt_id", ""),
        "fixture_id": group.get("fixture_id", ""),
        "language_validity_rate": float(group.get("language_validity_rate", 1.0)),
        "fixture_bundle_validity_rate": float(group.get("fixture_bundle_validity_rate", 1.0)),
        "selected_payload_valid": bool(group.get("selected_payload_valid", True)),
        "optimization_feasibility_rate": 1.0 - float(np.mean([bool(row["infeasible"]) for row in rows])),
        "feedback_latency_ms": float(group.get("feedback_latency_ms", 0.0)),
        "gamma_before": float(group.get("gamma_before", 0.08)),
        "gamma_after": "" if gamma_after is None else float(gamma_after),
        "risk_class": group.get("risk_class", ""),
        "objective_id": group.get("objective_id", ""),
        "trajectory_edit_id": group.get("trajectory_edit_id", ""),
    }


def _aggregate_language_metrics(runs: list[dict[str, Any]]) -> dict[str, Any]:
    def mean_numeric(key: str) -> float:
        values = [float(run[key]) for run in runs if run.get(key) != ""]
        return float(np.mean(values)) if values else 0.0

    first = runs[0]
    return {
        "llm_mode": first.get("llm_mode", ""),
        "prompt_id": first.get("prompt_id", ""),
        "fixture_id": first.get("fixture_id", ""),
        "language_validity_rate": mean_numeric("language_validity_rate"),
        "fixture_bundle_validity_rate": mean_numeric("fixture_bundle_validity_rate"),
        "selected_payload_valid": bool(first.get("selected_payload_valid", True)),
        "optimization_feasibility_rate": mean_numeric("optimization_feasibility_rate"),
        "feedback_latency_ms": mean_numeric("feedback_latency_ms"),
        "gamma_before": mean_numeric("gamma_before"),
        "gamma_after": mean_numeric("gamma_after"),
        "risk_class": first.get("risk_class", ""),
        "objective_id": first.get("objective_id", ""),
        "trajectory_edit_id": first.get("trajectory_edit_id", ""),
    }
