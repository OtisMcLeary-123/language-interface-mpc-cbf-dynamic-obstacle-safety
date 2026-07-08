# E13 Report

- Scenario: `point_mass_2d_dynamic_obstacle_v1`
- Seeds: `50`
- Backend: `random_shooting`
- Rejected language outputs: `1`

| Method | llm_mode | Runs | Success | Collision | Bundle validity | Selected valid | Feasibility | Clearance | Solve time |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|
| Fixed CBF gamma=0.08 | rule | 50 | 0.860 | 0.000 | 1.000 | True | 0.974 | 1.293 | 1.873 |
| Rule adaptive CBF | rule | 50 | 0.800 | 0.000 | 1.000 | True | 0.960 | 1.323 | 1.864 |
| Language risk prediction | mock | 50 | 0.880 | 0.000 | 0.500 | True | 0.792 | 1.423 | 1.860 |

## Rejected Language Outputs

- `e13_invalid_unknown_risk` rejected: risk_class must be one of low, medium, high, critical
