# E13 Report

- Scenario: `point_mass_2d_dynamic_obstacle_v1`
- Seeds: `10`
- Backend: `random_shooting`
- Rejected language outputs: `1`

| Method | llm_mode | Runs | Success | Collision | Language validity | Feasibility | Clearance | Solve time |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Fixed CBF gamma=0.08 | rule | 10 | 0.900 | 0.000 | 1.000 | 0.964 | 1.282 | 1.859 |
| Rule adaptive CBF | rule | 10 | 0.800 | 0.000 | 1.000 | 0.959 | 1.326 | 1.862 |
| Language risk prediction | mock | 10 | 0.900 | 0.000 | 0.500 | 0.806 | 1.437 | 1.858 |

## Rejected Language Outputs

- `e13_invalid_unknown_risk` rejected: risk_class must be one of low, medium, high, critical
