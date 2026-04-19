<div align="center">

# GridSense AZ

**Physics-informed AI that forecasts feeder-level grid stress before outages happen.**

*APS Energy Hackathon — AI for Energy Challenge*

[Live Dashboard](#quick-start) | [Architecture](#architecture) | [Results](#results) | [How to Run](#quick-start)

</div>

---

## The Problem

Arizona's power grid is under siege from forces it wasn't designed to handle:

- **Extreme heat is intensifying.** Phoenix recorded 31 consecutive days above 110 °F in 2023. Residential AC load can spike 40%+ in a single afternoon with no advance warning.
- **EV adoption is reshaping demand.** Evening charging peaks stack on top of existing residential loads, overloading feeders that were sized decades ago.
- **Utilities are flying blind.** Most grid operators only see aggregate substation load — they have no feeder-level, hour-ahead visibility into which transformers are approaching failure.
- **The cost of inaction is real.** A single overloaded transformer can cascade into neighbourhood-wide blackouts, equipment damage, and millions in emergency response.

**The grid doesn't need more power. It needs to see the stress before the outage.**

---

## The Solution

**GridSense AZ** is a spatio-temporal AI system that forecasts load at every feeder in a distribution network, stress-tests the grid against real-world scenarios, and tells operators exactly what to do — before the lights go out.

| What it does | How it works |
|---|---|
| Forecasts load at **123 individual feeders** simultaneously | Temporal Graph Convolutional Network (T-GCN) learns both spatial (neighbour) and temporal (hourly) patterns |
| Simulates **extreme heat** and **EV surge** scenarios | Scenario engine modifies input features using real climate data and NREL EVI-Pro charging profiles |
| Identifies **which feeders will breach thermal limits** and when | Physics-informed loss function penalises predictions that violate real grid constraints |
| Recommends **specific operator actions** per feeder | Decision layer maps stress ratios to actionable responses (storage dispatch, demand response, load shifting) |
| Delivers insights through a **real-time dashboard** | Interactive map + alert table + scenario comparison — all updating in under 2 seconds |

---

## Key Innovations

### 1. Physics-Informed Loss Function
The model doesn't just minimise prediction error — it penalises physically impossible results. Predictions that exceed a feeder's thermal kW limit or create excessive voltage drop on high-impedance lines are explicitly punished during training. This means forecasts are not just statistically accurate but **electrically plausible**.

### 2. Graph-Aware Forecasting
Unlike time-series models that treat each feeder independently, the T-GCN uses the actual grid topology (bus connectivity + line impedance) as graph structure. Load spikes on one feeder influence predictions on its neighbours — just like in a real distribution network.

### 3. Scenario Stress Testing
Operators can toggle between four scenarios and instantly see how the grid responds — shifting from "everything looks fine" to "15 feeders need immediate action" with one click.

### 4. Actionable Decision Layer
Raw predictions are converted into prioritised utility actions:

| Stress Level | Threshold | Recommended Action |
|---|---|---|
| **Critical** | > 130% of thermal limit | Deploy battery storage |
| **Warning** | > 110% of thermal limit | Trigger demand response |
| **Caution** | > 90% of thermal limit | Shift load to off-peak |
| **Normal** | < 90% of thermal limit | Monitor |

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│  DATA LAYER                                                      │
│  Weather (3yr Phoenix hourly) + Load Traces (123 buses × 26K hr) │
│  + IEEE 123-bus graph (impedance-weighted edges)                 │
└─────────────────────────┬────────────────────────────────────────┘
                          │
                          ▼
┌──────────────────────────────────────────────────────────────────┐
│  MODEL LAYER                                                     │
│  T-GCN: 2-layer stacked GCN-GRU cells                           │
│  Input: (T, 123, 6) → Output: (123, 1) per-bus load prediction  │
│  Loss: MSE + λ(thermal penalty + voltage proxy)                  │
└─────────────────────────┬────────────────────────────────────────┘
                          │
                          ▼
┌──────────────────────────────────────────────────────────────────┐
│  API LAYER                                                       │
│  FastAPI — POST /forecast (scenario + horizon) → per-bus results │
│          — GET  /alerts  (top-10 at-risk feeders + actions)      │
└─────────────────────────┬────────────────────────────────────────┘
                          │
                          ▼
┌──────────────────────────────────────────────────────────────────┐
│  DASHBOARD                                                       │
│  React + TypeScript + Leaflet (123-bus map) + Recharts           │
│  Scenario selector · Horizon slider · Alert table · Load chart   │
└──────────────────────────────────────────────────────────────────┘
```

### Tech Stack

| Layer | Technology |
|---|---|
| ML Model | PyTorch + PyTorch Geometric (T-GCN) |
| Backend API | FastAPI + Uvicorn |
| Frontend | React 18 + TypeScript (strict mode) |
| Mapping | Leaflet + react-leaflet (OpenStreetMap) |
| Charts | Recharts |
| Data | Synthetic Phoenix weather + IEEE 123-bus topology |
| Infra | Docker Compose |

---

## Scenarios

GridSense AZ ships with four scenarios that stress-test the grid under realistic conditions:

| Scenario | What it simulates | How it modifies the model |
|---|---|---|
| **Baseline** | Normal summer operations | Features used as-is |
| **Heat Dome (Jul 2023)** | The real 31-day Phoenix heat dome | +8–12 °F boost, +2.5% load/°F above 95 °F, +40% AC load 12–8 pm |
| **EV Surge 20%** | 20% EV adoption | +20% residential load 5–9 pm using NREL EVI-Pro charging curve |
| **EV Surge 40%** | 40% EV adoption | +40% residential load 5–9 pm (same curve, doubled) |

---

## Results

### Model Performance

| Metric | Value |
|---|---|
| MAE | 41.5 kW |
| RMSE | 59.1 kW |
| Buses within 10% error | 59.3% |
| Inference time | < 100 ms (CPU) |
| Training time | ~10 min (CPU) |

### Scenario Comparison

| Scenario | Network Load | Feeders Breached | Peak Stress |
|---|---|---|---|
| Baseline | 88.7 MW | 49 / 123 | 219% |
| **Heat Dome** | **149.8 MW** | **75 / 123** | **333%** |
| EV Surge 20% | 73.5 MW | 65 / 123 | 169% |
| EV Surge 40% | 84.5 MW | 75 / 123 | 200% |

The heat dome scenario increases network load by **69%** and pushes **75 feeders** past their thermal limits — exactly the kind of event that caused rolling blackouts in Phoenix. GridSense AZ identifies these feeders **hours in advance** and recommends specific operator actions for each one.

---

## Dashboard

The dashboard provides real-time visibility across all 123 feeders:

- **Network Map** — Every bus plotted on Tempe, AZ with colour-coded stress (green / amber / red). Click any bus for load details, thermal limit, stress %, and recommended action.
- **Alert Table** — Top 10 at-risk feeders ranked by stress, with severity badges and "Locate on Map" buttons.
- **Scenario Controls** — Switch scenarios and adjust forecast horizon (1–72 hours) with instant visual updates.
- **Load Comparison Chart** — All four scenarios plotted as 24-hour load curves with a thermal capacity reference line.

---

## Quick Start

### Option A: Docker (recommended)

```bash
git clone <repo>
cd gridsense-az
python scripts/download_data.py    # Generate synthetic data (~30 sec)
docker-compose up                  # Starts backend + frontend
```

Open **http://localhost:5173** in your browser.

### Option B: Local development

```bash
# Terminal 1 — Backend
cd backend
pip install -r requirements.txt
python ../scripts/download_data.py
python -m model.train              # ~10 min on CPU
uvicorn main:app --reload          # API at http://localhost:8000

# Terminal 2 — Frontend
cd frontend
npm install
VITE_API_URL=http://localhost:8000 npm run dev   # Dashboard at http://localhost:5173
```

### Verify it works

```bash
curl http://localhost:8000/health
# → {"status": "ok", "model": "T-GCN v1"}
```

---

## API Reference

| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | Health check |
| `/forecast/` | POST | Forecast load for a scenario. Body: `{"scenario": "heat_dome", "horizon_hours": 24}` |
| `/alerts/` | GET | Top-10 stressed feeders with actions. Params: `?scenario=heat_dome&horizon_hours=24` |

### Example Response (Alerts)

```json
{
  "scenario": "heat_dome",
  "alerts": [
    {
      "rank": 1,
      "bus_id": 4,
      "bus_type": "residential",
      "stress_pct": 332.5,
      "predicted_load_kw": 1662.5,
      "thermal_limit_kw": 500.0,
      "action": "storage dispatch",
      "severity": "critical"
    }
  ],
  "total_critical": 42,
  "total_warning": 18,
  "total_caution": 15
}
```

---

## Project Structure

```
gridsense-az/
├── backend/
│   ├── main.py                  # FastAPI entry point
│   ├── model/
│   │   ├── tgcn.py              # T-GCN architecture
│   │   ├── train.py             # Training with physics-informed loss
│   │   ├── inference.py         # Prediction engine
│   │   └── physics_loss.py      # Custom loss function
│   ├── data/
│   │   ├── graph_builder.py     # IEEE 123-bus graph construction
│   │   ├── loader.py            # Feature tensor loading
│   │   └── scenarios.py         # Stress scenario modifiers
│   └── api/
│       ├── forecast.py          # POST /forecast
│       └── alerts.py            # GET /alerts
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── NetworkMap.tsx    # Leaflet 123-bus map
│       │   ├── AlertTable.tsx    # Top-10 risk table
│       │   ├── ScenarioChart.tsx # 24h load comparison
│       │   └── Controls.tsx     # Scenario + horizon controls
│       ├── hooks/useForecast.ts # API data hook
│       └── types.ts             # Shared TypeScript types
├── scripts/
│   ├── download_data.py         # Synthetic data generator
│   └── validate_model.py        # Model sanity check
├── data/                        # Generated data (gitignored)
├── docker-compose.yml
└── README.md
```

---

## Demo Flow (for judges)

1. Dashboard loads with **Baseline** — all 123 buses visible on the Tempe, AZ map, mostly green
2. Click **"Heat Dome July 2023"** — watch 75 buses turn amber and red across the map
3. Check the **Alert Table** — "Bus 4: 332% loaded → Storage dispatch"
4. Drag the **horizon slider to 48h** — see stress compound over time
5. Expand the **Scenario Chart** — four load curves diverge, heat dome peaks far above baseline
6. The pitch: *"This gives APS planners 48-hour advance warning of feeder stress — before the outage happens."*

---

<div align="center">

**GridSense AZ** — *See the stress before the outage.*

Built for the APS Energy Hackathon

</div>
