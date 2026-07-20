"""
intervention_engine.py — Policy-oriented, evidence-based recommendations database for Greater Noida
Provides contextually prioritized interventions based on the current groundwater & supply crisis level.
"""

# Evidence-based interventions for Greater Noida Water Crisis
INTERVENTIONS_DATABASE = [
    # ─── IMMEDIATE / EMERGENCY (For Critical Level) ──────────────────────────
    {
        "id": "GN-IM-01",
        "title": "Borewell Sealing & Extraction Restrictions",
        "category": "Immediate Regulation",
        "priority": "CRITICAL",
        "description": "GNIDA to seal unauthorized borewells in highly depleted sectors (e.g. Beta/Delta/Chi sectors) and restrict extraction limits to emergency drinking needs only.",
        "estimated_impact": "Save ~15-20 MLD groundwater draft immediately",
        "implementation_time": "1-3 days",
        "cost_estimate": "Low (administrative enforcement)",
        "evidence_level": "High",
        "source": "CGWB Regulation Guidelines / NGT (National Green Tribunal) Orders"
    },
    {
        "id": "GN-IM-02",
        "title": "GNIDA Emergency Ganga Water Pipeline Diversion",
        "category": "Emergency Supply",
        "priority": "CRITICAL",
        "description": "Increase Ganga water supply mix by coordinating with UP Jal Nigam to divert additional raw water allocations from the Dehra treatment plant conduit.",
        "estimated_impact": "Increase supply by ~30 MLD",
        "implementation_time": "2-5 days",
        "cost_estimate": "Medium",
        "evidence_level": "Medium",
        "source": "GNIDA Master Plan 2031 / UP Water Policy"
    },
    {
        "id": "GN-IM-03",
        "title": "Sector-wise Water Rationing Schedule",
        "category": "Immediate Demand Management",
        "priority": "HIGH",
        "description": "Ration supply from GNIDA tubewells to 2 hours in the morning and 2 hours in the evening. Mandate low pressure in supply grids to prevent pipeline losses.",
        "estimated_impact": "Reduce domestic consumption by ~25%",
        "implementation_time": "1 day",
        "cost_estimate": "Negligible",
        "evidence_level": "High",
        "source": "CPHEEO Manual on Water Supply"
    },
    {
        "id": "GN-IM-04",
        "title": "Mandatory STP Water for Green Belts & Parks",
        "category": "Immediate Diversion",
        "priority": "HIGH",
        "description": "Completely ban the use of groundwater/drinking water for horticulture and park maintenance in Greater Noida. Deploy GNIDA treated sewage water tankers.",
        "estimated_impact": "Preserve ~12 MLD groundwater",
        "implementation_time": "3-5 days",
        "cost_estimate": "Low",
        "evidence_level": "High",
        "source": "UP Treated Waste Water Reuse Policy"
    },

    # ─── SHORT-TERM (For Warning / Watch Level) ──────────────────────────────
    {
        "id": "GN-ST-01",
        "title": "Acoustic Leak Detection & Repair Campaign",
        "category": "Infrastructure Maintenance",
        "priority": "MEDIUM",
        "description": "Deploy acoustic sensor surveys across Sector Alpha, Beta, Delta distribution pipes to identify and repair high-volume underground line leaks.",
        "estimated_impact": "Recover 8-10% of total supply (non-revenue water)",
        "implementation_time": "2-4 weeks",
        "cost_estimate": "Medium",
        "evidence_level": "High",
        "source": "World Bank NRW Reduction Best Practices"
    },
    {
        "id": "GN-ST-02",
        "title": "Water Metering & Dynamic Tariffs for Bulk Consumers",
        "category": "Policy & Demand",
        "priority": "MEDIUM",
        "description": "Install telemetry-based smart water meters for group housing societies, universities, and IT parks. Impose high tariffs for consumption exceeding 135 LPCD.",
        "estimated_impact": "15-20% drop in bulk demand",
        "evidence_level": "High",
        "implementation_time": "1-3 months",
        "cost_estimate": "High (subsidized by GNIDA)",
        "source": "Delhi/Noida Water Board Tariff Studies"
    },
    {
        "id": "GN-ST-03",
        "title": "Retrofitting Recharge Shafts in Stormwater Drains",
        "category": "Infrastructure Recharge",
        "priority": "MEDIUM",
        "description": "Install vertical artificial recharge shafts inside existing concrete stormwater drains to channel monsoon runoff back into the shallow aquifer.",
        "estimated_impact": "Recharge ~2.5 million cubic meters annually",
        "implementation_time": "1-2 months",
        "cost_estimate": "Medium",
        "evidence_level": "High",
        "source": "CGWB Artificial Recharge Master Plan"
    },
    {
        "id": "GN-ST-04",
        "title": "Industrial Water Auditing & STP Mandate",
        "category": "Industrial Regulation",
        "priority": "MEDIUM",
        "description": "Conduct mandatory water consumption audits for electronics manufacturing and data center zones in Greater Noida. Enforce 100% zero liquid discharge (ZLD).",
        "estimated_impact": "Reduce industrial groundwater dependency by 35%",
        "implementation_time": "2-3 months",
        "cost_estimate": "Low (borne by industries)",
        "evidence_level": "High",
        "source": "UP Pollution Control Board (UPPCB) Norms"
    },

    # ─── LONG-TERM (For Watch / Normal Level) ────────────────────────────────
    {
        "id": "GN-LT-01",
        "title": "Enforcement of Rainwater Harvesting (RWH) Bylaws",
        "category": "Policy & Infrastructure",
        "priority": "LOW",
        "description": "Mandate RWH completion certificates for all residential complexes, high-rises, and commercial plots. GNIDA to levy high penalties on non-compliant societies.",
        "estimated_impact": "Direct aquifer recharge boost of 15% of annual rainfall",
        "implementation_time": "6-12 months",
        "cost_estimate": "Low (regulatory enforcement)",
        "evidence_level": "High",
        "source": "Model Building Bye-Laws / CGWA Guidelines"
    },
    {
        "id": "GN-LT-02",
        "title": "Wetland Restoration & Hindon Floodplain Recharge",
        "category": "Ecological Restoration",
        "priority": "LOW",
        "description": "Restore natural wetlands in Surajpur Wetland Forest and along Hindon river floodplains to act as natural sponge zones for localized water table recharge.",
        "estimated_impact": "Rise in water table by 1-2 meters over 3 years",
        "implementation_time": "1-2 years",
        "cost_estimate": "High",
        "evidence_level": "High",
        "source": "Ramsar Conservation Guidelines / Yamuna Monitoring Committee"
    },
    {
        "id": "GN-LT-03",
        "title": "Dual-Pipeline Plumbing in New Noida Sector Developments",
        "category": "Infrastructure Development",
        "priority": "LOW",
        "description": "Amend building codes to require dual-pipeline plumbing (potable vs recycled flushing water) for all upcoming builder flats and sectors in Greater Noida.",
        "estimated_impact": "Reduce freshwater demand by 40% in new zones",
        "implementation_time": "2-3 years",
        "cost_estimate": "High (private developer cost)",
        "evidence_level": "High",
        "source": "CPWD Guidelines / National Building Code of India"
    },
    {
        "id": "GN-LT-04",
        "title": "Community-Led Water Security Plans (Water Panchayats)",
        "category": "Community Engagement",
        "priority": "LOW",
        "description": "Establish sector-level and village-level water committees to monitor groundwater levels, manage local rain structures, and promote household water saving.",
        "estimated_impact": "8-12% behavioral reduction in water consumption",
        "implementation_time": "6 months",
        "cost_estimate": "Low",
        "evidence_level": "Medium",
        "source": "Jal Jeevan Mission / Atal Bhujal Yojana"
    }
]


def prioritize_interventions(crisis_score: float, alert_level_name: str, indicators: dict) -> dict:
    """
    Filter and rank interventions based on Greater Noida's crisis level.
    Higher relevance score indicates closer alignment with current issues.
    """
    prioritized = []
    level = alert_level_name.upper()

    gw = indicators.get("groundwater", {})
    supply = indicators.get("supply", {})

    depth = gw.get("avg_depth_m", 15.0)
    deficit = supply.get("supply_deficit_mld", 20.0)
    tds = supply.get("water_tds_ppm", 500.0)

    for iv in INTERVENTIONS_DATABASE:
        score = 50  # Base relevance

        # Priority multiplier
        if level == "CRITICAL":
            if iv["priority"] == "CRITICAL":
                score += 35
            elif iv["priority"] == "HIGH":
                score += 20
            else:
                score -= 10
        elif level == "WARNING":
            if iv["priority"] == "HIGH":
                score += 30
            elif iv["priority"] == "MEDIUM":
                score += 20
            elif iv["priority"] == "CRITICAL":
                score += 10
            else:
                score -= 5
        elif level == "WATCH":
            if iv["priority"] == "MEDIUM":
                score += 30
            elif iv["priority"] == "LOW":
                score += 15
            else:
                score -= 5
        else:  # NORMAL
            if iv["priority"] == "LOW":
                score += 30
            else:
                score -= 15

        # Factor-based dynamic adjustments
        # Depleted groundwater triggers recharge/well regulation
        if depth > 20.0 and ("Borewell" in iv["title"] or "Recharge" in iv["title"] or "Rainwater" in iv["title"]):
            score += 15

        # Deficits triggers rationing and alternative piping
        if deficit > 50.0 and ("Rationing" in iv["title"] or "Ganga" in iv["title"] or "STP" in iv["title"]):
            score += 15

        # TDS triggers water audits or alternative water inputs
        if tds > 800 and ("STP" in iv["title"] or "Ganga" in iv["title"]):
            score += 10

        # Cap score between 0 and 100
        relevance = int(min(100, max(0, score)))

        prioritized.append({
            **iv,
            "relevance_score": relevance
        })

    # Sort by relevance score descending
    prioritized.sort(key=lambda x: x["relevance_score"], reverse=True)

    # Classify into UI-friendly buckets
    immediate_actions = [x for x in prioritized if x["implementation_time"] in ["1 day", "1-3 days", "2-5 days", "3-5 days"]]
    short_term_actions = [x for x in prioritized if "month" in x["implementation_time"] or "weeks" in x["implementation_time"]]
    long_term_actions = [x for x in prioritized if "year" in x["implementation_time"] or "years" in x["implementation_time"]]

    return {
        "crisis_level": level,
        "crisis_score": crisis_score,
        "total_interventions": len(prioritized),
        "immediate_actions": immediate_actions,
        "short_term_actions": short_term_actions,
        "long_term_actions": long_term_actions
    }
