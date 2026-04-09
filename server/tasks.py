# server/tasks.py

from typing import Dict

# FIX: Was `from models import LaneState` (bare import) — breaks when server/ is
# imported as a package (e.g. `from server.tasks import easy_task`).
# Use relative import with fallback for direct-run compatibility.
try:
    from ..models import LaneState
except ImportError:
    from models import LaneState  # fallback for direct execution

def easy_task() -> Dict[str, LaneState]:
    return {
        "A": LaneState(vehicles=5, waiting_time=0, emergency=False),
        "B": LaneState(vehicles=3, waiting_time=0, emergency=False),
        "C": LaneState(vehicles=0, waiting_time=0, emergency=False),
        "D": LaneState(vehicles=4, waiting_time=0, emergency=False),
    }

def medium_task() -> Dict[str, LaneState]:
    return {
        "A": LaneState(vehicles=8, waiting_time=0, emergency=False),
        "B": LaneState(vehicles=6, waiting_time=0, emergency=True),
        "C": LaneState(vehicles=2, waiting_time=0, emergency=False),
        "D": LaneState(vehicles=5, waiting_time=0, emergency=False),
    }

def hard_task() -> Dict[str, LaneState]:
    return {
        "A": LaneState(vehicles=12, waiting_time=0, emergency=False),
        "B": LaneState(vehicles=10, waiting_time=0, emergency=True),
        "C": LaneState(vehicles=8, waiting_time=0, emergency=False),
        "D": LaneState(vehicles=9, waiting_time=0, emergency=True),
    }

TASKS = [
    {"id": "easy",   "name": "Easy Traffic Control",   "grader": "server.graders:easy_grader"},
    {"id": "medium", "name": "Medium Traffic Control", "grader": "server.graders:medium_grader"},
    {"id": "hard",   "name": "Hard Traffic Control",   "grader": "server.graders:hard_grader"},
]