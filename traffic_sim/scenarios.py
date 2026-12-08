"""Predefined simulation scenarios and parametric sweep experiments."""

from __future__ import annotations

from dataclasses import replace
from typing import Dict, List

from .engine import SimulationEngine
from .models import Approach, ControlMode, SimulationConfig, SimulationResult


def build_default_scenarios(simulation_time: float = 600.0) -> Dict[str, SimulationConfig]:
    """Return the five predefined scenarios defined in Chapter 3 Section 3.6."""
    return {
        "Scenario 1: Low Traffic": SimulationConfig(
            scenario_name="Scenario 1: Low Traffic",
            arrival_rate=4.0,
            num_lanes=2,
            green_duration=30.0,
            yellow_duration=3.0,
            red_duration=33.0,
            simulation_time=simulation_time,
            road_capacity=60,
            control_mode=ControlMode.FIXED,
            seed=42,
        ),
        "Scenario 2: Medium Traffic": SimulationConfig(
            scenario_name="Scenario 2: Medium Traffic",
            arrival_rate=10.0,
            num_lanes=2,
            green_duration=30.0,
            yellow_duration=3.0,
            red_duration=33.0,
            simulation_time=simulation_time,
            road_capacity=60,
            control_mode=ControlMode.FIXED,
            seed=42,
        ),
        "Scenario 3: High Traffic": SimulationConfig(
            scenario_name="Scenario 3: High Traffic",
            arrival_rate=18.0,
            num_lanes=2,
            green_duration=30.0,
            yellow_duration=3.0,
            red_duration=33.0,
            simulation_time=simulation_time,
            road_capacity=60,
            control_mode=ControlMode.FIXED,
            seed=42,
        ),
        "Scenario 4: Fixed Traffic Lights": SimulationConfig(
            scenario_name="Scenario 4: Fixed Traffic Lights",
            arrival_rate=10.0,
            approach_arrival_rates={
                Approach.NORTH: 22.0,
                Approach.SOUTH: 20.0,
                Approach.EAST: 4.0,
                Approach.WEST: 4.0,
            },
            num_lanes=2,
            green_duration=30.0,
            yellow_duration=3.0,
            red_duration=33.0,
            simulation_time=simulation_time,
            road_capacity=60,
            control_mode=ControlMode.FIXED,
            seed=42,
        ),
        "Scenario 5: Adaptive Traffic Lights": SimulationConfig(
            scenario_name="Scenario 5: Adaptive Traffic Lights",
            arrival_rate=10.0,
            approach_arrival_rates={
                Approach.NORTH: 22.0,
                Approach.SOUTH: 20.0,
                Approach.EAST: 4.0,
                Approach.WEST: 4.0,
            },
            num_lanes=2,
            green_duration=30.0,
            yellow_duration=3.0,
            red_duration=33.0,
            simulation_time=simulation_time,
            road_capacity=60,
            control_mode=ControlMode.ADAPTIVE,
            min_green_duration=10.0,
            max_green_duration=60.0,
            seed=42,
        ),
    }


def run_all_scenarios(simulation_time: float = 600.0) -> List[SimulationResult]:
    """Execute all five predefined scenarios and return their results."""
    scenarios = build_default_scenarios(simulation_time=simulation_time)
    return [SimulationEngine(cfg).run() for cfg in scenarios.values()]


def run_volume_sweep(
    rates_per_approach: List[float] | None = None,
    simulation_time: float = 600.0,
) -> Dict[ControlMode, List[tuple[float, SimulationResult]]]:
    """Sweep arrival rates for both Fixed and Adaptive modes to study volume effects."""
    if rates_per_approach is None:
        rates_per_approach = [4.0, 8.0, 12.0, 16.0, 20.0, 24.0]

    results: Dict[ControlMode, List[tuple[float, SimulationResult]]] = {
        ControlMode.FIXED: [],
        ControlMode.ADAPTIVE: [],
    }
    base = SimulationConfig(
        num_lanes=2,
        green_duration=30.0,
        yellow_duration=3.0,
        red_duration=33.0,
        simulation_time=simulation_time,
        road_capacity=60,
        min_green_duration=10.0,
        max_green_duration=60.0,
        seed=42,
    )

    for rate in rates_per_approach:
        for mode in (ControlMode.FIXED, ControlMode.ADAPTIVE):
            cfg = replace(
                base,
                arrival_rate=rate,
                control_mode=mode,
                scenario_name=f"Volume {rate:.0f} ({mode.value})",
            )
            res = SimulationEngine(cfg).run()
            results[mode].append((rate, res))
    return results
