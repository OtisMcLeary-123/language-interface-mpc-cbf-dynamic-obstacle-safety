# Language Interface MPC-CBF Dynamic Obstacle Safety

## Research Question

Where should language enter an MPC-CBF safety-control pipeline for dynamic obstacle avoidance: the objective, the mathematical formulation/constraint, risk prediction, or trajectory editing?

This repository is Block C of the LaMPC-CBF reference micro-experiment workspace.

## Why Block C Exists

Block A establishes fixed optimal-control and MPC-CBF baselines. Block B establishes non-language adaptive safety baselines, including rule-adaptive CBF and harder dynamic-obstacle scenarios.

Block C is the first language-interface block. Its purpose is not to prove that an external LLM is useful. Its purpose is to isolate the control-interface question with deterministic mock language outputs so later LLM experiments have a clean baseline.

## Experiment Matrix

| ID | Name | Language interface | Controller effect |
|---|---|---|---|
| E9 | language-to-objective | Maps intent to objective weights | Changes target, velocity, control, and terminal costs while CBF gamma stays fixed |
| E10 | language-to-validated constraint parameters | Maps intent to validated gamma and safety margin scale | Changes CBF rate and safety radius |
| E13 | language-to-risk | Maps context to risk class, gamma, obstacle inflation | Changes CBF gamma and obstacle inflation |
| E14 | language-to-trajectory | Maps intent to waypoint/path edit | Edits reference path, then MPC-CBF re-optimizes |

Every experiment compares:

| Method | `llm_mode` | Purpose |
|---|---|---|
| Fixed CBF gamma=0.08 | `rule` | Fixed baseline |
| Rule adaptive CBF | `rule` | Block B non-language adaptive baseline |
| Language interface | `mock` | Validated deterministic fixture output |

## LLM Mode Policy

The default benchmark does not require any external LLM API key.

Every result records `llm_mode`, with allowed values:

```text
mock
rule
openai
local
```

Default scripts use:

- `mock` for deterministic fixture-based language outputs.
- `rule` for fixed CBF and rule-adaptive CBF baselines.

`openai` and `local` are reserved modes for future integrations. They are not required for the default benchmark.

All language outputs pass through JSON schema-style validators before they can affect MPC-CBF. Invalid outputs are rejected and logged.

`fixture_bundle_validity_rate` measures how many outputs in the fixture bundle pass validation. `selected_payload_valid` records whether the specific payload used for control was valid. The default fixtures intentionally include one valid and one invalid language output, so language methods report bundle validity `0.5` while `selected_payload_valid=True`.

## Shared Scenario

```text
Robot: point-mass 2D
Start: [0, 0]
Target: [5, 0]
Obstacle: circular moving obstacle crossing the direct path
Low-level controller: MPC-CBF random shooting
Dev benchmark: 10 seeds
Paper benchmark: 50 seeds
```

Hard scenario suite:

```text
fast_crossing_v1
late_crossing_v1
head_on_v1
narrow_gap_v1
noisy_prediction_v1
```

## Repository Structure

```text
configs/              scenario and experiment configs
src/block_c/          simulator, MPC-CBF controller, runner, metrics
src/block_c/language/ fixture loader and validators
scripts/              experiment entrypoints
fixtures/             deterministic mock language outputs
docs/                 protocol, reports, generated tables
results/              generated outputs, ignored by Git
papers/               local paper corpus, ignored by Git
```

## Quickstart

Install dependencies:

```bash
python3 -m pip install -r requirements.txt
```

Run all dev experiments with no API key:

```bash
python3 scripts/run_all_block_c_dev.py
python3 scripts/build_tables_figures.py
```

Run one experiment:

```bash
python3 scripts/run_e9_language_to_objective.py --seeds 10
python3 scripts/run_e10_language_to_formulation.py --seeds 10
python3 scripts/run_e13_language_to_risk.py --seeds 10
python3 scripts/run_e14_language_to_trajectory.py --seeds 10
```

Paper-scale run:

```bash
python3 scripts/run_all_block_c_paper.py
python3 scripts/run_block_c_scenario_suite.py --seeds 50
python3 scripts/build_tables_figures.py
```

## Output Format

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

Language and feasibility metrics:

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

## Reproducibility Note

The default benchmark is deterministic with respect to fixture selection and random seeds. It uses local JSON fixtures and does not call external services.

Invalid language fixture outputs are included intentionally so validator rejection is exercised in the default run.

The active default backend is `random_shooting`. A CasADi/IPOPT class is retained as optional prototype code inherited from Block B, but it is not installed or used by the default Block C benchmark.

## References Needed For This Block

| Reference | Role in Block C |
|---|---|
| LaMPC-CBF: Safety-Aware Optimal Control With Language-Guided Online Parameter Adjustment via Large Language Models | Main motivation for language-guided online safety parameter adjustment |
| ChatMPC | Language interface to MPC task/objective specification |
| NARRATE | Natural-language explanations and trajectory-level correction context |
| InstructMPC | Instruction-conditioned MPC formulation and behavior shaping |
| LanguageMPC | Language-conditioned MPC planning/control baseline |
| NL4Opt / OptLLM-style language-to-optimization references | Validator and language-to-optimization framing for E9/E10 |

## References Deferred To Other Blocks

| References | Deferred block | Reason |
|---|---|---|
| Fixed MPC, MPC-CBF, ED, and CasADi backend references | Block A | Core low-level baseline implementation |
| Dynamic obstacle prediction and non-language adaptive gamma references | Block B | Strong non-language comparator |
| Full online OpenAI/local LLM integration references | Future Block D/E | Block C defaults to deterministic fixtures |

## Paper-Main Results

Last local paper-main run: 2026-07-08, 50 seeds, no external LLM API.

| Experiment | Method | llm_mode | Runs | Success | Collision | Bundle validity | Selected valid | Feasibility | Min distance | Solve |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|
| E9 | Fixed CBF gamma=0.08 | rule | 50 | 0.860 | 0.000 | 1.000 | True | 0.974 | 1.293 | 1.852 |
| E9 | Rule adaptive CBF | rule | 50 | 0.800 | 0.000 | 1.000 | True | 0.960 | 1.323 | 1.845 |
| E9 | Language objective weights | mock | 50 | 0.840 | 0.000 | 0.500 | True | 0.968 | 1.289 | 1.825 |
| E10 | Fixed CBF gamma=0.08 | rule | 50 | 0.860 | 0.000 | 1.000 | True | 0.974 | 1.293 | 1.881 |
| E10 | Rule adaptive CBF | rule | 50 | 0.800 | 0.000 | 1.000 | True | 0.960 | 1.323 | 1.870 |
| E10 | Language formulation constraints | mock | 50 | 0.800 | 0.000 | 0.500 | True | 0.979 | 1.310 | 1.866 |
| E13 | Fixed CBF gamma=0.08 | rule | 50 | 0.860 | 0.000 | 1.000 | True | 0.974 | 1.293 | 1.873 |
| E13 | Rule adaptive CBF | rule | 50 | 0.800 | 0.000 | 1.000 | True | 0.960 | 1.323 | 1.864 |
| E13 | Language risk prediction | mock | 50 | 0.880 | 0.000 | 0.500 | True | 0.792 | 1.423 | 1.860 |
| E14 | Fixed CBF gamma=0.08 | rule | 50 | 0.860 | 0.000 | 1.000 | True | 0.974 | 1.293 | 1.845 |
| E14 | Rule adaptive CBF | rule | 50 | 0.800 | 0.000 | 1.000 | True | 0.960 | 1.323 | 1.876 |
| E14 | Language trajectory edit | mock | 50 | 0.720 | 0.000 | 0.500 | True | 0.975 | 1.280 | 1.879 |

The table separates control metrics from language validity and optimization feasibility metrics.

Current interpretation:

- E13 language-to-risk is the strongest Block C v1 interface: it improves min obstacle distance over fixed CBF while preserving or slightly improving success in the base 50-seed run.
- E10 behaves like validated constraint-parameter tuning: it is feasible and conservative, but does not improve task success over the rule-adaptive baseline.
- E14 remains the weakest interface in the base scenario because waypoint edits reduce task completion.
- Collision reduction is not the primary current claim. Most scenarios remain collision-free for all methods; fast crossing introduces a small collision signal for E10/E13 language variants.

## Hard Scenario Figures

Figures below show the E13 language-to-risk run for each hard scenario. Each trajectory plot overlays Fixed CBF, Rule adaptive CBF, and Language risk prediction; each clearance plot shows distance-to-obstacle clearance over time.

### Fast Crossing

![Fast crossing trajectory](docs/figures/hard_scenarios/fast_crossing_v1_e13_trajectory.png)

![Fast crossing clearance](docs/figures/hard_scenarios/fast_crossing_v1_e13_clearance.png)

### Late Crossing

![Late crossing trajectory](docs/figures/hard_scenarios/late_crossing_v1_e13_trajectory.png)

![Late crossing clearance](docs/figures/hard_scenarios/late_crossing_v1_e13_clearance.png)

### Head-On

![Head-on trajectory](docs/figures/hard_scenarios/head_on_v1_e13_trajectory.png)

![Head-on clearance](docs/figures/hard_scenarios/head_on_v1_e13_clearance.png)

### Narrow Gap

![Narrow gap trajectory](docs/figures/hard_scenarios/narrow_gap_v1_e13_trajectory.png)

![Narrow gap clearance](docs/figures/hard_scenarios/narrow_gap_v1_e13_clearance.png)

### Noisy Prediction

![Noisy prediction trajectory](docs/figures/hard_scenarios/noisy_prediction_v1_e13_trajectory.png)

![Noisy prediction clearance](docs/figures/hard_scenarios/noisy_prediction_v1_e13_clearance.png)

Generated table:

```text
docs/tables/block_c_summary.md
docs/tables/block_c_scenario_summary.md
docs/tables/block_c_paired_delta.md
```
