"""Quick sanity check on the trained model."""

import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from model.inference import GridSensePredictor


def main():
    print("Loading predictor...")
    predictor = GridSensePredictor()

    if not predictor.ready:
        print("FAIL: Model not ready. Train first.")
        sys.exit(1)

    for scenario in ["baseline", "heat_dome", "ev_surge_20", "ev_surge_40"]:
        result = predictor.predict(scenario, horizon_hours=24)
        n_breached = sum(result["breached"])
        total_load = sum(result["predicted_load_kw"]) / 1000  # MW
        max_stress = max(result["stress_ratio"])
        print(f"\n{scenario:15s} | Load: {total_load:8.1f} MW | Breached: {n_breached:3d}/123 | Max stress: {max_stress:.2%}")

    print("\nAll scenarios passed.")


if __name__ == "__main__":
    main()
