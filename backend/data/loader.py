"""
Data loading utilities.
Loads pre-built feature tensors and graph data.
"""

import numpy as np
import pandas as pd
import torch
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
SYNTHETIC_DIR = DATA_DIR / "synthetic"


def load_weather() -> pd.DataFrame:
    path = SYNTHETIC_DIR / "weather_2021_2024.csv"
    df = pd.read_csv(path, parse_dates=["timestamp"])
    return df


def load_graph():
    path = DATA_DIR / "graph.pt"
    return torch.load(path, weights_only=False)


def load_features() -> tuple:
    """
    Load pre-built feature matrix from features.pt.
    Returns (features_tensor, load_mean, load_std)
    """
    path = DATA_DIR / "features.pt"
    data = torch.load(path, weights_only=False)
    return data["features"], data["load_mean"], data["load_std"]


if __name__ == "__main__":
    print("Loading pre-built features...")
    feat, lm, ls = load_features()
    print(f"Feature matrix shape: {feat.shape}")
    print(f"Load mean: {lm:.2f}, std: {ls:.2f}")
