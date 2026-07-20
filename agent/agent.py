"""
agent.py — Main AI Agent Orchestrator for Greater Noida
Runs a continuous monitoring loop, aggregating all modules:
  1. Data Ingestion (Open-Meteo API + CGWB statistical groundwater model)
  2. Anomaly Detection (Z-score + Isolation Forest ML model)
  3. Forecasting (ARIMA + linear regression for groundwater depletion)
  4. Intervention Policy Engine
  5. State persistence for dashboard API
"""

import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import json
import time
import threading
from datetime import datetime, timedelta
from collections import deque

# Add parent directory to path
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.data_fetcher import get_all_indicators
from agent.crisis_detector import run_crisis_detection
from agent.forecaster import get_full_forecast
from agent.intervention_engine import prioritize_interventions

# ─── Shared State (thread-safe for Flask API) ─────────────────────────────────
agent_state = {
    "status": "INITIALIZING",
    "cycle_count": 0,
    "last_update": None,
    "current_indicators": None,
    "current_detection": None,
    "current_forecast": None,
    "current_interventions": None,
    "history": deque(maxlen=100),  # Last 100 cycles
    "alerts_history": deque(maxlen=50),
}

state_lock = threading.Lock()
_running = False


def run_agent_cycle():
    """Execute one full agent cycle."""
    global agent_state

    cycle_start = datetime.now()
    print(f"\n[Agent] === Cycle #{agent_state['cycle_count'] + 1} @ {cycle_start.strftime('%H:%M:%S')} ===")

    try:
        # Step 1: Fetch all Greater Noida indicators
        print("[Agent] Step 1: Fetching indicators...")
        indicators = get_all_indicators()

        # Step 2: Detect crisis
        print("[Agent] Step 2: Running crisis detection...")
        detection = run_crisis_detection(indicators)

        # Step 3: Forecast
        print("[Agent] Step 3: Running forecasts...")
        forecast = get_full_forecast(indicators)

        # Step 4: Get interventions
        print("[Agent] Step 4: Generating interventions...")
        alert_level = detection["alert_level"]["name"]
        crisis_score = detection["crisis_score"]
        interventions = prioritize_interventions(crisis_score, alert_level, indicators)

        # Step 5: Update state
        features = detection["features"]
        history_entry = {
            "timestamp": cycle_start.isoformat(),
            "crisis_score": crisis_score,
            "alert_level": alert_level,
            "groundwater_depth_m": features["groundwater_depth_m"],
            "avg_30d_rainfall_mm": features["avg_30d_rainfall_mm"],
            "supply_deficit_mld": features["supply_deficit_mld"],
            "supply_hours_per_day": features["supply_hours_per_day"],
        }

        with state_lock:
            agent_state["status"] = "RUNNING"
            agent_state["cycle_count"] += 1
            agent_state["last_update"] = cycle_start.isoformat()
            agent_state["current_indicators"] = indicators
            agent_state["current_detection"] = detection
            agent_state["current_forecast"] = forecast
            agent_state["current_interventions"] = interventions
            agent_state["history"].append(history_entry)

            # Track new alerts
            for alert in detection.get("alerts", []):
                if alert.get("severity") != "NORMAL":
                    agent_state["alerts_history"].appendleft(alert)

        elapsed = (datetime.now() - cycle_start).total_seconds()
        print(f"[Agent] Cycle complete in {elapsed:.2f}s | Score: {crisis_score} | Level: {alert_level}")

    except Exception as e:
        print(f"[Agent] ERROR in cycle: {e}")
        import traceback
        traceback.print_exc()
        with state_lock:
            agent_state["status"] = "ERROR"


def get_state_snapshot() -> dict:
    """Thread-safe getter for current agent state (for API)."""
    with state_lock:
        return {
            "status": agent_state["status"],
            "cycle_count": agent_state["cycle_count"],
            "last_update": agent_state["last_update"],
            "indicators": agent_state["current_indicators"],
            "detection": agent_state["current_detection"],
            "forecast": agent_state["current_forecast"],
            "interventions": agent_state["current_interventions"],
            "history": list(agent_state["history"]),
            "alerts_history": list(agent_state["alerts_history"]),
        }


def start_agent_loop(interval_seconds: int = 30):
    """Start the agent in a background thread."""
    global _running
    _running = True

    def loop():
        while _running:
            run_agent_cycle()
            if _running:
                print(f"[Agent] Sleeping {interval_seconds}s until next cycle...")
                time.sleep(interval_seconds)

    thread = threading.Thread(target=loop, daemon=True, name="AgentLoop")
    thread.start()
    print(f"[Agent] Started background loop (interval: {interval_seconds}s)")
    return thread


def stop_agent():
    """Stop the agent loop."""
    global _running
    _running = False
    print("[Agent] Stopping...")


if __name__ == "__main__":
    # Run standalone (without Flask)
    print("=" * 60)
    print("  Greater Noida Water Crisis Detection AI Agent")
    print("  Running standalone mode (Ctrl+C to stop)")
    print("=" * 60)

    run_agent_cycle()  # Run one cycle immediately
    print("\n[Agent] Done. Results are in agent_state.")
    print(f"[Agent] Crisis Score: {agent_state['current_detection']['crisis_score']}")
    print(f"[Agent] Alert Level: {agent_state['current_detection']['alert_level']['name']}")
    print(f"[Agent] Interventions: {agent_state['current_interventions']['total_interventions']}")
