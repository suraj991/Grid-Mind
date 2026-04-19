"""
Scenario modifiers for stress testing.
Modifies base feature matrices to simulate heat dome and EV surge conditions.
"""

import numpy as np
import torch
import pandas as pd


def _nrel_ev_shape(hour: int) -> float:
    """NREL EVI-Pro inspired charging profile: peak at 6pm, taper by 10pm."""
    if hour < 17 or hour > 22:
        return 0.0
    # Bell curve centered at hour 18
    return np.exp(-0.5 * ((hour - 18) / 1.2) ** 2)


def get_scenario(
    base_features: torch.Tensor,
    scenario_name: str,
    weather_df: pd.DataFrame,
    bus_types: list,
    thermal_limits: torch.Tensor,
    load_mean: float,
    load_std: float,
    penetration: float = 0.20,
) -> torch.Tensor:
    """
    Modify base feature matrix according to scenario.

    Args:
        base_features: (T, N, F) tensor
        scenario_name: "baseline" | "heat_dome" | "ev_surge_20" | "ev_surge_40"
        weather_df: weather DataFrame
        bus_types: list of bus type strings
        thermal_limits: (N,) tensor
        load_mean: mean load for denormalization
        load_std: std load for denormalization
        penetration: EV penetration fraction

    Returns:
        Modified (T, N, F) tensor
    """
    if scenario_name == "baseline":
        return base_features.clone()

    features = base_features.clone()
    T, N, F = features.shape
    timestamps = sorted(weather_df["timestamp"].unique())

    if scenario_name == "heat_dome":
        # Find July 2023 heat dome period indices
        heat_start = pd.Timestamp("2023-07-10")
        heat_end = pd.Timestamp("2023-07-31 23:00:00")

        for t_idx in range(T):
            if t_idx >= len(timestamps):
                break
            ts = timestamps[t_idx]
            if heat_start <= ts <= heat_end:
                # Get original temp and boost it
                orig_temp_norm = features[t_idx, 0, 1].item()
                temp_f_approx = orig_temp_norm * weather_df["temp_f"].std() + weather_df["temp_f"].mean()
                boosted_temp = temp_f_approx + np.random.uniform(8, 12)
                new_temp_norm = (boosted_temp - weather_df["temp_f"].mean()) / weather_df["temp_f"].std()

                for bus_id in range(N):
                    features[t_idx, bus_id, 1] = new_temp_norm

                    if bus_types[bus_id] == "residential":
                        # Scale up load by temperature sensitivity
                        orig_load_norm = features[t_idx, bus_id, 0].item()
                        orig_load = orig_load_norm * load_std + load_mean

                        if boosted_temp > 95:
                            # 2.5% per degree above 95 + extra AC load
                            excess = boosted_temp - 95
                            scale = 1 + 0.025 * excess
                            hour = ts.hour
                            if 12 <= hour <= 20:
                                scale *= 1.4  # AC load
                            orig_load *= scale

                        new_load_norm = (orig_load - load_mean) / load_std
                        features[t_idx, bus_id, 0] = new_load_norm

                    elif bus_types[bus_id] == "commercial":
                        orig_load_norm = features[t_idx, bus_id, 0].item()
                        orig_load = orig_load_norm * load_std + load_mean
                        if boosted_temp > 95:
                            hour = ts.hour
                            if 10 <= hour <= 18:
                                orig_load *= 1.3
                        new_load_norm = (orig_load - load_mean) / load_std
                        features[t_idx, bus_id, 0] = new_load_norm

        return features

    if scenario_name in ("ev_surge_20", "ev_surge_40"):
        if scenario_name == "ev_surge_20":
            pen = 0.20
        else:
            pen = 0.40

        for t_idx in range(T):
            if t_idx >= len(timestamps):
                break
            ts = timestamps[t_idx]
            hour = ts.hour
            ev_factor = _nrel_ev_shape(hour)

            if ev_factor > 0:
                for bus_id in range(N):
                    if bus_types[bus_id] == "residential":
                        orig_load_norm = features[t_idx, bus_id, 0].item()
                        orig_load = orig_load_norm * load_std + load_mean
                        # EV charging adds load proportional to penetration and time shape
                        ev_load = orig_load * pen * ev_factor
                        new_load = orig_load + ev_load
                        features[t_idx, bus_id, 0] = (new_load - load_mean) / load_std

        return features

    raise ValueError(f"Unknown scenario: {scenario_name}")
