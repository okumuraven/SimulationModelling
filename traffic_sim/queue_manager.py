"""Queue manager maintaining vehicle queues and capacity limits per approach."""

from __future__ import annotations

from collections import deque
from typing import Deque, Dict, List

from .models import Approach, Vehicle


class QueueManager:
    """Maintains FIFO vehicle queues for North, South, East, and West approaches."""

    def __init__(self, road_capacity: int) -> None:
        """Initialize empty queues with the given per-approach road capacity."""
        self.road_capacity = road_capacity
        self.queues: Dict[Approach, Deque[Vehicle]] = {app: deque() for app in Approach}
        self.arrivals_count: Dict[Approach, int] = {app: 0 for app in Approach}
        self.blocked_count: Dict[Approach, int] = {app: 0 for app in Approach}
        self.departed_by_approach: Dict[Approach, List[Vehicle]] = {
            app: [] for app in Approach
        }

    def enqueue(self, vehicle: Vehicle) -> bool:
        """Add an arriving vehicle to its approach queue if below road capacity."""
        app = vehicle.approach
        self.arrivals_count[app] += 1
        if len(self.queues[app]) >= self.road_capacity:
            self.blocked_count[app] += 1
            return False
        self.queues[app].append(vehicle)
        return True

    def dequeue(self, approach: Approach, departure_time: float) -> Vehicle | None:
        """Remove and timestamp the head vehicle from an approach queue."""
        q = self.queues[approach]
        if not q:
            return None
        vehicle = q.popleft()
        vehicle.departure_time = departure_time
        self.departed_by_approach[approach].append(vehicle)
        return vehicle

    def queue_length(self, approach: Approach) -> int:
        """Return current number of waiting vehicles on an approach."""
        return len(self.queues[approach])

    def phase_queue_length(self, phase: str) -> int:
        """Return combined waiting vehicles for a signal phase ('NS' or 'EW')."""
        return sum(
            len(self.queues[app]) for app in Approach if app.phase == phase
        )

    def all_queue_lengths(self) -> Dict[Approach, int]:
        """Return a snapshot mapping each approach to its current queue length."""
        return {app: len(self.queues[app]) for app in Approach}

    def total_queued(self) -> int:
        """Return total vehicles currently waiting across all approaches."""
        return sum(len(q) for q in self.queues.values())

    def total_arrivals(self) -> int:
        """Return total vehicles that attempted to enter the intersection."""
        return sum(self.arrivals_count.values())

    def total_processed(self) -> int:
        """Return total vehicles that successfully passed through the intersection."""
        return sum(len(v) for v in self.departed_by_approach.values())

    def total_blocked(self) -> int:
        """Return total vehicles rejected because an approach reached road capacity."""
        return sum(self.blocked_count.values())

    def all_departed(self) -> List[Vehicle]:
        """Return all departed vehicles across all approaches."""
        vehicles: List[Vehicle] = []
        for app in Approach:
            vehicles.extend(self.departed_by_approach[app])
        return vehicles

    def all_remaining(self) -> List[Vehicle]:
        """Return all vehicles still waiting in queues at simulation end."""
        vehicles: List[Vehicle] = []
        for app in Approach:
            vehicles.extend(self.queues[app])
        return vehicles
