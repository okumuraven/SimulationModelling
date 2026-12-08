"""Traffic-light controller supporting fixed-time and adaptive queue-responsive modes."""

from __future__ import annotations

from typing import Dict, Generator

import simpy

from .models import Approach, ControlMode, SignalState, SimulationConfig
from .queue_manager import QueueManager


class TrafficLightController:
    """Controls 2-phase (NS / EW) traffic signal states and phase durations."""

    def __init__(
        self,
        env: simpy.Environment,
        config: SimulationConfig,
        queue_manager: QueueManager,
    ) -> None:
        """Initialize controller with NS green and EW red."""
        self.env = env
        self.config = config
        self.queue_manager = queue_manager
        self.active_phase = "NS"
        self.phase_switches = 0
        self.states: Dict[Approach, SignalState] = {
            Approach.NORTH: SignalState.GREEN,
            Approach.SOUTH: SignalState.GREEN,
            Approach.EAST: SignalState.RED,
            Approach.WEST: SignalState.RED,
        }

    def _set_phase_state(self, phase: str, state: SignalState) -> None:
        for app in Approach:
            if app.phase == phase:
                self.states[app] = state

    def is_green(self, approach: Approach) -> bool:
        """Return True if the specified approach currently has a GREEN signal."""
        return self.states[approach] == SignalState.GREEN

    def current_states(self) -> Dict[Approach, SignalState]:
        """Return a copy of the current signal state for all approaches."""
        return dict(self.states)

    def compute_adaptive_green_target(self, active_phase: str) -> float:
        """Compute target green duration for active_phase from current queue imbalance."""
        other_phase = "EW" if active_phase == "NS" else "NS"
        q_active = self.queue_manager.phase_queue_length(active_phase)
        q_other = self.queue_manager.phase_queue_length(other_phase)

        min_g = self.config.min_green_duration
        max_g = self.config.max_green_duration

        if q_active == 0 and q_other == 0:
            return min_g
        share = q_active / (q_active + q_other)
        return min_g + (max_g - min_g) * share

    def _fixed_green_for_phase(self, phase: str) -> float:
        """Return fixed green duration for a phase, honoring red_duration if asymmetric."""
        if phase == "NS":
            return self.config.green_duration
        # Opposing phase green matches red_duration - yellow_duration when configured larger,
        # otherwise uses green_duration so symmetric setups behave predictably.
        derived_ew = self.config.red_duration - self.config.yellow_duration
        if derived_ew > self.config.green_duration:
            return derived_ew
        return self.config.green_duration

    def run(self) -> Generator[simpy.Event, None, None]:
        """SimPy process cycling phases in either fixed or adaptive control mode."""
        while True:
            active = self.active_phase
            other = "EW" if active == "NS" else "NS"

            self._set_phase_state(active, SignalState.GREEN)
            self._set_phase_state(other, SignalState.RED)

            if self.config.control_mode == ControlMode.FIXED:
                yield self.env.timeout(self._fixed_green_for_phase(active))
            else:
                # Adaptive green: serve at least min_green, then check every 1s whether to
                # extend based on live queue balance or cut short when active queue clears.
                elapsed = 0.0
                min_g = self.config.min_green_duration
                yield self.env.timeout(min_g)
                elapsed += min_g

                while elapsed < self.config.max_green_duration:
                    target = self.compute_adaptive_green_target(active)
                    q_active = self.queue_manager.phase_queue_length(active)
                    q_other = self.queue_manager.phase_queue_length(other)

                    # Switch early once active approach clears and opposing traffic is waiting.
                    if q_active == 0 and q_other > 0:
                        break
                    if elapsed >= target:
                        break
                    step = min(1.0, self.config.max_green_duration - elapsed)
                    yield self.env.timeout(step)
                    elapsed += step

            if self.config.yellow_duration > 0:
                self._set_phase_state(active, SignalState.YELLOW)
                yield self.env.timeout(self.config.yellow_duration)

            self._set_phase_state(active, SignalState.RED)
            self.active_phase = other
            self.phase_switches += 1
