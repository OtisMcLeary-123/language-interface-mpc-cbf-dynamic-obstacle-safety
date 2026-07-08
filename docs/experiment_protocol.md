# Block C Experiment Protocol

## Purpose

Block C tests where language should enter an MPC-CBF safety-control pipeline for dynamic obstacle avoidance.

The default benchmark is deterministic and uses mock language fixtures, not external LLM APIs.

## Experiments

| ID | Interface | Language output affects |
|---|---|---|
| E9 | language-to-objective | MPC objective weights |
| E10 | language-to-validated constraint parameters | CBF gamma and safety margin scale |
| E13 | language-to-risk | risk class, gamma, obstacle inflation |
| E14 | language-to-trajectory | reference waypoints before MPC-CBF re-optimization |

## Required Comparisons

Every experiment compares:

| Method | Purpose |
|---|---|
| Fixed CBF gamma=0.08 | Fixed safety baseline |
| Rule adaptive CBF | Non-language adaptive baseline from Block B |
| Language interface | Validated deterministic language fixture output |

## Language Policy

Every result row must record `llm_mode`.

Allowed values:

```text
mock
rule
openai
local
```

Default scripts use `mock` for language fixtures and `rule` for non-language baselines.

All language outputs must pass validators before they can affect MPC-CBF. Invalid outputs are rejected and logged in each `summary.json` and `docs/exp_<id>_report.md`.

`fixture_bundle_validity_rate` measures validation coverage over all outputs in a fixture file. `selected_payload_valid` records whether the specific payload selected for control was valid.

## Scenario Suite

The paper scenario suite includes:

```text
point_mass_2d_dynamic_obstacle_v1
fast_crossing_v1
late_crossing_v1
head_on_v1
narrow_gap_v1
noisy_prediction_v1
```

Run it with:

```bash
python3 scripts/run_block_c_scenario_suite.py --seeds 50
```

## Outputs

Each experiment writes:

```text
configs/exp_<id>.json
results/exp_<id>/summary.json
results/exp_<id>/trace.csv
results/exp_<id>/trajectory.png
results/exp_<id>/distance_to_obstacle.png
docs/exp_<id>_report.md
```

## Metrics

Control metrics and language metrics are reported separately.

Control metrics:

```text
success_rate
collision_rate
min_obstacle_distance_mean
min_obstacle_distance_std
path_length
completion_time
mean_solve_time_ms
solver_failure_rate
```

Language/optimization metrics:

```text
llm_mode
prompt_id
fixture_id
fixture_bundle_validity_rate
selected_payload_valid
optimization_feasibility_rate
feedback_latency_ms
gamma_before
gamma_after
risk_class
objective_id
trajectory_edit_id
```
