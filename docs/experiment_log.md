# Experiment Log

## 2026-07-08

- Created Block C as a standalone reproducible research repository.
- Reused the Block B point-mass 2D dynamic obstacle scenario and MPC-CBF random-shooting controller design.
- Added deterministic mock language fixtures for E9, E10, E13, and E14.
- Added schema validators that reject invalid language outputs before controller modification.
- Added 50-seed paper-main runs and 50-seed scenario suite runs.
- Added hard scenarios: `fast_crossing_v1`, `late_crossing_v1`, `head_on_v1`, `narrow_gap_v1`, and `noisy_prediction_v1`.
- Split fixture-bundle validity from selected-payload validity.
- Added paired-delta table against fixed CBF and rule-adaptive CBF.
- Added `docs/research_gap.md`.
