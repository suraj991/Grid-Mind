from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.forecast import router as forecast_router
from api.alerts import router as alerts_router

app = FastAPI(title="GridSense AZ API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(forecast_router)
app.include_router(alerts_router)


@app.get("/health")
def health():
    return {"status": "ok", "model": "T-GCN v1"}
