"""Vehicle arrival generator using a Poisson process per approach."""

from __future__ import annotations

import random
from typing import Callable, Generator

import simpy

from .models import Approach, Vehicle


class VehicleGenerator:
    """Generates arriving vehicles according to configured per-approach arrival rates."""

    def __init__(
        self,
        env: simpy.Environment,
        rng: random.Random,
        on_arrival: Callable[[Vehicle], None],
    ) -> None:
        """Initialize generator with SimPy environment, seeded RNG, and arrival callback."""
        self.env = env
        self.rng = rng
        self.on_arrival = on_arrival
        self._next_vehicle_id = 1

    def run_approach(
        self,
        approach: Approach,
        arrival_rate_per_min: float,
    ) -> Generator[simpy.Event, None, None]:
        """SimPy process generating vehicles for one approach with exponential inter-arrivals."""
        if arrival_rate_per_min <= 0:
            return

        rate_per_sec = arrival_rate_per_min / 60.0
        while True:
            inter_arrival = self.rng.expovariate(rate_per_sec)
            yield self.env.timeout(inter_arrival)
            vehicle = Vehicle(
                vehicle_id=self._next_vehicle_id,
                approach=approach,
                arrival_time=float(self.env.now),
            )
            self._next_vehicle_id += 1
            self.on_arrival(vehicle)
