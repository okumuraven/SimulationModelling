"""Automated system tests corresponding to Chapter 5 Table 5.1."""

from __future__ import annotations

from pathlib import Path

import pytest

from traffic_sim import (
    Approach,
    ControlMode,
    SignalState,
    SimulationConfig,
    SimulationEngine,
    VisualizationModule,
    run_all_scenarios,
    run_volume_sweep,
)
from traffic_sim.models import Vehicle
from traffic_sim.queue_manager import QueueManager


def test_vehicle_generation_matches_arrival_rate() -> None:
    """Test 1: Vehicles are generated proportionally to configured arrival rates."""
    low_cfg = SimulationConfig(arrival_rate=4.0, simulation_time=600.0, seed=10)
    high_cfg = SimulationConfig(arrival_rate=18.0, simulation_time=600.0, seed=10)

    low_res = SimulationEngine(low_cfg).run()
    high_res = SimulationEngine(high_cfg).run()

    assert low_res.metrics.total_arrivals > 0
    assert high_res.metrics.total_arrivals > low_res.metrics.total_arrivals * 2


def test_red_light_builds_queue_and_blocks_departures() -> None:
    """Test 2: Vehicles join the queue when their signal is RED and do not depart."""
    # East/West start RED while NS has a very long green (60s).
    cfg = SimulationConfig(
        approach_arrival_rates={
            Approach.NORTH: 0.0,
            Approach.SOUTH: 0.0,
            Approach.EAST: 20.0,
            Approach.WEST: 20.0,
        },
        green_duration=60.0,
        yellow_duration=3.0,
        red_duration=63.0,
        simulation_time=50.0,
        control_mode=ControlMode.FIXED,
        seed=42,
    )
    res = SimulationEngine(cfg).run()

    assert res.metrics.total_arrivals > 0
    assert res.metrics.total_processed == 0
    assert len(res.remaining_vehicles) == res.metrics.total_arrivals


def test_green_light_discharges_queued_vehicles() -> None:
    """Test 3: Vehicles leave the queue during GREEN light."""
    cfg = SimulationConfig(
        approach_arrival_rates={
            Approach.NORTH: 20.0,
            Approach.SOUTH: 20.0,
            Approach.EAST: 0.0,
            Approach.WEST: 0.0,
        },
        green_duration=30.0,
        yellow_duration=3.0,
        red_duration=33.0,
        simulation_time=30.0,
        control_mode=ControlMode.FIXED,
        seed=42,
    )
    res = SimulationEngine(cfg).run()

    assert res.metrics.total_arrivals > 0
    assert res.metrics.total_processed > 0


def test_queue_calculation_and_capacity_limit() -> None:
    """Test 4: QueueManager tracks waiting count accurately and enforces road_capacity."""
    qm = QueueManager(road_capacity=2)
    v1 = Vehicle(1, Approach.NORTH, 1.0)
    v2 = Vehicle(2, Approach.NORTH, 2.0)
    v3 = Vehicle(3, Approach.NORTH, 3.0)

    assert qm.enqueue(v1) is True
    assert qm.enqueue(v2) is True
    assert qm.enqueue(v3) is False  # capacity reached
    assert qm.queue_length(Approach.NORTH) == 2
    assert qm.blocked_count[Approach.NORTH] == 1

    departed = qm.dequeue(Approach.NORTH, 10.0)
    assert departed is v1
    assert departed.waiting_time == pytest.approx(9.0)
    assert qm.queue_length(Approach.NORTH) == 1


def test_timer_transitions_signal_states_on_schedule() -> None:
    """Test 5: Fixed timer cycles GREEN -> YELLOW -> RED according to configured durations."""
    cfg = SimulationConfig(
        arrival_rate=0.0,
        green_duration=10.0,
        yellow_duration=2.0,
        red_duration=12.0,
        simulation_time=26.0,
        control_mode=ControlMode.FIXED,
        sample_interval=1.0,
    )
    res = SimulationEngine(cfg).run()

    ns_at_5 = res.samples[5].signal_states[Approach.NORTH]
    ns_at_11 = res.samples[11].signal_states[Approach.NORTH]
    ns_at_15 = res.samples[15].signal_states[Approach.NORTH]
    ew_at_15 = res.samples[15].signal_states[Approach.EAST]

    assert ns_at_5 == SignalState.GREEN
    assert ns_at_11 == SignalState.YELLOW
    assert ns_at_15 == SignalState.RED
    assert ew_at_15 == SignalState.GREEN


def test_adaptive_control_reduces_asymmetric_congestion() -> None:
    """Test 6: Adaptive control reduces waiting time and max queue under asymmetric load."""
    scenarios = run_all_scenarios(simulation_time=600.0)
    fixed_asym = scenarios[3]
    adaptive_asym = scenarios[4]

    assert fixed_asym.metrics.control_mode == ControlMode.FIXED
    assert adaptive_asym.metrics.control_mode == ControlMode.ADAPTIVE
    assert adaptive_asym.metrics.average_waiting_time_s < fixed_asym.metrics.average_waiting_time_s
    assert adaptive_asym.metrics.max_queue_length < fixed_asym.metrics.max_queue_length
    assert adaptive_asym.metrics.total_processed >= fixed_asym.metrics.total_processed


def test_data_collection_records_full_time_series() -> None:
    """Test 7: DataCollectionModule records telemetry at every interval with valid bounds."""
    cfg = SimulationConfig(arrival_rate=10.0, simulation_time=120.0, sample_interval=2.0)
    res = SimulationEngine(cfg).run()

    assert len(res.samples) == 60
    assert res.samples[0].time_s == 0.0
    assert res.samples[-1].time_s == pytest.approx(118.0)
    for sample in res.samples:
        assert sample.traffic_density_veh_per_km >= 0.0
        assert 0.0 <= sample.average_speed_kmh <= cfg.free_flow_speed_kmh


def test_graph_generation_saves_all_charts(tmp_path: Path) -> None:
    """Test 8: VisualizationModule generates and saves all expected PNG charts."""
    scenario_results = run_all_scenarios(simulation_time=300.0)
    sweep_results = run_volume_sweep(
        rates_per_approach=[4.0, 10.0, 16.0], simulation_time=300.0
    )
    paths = VisualizationModule.save_all_report_charts(
        scenario_results, sweep_results, tmp_path
    )

    assert len(paths) == 6
    for path in paths.values():
        assert path.exists()
        assert path.stat().st_size > 1024


def test_invalid_configuration_raises_value_error() -> None:
    """Ensure negative or invalid inputs are rejected cleanly."""
    with pytest.raises(ValueError):
        SimulationEngine(SimulationConfig(arrival_rate=-1.0))
    with pytest.raises(ValueError):
        SimulationEngine(SimulationConfig(num_lanes=0))
    with pytest.raises(ValueError):
        SimulationEngine(SimulationConfig(simulation_time=0.0))
