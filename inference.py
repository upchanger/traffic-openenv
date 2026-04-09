# inference.py

import os
import sys
from typing import List
from openai import OpenAI
from dotenv import load_dotenv
load_dotenv()

try:
    from server.traffic_signal_environment import TrafficSignalEnvironment
    from models import TrafficSignalAction
except ImportError:
    from traffic_signal.server.traffic_signal_environment import TrafficSignalEnvironment
    from traffic_signal.models import TrafficSignalAction

API_BASE_URL = os.getenv("API_BASE_URL", "https://router.huggingface.co/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-72B-Instruct")
API_KEY = os.getenv("HF_TOKEN")
LOCAL_IMAGE_NAME = os.getenv("LOCAL_IMAGE_NAME", "traffic_signal")
TASK_LEVEL = os.getenv("TASK", "easy")
BENCHMARK = os.getenv("BENCHMARK", "traffic_signal")

MAX_STEPS = 10
TEMPERATURE = 0.2
MAX_TOKENS = 64  # FIX: Was 10 — too small to reliably get "A-120" format; caused frequent parse failures and fallback penalty
SUCCESS_SCORE_THRESHOLD = 0.5

client = OpenAI(base_url=API_BASE_URL, api_key=API_KEY)

# ---------------- LOGGING ---------------- #

def log_start():
    print(f"[START] task={TASK_LEVEL} env={BENCHMARK} model={MODEL_NAME}", flush=True)


def log_step(step, action, reward, done):
    print(
        f"[STEP] step={step} action={action} reward={reward:.2f} done={str(done).lower()} error=null",
        flush=True,
    )


def log_end(success, steps, score, rewards: List[float]):
    rewards_str = ",".join(f"{r:.2f}" for r in rewards)
    print(
        f"[END] success={str(success).lower()} steps={steps} score={score:.2f} rewards={rewards_str}",
        flush=True,
    )


# ---------------- PROMPT ---------------- #

SYSTEM_PROMPT = """
You are controlling a 4-lane traffic signal (A, B, C, D).

Goal:
- Maximize reward
- Prioritize emergency lanes
- Clear vehicles efficiently
- Avoid empty lanes

Rules:
- If emergency exists → MUST pick that lane
- Choose duration: 30, 60, or 120
- DO NOT explain anything

CRITICAL RULES: (important must follow)
- NEVER select a lane with vehicles == 0
- NEVER select a lane with waiting == 0
- ALWAYS prefer lanes with MAXIMUM waiting  
- ALWAYS prefer lanes with vehicles > 0
- If all lanes have 0 vehicles, then choose based on highest waiting time

Output format STRICTLY:
A-30
B-60
C-120

Avoid repeating the same lane consecutively unless necessary.
Prefer lanes with higher waiting time if vehicles exist.

Output ONLY the action. No extra text.
Bad actions will reduce reward significantly.
"""


def build_prompt(obs):
    text = "Current traffic state:\n"
    for lane, data in obs.lanes.items():
        text += f"{lane}: vehicles={data.vehicles}, waiting={data.waiting_time}, emergency={data.emergency}\n"
    text += "\nChoose best action."
    return text


# ---------------- LLM DECISION ---------------- #

import re

def get_llm_action(obs):
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_prompt(obs)},
            ],
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
        )

        text = (response.choices[0].message.content or "").strip()
        text = text.upper().replace(" ", "").replace("\n", "")
        matches = re.findall(r"([ABCD])-(30|60|120)", text)

        if matches:
            lane, duration = matches[0]
            return lane, int(duration)

        raise ValueError(f"Invalid format: {text}")

    except Exception:
        return None, None


# ---------------- FALLBACK LOGIC ---------------- #

def smart_action(obs, last_lane):
    # PRIORITY 1: Emergency
    emergency_lanes = [l for l in obs.lanes if obs.lanes[l].emergency]
    if emergency_lanes:
        lane = emergency_lanes[0]
    else:
        valid_lanes = [l for l in obs.lanes if obs.lanes[l].vehicles > 0]

        if valid_lanes:
            max_wait = max(obs.lanes[l].waiting_time for l in valid_lanes)
            high_wait_lanes = [l for l in valid_lanes if obs.lanes[l].waiting_time == max_wait]
            lane = max(high_wait_lanes, key=lambda l: obs.lanes[l].vehicles)

            if lane == last_lane:
                alternatives = [l for l in high_wait_lanes if l != last_lane]
                if alternatives:
                    lane = max(alternatives, key=lambda l: obs.lanes[l].vehicles)
        else:
            lane = max(obs.lanes, key=lambda l: obs.lanes[l].waiting_time)

    vehicles = obs.lanes[lane].vehicles
    if vehicles <= 3:
        duration = 30
    elif vehicles <= 7:
        duration = 60
    else:
        duration = 120

    return lane, duration


# ---------------- MAIN ---------------- #

def main():  # FIX: Was `async def` but nothing inside is awaited; asyncio.run() is unnecessary overhead
    env = TrafficSignalEnvironment()

    rewards = []
    steps_taken = 0
    score = 0.0
    success = False

    log_start()

    try:
        obs = env.reset()
        last_lane = None

        for step in range(1, MAX_STEPS + 1):
            steps_taken = step

            lane, duration = get_llm_action(obs)
            valid = True
            used_fallback = False

            if lane not in ["A", "B", "C", "D"]:
                valid = False
            if duration not in [30, 60, 120]:
                valid = False

            if not valid:
                lane, duration = smart_action(obs, last_lane)
                used_fallback = True

            last_lane = lane
            action = TrafficSignalAction(lane=lane, duration=duration)

            obs = env.step(action)

            done = obs.lanes[lane].done

            # FIX: removed dead first assignment of reward (was overwritten unconditionally below).
            # Penalize fallback usage with 0 reward, otherwise use environment reward.
            if used_fallback:
                reward = 0.0
            else:
                reward = obs.lanes[lane].reward

            rewards.append(reward)
            log_step(step, f"{lane}-{duration}", reward, done)

            if done:
                break

    finally:
        if rewards:
            score = sum(rewards) / len(rewards)
            success = score > SUCCESS_SCORE_THRESHOLD

        log_end(success, steps_taken, score, rewards)


if __name__ == "__main__":
    main()  # FIX: Was asyncio.run(main()) but main() is not async