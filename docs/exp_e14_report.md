# E14 Report

- Scenario: `point_mass_2d_dynamic_obstacle_v1`
- Seeds: `50`
- Backend: `random_shooting`
- Rejected language outputs: `1`

| Method | llm_mode | Runs | Success | Collision | Bundle validity | Selected valid | Feasibility | Clearance | Solve time |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|
| Fixed CBF gamma=0.08 | rule | 50 | 0.860 | 0.000 | 1.000 | True | 0.974 | 1.293 | 1.845 |
| Rule adaptive CBF | rule | 50 | 0.800 | 0.000 | 1.000 | True | 0.960 | 1.323 | 1.876 |
| Language trajectory edit | mock | 50 | 0.720 | 0.000 | 0.500 | True | 0.975 | 1.280 | 1.879 |

## Rejected Language Outputs

- `e14_invalid_outside_workspace` rejected: waypoint 0 is outside allowed workspace
