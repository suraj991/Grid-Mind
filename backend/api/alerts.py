"""
GET /alerts?scenario=heat_dome

Returns top-10 at-risk feeders with recommended utility actions.
Decision logic:
    stress_ratio > 1.3 -> "storage dispatch"  (critical)
    stress_ratio > 1.1 -> "demand response"   (warning)
    stress_ratio > 0.9 -> "load shift"         (caution)
    else               -> "monitor"            (normal)
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/alerts", tags=["alerts"])


class Alert(BaseModel):
    rank: int
    bus_id: int
    bus_type: str
    stress_pct: float
    predicted_load_kw: float
    thermal_limit_kw: float
    action: str
    severity: str
    lat: float
    lng: float


class AlertsResponse(BaseModel):
    scenario: str
    alerts: list[Alert]
    total_critical: int
    total_warning: int
    total_caution: int


def _classify(stress_ratio: float) -> tuple[str, str]:
    if stress_ratio > 1.3:
        return "storage dispatch", "critical"
    elif stress_ratio > 1.1:
        return "demand response", "warning"
    elif stress_ratio > 0.9:
        return "load shift", "caution"
    else:
        return "monitor", "normal"


@router.get("/", response_model=AlertsResponse)
def get_alerts(scenario: str = "baseline", horizon_hours: int = 24):
    from api.forecast import get_predictor

    predictor = get_predictor()
    if not predictor.ready:
        raise HTTPException(status_code=503, detail="Model not loaded. Run: python -m model.train")

    valid_scenarios = ["baseline", "heat_dome", "ev_surge_20", "ev_surge_40"]
    if scenario not in valid_scenarios:
        raise HTTPException(status_code=400, detail=f"Invalid scenario. Choose from: {valid_scenarios}")

    result = predictor.predict(scenario, horizon_hours)

    # Build alerts sorted by stress ratio (descending)
    bus_data = list(zip(
        result["bus_ids"],
        result["stress_ratio"],
        result["predicted_load_kw"],
        result["thermal_limits_kw"],
        result["bus_type"],
        result["lat"],
        result["lng"],
    ))
    bus_data.sort(key=lambda x: x[1], reverse=True)

    # Top 10
    alerts = []
    total_critical = 0
    total_warning = 0
    total_caution = 0

    for rank_idx, (bus_id, stress, pred, limit, btype, lat, lng) in enumerate(bus_data[:10]):
        action, severity = _classify(stress)
        alerts.append(Alert(
            rank=rank_idx + 1,
            bus_id=bus_id,
            bus_type=btype,
            stress_pct=round(stress * 100, 1),
            predicted_load_kw=round(pred, 2),
            thermal_limit_kw=round(limit, 2),
            action=action,
            severity=severity,
            lat=lat,
            lng=lng,
        ))

    # Count all buses (not just top 10)
    for _, stress, *_ in bus_data:
        _, severity = _classify(stress)
        if severity == "critical":
            total_critical += 1
        elif severity == "warning":
            total_warning += 1
        elif severity == "caution":
            total_caution += 1

    return AlertsResponse(
        scenario=scenario,
        alerts=alerts,
        total_critical=total_critical,
        total_warning=total_warning,
        total_caution=total_caution,
    )
