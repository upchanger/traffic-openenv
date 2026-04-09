from typing import Dict

from openenv.core import EnvClient
from openenv.core.client_types import StepResult
from openenv.core.env_server.types import State

from .models import TrafficSignalAction, TrafficObservation, LaneState

class TrafficSignalEnv(EnvClient[TrafficSignalAction, TrafficObservation, State]):
    
    def _step_payload(self, action: TrafficSignalAction) -> Dict:
        # FIXED: Tell the bot to send lane and duration, not "message"
        return {
            "lane": action.lane,
            "duration": action.duration,
        }

    def _parse_result(self, payload: Dict) -> StepResult[TrafficObservation]:
        obs_data = payload.get("observation", {})
        lanes_data = obs_data.get("lanes", {})
        
        # FIXED: Parse the dictionary back into proper LaneState objects
        parsed_lanes = {}
        for lane_key, lane_val in lanes_data.items():
            parsed_lanes[lane_key] = LaneState(
                vehicles=lane_val.get("vehicles", 0),
                waiting_time=lane_val.get("waiting_time", 0),
                emergency=lane_val.get("emergency", False),
                reward=lane_val.get("reward", 0.0),
                done=lane_val.get("done", False)
            )

        observation = TrafficObservation(lanes=parsed_lanes)

        return StepResult(
            observation=observation,
            reward=payload.get("reward", 0.0),
            done=payload.get("done", False),
        )

    def _parse_state(self, payload: Dict) -> State:
        return State(
            episode_id=payload.get("episode_id"),
            step_count=payload.get("step_count", 0),
        )