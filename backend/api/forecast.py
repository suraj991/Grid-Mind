from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/forecast", tags=["forecast"])

# Lazy-loaded predictor
_predictor = None


def get_predictor():
    global _predictor
    if _predictor is None:
        from model.inference import GridSensePredictor
        _predictor = GridSensePredictor()
    return _predictor


class ForecastRequest(BaseModel):
    scenario: str = "baseline"
    horizon_hours: int = 24


class ForecastResponse(BaseModel):
    bus_ids: list[int]
    predicted_load_kw: list[float]
    thermal_limits_kw: list[float]
    stress_ratio: list[float]
    breached: list[bool]
    lat: list[float]
    lng: list[float]
    bus_type: list[str]
    scenario: str
    horizon_hours: int
    total_network_load_kw: float
    num_breached_buses: int


@router.post("/", response_model=ForecastResponse)
def post_forecast(req: ForecastRequest):
    predictor = get_predictor()
    if not predictor.ready:
        raise HTTPException(status_code=503, detail="Model not loaded. Run: python -m model.train")

    valid_scenarios = ["baseline", "heat_dome", "ev_surge_20", "ev_surge_40"]
    if req.scenario not in valid_scenarios:
        raise HTTPException(status_code=400, detail=f"Invalid scenario. Choose from: {valid_scenarios}")

    if not 1 <= req.horizon_hours <= 72:
        raise HTTPException(status_code=400, detail="horizon_hours must be between 1 and 72")

    result = predictor.predict(req.scenario, req.horizon_hours)

    total_load = sum(result["predicted_load_kw"])
    num_breached = sum(result["breached"])

    return ForecastResponse(
        bus_ids=result["bus_ids"],
        predicted_load_kw=result["predicted_load_kw"],
        thermal_limits_kw=result["thermal_limits_kw"],
        stress_ratio=result["stress_ratio"],
        breached=result["breached"],
        lat=result["lat"],
        lng=result["lng"],
        bus_type=result["bus_type"],
        scenario=req.scenario,
        horizon_hours=req.horizon_hours,
        total_network_load_kw=round(total_load, 2),
        num_breached_buses=num_breached,
    )
