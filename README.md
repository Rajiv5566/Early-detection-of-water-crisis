# Greater Noida Water Crisis — AI Early Warning & Intervention System
## Data Science Bootcamp Project

---

## Project Topic
**"Detect emerging crises before they become severe and recommend evidence-based interventions."**
**Case Study: Greater Noida Groundwater Depletion & Supply Deficit**

---

## Project Structure

```
Bootcamp 2/
│
├── agent/                        ← SECTOR 1: AI Agent Core (Brain)
│   ├── data_fetcher.py           - Ingests Greater Noida weather (Open-Meteo) & CGWB groundwater depth model
│   ├── crisis_detector.py        - Z-Score + Isolation Forest ML anomaly detection
│   ├── forecaster.py             - ARIMA 7-day groundwater table depth forecasting
│   ├── intervention_engine.py    - Policy database (sealing illegal wells, STP reuse, RWH audits)
│   └── agent.py                  - Main orchestrator loop (runs every 30s)
│
├── api/                          ← SECTOR 2: REST API Bridge
│   └── server.py                 - Flask API server (serves dashboard + JSON endpoints)
│
├── dashboard/                    ← SECTOR 3: Interactive Web Dashboard
│   ├── index.html                - Main UI layout (groundwater indicators, warning banners)
│   ├── style.css                 - Glassmorphism dark theme + animations
│   └── app.js                    - Real-time Chart.js renderers + API polling
│
├── data/                         ← SECTOR 4: Data & Outputs
│   └── (generated CSVs and logs go here)
│
├── greater_noida_water_analysis.ipynb ← SECTOR 5: Jupyter Notebook (Data Science Analysis)
├── requirements.txt              ← Python dependencies list
├── run.bat                       ← One-click launcher (double-click to start!)
└── README.md                     ← This file
```

---

## ML / Data Science Techniques Used

| Technique | Library | Purpose |
|---|---|---|
| Z-Score Thresholding | NumPy | Individual indicator anomaly scoring |
| Isolation Forest | scikit-learn | Multivariate anomaly detection (unsupervised ML) |
| ARIMA (2,1,2) | statsmodels | 7-day time series forecasting |
| Weighted Composite Score | NumPy | Overall crisis severity scoring (0–100) |
| Rule-based Reasoning | Python | Evidence-based intervention mapping |

---

## Data Sources

| Source | Data | Cost |
|---|---|---|
| Open-Meteo API | Greater Noida weather forecast + 30-day average rainfall | FREE |
| CGWB Historical Model | Groundwater depth (Beta/Delta/Alpha sectors) — CGWB trends | Statistical |
| GNIDA Supply Reports | Piped water supply, deficit MLD, smart meters | Statistical |

---

## How to Run

### Option 1 — Double-click (easiest)
Double-click **`run.bat`** in this folder.

### Option 2 — Manual
```bash
C:\Users\Admin\AppData\Local\Python\bin\python3.exe api/server.py
```

Then open your browser at:
**http://localhost:5000**
