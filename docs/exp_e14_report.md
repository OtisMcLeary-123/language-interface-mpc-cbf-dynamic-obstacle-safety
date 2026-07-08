# E14 Report

- Scenario: `point_mass_2d_dynamic_obstacle_v1`
- Seeds: `10`
- Backend: `random_shooting`
- Rejected language outputs: `1`

| Method | llm_mode | Runs | Success | Collision | Language validity | Feasibility | Clearance | Solve time |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Fixed CBF gamma=0.08 | rule | 10 | 0.900 | 0.000 | 1.000 | 0.964 | 1.282 | 1.840 |
| Rule adaptive CBF | rule | 10 | 0.800 | 0.000 | 1.000 | 0.959 | 1.326 | 1.864 |
| Language trajectory edit | mock | 10 | 0.700 | 0.000 | 0.500 | 0.976 | 1.281 | 1.880 |

## Rejected Language Outputs

- `e14_invalid_outside_workspace` rejected: waypoint 0 is outside allowed workspace
