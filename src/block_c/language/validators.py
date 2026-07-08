from __future__ import annotations

from typing import Any


ALLOWED_LLM_MODES = {"mock", "rule", "openai", "local"}
RISK_CLASSES = {"low", "medium", "high", "critical"}


def validate_interface(experiment_id: str, payload: dict[str, Any]) -> tuple[bool, list[str]]:
    errors = _validate_common(payload)
    if experiment_id == "E9":
        errors.extend(_validate_e9(payload))
    elif experiment_id == "E10":
        errors.extend(_validate_e10(payload))
    elif experiment_id == "E13":
        errors.extend(_validate_e13(payload))
    elif experiment_id == "E14":
        errors.extend(_validate_e14(payload))
    else:
        errors.append(f"unsupported experiment_id={experiment_id}")
    return len(errors) == 0, errors


def _validate_common(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for key in ["fixture_id", "prompt_id", "llm_mode"]:
        if not isinstance(payload.get(key), str) or not payload[key]:
            errors.append(f"{key} must be a non-empty string")
    if payload.get("llm_mode") not in ALLOWED_LLM_MODES:
        errors.append("llm_mode must be one of mock, rule, openai, local")
    return errors


def _validate_e9(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(payload.get("objective_id"), str) or not payload["objective_id"]:
        errors.append("objective_id must be a non-empty string")
    weights = payload.get("objective_weights")
    if not isinstance(weights, dict):
        return [*errors, "objective_weights must be an object"]
    allowed = {"target", "velocity", "control", "terminal"}
    for key, value in weights.items():
        if key not in allowed:
            errors.append(f"unknown objective weight: {key}")
        if not _number_in_range(value, 0.0, 30.0):
            errors.append(f"objective weight {key} must be in [0, 30]")
    return errors


def _validate_e10(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not _number_in_range(payload.get("gamma"), 0.01, 0.50):
        errors.append("gamma must be in [0.01, 0.50]")
    if not _number_in_range(payload.get("safety_margin_scale"), 0.8, 2.0):
        errors.append("safety_margin_scale must be in [0.8, 2.0]")
    return errors


def _validate_e13(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if payload.get("risk_class") not in RISK_CLASSES:
        errors.append("risk_class must be one of low, medium, high, critical")
    if not _number_in_range(payload.get("gamma"), 0.01, 0.50):
        errors.append("gamma must be in [0.01, 0.50]")
    if not _number_in_range(payload.get("obstacle_inflation"), 0.0, 0.50):
        errors.append("obstacle_inflation must be in [0, 0.50]")
    return errors


def _validate_e14(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(payload.get("trajectory_edit_id"), str) or not payload["trajectory_edit_id"]:
        errors.append("trajectory_edit_id must be a non-empty string")
    waypoints = payload.get("waypoints")
    if not isinstance(waypoints, list) or not 1 <= len(waypoints) <= 6:
        return [*errors, "waypoints must contain 1 to 6 points"]
    for idx, waypoint in enumerate(waypoints):
        if not isinstance(waypoint, list) or len(waypoint) != 2:
            errors.append(f"waypoint {idx} must be [x, y]")
            continue
        if not _number_in_range(waypoint[0], -1.0, 6.0) or not _number_in_range(waypoint[1], -2.5, 2.5):
            errors.append(f"waypoint {idx} is outside allowed workspace")
    return errors


def _number_in_range(value: Any, low: float, high: float) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and low <= float(value) <= high
