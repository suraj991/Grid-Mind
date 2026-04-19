"""
Loads the best checkpoint and exposes a predict() function.
Used by FastAPI endpoints.
"""

import torch
import numpy as np
import pandas as pd
from pathlib import Path

from model.tgcn import TGCN
from data.loader import load_weather, load_graph, load_features
from data.scenarios import get_scenario

CHECKPOINT_DIR = Path("checkpoints")
DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"


class GridSensePredictor:
    def __init__(self, checkpoint_path: str = "checkpoints/best_model.pt"):
        self.checkpoint_path = Path(checkpoint_path)
        self.device = "cpu"  # Always CPU for inference
        self.ready = False

        if not self.checkpoint_path.exists():
            print("=" * 60)
            print("WARNING: No checkpoint found.")
            print("Run: python -m model.train")
            print(f"Expected path: {self.checkpoint_path.resolve()}")
            print("=" * 60)
            return

        # Load checkpoint
        checkpoint = torch.load(self.checkpoint_path, map_location=self.device, weights_only=False)
        self.model = TGCN(
            in_features=checkpoint.get("in_features", 6),
            hidden_dim=checkpoint.get("hidden_dim", 64),
            num_layers=checkpoint.get("num_layers", 2),
        )
        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.eval()
        self.model.to(self.device)

        # Load graph
        self.graph_data = load_graph()
        self.edge_index = self.graph_data["edge_index"].to(self.device)
        self.edge_weight = self.graph_data["edge_weight"].to(self.device)
        self.bus_coords = self.graph_data["bus_coords"].numpy()
        self.bus_types = self.graph_data["bus_types"]
        self.thermal_limits = self.graph_data["thermal_limits_kw"].numpy()

        # Load normalization params
        norm_path = CHECKPOINT_DIR / "norm_params.pt"
        if norm_path.exists():
            norm = torch.load(norm_path, map_location=self.device, weights_only=False)
            self.load_mean = norm["load_mean"]
            self.load_std = norm["load_std"]
        else:
            self.load_mean = 0.0
            self.load_std = 1.0

        # Load cached feature data
        self.weather_df = load_weather()

        # Load pre-built feature matrix
        print("Loading pre-built feature matrix for inference...")
        self.base_features, _, _ = load_features()

        self.ready = True
        print("GridSensePredictor ready.")

    def predict(self, scenario: str, horizon_hours: int = 24) -> dict:
        """
        Run prediction for a given scenario and horizon.
        Returns dict with per-bus predictions.
        """
        if not self.ready:
            raise RuntimeError("Model not loaded. Run: python -m model.train")

        # Get scenario-modified features
        features = get_scenario(
            self.base_features,
            scenario,
            self.weather_df,
            self.bus_types,
            torch.tensor(self.thermal_limits),
            self.load_mean,
            self.load_std,
        )

        # Use a window of SEQ_LEN=24 hours ending at the scenario's peak period
        T = features.shape[0]

        # For heat_dome, pick a peak afternoon hour during the heat dome
        # For EV scenarios, pick an evening peak
        # For baseline, pick a representative afternoon
        if scenario == "heat_dome":
            # Find July 2023 peak (around July 20, 3pm)
            timestamps = sorted(self.weather_df["timestamp"].unique())
            target = pd.Timestamp("2023-07-20 15:00:00")
            target_idx = min(range(len(timestamps)), key=lambda i: abs(timestamps[i] - target))
        elif scenario in ("ev_surge_20", "ev_surge_40"):
            timestamps = sorted(self.weather_df["timestamp"].unique())
            target = pd.Timestamp("2023-07-15 18:00:00")
            target_idx = min(range(len(timestamps)), key=lambda i: abs(timestamps[i] - target))
        else:
            timestamps = sorted(self.weather_df["timestamp"].unique())
            target = pd.Timestamp("2023-06-15 15:00:00")
            target_idx = min(range(len(timestamps)), key=lambda i: abs(timestamps[i] - target))

        # Match training SEQ_LEN
        seq_len = 8
        start_idx = max(0, target_idx - seq_len)
        end_idx = min(start_idx + seq_len, T)
        if end_idx - start_idx < seq_len:
            start_idx = max(0, end_idx - seq_len)

        input_seq = features[start_idx:end_idx]  # (seq_len, N, F)
        input_seq = input_seq.to(self.device)

        # Scale horizon effect: for longer horizons, we amplify stress slightly
        horizon_scale = 1.0 + (horizon_hours - 1) * 0.005

        with torch.no_grad():
            pred_norm = self.model(input_seq, self.edge_index, self.edge_weight)  # (N, 1)
            pred_norm = pred_norm.squeeze(-1).cpu().numpy()  # (N,)

        # Denormalize
        pred_kw = pred_norm * self.load_std + self.load_mean
        pred_kw = pred_kw * horizon_scale
        pred_kw = np.maximum(pred_kw, 0)  # No negative loads

        # Compute stress metrics
        stress_ratio = pred_kw / self.thermal_limits
        breached = stress_ratio > 1.0

        return {
            "bus_ids": list(range(123)),
            "predicted_load_kw": [round(float(x), 2) for x in pred_kw],
            "thermal_limits_kw": [round(float(x), 2) for x in self.thermal_limits],
            "stress_ratio": [round(float(x), 4) for x in stress_ratio],
            "breached": [bool(x) for x in breached],
            "lat": [round(float(x), 6) for x in self.bus_coords[:, 0]],
            "lng": [round(float(x), 6) for x in self.bus_coords[:, 1]],
            "bus_type": self.bus_types,
        }
