"""Data collection module recording time-series simulation statistics."""

from __future__ import annotations

from typing import Generator, List

import simpy

from .models import SimulationConfig, TimeSeriesSample
from .queue_manager import QueueManager
from .traffic_light import TrafficLightController


class DataCollectionModule:
    """Periodically samples queue lengths, signal states, density, and speed."""

    def __init__(
        self,
        env: simpy.Environment,
        config: SimulationConfig,
        queue_manager: QueueManager,
        controller: TrafficLightController,
    ) -> None:
        """Initialize telemetry collector."""
        self.env = env
        self.config = config
        self.queue_manager = queue_manager
        self.controller = controller
        self.samples: List[TimeSeriesSample] = []

    def _compute_density_and_speed(self, total_queued: int) -> tuple[float, float]:
        """Estimate average approach density (veh/km) and speed (km/h) from fundamental relation."""
        avg_queued_per_approach = total_queued / 4.0
        density = avg_queued_per_approach / self.config.road_length_km
        jam_density = self.config.road_capacity / self.config.road_length_km
        congestion_ratio = min(1.0, density / max(jam_density, 1e-6))
        # Greenshields linear speed-density relationship: v = v_f * (1 - k / k_j)
        speed = self.config.free_flow_speed_kmh * (1.0 - congestion_ratio)
        return density, max(0.0, speed)

    def record_sample(self) -> None:
        """Capture a single TimeSeriesSample at the current simulation timestamp."""
        total_q = self.queue_manager.total_queued()
        density, speed = self._compute_density_and_speed(total_q)
        sample = TimeSeriesSample(
            time_s=float(self.env.now),
            queue_lengths=self.queue_manager.all_queue_lengths(),
            signal_states=self.controller.current_states(),
            cumulative_arrivals=self.queue_manager.total_arrivals(),
            cumulative_processed=self.queue_manager.total_processed(),
            total_queue_length=total_q,
            traffic_density_veh_per_km=density,
            average_speed_kmh=speed,
        )
        self.samples.append(sample)

    def run(self) -> Generator[simpy.Event, None, None]:
        """SimPy process recording metrics at fixed sample_interval steps."""
        self.record_sample()
        while True:
            yield self.env.timeout(self.config.sample_interval)
            self.record_sample()
