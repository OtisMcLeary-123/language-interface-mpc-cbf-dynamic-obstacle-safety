# Block C Research Gap

## Gap

Most language-guided MPC and CBF-MPC work demonstrates that natural language can specify goals, preferences, constraints, explanations, or online parameter changes. The unresolved control-design question is narrower:

```text
Where should a language interface enter a safety-critical MPC-CBF pipeline?
```

Block C isolates this question before using real online LLM calls. It compares four deterministic mock-language interfaces against fixed CBF and rule-adaptive CBF baselines inherited from Blocks A and B.

## Research Question

Which language-to-control interface gives the best safety-margin and task-completion trade-off in dynamic obstacle avoidance?

Interfaces:

| Experiment | Interface | Control hook |
|---|---|---|
| E9 | language-to-objective | Objective weights |
| E10 | language-to-validated constraint parameters | CBF gamma and safety margin scale |
| E13 | language-to-risk | Risk class, gamma, obstacle inflation |
| E14 | language-to-trajectory | Reference waypoints |

## Hypotheses

| ID | Hypothesis | Current v1 signal |
|---|---|---|
| H1 | Language-to-risk should improve safety margin more directly than objective-only language. | Supported in base 50-seed run: E13 min distance `1.423` vs fixed CBF `1.293`. |
| H2 | Constraint-parameter language should increase safety but may reduce task completion when conservative. | Partially supported: E10 feasibility is high, but success remains `0.800`. |
| H3 | Trajectory editing can harm task completion if waypoints are not progress-aware. | Supported: E14 success is `0.720` in the base 50-seed run. |
| H4 | Mock-language interfaces should not be claimed as real LLM improvements. | Enforced by `llm_mode=mock` and fixture validators. |

## Related-Work Map

| Literature family | Why it matters here |
|---|---|
| LaMPC-CBF | Motivates language-guided online safety parameter adjustment. |
| ChatMPC / LanguageMPC / InstructMPC | Motivate language-to-objective and language-to-formulation interfaces. |
| NARRATE-style trajectory feedback | Motivates language-to-trajectory editing. |
| NL4Opt / OptLLM-style language-to-optimization | Motivates schema validation before optimization parameters affect MPC-CBF. |
| Block A MPC-CBF baselines | Provide fixed low-level safety controller comparisons. |
| Block B adaptive CBF baselines | Provide non-language adaptive safety comparator. |

## Current Evidence

The 50-seed base run indicates that E13 language-to-risk is the strongest Block C v1 interface:

| Method | Success | Collision | Min distance | Feasibility |
|---|---:|---:|---:|---:|
| Fixed CBF gamma=0.08 | 0.860 | 0.000 | 1.293 | 0.974 |
| Rule adaptive CBF | 0.800 | 0.000 | 1.323 | 0.960 |
| E13 language-to-risk | 0.880 | 0.000 | 1.423 | 0.792 |

Interpretation: E13 improves safety margin, but does not yet support a collision-reduction claim because most scenarios remain collision-free for all methods.

## Remaining Gap Before Stronger Claims

- Add scenarios that produce clearer collision or safety-violation separation.
- Replace deterministic mock fixtures with controlled `local` or `openai` modes only after the fixture benchmark is stable.
- Improve E14 waypoint selection so language trajectory edits preserve progress.
- Add symbolic whitelist constraints if E10 should be claimed as true language-to-formulation rather than validated parameter tuning.
