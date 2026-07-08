# E9 Report

- Scenario: `point_mass_2d_dynamic_obstacle_v1`
- Seeds: `10`
- Backend: `random_shooting`
- Rejected language outputs: `1`

| Method | llm_mode | Runs | Success | Collision | Language validity | Feasibility | Clearance | Solve time |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Fixed CBF gamma=0.08 | rule | 10 | 0.900 | 0.000 | 1.000 | 0.964 | 1.282 | 1.824 |
| Rule adaptive CBF | rule | 10 | 0.800 | 0.000 | 1.000 | 0.959 | 1.326 | 1.829 |
| Language objective weights | mock | 10 | 0.900 | 0.000 | 0.500 | 0.960 | 1.275 | 1.833 |

## Rejected Language Outputs

- `e9_invalid_negative_weight` rejected: objective weight target must be in [0, 30]
