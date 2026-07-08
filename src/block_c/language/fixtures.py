from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .validators import validate_interface


def load_fixture_bundle(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text())
    if "experiment_id" not in data or "outputs" not in data:
        raise ValueError(f"Fixture bundle {path} must contain experiment_id and outputs")
    return data


def validate_fixture_bundle(path: str | Path) -> dict[str, Any]:
    bundle = load_fixture_bundle(path)
    experiment_id = str(bundle["experiment_id"])
    valid: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for output in bundle["outputs"]:
        is_valid, errors = validate_interface(experiment_id, output)
        record = {"payload": output, "valid": is_valid, "errors": errors}
        if is_valid:
            valid.append(record)
        else:
            rejected.append(record)
    return {
        "experiment_id": experiment_id,
        "path": str(path),
        "valid": valid,
        "rejected": rejected,
        "validity_rate": len(valid) / max(1, len(valid) + len(rejected)),
    }


def select_first_valid(path: str | Path) -> tuple[dict[str, Any], dict[str, Any]]:
    validation = validate_fixture_bundle(path)
    if not validation["valid"]:
        raise ValueError(f"No valid language fixture outputs in {path}")
    return validation["valid"][0]["payload"], validation
