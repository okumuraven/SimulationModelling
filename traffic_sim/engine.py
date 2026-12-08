"""Discrete-event SimPy simulation engine coordinating intersection modules."""

from __future__ import annotations

import random
from typing import Generator

import simpy

from .analysis import AnalysisModule
from .data_collector import DataCollectionModule
from .models import Approach, SimulationConfig, SimulationResult
from .queue_manager import QueueManager
from .traffic_light import TrafficLightController
from .vehicle_generator import VehicleGenerator


class SimulationEngine:
    """Executes discrete-event intersection simulation using SimPy."""

    def __init__(self, config: SimulationConfig) -> None:
        """Validate configuration and store parameters for execution."""
        config.validate()
        self.config = config

    def _run_departure_process(
        self,
        env: simpy.Environment,
        approach: Approach,
        queue_manager: QueueManager,
        controller: TrafficLightController,
    ) -> Generator[simpy.Event, None, None]:
        """Discharge vehicles from an approach queue when its signal is GREEN."""
        # Effective headway scales inversely with number of lanes.
        headway = self.config.saturation_headway_s / self.config.num_lanes
        while True:
            if controller.is_green(approach) and queue_manager.queue_length(approach) > 0:
                yield env.timeout(headway)
                # Re-check green after headway elapses so vehicles do not cross on red.
                if controller.is_green(approach):
                    queue_manager.dequeue(approach, float(env.now))
            else:
                yield env.timeout(0.5)

    def run(self) -> SimulationResult:
        """Run the full simulation and return time-series data and computed metrics."""
        env = simpy.Environment()
        rng = random.Random(self.config.seed)

        queue_manager = QueueManager(road_capacity=self.config.road_capacity)
        controller = TrafficLightController(env, self.config, queue_manager)
        collector = DataCollectionModule(env, self.config, queue_manager, controller)
        generator = VehicleGenerator(env, rng, on_arrival=queue_manager.enqueue)

        for approach in Approach:
            rate = self.config.get_arrival_rate(approach)
            env.process(generator.run_approach(approach, rate))
            env.process(
                self._run_departure_process(env, approach, queue_manager, controller)
            )

        env.process(controller.run())
        env.process(collector.run())

        env.run(until=self.config.simulation_time)

        metrics = AnalysisModule.compute_metrics(
            config=self.config,
            samples=collector.samples,
            queue_manager=queue_manager,
            phase_switches=controller.phase_switches,
        )

        return SimulationResult(
            config=self.config,
            samples=collector.samples,
            departed_vehicles=queue_manager.all_departed(),
            remaining_vehicles=queue_manager.all_remaining(),
            metrics=metrics,
        )
