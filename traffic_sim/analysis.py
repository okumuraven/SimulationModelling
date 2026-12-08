"""Analysis module computing performance indicators from simulation outputs."""

from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd

from .models import (
    Approach,
    ApproachMetrics,
    SimulationConfig,
    SimulationMetrics,
    TimeSeriesSample,
    Vehicle,
)
from .queue_manager import QueueManager


def classify_congestion(avg_wait_s: float, avg_queue: float, capacity: int) -> str:
    """Classify intersection congestion level from waiting time and queue utilization."""
    utilization = avg_queue / max(capacity, 1)
    if avg_wait_s < 15.0 and utilization < 0.15:
        return "Low"
    if avg_wait_s < 35.0 and utilization < 0.35:
        return "Moderate"
    if avg_wait_s < 75.0 and utilization < 0.65:
        return "High"
    return "Severe"


class AnalysisModule:
    """Calculates system-wide and per-approach traffic performance metrics."""

    @staticmethod
    def compute_metrics(
        config: SimulationConfig,
        samples: List[TimeSeriesSample],
        queue_manager: QueueManager,
        phase_switches: int,
    ) -> SimulationMetrics:
        """Aggregate collected samples and vehicle records into SimulationMetrics."""
        departed = queue_manager.all_departed()
        remaining = queue_manager.all_remaining()

        # Include current accrued waiting time of vehicles still queued at simulation end
        # so severe congestion isn't masked by unserved vehicles.
        end_time = config.simulation_time
        all_waits = [v.waiting_time for v in departed] + [
            max(0.0, end_time - v.arrival_time) for v in remaining
        ]

        avg_wait = float(np.mean(all_waits)) if all_waits else 0.0
        max_wait = float(np.max(all_waits)) if all_waits else 0.0

        total_queues = [s.total_queue_length for s in samples]
        densities = [s.traffic_density_veh_per_km for s in samples]
        speeds = [s.average_speed_kmh for s in samples]

        avg_total_queue = float(np.mean(total_queues)) if total_queues else 0.0
        max_total_queue = int(np.max(total_queues)) if total_queues else 0
        avg_density = float(np.mean(densities)) if densities else 0.0
        avg_speed = float(np.mean(speeds)) if speeds else config.free_flow_speed_kmh

        sim_minutes = config.simulation_time / 60.0
        total_processed = queue_manager.total_processed()
        throughput_per_min = total_processed / sim_minutes if sim_minutes > 0 else 0.0

        approach_metrics: Dict[Approach, ApproachMetrics] = {}
        for app in Approach:
            app_departed = queue_manager.departed_by_approach[app]
            app_remaining = list(queue_manager.queues[app])
            app_waits = [v.waiting_time for v in app_departed] + [
                max(0.0, end_time - v.arrival_time) for v in app_remaining
            ]
            app_q_series = [s.queue_lengths[app] for s in samples]
            app_avg_q = float(np.mean(app_q_series)) if app_q_series else 0.0
            app_max_q = int(np.max(app_q_series)) if app_q_series else 0
            app_processed = len(app_departed)

            approach_metrics[app] = ApproachMetrics(
                approach=app,
                arrivals=queue_manager.arrivals_count[app],
                processed=app_processed,
                blocked=queue_manager.blocked_count[app],
                average_waiting_time_s=float(np.mean(app_waits)) if app_waits else 0.0,
                average_queue_length=app_avg_q,
                max_queue_length=app_max_q,
                throughput_veh_per_min=(
                    app_processed / sim_minutes if sim_minutes > 0 else 0.0
                ),
                average_density_veh_per_km=app_avg_q / config.road_length_km,
            )

        congestion = classify_congestion(
            avg_wait,
            avg_total_queue / 4.0,
            config.road_capacity,
        )

        return SimulationMetrics(
            scenario_name=config.scenario_name,
            control_mode=config.control_mode,
            simulation_time_s=config.simulation_time,
            total_arrivals=queue_manager.total_arrivals(),
            total_processed=total_processed,
            total_blocked=queue_manager.total_blocked(),
            average_waiting_time_s=avg_wait,
            max_waiting_time_s=max_wait,
            average_queue_length=avg_total_queue,
            max_queue_length=max_total_queue,
            throughput_veh_per_min=throughput_per_min,
            average_density_veh_per_km=avg_density,
            average_speed_kmh=avg_speed,
            congestion_level=congestion,
            approach_metrics=approach_metrics,
            phase_switches=phase_switches,
        )

    @staticmethod
    def samples_to_dataframe(samples: List[TimeSeriesSample]) -> pd.DataFrame:
        """Convert collected time-series samples to a Pandas DataFrame."""
        rows = []
        for s in samples:
            rows.append(
                {
                    "time_s": s.time_s,
                    "north_queue": s.queue_lengths[Approach.NORTH],
                    "south_queue": s.queue_lengths[Approach.SOUTH],
                    "east_queue": s.queue_lengths[Approach.EAST],
                    "west_queue": s.queue_lengths[Approach.WEST],
                    "total_queue_length": s.total_queue_length,
                    "cumulative_arrivals": s.cumulative_arrivals,
                    "cumulative_processed": s.cumulative_processed,
                    "traffic_density_veh_per_km": s.traffic_density_veh_per_km,
                    "average_speed_kmh": s.average_speed_kmh,
                    "ns_signal": s.signal_states[Approach.NORTH].value,
                    "ew_signal": s.signal_states[Approach.EAST].value,
                }
            )
        return pd.DataFrame(rows)
