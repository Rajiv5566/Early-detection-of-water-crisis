"""
chat_engine.py — Advanced Hybrid LLM Engine (OpenRouter/Gemini API + Local Fallback)
Ingests live Greater Noida telemetry and processes queries via OpenRouter (Gemini 2.5 Flash)
or local rule-based system.
"""

import os
import json
import requests
import numpy as np
from datetime import datetime
from dotenv import load_dotenv

# Ensure environment is loaded from .env
load_dotenv()

# Greater Noida Specific Database (for fallback and system instruction)
GREATER_NOIDA_KB = {
    "administration": (
        "Greater Noida's water infrastructure is managed by GNIDA (Greater Noida Industrial Development Authority). "
        "The Water Supply Department is based at the GNIDA Office in Sector Knowledge Park-IV."
    ),
    "geography": (
        "Greater Noida is situated in Gautam Buddh Nagar district, UP, bounded by the Yamuna River (west) and Hindon River (east)."
    ),
    "aquifer": (
        "Greater Noida sits on Indo-Gangetic alluvial aquifers. The water table is depleting rapidly (~0.4m/year) due to heavy drafting."
    ),
    "ganga_water": (
        "The Ganga Water Project treats surface water from the Upper Ganges Canal at the 85 MLD Dehra Water Treatment Plant, "
        "mixing it in an 80:20 ratio with local groundwater to supply sectors Alpha, Beta, Delta, and Gamma."
    ),
    "industries": (
        "Heavy electronics manufacturing (Oppo, Vivo) and IT data centers consume 45-50 MLD of water daily, putting high pressure on aquifer levels."
    ),
    "infrastructure": (
        "Infrastructure includes 100+ municipal tubewells, 34 Underground Reservoirs (UGRs), and STPs in Kasna and Badalpur."
    )
}

# Domain keywords to check for domain filtering
IN_DOMAIN_KEYWORDS = [
    "water", "groundwater", "aquifer", "depth", "mld", "tds", "ppm", "supply", "deficit", "demand", 
    "hour", "hours", "tanker", "trip", "rain", "weather", "precipitation", "temperature", "forecast", 
    "predict", "arima", "breach", "critical", "warning", "watch", "normal", "score", "anomaly", 
    "isolation forest", "zscore", "z-score", "intervention", "policy", "action", "recommend", 
    "sector", "alpha", "beta", "gamma", "delta", "chi", "phi", "omega", "knowledge park", 
    "gnida", "authority", "ganga", "yamuna", "hindon", "river", "well", "borewell", "extraction", 
    "treatment", "stp", "sewage", "recharge", "rainwater", "harvesting", "administration", 
    "geography", "industry", "industrial", "infrastructure"
]


def handle_chat_query(query: str, state_snapshot: dict) -> str:
    """
    Core entry point. Checks for OpenRouter or Gemini API keys.
    Falls back to local rule-based system if no keys are found.
    """
    openrouter_key = os.environ.get("OPENROUTER_API_KEY")
    gemini_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    
    if openrouter_key:
        try:
            return call_openrouter_api(query, state_snapshot, openrouter_key)
        except Exception as e:
            print(f"[ChatEngine] OpenRouter API failed ({e}), trying native Gemini API.")
            
    if gemini_key:
        try:
            return call_gemini_api(query, state_snapshot, gemini_key)
        except Exception as e:
            print(f"[ChatEngine] Native Gemini API failed ({e}), falling back to local model.")
            
    return call_local_fallback(query, state_snapshot)


def call_openrouter_api(query: str, state_snapshot: dict, api_key: str) -> str:
    """Queries OpenRouter endpoint for Gemini 2.5 Flash model."""
    system_instruction = build_system_instruction(state_snapshot)
    
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:5000"
    }
    
    payload = {
        "model": "google/gemini-2.5-flash",
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": query}
        ],
        "temperature": 0.3,
        "max_tokens": 450
    }
    
    resp = requests.post(url, data=json.dumps(payload), headers=headers, timeout=10)
    resp.raise_for_status()
    
    data = resp.json()
    reply = data['choices'][0]['message']['content']
    return reply


def call_gemini_api(query: str, state_snapshot: dict, api_key: str) -> str:
    """Queries native Gemini API endpoint directly."""
    system_instruction = build_system_instruction(state_snapshot)
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": query}
                ]
            }
        ],
        "systemInstruction": {
            "parts": [
                {"text": system_instruction}
            ]
        },
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 450
        }
    }
    
    headers = {"Content-Type": "application/json"}
    resp = requests.post(url, data=json.dumps(payload), headers=headers, timeout=10)
    resp.raise_for_status()
    
    data = resp.json()
    reply = data['candidates'][0]['content']['parts'][0]['text']
    return reply


def build_system_instruction(state_snapshot: dict) -> str:
    """Builds a rich context-aware system instruction string for the LLM."""
    detection = state_snapshot.get("detection") or {}
    indicators = state_snapshot.get("indicators") or {}
    forecast = state_snapshot.get("forecast") or {}
    interventions = state_snapshot.get("interventions") or {}
    
    features = detection.get("features") or {}
    gw = indicators.get("groundwater") or {}
    supply = indicators.get("supply") or {}
    
    avg_depth = features.get("groundwater_depth_m") or gw.get("avg_depth_m", 15.0)
    deficit = features.get("supply_deficit_mld") or supply.get("supply_deficit_mld", 0.0)
    hours = features.get("supply_hours_per_day") or supply.get("supply_hours_per_day", 12.0)
    tds = features.get("water_tds_ppm") or supply.get("water_tds_ppm", 500.0)
    score = detection.get("crisis_score", 0.0)
    level = detection.get("alert_level", {}).get("name", "NORMAL")
    
    sector_str = ""
    for zone, data in gw.get("zones", {}).items():
        sector_str += f"- {zone}: Depth {data.get('groundwater_depth_m')}m, Status {data.get('status')}\n"

    return (
        "You are the Greater Noida Water Crisis AI Agent, an advanced domain-specific hydrology assistant.\n"
        "Your role is to assist the municipal authorities (GNIDA) and residents by explaining current states, forecasts, and policies.\n\n"
        
        "CRITICAL RULES:\n"
        "1. Never greet the user redundantly (e.g. 'Hello', 'Welcome') on every turn unless they specifically greet you (e.g. 'Hi', 'Hello'). Keep greetings down to a brief one-sentence reply.\n"
        "2. If the user asks questions or makes requests outside of Greater Noida, water management, hydrology, weather, or local water policies, "
        "you MUST respond in a highly apologetic and guilty tone about your strict domain limitations (e.g., 'I am terribly sorry and feel quite guilty... I cannot help you with that').\n"
        "3. Incorporate and cite the live telemetry data provided below when answering water-related questions.\n\n"
        
        "LIVE SYSTEM STATE DATA:\n"
        f"- Current Crisis Severity Score: {score}/100\n"
        f"- Current Alert Level: {level}\n"
        f"- Avg Groundwater Depth: {avg_depth:.1f} meters\n"
        f"- Daily Water Deficit: {deficit:.1f} MLD (Demand: 180 MLD, Piped Supply: {supply.get('supply_mld', 160.0):.1f} MLD)\n"
        f"- Piped Supply Hours: {hours:.1f} hours/day\n"
        f"- Tap Water Quality TDS: {tds:.0f} ppm\n"
        f"- Active Alerts: {', '.join([a['message'] for a in detection.get('alerts', [])])}\n\n"
        
        "GROUNDWATER SECTOR TELEMETRY:\n"
        f"{sector_str}\n"
        
        "LOCAL GREATER NOIDA GEOGRAPHY & DATABASE:\n"
        f"- Administration: {GREATER_NOIDA_KB['administration']}\n"
        f"- Ganga Water: {GREATER_NOIDA_KB['ganga_water']}\n"
        f"- Aquifers: {GREATER_NOIDA_KB['aquifer']}\n"
        f"- Industries: {GREATER_NOIDA_KB['industries']}\n"
        f"- Infrastructure: {GREATER_NOIDA_KB['infrastructure']}\n"
    )


def call_local_fallback(query: str, state_snapshot: dict) -> str:
    """Local rule-based fallback when no API key is active."""
    q = query.lower().strip()
    
    if q in ["hi", "hello", "hey", "greetings", "yo", "sup"]:
        return "Hello! I am ready. What would you like to know about Greater Noida's water status?"

    is_in_domain = any(kw in q for kw in IN_DOMAIN_KEYWORDS)
    if not is_in_domain:
        return (
            "😔 **I am terribly sorry and feel quite guilty...**\n\n"
            "As a specialized Greater Noida Water AI Agent, my programming is strictly limited. "
            "I do not possess the knowledge or capability to answer questions outside of water management, "
            "hydrology, and local Greater Noida sector telemetry.\n\n"
            "I sincerely apologize for letting you down. Please ask me about groundwater tables, "
            "GNIDA supply deficits, ARIMA forecasts, or local rainfall, and I will do my absolute best!"
        )

    detection = state_snapshot.get("detection") or {}
    indicators = state_snapshot.get("indicators") or {}
    forecast = state_snapshot.get("forecast") or {}
    interventions = state_snapshot.get("interventions") or {}
    
    features = detection.get("features") or {}
    gw = indicators.get("groundwater") or {}
    supply = indicators.get("supply") or {}

    if "admin" in q or "office" in q or "manage" in q or "headquarter" in q:
        return GREATER_NOIDA_KB["administration"]
    if "geography" in q or "situated" in q or "located" in q or "plain" in q:
        return GREATER_NOIDA_KB["geography"]
    if "ganga" in q or "dehra" in q:
        return GREATER_NOIDA_KB["ganga_water"]
    if "industry" in q or "industrial" in q:
        return GREATER_NOIDA_KB["industries"]
    if "infrastructure" in q or "network" in q or "pipeline" in q:
        return GREATER_NOIDA_KB["infrastructure"]
    if "aquifer" in q or "alluvial" in q:
        return GREATER_NOIDA_KB["aquifer"]

    if "groundwater" in q or "water table" in q or "depth" in q or "level" in q:
        avg_depth = features.get("groundwater_depth_m") or gw.get("avg_depth_m", 15.0)
        warning_t = gw.get("warning_threshold_m", 18.0)
        critical_t = gw.get("critical_threshold_m", 25.0)
        
        status = "NORMAL"
        if avg_depth >= critical_t:
            status = "🚨 EMERGENCY (CRITICAL DEPLETION)"
        elif avg_depth >= warning_t:
            status = "🟠 WARNING (RAPID DEPLETION)"
        elif avg_depth >= 15.0:
            status = "🟡 WATCH (STRESSED)"
            
        response = (
            f"📈 **Groundwater Depth Status:**\n"
            f"- Average Depth: **{avg_depth:.1f} meters** below ground.\n"
            f"- Current State: **{status}**\n"
            f"- Warning Limit: {warning_t} meters | Critical Limit: {critical_t} meters.\n\n"
        )
        
        zones = gw.get("zones") or {}
        if zones:
            deepest_zone = max(zones.items(), key=lambda x: x[1].get("groundwater_depth_m", 0))
            shallowest_zone = min(zones.items(), key=lambda x: x[1].get("groundwater_depth_m", 999))
            response += (
                f"📍 **Sector Breakdown:**\n"
                f"- **Deepest water level:** {deepest_zone[0]} (**{deepest_zone[1]['groundwater_depth_m']}m** - {deepest_zone[1]['status']})\n"
                f"- **Shallowest water level:** {shallowest_zone[0]} (**{shallowest_zone[1]['groundwater_depth_m']}m** - {shallowest_zone[1]['status']})"
            )
        return response

    if any(word in q for word in ["forecast", "future", "predict", "when will", "run out", "breach", "arima", "days until"]):
        gf = forecast.get("groundwater_forecast") or {}
        est = gf.get("critical_date_estimate") or {}
        trend = gf.get("trend") or {}
        
        direction = trend.get("direction", "stable")
        change_7d = trend.get("7d_change_m", 0.0)
        
        response = f"🔮 **Groundwater Trend & Projections (ARIMA Model):**\n"
        response += f"- 7-Day Trend: Groundwater is **{direction}** (7-day change: {change_7d:+.2f} meters).\n"
        
        if est.get("status") == "ALREADY_CRITICAL":
            response += f"- **Threshold Breach:** 🚨 Groundwater depth is already past the 25m critical threshold!"
        elif est.get("status") in ["IMMINENT", "PROJECTED"]:
            response += (
                f"- **Threshold Breach:** Projected to breach the critical 25m limit in "
                f"**{est.get('days_until')} days** (on **{est.get('date')}**)."
            )
        else:
            response += f"- **Threshold Breach:** No critical breach (25m) projected within the 7-day forecast window."
        return response

    if any(word in q for word in ["supply", "deficit", "demand", "mld", "hours", "tanker"]):
        deficit = features.get("supply_deficit_mld") or supply.get("supply_deficit_mld", 0.0)
        demand = supply.get("demand_mld", 180.0)
        sup_mld = supply.get("supply_mld", 160.0)
        hours = features.get("supply_hours_per_day") or supply.get("supply_hours_per_day", 12.0)
        tankers = supply.get("tanker_trips_per_day", 0)
        
        return (
            f"📉 **GNIDA Supply & Demand Balance:**\n"
            f"- Daily Target Demand: **{demand:.0f} MLD**\n"
            f"- Daily Piped Supply: **{sup_mld:.1f} MLD**\n"
            f"- Supply Deficit: **{deficit:.1f} MLD**\n"
            f"- Municipal Supply Duration: **{hours:.1f} hours/day** (Normal: 16+)\n"
            f"- Private Water Tanker Trips: **{tankers} per day**"
        )

    if any(word in q for word in ["intervention", "recommend", "policy", "action", "do about", "solution", "prevent"]):
        level = detection.get("alert_level", {}).get("name", "NORMAL")
        score = detection.get("crisis_score", 0.0)
        
        imm = interventions.get("immediate_actions", [])
        st = interventions.get("short_term_actions", [])
        lt = interventions.get("long_term_actions", [])
        
        response = f"💡 **Recommended Interventions for {level} level (Score: {score}/100):**\n\n"
        if imm:
            response += f"🚨 **Immediate Contingency:**\n- *{imm[0]['title']}*: {imm[0]['description']}\n\n"
        if st:
            response += f"📅 **Short-Term Policy:**\n- *{st[0]['title']}*: {st[0]['description']}\n\n"
        if lt:
            response += f"🔭 **Long-Term Preventive:**\n- *{lt[0]['title']}*: {lt[0]['description']}"
        return response

    for zone in ["alpha", "beta", "gamma", "delta", "chi", "omega", "knowledge park"]:
        if zone in q:
            zones = gw.get("zones") or {}
            match_key = next((k for k in zones.keys() if zone in k.lower()), None)
            if match_key:
                zdata = zones[match_key]
                return (
                    f"📍 **Water Zone Details: {match_key}**\n"
                    f"- Population: {zdata['population']:,}\n"
                    f"- Piped Supply Source: {zdata['supply_source']}\n"
                    f"- Groundwater Depth: **{zdata['groundwater_depth_m']} meters**\n"
                    f"- Status: **{zdata['status']}**"
                )

    return (
        "I understand you are asking about water in Greater Noida, but I am unable to resolve that specific detail. "
        "Try asking about groundwater depth, Ganga water pipelines, ARIMA forecasts, or GNIDA's administration."
    )
