"""
server.py — Flask REST API + Web Server
Serves the dashboard and exposes all agent data as JSON endpoints.
"""

import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

from flask import Flask, jsonify, send_from_directory, request
from flask_cors import CORS
import sys
import json
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.agent import start_agent_loop, get_state_snapshot, run_agent_cycle, agent_state

app = Flask(__name__, static_folder="../dashboard", static_url_path="")
CORS(app)  # Enable CORS for all routes

# ─── Dashboard Routes ──────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Serve the main dashboard."""
    return send_from_directory(app.static_folder, "index.html")


@app.route("/<path:filename>")
def static_files(filename):
    """Serve static dashboard files."""
    return send_from_directory(app.static_folder, filename)


# ─── API Routes ───────────────────────────────────────────────────────────────

@app.route("/api/status")
def api_status():
    """Current crisis level and agent status."""
    state = get_state_snapshot()
    detection = state.get("detection") or {}
    return jsonify({
        "agent_status": state["status"],
        "cycle_count": state["cycle_count"],
        "last_update": state["last_update"],
        "crisis_score": detection.get("crisis_score", 0),
        "alert_level": detection.get("alert_level", {"name": "NORMAL", "color": "#22c55e", "emoji": "🟢"}),
        "isolation_forest": detection.get("isolation_forest", {}),
        "model_info": detection.get("model_info", {}),
    })


@app.route("/api/indicators")
def api_indicators():
    """All current raw indicator readings."""
    state = get_state_snapshot()
    indicators = state.get("indicators") or {}
    return jsonify(indicators)


@app.route("/api/detection")
def api_detection():
    """Full detection result including per-indicator anomaly scores."""
    state = get_state_snapshot()
    detection = state.get("detection") or {}
    return jsonify(detection)


@app.route("/api/forecast")
def api_forecast():
    """7-day forecast for reservoir levels, supply/demand, and rainfall."""
    state = get_state_snapshot()
    forecast = state.get("forecast") or {}
    return jsonify(forecast)


@app.route("/api/interventions")
def api_interventions():
    """Evidence-based intervention recommendations."""
    state = get_state_snapshot()
    interventions = state.get("interventions") or {}
    return jsonify(interventions)


@app.route("/api/history")
def api_history():
    """Time-series history of crisis scores (last 100 cycles)."""
    state = get_state_snapshot()
    history = state.get("history", [])
    return jsonify({
        "count": len(history),
        "history": history
    })


@app.route("/api/alerts")
def api_alerts():
    """Recent alert log."""
    state = get_state_snapshot()
    return jsonify({
        "alerts": state.get("alerts_history", [])
    })


@app.route("/api/trigger-cycle", methods=["POST"])
def api_trigger_cycle():
    """Manually trigger an agent cycle (for demo/testing)."""
    run_agent_cycle()
    state = get_state_snapshot()
    return jsonify({
        "success": True,
        "message": "Cycle triggered",
        "crisis_score": state.get("detection", {}).get("crisis_score", 0),
        "alert_level": state.get("detection", {}).get("alert_level", {}).get("name", "NORMAL")
    })


@app.route("/api/chat", methods=["POST"])
def api_chat():
    """Interactive AI Agent Chat API."""
    from agent.chat_engine import handle_chat_query
    data = request.get_json() or {}
    query = data.get("message", "")
    state = get_state_snapshot()
    
    reply = handle_chat_query(query, state)
    return jsonify({
        "reply": reply
    })


@app.route("/api/simulate", methods=["POST"])
def api_simulate():
    """
    Simulate a specific crisis scenario for demo purposes.
    POST body: { "scenario": "drought" | "monsoon_failure" | "normal" | "critical" }
    """
    data = request.get_json() or {}
    scenario = data.get("scenario", "normal")

    # Override groundwater depth based on scenario
    scenarios = {
        "normal":          {"depth_override": 11.5, "rain_override": 12.0},
        "watch":           {"depth_override": 16.5, "rain_override": 3.0},
        "warning":         {"depth_override": 22.0, "rain_override": 0.5},
        "critical":        {"depth_override": 27.5, "rain_override": 0.0},
        "monsoon_failure": {"depth_override": 23.0, "rain_override": 0.2},
        "drought":         {"depth_override": 29.0, "rain_override": 0.0},
    }

    if scenario not in scenarios:
        return jsonify({"error": f"Unknown scenario: {scenario}. Choose from: {list(scenarios.keys())}"}), 400

    params = scenarios[scenario]
    
    from agent.data_fetcher import set_overrides
    if scenario == "normal":
        set_overrides(None, None)  # reset to baseline
    else:
        set_overrides(depth=params["depth_override"], rain=params["rain_override"])
        
    # Run cycle synchronously so user gets instant updates
    run_agent_cycle()

    return jsonify({
        "success": True,
        "scenario": scenario,
        "description": f"Simulating {scenario} scenario (depth: {params['depth_override']}m, rain: {params['rain_override']} mm/day)",
        "note": "Refresh /api/status to see updated detection results"
    })


# ─── Main Entry Point ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("  ~ Greater Noida Water Crisis Detection AI Agent")
    print("  Flask Server + Real-Time Dashboard")
    print("=" * 60)
    print()
    print("  * Dashboard:    http://localhost:5000")
    print("  * API Status:   http://localhost:5000/api/status")
    print("  * Indicators:   http://localhost:5000/api/indicators")
    print("  * Forecast:     http://localhost:5000/api/forecast")
    print("  * Interventions:http://localhost:5000/api/interventions")
    print("  * History:      http://localhost:5000/api/history")
    print()

    # Run first cycle synchronously so dashboard has data immediately
    print("[Server] Running initial agent cycle...")
    run_agent_cycle()

    # Start background agent loop (every 30 seconds)
    start_agent_loop(interval_seconds=30)

    print("[Server] Starting Flask server...")
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
