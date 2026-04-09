# server/traffic_signal_environment.py

from uuid import uuid4
from typing import Dict
import random
import os

# Protect against the bot not having dotenv installed
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from openenv.core.env_server.interfaces import Environment
from openenv.core.env_server.types import State

try:
    from ..models import TrafficSignalAction, TrafficObservation, LaneState
except ImportError:
    from models import TrafficSignalAction, TrafficObservation, LaneState

# FIX: Added the dot (.) so it safely imports tasks.py from the exact same server/ folder
from .tasks import easy_task, medium_task, hard_task
class TrafficSignalEnvironment(Environment):

    SUPPORTS_CONCURRENT_SESSIONS: bool = True

    def __init__(self):
        self._state = State(episode_id=str(uuid4()), step_count=0)
        self.lanes: Dict[str, LaneState] = {}
        self.max_steps = 20
        self.current_task = os.getenv("TASK", "easy")

    def reset(self, params: Dict = None) -> TrafficObservation:
        self._state = State(episode_id=str(uuid4()), step_count=0)
        random.seed(42)

        if params and "task_level" in params:
            self.current_task = params["task_level"]
        else:
            self.current_task = os.getenv("TASK", "easy")

        if self.current_task == "easy":
            self.lanes = easy_task()
        elif self.current_task == "medium":
            self.lanes = medium_task()
        else:
            self.lanes = hard_task()

        return TrafficObservation(lanes=self.lanes)

    def step(self, action: TrafficSignalAction) -> TrafficObservation:

        if not self.lanes:
            self.reset()

        self._state.step_count += 1

        chosen_lane = action.lane
        duration = action.duration

        vehicles_cleared = duration // 10
        reward = 0.0

        # ----------------  EVALUATE EMERGENCY RESPONSE ---------------- #
        emergency_lanes = [l for l, d in self.lanes.items() if d.emergency]

        if emergency_lanes:
            if chosen_lane in emergency_lanes:
                reward += 3.0
            else:
                reward -= 5.0

        vehicles_before = self.lanes[chosen_lane].vehicles

        # ----------------  STRONG EMPTY LANE PENALTY ---------------- #
        non_empty_exists = any(d.vehicles > 0 for d in self.lanes.values())

        if vehicles_before == 0 and non_empty_exists:
            reward -= 2.0

        # ----------------  TIMER INTELLIGENCE ---------------- #
        if vehicles_before == 0:
            level = "empty"
        elif vehicles_before <= 3:
            level = "low"
        elif vehicles_before <= 7:
            level = "medium"
        else:
            level = "high"

        if level == "low" and duration == 30:
            reward += 0.3
        elif level == "medium" and duration == 60:
            reward += 0.3
        elif level == "high" and duration == 120:
            reward += 0.3
        elif level != "empty":
            reward -= 0.5

        # ----------------  UPDATE LANES ---------------- #
        for lane, data in self.lanes.items():
            if lane == chosen_lane:
                cleared = min(data.vehicles, vehicles_cleared)
                data.vehicles -= cleared
                data.waiting_time = 0

                reward += cleared * 0.3

                if data.emergency and cleared > 0:
                    data.emergency = False
            else:
                data.waiting_time += duration

        # ----------------  NEW VEHICLE ARRIVAL & EMERGENCIES ---------------- #
        # FIX: Use self.current_task instead of re-reading os.getenv("TASK")
        # Previously the env var was read here but reset() may have been called
        # with params overriding the task level — this caused the wrong difficulty
        # logic to run in step() even after a params-based reset.
        task_level = self.current_task

        active_emergencies = sum(1 for d in self.lanes.values() if d.emergency)

        for lane, data in self.lanes.items():
            incoming = random.randint(0, 2)
            data.vehicles += incoming

            if incoming > 0 and not data.emergency:
                spawn_emergency = False
                if task_level == "medium" and active_emergencies == 0:
                    if random.random() < 0.10:
                        spawn_emergency = True
                elif task_level == "hard":
                    if random.random() < 0.10:
                        spawn_emergency = True
                if spawn_emergency:
                    data.emergency = True
                    active_emergencies += 1

        # ----------------  FAIRNESS ---------------- #
        WAIT_THRESHOLD = 120

        for lane, data in self.lanes.items():
            if data.waiting_time > WAIT_THRESHOLD:
                reward -= 0.5

        # bonus for serving active lane
        if vehicles_before > 0:
            reward += 0.3

        # ---------------- TIME PENALTY ---------------- #
        reward -= 0.1

        done = self._state.step_count >= self.max_steps

        # ---------------- NORMALIZE REWARD  ---------------- #
        MIN_POSSIBLE = -10.0
        MAX_POSSIBLE = 10.0

        normalized_reward = (reward - MIN_POSSIBLE) / (MAX_POSSIBLE - MIN_POSSIBLE)
        final_reward = max(0.0, min(1.0, normalized_reward))

        self.lanes[chosen_lane].reward = float(final_reward)
        self.lanes[chosen_lane].done = bool(done)

        return TrafficObservation(lanes=self.lanes)

    @property
    def state(self) -> State:
        return self._state