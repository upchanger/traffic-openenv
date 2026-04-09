from openenv.core.env_server.types import Action, Observation
from pydantic import Field
from typing import Dict, Literal

# Allowed lane names
Lane = Literal["A", "B", "C", "D"]

# Allowed durations
Duration = Literal[30, 60, 120]

class LaneState(Observation):
    vehicles: int = Field(..., ge=0)
    waiting_time: int = Field(..., ge=0)
    emergency: bool
    reward: float = 0.0
    done: bool = False

class TrafficObservation(Observation):
    lanes: Dict[Lane, LaneState]

class TrafficSignalAction(Action):
    lane: Lane
    duration: Duration