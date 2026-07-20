"""
crisis_detector.py — Anomaly detection & crisis classification for Greater Noida
Methods:
  - Z-Score Thresholding for individual indicators
  - Weighted Composite Score calculation
  - Isolation Forest (Unsupervised ML) for multivariate anomaly detection
"""

import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import numpy as np
from sklearn.ensemble import IsolationForest
import pandas as pd
from datetime import datetime

# 7 Critical Indicators with their weights & direction (higher is worse vs lower is worse)
# For Greater Noida, the core stressor is Groundwater Depth (deeper is worse)
INDICATOR_METRICS = {
    "groundwater_depth_m": {
        "weight": 0.25,
        "direction": "higher",    # deeper groundwater = critical depletion
        "nominal_mean": 12.0,      # normal pre-development baseline
        "nominal_std": 3.0,
        "warning_threshold": 18.0,
        "critical_threshold": 25.0
    },
    "supply_deficit_mld": {
        "weight": 0.20,
        "direction": "higher",    # larger deficit = bad
        "nominal_mean": 20.0,
        "nominal_std": 10.0,
        "critical_threshold": 90.0
    },
    "avg_30d_rainfall_mm": {
        "weight": 0.15,
        "direction": "lower",     # less rain = bad (drought/low recharge)
        "nominal_mean": 15.0,
        "nominal_std": 8.0,
        "critical_threshold": 2.0
    },
    "supply_hours_per_day": {
        "weight": 0.15,
        "direction": "lower",     # fewer hours = bad
        "nominal_mean": 16.0,
        "nominal_std": 3.0,
        "critical_threshold": 4.0
    },
    "tanker_trips_per_day": {
        "weight": 0.10,
        "direction": "higher",    # more tankers = local stress
        "nominal_mean": 100.0,
        "nominal_std": 50.0,
        "critical_threshold": 800.0
    },
    "industrial_draw_mld": {
        "weight": 0.08,
        "direction": "higher",    # high industrial extraction = stress on water table
        "nominal_mean": 45.0,
        "nominal_std": 5.0,
        "critical_threshold": 70.0
    },
    "water_tds_ppm": {
        "weight": 0.07,
        "direction": "higher",    # higher TDS = worse groundwater quality
        "nominal_mean": 450.0,
        "nominal_std": 100.0,
        "critical_threshold": 1200.0
    }
}

# Threshold mappings for the Composite Crisis Score
ALERT_LEVELS = [
    {"name": "NORMAL",   "min_score": 0.0,  "max_score": 30.0, "color": "#22c55e", "emoji": "🟢", "level": 0},
    {"name": "WATCH",    "min_score": 30.0, "max_score": 55.0, "color": "#eab308", "emoji": "🟡", "level": 1},
    {"name": "WARNING",  "min_score": 55.0, "max_score": 75.0, "color": "#f97316", "emoji": "🟠", "level": 2},
    {"name": "CRITICAL", "min_score": 75.0, "max_score": 100.1,"color": "#ef4444", "emoji": "🔴", "level": 3}
]

# Historical buffer for training the Isolation Forest model
_anomaly_training_history = []

def _preseed_anomaly_history():
    global _anomaly_training_history
    print("[Detector] Pre-seeding anomaly training history with 30 baseline samples...")
    for _ in range(30):
        row = []
        for key in sorted(INDICATOR_METRICS.keys()):
            spec = INDICATOR_METRICS[key]
            # Generate nominal readings with slight noise
            val = spec["nominal_mean"] + np.random.normal(0, spec["nominal_std"] * 0.4)
            # Clip bounds
            if spec["direction"] == "lower":
                val = max(spec["critical_threshold"] + 1.0, val)
            else:
                val = min(spec["critical_threshold"] - 1.0, val)
            row.append(max(0.1, val))
        _anomaly_training_history.append(row)

_preseed_anomaly_history()


def calculate_zscore(value, nominal_mean, nominal_std, direction):
    """Compute Z-score. Clamp to realistic range [-3, 5]."""
    if nominal_std == 0:
        return 0.0
    z = (value - nominal_mean) / nominal_std
    # invert for indicators where LOWER is worse (e.g. rainfall, supply hours)
    if direction == "lower":
        z = -z
    return max(-3.0, min(5.0, z))


def compute_indicator_anomaly_score(zscore):
    """Map Z-score [-3, 5] to an anomaly score [0, 100]."""
    # 0 maps to 30 (nominal). Negative z means better than average (0).
    # Positive z means worse than average, scaling up to 100.
    if zscore < 0:
        return max(0.0, 30.0 + (zscore * 10.0))
    else:
        return min(100.0, 30.0 + (zscore * 14.0))


def run_crisis_detection(indicators: dict) -> dict:
    """
    Run crisis detection on the ingest indicators.
    Computes weighted composite score + trains/predicts with Isolation Forest.
    """
    now = datetime.now()

    # Flatten inputs
    gw = indicators.get("groundwater", {})
    supply = indicators.get("supply", {})
    wx = indicators.get("weather", {})

    features = {
        "groundwater_depth_m":  gw.get("avg_depth_m", 15.0),
        "supply_deficit_mld":   supply.get("supply_deficit_mld", 20.0),
        "avg_30d_rainfall_mm":   wx.get("avg_30d_rainfall_mm", 10.0),
        "supply_hours_per_day": supply.get("supply_hours_per_day", 12.0),
        "tanker_trips_per_day": float(supply.get("tanker_trips_per_day", 100.0)),
        "industrial_draw_mld":   supply.get("industrial_draw_mld", 45.0),
        "water_tds_ppm":        supply.get("water_tds_ppm", 500.0)
    }

    # 1. Z-score and Indicator Anomaly Score computation
    contributions = {}
    weighted_score_sum = 0.0

    for key, spec in INDICATOR_METRICS.items():
        val = features[key]
        z = calculate_zscore(val, spec["nominal_mean"], spec["nominal_std"], spec["direction"])
        ind_score = compute_indicator_anomaly_score(z)

        # Scale by weight
        weighted_score_sum += ind_score * spec["weight"]

        contributions[key] = {
            "value": round(val, 2),
            "zscore": round(z, 2),
            "anomaly_score": round(ind_score, 1),
            "weight": spec["weight"]
        }

    # Final composite score (capped at 100)
    crisis_score = round(min(100.0, max(0.0, weighted_score_sum)), 1)

    # 2. Alert Level Classification
    alert_level = ALERT_LEVELS[0]
    for lvl in ALERT_LEVELS:
        if lvl["min_score"] <= crisis_score <= lvl["max_score"]:
            alert_level = lvl
            break

    # 3. Isolation Forest Anomaly Detection (Unsupervised ML)
    # Record to historical buffer for continuous training
    row_values = [features[k] for k in sorted(INDICATOR_METRICS.keys())]
    _anomaly_training_history.append(row_values)
    if len(_anomaly_training_history) > 1000:
        _anomaly_training_history.pop(0)

    # We need at least 15 historical points to run Isolation Forest reliably
    iso_forest_result = {
        "model_trained": False,
        "is_anomaly": False,
        "confidence": 0.0,
        "score": 0.0
    }

    if len(_anomaly_training_history) >= 15:
        try:
            X_train = np.array(_anomaly_training_history)
            # Standardize features
            means = np.mean(X_train, axis=0)
            stds = np.std(X_train, axis=0)
            # Handle zero std
            stds[stds == 0] = 1.0
            X_scaled = (X_train - means) / stds

            # Train Isolation Forest
            clf = IsolationForest(contamination=0.08, random_state=42)
            clf.fit(X_scaled)

            # Predict on latest sample
            latest_sample = X_scaled[-1].reshape(1, -1)
            pred = clf.predict(latest_sample)[0]  # -1 = anomaly, 1 = normal
            decision = clf.decision_function(latest_sample)[0]  # raw anomaly score

            is_anomaly = bool(pred == -1)
            # Map raw decision score [-0.5, 0.5] to a confidence [0, 1]
            confidence = round(float(np.clip((0.5 - decision) / 1.0, 0.0, 1.0)), 2)

            iso_forest_result = {
                "model_trained": True,
                "is_anomaly": is_anomaly,
                "confidence": confidence,
                "score": round(float(decision), 3)
            }
        except Exception as e:
            print(f"[Detector] Isolation Forest training failed: {e}")

    # 4. Actionable Alerts Generation
    alerts = []
    # Core alerts based on thresholds
    if features["groundwater_depth_m"] >= INDICATOR_METRICS["groundwater_depth_m"]["critical_threshold"]:
        alerts.append({
            "severity": "CRITICAL",
            "message": f"Groundwater depth has breached critical levels ({features['groundwater_depth_m']}m). Risk of pump failures.",
            "time": now.strftime("%H:%M:%S")
        })
    elif features["groundwater_depth_m"] >= INDICATOR_METRICS["groundwater_depth_m"]["warning_threshold"]:
        alerts.append({
            "severity": "WARNING",
            "message": f"Groundwater depth is dropping rapidly ({features['groundwater_depth_m']}m). Pumping strain detected.",
            "time": now.strftime("%H:%M:%S")
        })

    if features["supply_deficit_mld"] > 60:
        alerts.append({
            "severity": "WARNING",
            "message": f"Piped water supply deficit is high ({features['supply_deficit_mld']} MLD). Greater Noida sectors facing supply shortages.",
            "time": now.strftime("%H:%M:%S")
        })

    if features["water_tds_ppm"] > INDICATOR_METRICS["water_tds_ppm"]["critical_threshold"]:
        alerts.append({
            "severity": "CRITICAL",
            "message": f"Water TDS ({features['water_tds_ppm']} ppm) exceeds potable limits. High salinity in supply wells.",
            "time": now.strftime("%H:%M:%S")
        })

    # ML Anomaly Alert
    if iso_forest_result["is_anomaly"]:
        alerts.append({
            "severity": "WARNING",
            "message": f"Unsupervised ML (Isolation Forest) detected anomalous multivariate stress signature (confidence {int(iso_forest_result['confidence']*100)}%).",
            "time": now.strftime("%H:%M:%S")
        })

    # Default fallback alert
    if not alerts:
        alerts.append({
            "severity": "NORMAL",
            "message": "All monitoring indicators are within normal parameters.",
            "time": now.strftime("%H:%M:%S")
        })

    return {
        "timestamp": now.isoformat(),
        "crisis_score": crisis_score,
        "alert_level": alert_level,
        "features": features,
        "indicator_contributions": contributions,
        "isolation_forest": iso_forest_result,
        "alerts": alerts,
        "model_info": {
            "methods": ["Z-Score Thresholding", "Weighted Composite Score", "Isolation Forest"],
            "history_samples": len(_anomaly_training_history),
            "model_trained": iso_forest_result["model_trained"]
        }
    }
