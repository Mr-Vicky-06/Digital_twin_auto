from dataclasses import dataclass

@dataclass
class VehicleState:
    x: float
    y: float
    velocity: float
    lane_offset: float
    heading: float
    collision: bool
