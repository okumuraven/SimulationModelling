"""Core data structures, enumerations, and configuration models for traffic simulation."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List


class Approach(str, Enum):
    """Cardinal road approaches entering the 4-way intersection."""

    NORTH = "North"
    SOUTH = "South"
    EAST = "East"
    WEST = "West"

    @property
    def phase(self) -> str:
        """Return the signal phase ('NS' or 'EW') for this approach."""
        return "NS" if self in (Approach.NORTH, Approach.SOUTH) else "EW"


class SignalState(str, Enum):
    """Traffic signal states."""

    GREEN = "GREEN"
    YELLOW = "YELLOW"
    RED = "RED"


class ControlMode(str, Enum):
    """Traffic signal control strategy."""

    FIXED = "fixed"
    ADAPTIVE = "adaptive"


@dataclass
class SimulationConfig:
    """Configuration parameters for a traffic intersection simulation run."""

    arrival_rate: float = 10.0  # vehicles per minute per approach (default)
    approach_arrival_rates: Dict[Approach, float] = field(default_factory=dict)
    num_lanes: int = 2
    green_duration: float = 30.0  # seconds
    yellow_duration: float = 3.0  # seconds
    red_duration: float = 33.0  # seconds (base opposing red / cycle reference)
    simulation_time: float = 600.0  # total simulation period in seconds
    road_capacity: int = 60  # max vehicles supported per approach
    road_length_km: float = 0.5  # modeled approach length in km for density/speed
    free_flow_speed_kmh: float = 50.0  # speed when density is near zero
    saturation_headway_s: float = 2.0  # seconds per vehicle per lane during green
    control_mode: ControlMode = ControlMode.FIXED
    min_green_duration: float = 10.0  # minimum green time in adaptive mode
    max_green_duration: float = 60.0  # maximum green time in adaptive mode
    sample_interval: float = 1.0  # seconds between telemetry samples
    seed: int = 42
    scenario_name: str = "Custom Scenario"

    def get_arrival_rate(self, approach: Approach) -> float:
        """Return arrival rate (veh/min) for a specific approach."""
        return self.approach_arrival_rates.get(approach, self.arrival_rate)

    def validate(self) -> None:
        """Validate configuration parameters, raising ValueError on invalid inputs."""
        if self.arrival_rate < 0:
            raise ValueError("arrival_rate must be non-negative")
        for app, rate in self.approach_arrival_rates.items():
            if rate < 0:
                raise ValueError(f"arrival rate for {app.value} must be non-negative")
        if self.num_lanes < 1:
            raise ValueError("num_lanes must be at least 1")
        if self.green_duration <= 0 or self.yellow_duration < 0 or self.red_duration <= 0:
            raise ValueError("signal durations must be positive (yellow >= 0)")
        if self.simulation_time <= 0:
            raise ValueError("simulation_time must be positive")
        if self.road_capacity < 1:
            raise ValueError("road_capacity must be at least 1")
        if self.road_length_km <= 0:
            raise ValueError("road_length_km must be positive")
        if self.min_green_duration <= 0 or self.max_green_duration < self.min_green_duration:
            raise ValueError("adaptive green bounds must satisfy 0 < min_green <= max_green")


@dataclass
class Vehicle:
    """Represents a single simulated vehicle entering an approach."""

    vehicle_id: int
    approach: Approach
    arrival_time: float
    departure_time: float | None = None

    @property
    def waiting_time(self) -> float:
        """Return waiting time in seconds once departed (or 0.0 if still queued)."""
        if self.departure_time is None:
            return 0.0
        return max(0.0, self.departure_time - self.arrival_time)


@dataclass
class TimeSeriesSample:
    """Snapshot of intersection state recorded at a simulation timestamp."""

    time_s: float
    queue_lengths: Dict[Approach, int]
    signal_states: Dict[Approach, SignalState]
    cumulative_arrivals: int
    cumulative_processed: int
    total_queue_length: int
    traffic_density_veh_per_km: float
    average_speed_kmh: float


@dataclass
class ApproachMetrics:
    """Aggregated performance metrics for a single intersection approach."""

    approach: Approach
    arrivals: int
    processed: int
    blocked: int
    average_waiting_time_s: float
    average_queue_length: float
    max_queue_length: int
    throughput_veh_per_min: float
    average_density_veh_per_km: float


@dataclass
class SimulationMetrics:
    """Aggregated system-wide performance metrics for a simulation run."""

    scenario_name: str
    control_mode: ControlMode
    simulation_time_s: float
    total_arrivals: int
    total_processed: int
    total_blocked: int
    average_waiting_time_s: float
    max_waiting_time_s: float
    average_queue_length: float
    max_queue_length: int
    throughput_veh_per_min: float
    average_density_veh_per_km: float
    average_speed_kmh: float
    congestion_level: str
    approach_metrics: Dict[Approach, ApproachMetrics]
    phase_switches: int


@dataclass
class SimulationResult:
    """Complete output from a simulation run including config, time series, and metrics."""

    config: SimulationConfig
    samples: List[TimeSeriesSample]
    departed_vehicles: List[Vehicle]
    remaining_vehicles: List[Vehicle]
    metrics: SimulationMetrics
