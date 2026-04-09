# server/app.py
try:
    from openenv.core.env_server.http_server import create_app
except Exception as e:
    raise ImportError(
        "openenv is required for the web interface. Install dependencies with '\n    uv sync\n'"
    ) from e

# Safe imports that work in Docker and on the Platform
try:
    from ..models import TrafficSignalAction, TrafficObservation
except ImportError:
    from models import TrafficSignalAction, TrafficObservation

from .traffic_signal_environment import TrafficSignalEnvironment

# create_app AUTOMATICALLY creates perfectly formatted /tasks and /grade 
# endpoints based on your openenv.yaml. We don't need to write them!
app = create_app(
    TrafficSignalEnvironment,
    TrafficSignalAction,
    TrafficObservation,
    env_name="traffic_signal",
    max_concurrent_envs=1,
)

def main():
    import uvicorn
    uvicorn.run("server.app:app", host="0.0.0.0", port=8000)

if __name__ == "__main__":
    main()