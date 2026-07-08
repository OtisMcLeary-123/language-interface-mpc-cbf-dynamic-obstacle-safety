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
| E10 | language-to-formulation / constraint | Maps intent to gamma and safety margin scale | Changes CBF rate and safety radius |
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
python3 scripts/run_all_block_c_dev.py --seeds 50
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
language_validity_rate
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

## Dev Results

Last local dev run: 2026-07-08, 10 seeds, no external LLM API.

| Experiment | Method | llm_mode | Runs | Success | Collision | Validity | Feasibility | Clearance | Solve |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| E9 | Fixed CBF gamma=0.08 | rule | 10 | 0.900 | 0.000 | 1.000 | 0.964 | 1.282 | 1.824 |
| E9 | Rule adaptive CBF | rule | 10 | 0.800 | 0.000 | 1.000 | 0.959 | 1.326 | 1.829 |
| E9 | Language objective weights | mock | 10 | 0.900 | 0.000 | 0.500 | 0.960 | 1.275 | 1.833 |
| E10 | Fixed CBF gamma=0.08 | rule | 10 | 0.900 | 0.000 | 1.000 | 0.964 | 1.282 | 1.856 |
| E10 | Rule adaptive CBF | rule | 10 | 0.800 | 0.000 | 1.000 | 0.959 | 1.326 | 1.864 |
| E10 | Language formulation constraints | mock | 10 | 0.800 | 0.000 | 0.500 | 0.983 | 1.312 | 1.859 |
| E13 | Fixed CBF gamma=0.08 | rule | 10 | 0.900 | 0.000 | 1.000 | 0.964 | 1.282 | 1.859 |
| E13 | Rule adaptive CBF | rule | 10 | 0.800 | 0.000 | 1.000 | 0.959 | 1.326 | 1.862 |
| E13 | Language risk prediction | mock | 10 | 0.900 | 0.000 | 0.500 | 0.806 | 1.437 | 1.858 |
| E14 | Fixed CBF gamma=0.08 | rule | 10 | 0.900 | 0.000 | 1.000 | 0.964 | 1.282 | 1.840 |
| E14 | Rule adaptive CBF | rule | 10 | 0.800 | 0.000 | 1.000 | 0.959 | 1.326 | 1.864 |
| E14 | Language trajectory edit | mock | 10 | 0.700 | 0.000 | 0.500 | 0.976 | 1.281 | 1.880 |

The table separates control metrics from language validity and optimization feasibility metrics.

Generated table:

```text
docs/tables/block_c_summary.md
```
