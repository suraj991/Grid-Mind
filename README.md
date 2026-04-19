# GridSense AZ

Physics-informed spatio-temporal load forecasting for APS-like distribution networks

## Quick start (5 minutes)

### Option A: Docker (recommended)

```bash
git clone <repo>
cd gridsense-az
python scripts/download_data.py    # Generate training data (~2 min)
docker-compose up                  # Starts both services
```

Open: http://localhost:5173

### Option B: Local dev

```bash
# Backend
cd backend
pip install -r requirements.txt
python ../scripts/download_data.py
python -m model.train              # ~45 min CPU, creates checkpoints/best_model.pt
uvicorn main:app --reload

# Frontend (new terminal)
cd frontend
npm install
VITE_API_URL=http://localhost:8000 npm run dev
```

## Architecture

- Model: T-GCN (Temporal Graph Convolutional Network) with physics-informed loss
- Grid: IEEE 123-bus test feeder (Arizona distribution network)
- Scenarios: Baseline, Heat Dome (July 2023), EV Surge 20%, EV Surge 40%
- Backend: FastAPI + PyTorch
- Frontend: React + TypeScript + Leaflet + Recharts

## Key technical differentiator

The physics-informed loss penalizes predictions that violate thermal line limits and power flow constraints, making forecasts physically plausible — not just statistically accurate.

## Scenarios

| Scenario | Description |
|----------|-------------|
| Baseline | Normal operating conditions |
| Heat Dome July 2023 | Simulates the real 2023 Phoenix heat dome (31 consecutive days >110F) |
| EV Surge 20% | 20% EV penetration with NREL EVI-Pro evening charging profile |
| EV Surge 40% | 40% EV penetration — tests grid resilience under high adoption |

## API Endpoints

- `GET /health` — Health check
- `POST /forecast` — Get load forecast for a scenario
- `GET /alerts?scenario=heat_dome` — Get top-10 at-risk feeders with recommended actions
