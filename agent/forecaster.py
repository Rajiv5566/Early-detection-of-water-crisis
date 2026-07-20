"""
forecaster.py — Time-series forecasting for Greater Noida water crisis
Methods:
  - ARIMA model for groundwater depth 7-day forecast
  - Linear regression for demand/supply trend
  - Critical groundwater level breach date estimation
"""

import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings("ignore")

try:
    from statsmodels.tsa.arima.model import ARIMA
    ARIMA_AVAILABLE = True
except ImportError:
    ARIMA_AVAILABLE = False
    print("[Forecaster] statsmodels not installed, using linear regression fallback")


# Internal history for ARIMA
_gw_depth_history = []
_rainfall_history = []


def update_history(depth_m: float, rainfall_mm: float):
    """Add latest readings to history buffer."""
    _gw_depth_history.append(depth_m)
    _rainfall_history.append(rainfall_mm)
    # Keep last 90 days
    if len(_gw_depth_history) > 90:
        _gw_depth_history.pop(0)
    if len(_rainfall_history) > 90:
        _rainfall_history.pop(0)


def _seed_history_if_empty(current_depth: float, avg_rain: float):
    """Seed history with plausible historical values if buffer is empty."""
    if len(_gw_depth_history) < 20:
        for i in range(30, 0, -1):
            noise = np.random.normal(0, 0.15)
            # Trend: go back in time, slightly shallower groundwater levels
            past_depth = current_depth - (i * 0.05) + noise
            past_depth = max(5, past_depth)
            _gw_depth_history.insert(0, past_depth)
            _rainfall_history.insert(0, max(0, avg_rain + np.random.normal(0, 3)))


def forecast_groundwater_arima(current_depth: float, avg_rain: float, forecast_days: int = 7) -> dict:
    """
    Forecast groundwater depth for the next N days using ARIMA.
    Falls back to linear regression if ARIMA fails.
    """
    _seed_history_if_empty(current_depth, avg_rain)
    update_history(current_depth, avg_rain)

    history = _gw_depth_history[-60:]  # Use last 60 days

    if ARIMA_AVAILABLE and len(history) >= 15:
        try:
            model = ARIMA(history, order=(2, 1, 2))
            fitted = model.fit()
            forecast_result = fitted.get_forecast(steps=forecast_days)
            forecast_vals = forecast_result.predicted_mean.tolist()
            conf_int = forecast_result.conf_int(alpha=0.2)
            if hasattr(conf_int, "iloc"):
                lower = conf_int.iloc[:, 0].tolist()
                upper = conf_int.iloc[:, 1].tolist()
            else:
                lower = conf_int[:, 0].tolist()
                upper = conf_int[:, 1].tolist()
            method = "ARIMA(2,1,2)"
        except Exception as e:
            print(f"[Forecaster] ARIMA failed: {e}, using linear regression")
            forecast_vals, lower, upper = _linear_regression_forecast(history, forecast_days)
            method = "Linear Regression (ARIMA fallback)"
    else:
        forecast_vals, lower, upper = _linear_regression_forecast(history, forecast_days)
        method = "Linear Regression"

    # Apply rainfall correction: more rain -> slight groundwater recharge (depth decreases)
    rain_recharge = min(0.15, avg_rain / 40.0)  # Up to -0.15m per day recharge from rain
    forecast_vals = [max(5.0, v - rain_recharge) for v in forecast_vals]

    # Dates
    today = datetime.now()
    forecast_dates = [(today + timedelta(days=i + 1)).strftime("%Y-%m-%d") for i in range(forecast_days)]

    # Predict when critical threshold (25m) will be hit
    critical_date = _estimate_critical_date(current_depth, forecast_vals, forecast_dates)

    return {
        "method": method,
        "forecast_dates": forecast_dates,
        "forecast_depth_m": [round(v, 1) for v in forecast_vals],
        "lower_bound": [round(max(5.0, v), 1) for v in lower],
        "upper_bound": [round(v, 1) for v in upper],
        "current_depth_m": current_depth,
        "critical_threshold_m": 25.0,
        "critical_date_estimate": critical_date,
        "trend": _compute_trend(history),
    }


def _linear_regression_forecast(history: list, steps: int) -> tuple:
    """Simple linear regression forecast."""
    n = len(history)
    x = np.arange(n)
    y = np.array(history)
    coeffs = np.polyfit(x, y, 1)
    future_x = np.arange(n, n + steps)
    forecast = np.polyval(coeffs, future_x).tolist()
    std = np.std(y) * 0.5
    lower = [v - 1.5 * std for v in forecast]
    upper = [v + 1.5 * std for v in forecast]
    return forecast, lower, upper


def _compute_trend(history: list) -> dict:
    """Compute 7-day and 30-day trend in groundwater level."""
    if len(history) < 7:
        return {"7d": 0, "30d": 0, "direction": "stable"}

    recent_7 = history[-7:]
    trend_7 = recent_7[-1] - recent_7[0]

    if len(history) >= 30:
        recent_30 = history[-30:]
        trend_30 = recent_30[-1] - recent_30[0]
    else:
        trend_30 = trend_7 * 4

    # positive change means groundwater is getting deeper (depleting)
    direction = "depleting" if trend_7 > 0.1 else "recharging" if trend_7 < -0.1 else "stable"

    return {
        "7d_change_m": round(trend_7, 2),
        "30d_change_m": round(trend_30, 2),
        "direction": direction
    }


def _estimate_critical_date(current: float, forecast: list, dates: list) -> dict:
    """Estimate when groundwater depth will hit critical threshold (25m)."""
    CRITICAL_THRESHOLD = 25.0

    if current >= CRITICAL_THRESHOLD:
        return {"status": "ALREADY_CRITICAL", "days_until": 0, "date": datetime.now().strftime("%Y-%m-%d")}

    # Check forecast
    for i, (val, date) in enumerate(zip(forecast, dates)):
        if val >= CRITICAL_THRESHOLD:
            return {"status": "IMMINENT", "days_until": i + 1, "date": date}

    # Extrapolate using 7-day trend
    if len(_gw_depth_history) >= 7:
        daily_change = (_gw_depth_history[-1] - _gw_depth_history[-7]) / 7
        if daily_change > 0:  # depth is increasing
            days_to_critical = (CRITICAL_THRESHOLD - current) / daily_change
            eta = datetime.now() + timedelta(days=days_to_critical)
            return {
                "status": "PROJECTED",
                "days_until": round(days_to_critical),
                "date": eta.strftime("%Y-%m-%d")
            }

    return {"status": "NOT_IMMINENT", "days_until": None, "date": None}


def forecast_supply_demand_trend(demand: dict, forecast_days: int = 7) -> dict:
    """Project supply-demand gap for the next 7 days."""
    today = datetime.now()
    dates = [(today + timedelta(days=i + 1)).strftime("%Y-%m-%d") for i in range(forecast_days)]

    deficit = demand.get("supply_deficit_mld", 20.0)
    supply = demand.get("supply_mld", 160.0)
    demand_mld = demand.get("demand_mld", 180.0)

    projected_deficits = []
    projected_supply = []
    for i in range(forecast_days):
        factor = 1 + (0.02 * i)  # Deficit worsens by ~2% daily in dry periods
        proj_def = round(deficit * factor, 1)
        proj_sup = round(max(50.0, supply - (i * 1.5)), 1)
        projected_deficits.append(proj_def)
        projected_supply.append(proj_sup)

    return {
        "forecast_dates": dates,
        "projected_deficit_mld": projected_deficits,
        "projected_supply_mld": projected_supply,
        "demand_mld": demand_mld
    }


def get_full_forecast(indicators: dict) -> dict:
    """Run all forecasting models and return unified forecast package."""
    gw = indicators.get("groundwater", {})
    weather = indicators.get("weather", {})
    demand = indicators.get("supply", {})  # in Noida fetcher this key is 'supply'

    current_depth = gw.get("avg_depth_m", 15.0)
    avg_rain = weather.get("avg_30d_rainfall_mm", 5.0)

    gw_forecast = forecast_groundwater_arima(current_depth, avg_rain)
    demand_forecast = forecast_supply_demand_trend(demand)

    return {
        "timestamp": datetime.now().isoformat(),
        "groundwater_forecast": gw_forecast,
        "demand_supply_forecast": demand_forecast,
        "forecast_rainfall": {
            "dates": weather.get("forecast_dates", []),
            "rainfall_mm": weather.get("forecast_7d_rain_mm", []),
            "probability_pct": weather.get("forecast_7d_rain_prob", []),
            "source": "Open-Meteo Forecast API"
        }
    }
