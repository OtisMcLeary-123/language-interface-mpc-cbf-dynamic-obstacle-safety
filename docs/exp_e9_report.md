# E9 Report

- Scenario: `point_mass_2d_dynamic_obstacle_v1`
- Seeds: `50`
- Backend: `random_shooting`
- Rejected language outputs: `1`

| Method | llm_mode | Runs | Success | Collision | Bundle validity | Selected valid | Feasibility | Clearance | Solve time |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|
| Fixed CBF gamma=0.08 | rule | 50 | 0.860 | 0.000 | 1.000 | True | 0.974 | 1.293 | 1.852 |
| Rule adaptive CBF | rule | 50 | 0.800 | 0.000 | 1.000 | True | 0.960 | 1.323 | 1.845 |
| Language objective weights | mock | 50 | 0.840 | 0.000 | 0.500 | True | 0.968 | 1.289 | 1.825 |

## Rejected Language Outputs

- `e9_invalid_negative_weight` rejected: objective weight target must be in [0, 30]
