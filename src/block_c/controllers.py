from __future__ import annotations

from dataclasses import dataclass
import time

import numpy as np

from .dynamics import clip_norm, nominal_pd_control, step_state
from .scenario import Scenario, obstacle_position

try:
    import casadi as ca
except ImportError:  # pragma: no cover - optional dependency.
    ca = None


@dataclass(frozen=True)
class ControlResult:
    control: np.ndarray
    solve_time_ms: float
    solver_success: bool
    predicted_violation: float
    gamma_used: float | None
    backend: str = "random_shooting"
    infeasible: bool = False
    fallback_used: bool = False
    solver_status: str = "ok"


class SamplingMPCController:
    """Deterministic random-shooting MPC for lightweight baseline experiments."""

    def __init__(
        self,
        scenario: Scenario,
        method: str,
        seed: int,
        gamma: float | None = None,
        obstacle_enabled: bool = True,
        prediction_mode: str = "true_velocity",
        sensor_delay_steps: int = 0,
        objective_weights: dict[str, float] | None = None,
        safety_margin_scale: float = 1.0,
        obstacle_inflation: float = 0.0,
        reference_waypoints: list[list[float]] | None = None,
    ) -> None:
        if method not in {"smoke", "ed", "cbf", "adaptive_cbf"}:
            raise ValueError(f"Unsupported method: {method}")
        if prediction_mode not in {"true_velocity", "static", "stale_velocity"}:
            raise ValueError(f"Unsupported prediction mode: {prediction_mode}")
        self.scenario = scenario
        self.method = method
        self.seed = seed
        self.gamma = gamma
        self.obstacle_enabled = obstacle_enabled
        self.prediction_mode = prediction_mode
        self.sensor_delay_steps = sensor_delay_steps
        self.objective_weights = {
            "target": 1.0,
            "velocity": 0.05,
            "control": 0.02,
            "terminal": 12.0,
            **(objective_weights or {}),
        }
        self.safety_margin_scale = float(safety_margin_scale)
        self.obstacle_inflation = float(obstacle_inflation)
        self.reference_waypoints = [
            np.array(waypoint, dtype=float) for waypoint in (reference_waypoints or [])
        ]

    @property
    def safe_radius(self) -> float:
        base = self.scenario.robot.radius + self.scenario.obstacle.radius
        return base * self.safety_margin_scale + self.obstacle_inflation

    def solve(self, state: np.ndarray, step: int) -> ControlResult:
        start = time.perf_counter()
        if self.method == "smoke" and not self.obstacle_enabled:
            control = nominal_pd_control(state, self.scenario)
            solve_time_ms = (time.perf_counter() - start) * 1000.0
            return ControlResult(
                control=control,
                solve_time_ms=solve_time_ms,
                solver_success=True,
                predicted_violation=0.0,
                gamma_used=None,
                solver_status="not_applicable",
            )
        gamma_used = self._effective_gamma(state, step)
        controls = self._candidate_sequences(state, step)
        cost, violation = self._score_sequences(state, controls, step, gamma_used)
        best_idx = int(np.argmin(cost))
        solve_time_ms = (time.perf_counter() - start) * 1000.0
        return ControlResult(
            control=controls[best_idx, 0],
            solve_time_ms=solve_time_ms,
            solver_success=True,
            predicted_violation=float(violation[best_idx]),
            gamma_used=gamma_used,
            infeasible=bool(violation[best_idx] > 1e-7),
            fallback_used=False,
            solver_status="feasible_candidate" if violation[best_idx] <= 1e-7 else "best_candidate_infeasible",
        )

    def _candidate_sequences(self, state: np.ndarray, step: int) -> np.ndarray:
        sim = self.scenario.simulation
        robot = self.scenario.robot
        rng = np.random.default_rng(self.seed * 10007 + step * 97 + 13)
        horizon = sim.horizon_steps
        n = sim.candidate_sequences
        nominal = nominal_pd_control(state, self.scenario)

        controls = rng.normal(loc=nominal, scale=0.95, size=(n, horizon, 2))
        decay = np.linspace(1.0, 0.45, horizon)[None, :, None]
        controls = nominal + (controls - nominal) * decay

        controls[0, :, :] = nominal
        lateral = self._lateral_direction(state, step)
        for idx, scale in enumerate([0.7, 1.1, -0.7, -1.1], start=1):
            if idx < n:
                controls[idx, :, :] = nominal + scale * lateral * robot.max_accel
        return clip_norm(controls, robot.max_accel)

    def _lateral_direction(self, state: np.ndarray, step: int) -> np.ndarray:
        pos = state[:2]
        obs = obstacle_position(self.scenario, step)
        to_target = self.scenario.robot.target - pos
        direction = np.array([-to_target[1], to_target[0]], dtype=float)
        if np.linalg.norm(direction) < 1e-9:
            direction = np.array([0.0, 1.0])
        direction = direction / np.linalg.norm(direction)
        if np.dot(obs - pos, direction) > 0:
            direction = -direction
        return direction

    def _score_sequences(
        self, state: np.ndarray, controls: np.ndarray, step: int, gamma_used: float | None
    ) -> tuple[np.ndarray, np.ndarray]:
        scenario = self.scenario
        states = np.repeat(state[None, :], controls.shape[0], axis=0)
        cost = np.zeros(controls.shape[0])
        violation_total = np.zeros(controls.shape[0])
        previous_h = self._barrier_value(states[:, :2], self._predicted_obstacle_position(step, 0))

        for horizon_idx in range(scenario.simulation.horizon_steps):
            u = controls[:, horizon_idx, :]
            states = step_state(states, u, scenario)
            pos = states[:, :2]
            vel = states[:, 2:]
            target = self._reference_target(state[:2], horizon_idx)
            target_error = pos - target
            cost += self.objective_weights["target"] * np.sum(target_error * target_error, axis=1)
            cost += self.objective_weights["velocity"] * np.sum(vel * vel, axis=1)
            cost += self.objective_weights["control"] * np.sum(u * u, axis=1)

            if self.obstacle_enabled:
                obs = self._predicted_obstacle_position(step, horizon_idx + 1)
                h_value = self._barrier_value(pos, obs)
                if self.method == "ed":
                    violation = np.maximum(0.0, -h_value)
                elif self.method in {"cbf", "adaptive_cbf"}:
                    gamma = 1.0 if gamma_used is None else float(gamma_used)
                    cbf_rhs = (1.0 - gamma) * previous_h
                    violation = np.maximum(0.0, cbf_rhs - h_value)
                    violation += 5.0 * np.maximum(0.0, -h_value)
                    previous_h = h_value
                else:
                    violation = np.zeros_like(h_value)
                violation_total += violation
                cost += 9000.0 * violation * violation + 2000.0 * violation

        final_error = states[:, :2] - scenario.robot.target
        cost += self.objective_weights["terminal"] * np.sum(final_error * final_error, axis=1)
        return cost, violation_total

    def _reference_target(self, current_position: np.ndarray, horizon_idx: int) -> np.ndarray:
        if not self.reference_waypoints:
            return self.scenario.robot.target
        active = 0
        for idx, waypoint in enumerate(self.reference_waypoints):
            if current_position[0] <= waypoint[0] + 0.25:
                active = idx
                break
        else:
            return self.scenario.robot.target
        remaining = self.reference_waypoints[active:]
        idx = min(horizon_idx * len(remaining) // self.scenario.simulation.horizon_steps, len(remaining) - 1)
        return remaining[idx]

    def _barrier_value(self, positions: np.ndarray, obstacle: np.ndarray) -> np.ndarray:
        delta = positions - obstacle
        return np.sum(delta * delta, axis=-1) - self.safe_radius * self.safe_radius

    def _effective_gamma(self, state: np.ndarray, step: int) -> float | None:
        if self.method == "adaptive_cbf":
            return self._rule_based_gamma(state, step)
        if self.method == "cbf":
            return 0.15 if self.gamma is None else float(self.gamma)
        return self.gamma

    def _rule_based_gamma(self, state: np.ndarray, step: int) -> float:
        pos = state[:2]
        vel = state[2:]
        obs = obstacle_position(self.scenario, step)
        rel = obs - pos
        distance = float(np.linalg.norm(rel))
        clearance = distance - self.safe_radius
        if distance < 1e-9:
            return 0.02

        rel_velocity = self.scenario.obstacle.velocity - vel
        closing_speed = -float(np.dot(rel_velocity, rel / distance))
        ttc = clearance / max(closing_speed, 1e-6) if closing_speed > 0.0 else np.inf

        if clearance < 0.35 or ttc < 1.0:
            return 0.02
        if clearance < 0.75 or ttc < 2.0:
            return 0.04
        return 0.08

    def _predicted_obstacle_position(self, current_step: int, horizon_offset: int) -> np.ndarray:
        if self.prediction_mode == "true_velocity":
            return obstacle_position(self.scenario, current_step + horizon_offset)

        sensed_step = max(0, current_step - self.sensor_delay_steps)
        sensed_position = obstacle_position(self.scenario, sensed_step)
        if self.prediction_mode == "static":
            return sensed_position
        return sensed_position + horizon_offset * self.scenario.simulation.dt * self.scenario.obstacle.velocity


class CasadiMPCController:
    """CasADi/IPOPT CBF-MPC backend for Block B fixed and adaptive gamma comparisons."""

    def __init__(
        self,
        scenario: Scenario,
        method: str,
        seed: int,
        gamma: float | None = None,
        obstacle_enabled: bool = True,
        prediction_mode: str = "true_velocity",
        sensor_delay_steps: int = 0,
        horizon_steps: int | None = None,
    ) -> None:
        if ca is None:
            raise RuntimeError("CasADi is not installed. Install with `python3 -m pip install casadi`.")
        if method not in {"cbf", "adaptive_cbf"}:
            raise ValueError("CasADi backend currently supports `cbf` and `adaptive_cbf` in Block B.")
        if prediction_mode not in {"true_velocity", "static", "stale_velocity"}:
            raise ValueError(f"Unsupported prediction mode: {prediction_mode}")
        self.scenario = scenario
        self.method = method
        self.seed = seed
        self.gamma = gamma
        self.obstacle_enabled = obstacle_enabled
        self.prediction_mode = prediction_mode
        self.sensor_delay_steps = sensor_delay_steps
        self.horizon_steps = min(int(horizon_steps or scenario.simulation.horizon_steps), 10)
        self._build_solver()

    @property
    def safe_radius(self) -> float:
        return self.scenario.robot.radius + self.scenario.obstacle.radius

    def _build_solver(self) -> None:
        scenario = self.scenario
        n = self.horizon_steps
        dt = scenario.simulation.dt
        self.opti = ca.Opti()
        self.x = self.opti.variable(4, n + 1)
        self.u = self.opti.variable(2, n)
        self.x0 = self.opti.parameter(4)
        self.obs = self.opti.parameter(2, n + 1)
        self.gamma_param = self.opti.parameter()

        target = scenario.robot.target
        self.opti.subject_to(self.x[:, 0] == self.x0)
        objective = 0
        for k in range(n):
            px = self.x[0, k]
            py = self.x[1, k]
            vx = self.x[2, k]
            vy = self.x[3, k]
            ax = self.u[0, k]
            ay = self.u[1, k]
            self.opti.subject_to(self.x[0, k + 1] == px + vx * dt + 0.5 * ax * dt * dt)
            self.opti.subject_to(self.x[1, k + 1] == py + vy * dt + 0.5 * ay * dt * dt)
            self.opti.subject_to(self.x[2, k + 1] == vx + ax * dt)
            self.opti.subject_to(self.x[3, k + 1] == vy + ay * dt)
            self.opti.subject_to(self.opti.bounded(-scenario.robot.max_accel, ax, scenario.robot.max_accel))
            self.opti.subject_to(self.opti.bounded(-scenario.robot.max_accel, ay, scenario.robot.max_accel))
            self.opti.subject_to(self.opti.bounded(-scenario.robot.max_speed, self.x[2, k + 1], scenario.robot.max_speed))
            self.opti.subject_to(self.opti.bounded(-scenario.robot.max_speed, self.x[3, k + 1], scenario.robot.max_speed))

            objective += 1.0 * ((self.x[0, k + 1] - target[0]) ** 2 + (self.x[1, k + 1] - target[1]) ** 2)
            objective += 0.03 * (ax**2 + ay**2)

            if self.obstacle_enabled:
                h_now = self._casadi_h(self.x[0:2, k], self.obs[:, k])
                h_next = self._casadi_h(self.x[0:2, k + 1], self.obs[:, k + 1])
                self.opti.subject_to(h_next >= (1.0 - self.gamma_param) * h_now)
                self.opti.subject_to(h_next >= 0)

        objective += 10.0 * ((self.x[0, n] - target[0]) ** 2 + (self.x[1, n] - target[1]) ** 2)
        self.opti.minimize(objective)
        self.opti.solver(
            "ipopt",
            {
                "print_time": False,
                "ipopt.print_level": 0,
                "ipopt.max_iter": 80,
                "ipopt.sb": "yes",
                "ipopt.acceptable_tol": 1e-5,
            },
        )

    def _casadi_h(self, position, obstacle):
        dx = position[0] - obstacle[0]
        dy = position[1] - obstacle[1]
        return dx * dx + dy * dy - self.safe_radius * self.safe_radius

    def solve(self, state: np.ndarray, step: int) -> ControlResult:
        start = time.perf_counter()
        gamma_used = self._effective_gamma(state, step)
        try:
            obs = np.stack([self._predicted_obstacle_position(step, k) for k in range(self.horizon_steps + 1)], axis=1)
            self.opti.set_value(self.x0, state)
            self.opti.set_value(self.obs, obs)
            self.opti.set_value(self.gamma_param, gamma_used)
            nominal = nominal_pd_control(state, self.scenario)
            self.opti.set_initial(self.u, np.tile(nominal.reshape(2, 1), (1, self.horizon_steps)))
            self.opti.set_initial(self.x, np.tile(state.reshape(4, 1), (1, self.horizon_steps + 1)))
            sol = self.opti.solve()
            control = np.array(sol.value(self.u[:, 0]), dtype=float).reshape(2)
            success = True
            fallback_used = False
            infeasible = False
            status = str(self.opti.return_status())
            violation = 0.0
        except Exception as exc:
            control = nominal_pd_control(state, self.scenario)
            success = False
            fallback_used = True
            try:
                status = str(self.opti.return_status())
            except Exception:
                status = type(exc).__name__
            exc_text = f"{status} {type(exc).__name__} {exc}".lower()
            infeasible = "infeasible" in exc_text or "restoration_failed" in exc_text
            violation = 1.0

        solve_time_ms = (time.perf_counter() - start) * 1000.0
        return ControlResult(
            control=clip_norm(control[None, :], self.scenario.robot.max_accel)[0],
            solve_time_ms=solve_time_ms,
            solver_success=success,
            predicted_violation=violation,
            gamma_used=gamma_used,
            backend="casadi_ipopt",
            infeasible=infeasible,
            fallback_used=fallback_used,
            solver_status=status,
        )

    def _effective_gamma(self, state: np.ndarray, step: int) -> float:
        if self.method == "adaptive_cbf":
            return self._rule_based_gamma(state, step)
        return 0.15 if self.gamma is None else float(self.gamma)

    def _rule_based_gamma(self, state: np.ndarray, step: int) -> float:
        pos = state[:2]
        vel = state[2:]
        obs = obstacle_position(self.scenario, step)
        rel = obs - pos
        distance = float(np.linalg.norm(rel))
        clearance = distance - self.safe_radius
        if distance < 1e-9:
            return 0.02

        rel_velocity = self.scenario.obstacle.velocity - vel
        closing_speed = -float(np.dot(rel_velocity, rel / distance))
        ttc = clearance / max(closing_speed, 1e-6) if closing_speed > 0.0 else np.inf

        if clearance < 0.35 or ttc < 1.0:
            return 0.02
        if clearance < 0.75 or ttc < 2.0:
            return 0.04
        return 0.08

    def _predicted_obstacle_position(self, current_step: int, horizon_offset: int) -> np.ndarray:
        if self.prediction_mode == "true_velocity":
            return obstacle_position(self.scenario, current_step + horizon_offset)

        sensed_step = max(0, current_step - self.sensor_delay_steps)
        sensed_position = obstacle_position(self.scenario, sensed_step)
        if self.prediction_mode == "static":
            return sensed_position
        return sensed_position + horizon_offset * self.scenario.simulation.dt * self.scenario.obstacle.velocity
