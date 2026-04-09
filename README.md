---
title: Traffic Signal Environment
emoji: 🚦
colorFrom: green
colorTo: blue
sdk: docker
app_port: 8000
---

# 🚦 Traffic Signal Optimization - AI Agent Environment

An intelligent, LLM-driven traffic control simulation built for the OpenEnv framework. This project features a robust Reinforcement Learning (RL) environment where an AI agent manages a 4-lane intersection (A, B, C, D) to optimize traffic flow, minimize waiting times, and dynamically route emergency vehicles.

This project demonstrates advanced Agentic Architecture by strictly separating the **Evaluation Environment** (the judge) from the **Agent Wrapper** (the driver), ensuring a flawless simulation loop even when the AI hallucinates.

---

## 🏗️ System Architecture & Design Philosophy

The system is designed to prevent the "Two Truths" problem in RL evaluation. It relies on three core components:

* **`server/traffic_signal_environment.py` (The Ruthless Judge):** A strict, physics-based traffic simulator. It processes vehicles, increments waiting times, dynamically spawns emergencies, and mathematically grades the agent's actions using a complex reward/penalty matrix.
* **`inference.py` (The Agent Wrapper & Failsafe):** Handles the LLM API calls, structures the system prompt, parses JSON/text outputs, and contains a Smart Fallback Mechanism. If the LLM outputs invalid formatting, the wrapper intercepts it and generates a safe mathematical move to keep the simulation alive, but strictly logs a `0.00` score to penalize the AI.
* **`models.py` (The Data Contract):** Pydantic schemas ensuring strict I/O typing between the AI and the environment container.

---

## ⚙️ The Environment & Reward Mechanics

The environment evaluates the LLM based on its ability to prioritize tasks and maintain fairness. The raw scores are calculated dynamically and then normalized to a Hackathon-compliant `[0.0, 1.0]` scale.

| Action | Type | Score | Description |
| :--- | :--- | :--- | :--- |
| **Ignored Ambulance** | Penalty | `-5.0` | AI selects a different lane when an emergency vehicle is present. |
| **Ghost Town** | Penalty | `-2.0` | AI green-lights a lane with `0` vehicles while other lanes have waiting traffic. |
| **Starvation** | Penalty | `-0.5` | Applied every turn for any lane left waiting for more than 180 seconds. |
| **Ticking Clock** | Penalty | `-0.1` | Flat step penalty applied every turn to encourage speed. |
| **Emergency Prioritization** | Reward | `+3.0` | Instantly clearing an active ambulance. |
| **Traffic Cleared** | Reward | `+0.3` | Applied per vehicle successfully moved through the intersection. |
| **Timer Intelligence** | Reward | `+0.3` | Perfectly matching green light duration to traffic density (e.g., 30s for 1-3 cars). |

---

## 📈 Dynamic Difficulty Scaling

The environment supports three difficulty modes, controlled via the `TASK` environment variable. The difficulty heavily alters how Emergency Vehicles spawn.

* 🟢 **Easy:** Traffic flows normally. No emergencies are generated.
* 🟡 **Medium:** Emergencies spawn dynamically (10% chance per vehicle arrival), but **only one emergency can exist at a time**. The AI only has to triage a single crisis.
* 🔴 **Hard:** The safety rails are off. Multiple lanes can spawn emergencies simultaneously, forcing the LLM to make difficult prioritization choices under extreme pressure.

---

## 🧠 Smart Action Fallback (Direct Zero Penalty)

Because LLMs can occasionally output badly formatted text or hallucinate non-existent lanes (e.g., `E-300`), the `inference.py` script includes a resilient Auto-Pilot.

If the LLM breaks the strict output format (`[LANE]-[DURATION]`):
1.  The wrapper **rejects** the LLM's action.
2.  The `smart_action()` logic automatically calculates the mathematically safest move to clear traffic.
3.  The safe move is sent to the Docker environment to prevent the server from crashing.
4.  **The Direct Zero Penalty:** The wrapper overrides the environment's positive reward and strictly appends `0.00` to the STDOUT logs.

> **Note:** The wrapper ONLY protects against formatting errors. If the LLM makes a valid but logically terrible move (like picking an empty lane), the wrapper lets the action pass so the environment can properly punish the AI.

---

## 🚀 Local Development & Testing

### 1. Environment Setup
Create a `.env` file in your root directory with your API credentials:

```ini
API_BASE_URL="[https://router.huggingface.co/v1](https://router.huggingface.co/v1)"
MODEL_NAME="Qwen/Qwen2.5-72B-Instruct"
HF_TOKEN="your_huggingface_api_token"
TASK="hard"