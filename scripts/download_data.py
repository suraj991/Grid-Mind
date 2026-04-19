"""
Run this first: python scripts/download_data.py

Generates all training data and saves to data/synthetic/.
Takes ~2 minutes to run.
Prints summary statistics on completion.
"""

import numpy as np
import pandas as pd
import torch
import networkx as nx
from pathlib import Path
from datetime import datetime, timedelta

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SYNTHETIC_DIR = DATA_DIR / "synthetic"
SYNTHETIC_DIR.mkdir(parents=True, exist_ok=True)

NUM_BUSES = 123
CENTER_LAT = 33.4255
CENTER_LNG = -111.9400
SPREAD_KM = 5.0

# Approximate degrees per km at this latitude
DEG_PER_KM_LAT = 1 / 111.0
DEG_PER_KM_LNG = 1 / (111.0 * np.cos(np.radians(CENTER_LAT)))


def assign_bus_types(n=NUM_BUSES):
    np.random.seed(42)
    types = []
    for i in range(n):
        r = np.random.random()
        if r < 0.60:
            types.append("residential")
        elif r < 0.85:
            types.append("commercial")
        else:
            types.append("industrial")
    return types


def generate_bus_coordinates(n=NUM_BUSES):
    np.random.seed(42)
    coords = np.zeros((n, 2))
    # Lay out on a grid-like pattern with some jitter
    grid_side = int(np.ceil(np.sqrt(n)))
    spacing_km = (2 * SPREAD_KM) / grid_side
    idx = 0
    for row in range(grid_side):
        for col in range(grid_side):
            if idx >= n:
                break
            lat_offset = (row - grid_side / 2) * spacing_km * DEG_PER_KM_LAT
            lng_offset = (col - grid_side / 2) * spacing_km * DEG_PER_KM_LNG
            jitter_lat = np.random.uniform(-0.002, 0.002)
            jitter_lng = np.random.uniform(-0.002, 0.002)
            coords[idx, 0] = CENTER_LAT + lat_offset + jitter_lat
            coords[idx, 1] = CENTER_LNG + lng_offset + jitter_lng
            idx += 1
    return coords


def build_graph(n=NUM_BUSES, bus_types=None):
    np.random.seed(42)
    G = nx.Graph()
    for i in range(n):
        G.add_node(i)

    # Connect in a chain (backbone feeder)
    for i in range(n - 1):
        impedance = np.random.uniform(0.01, 0.15)
        G.add_edge(i, i + 1, weight=impedance)

    # Add lateral branches (realistic distribution topology)
    for i in range(0, n, 5):
        target = min(i + np.random.randint(2, 8), n - 1)
        if not G.has_edge(i, target) and i != target:
            impedance = np.random.uniform(0.02, 0.20)
            G.add_edge(i, target, weight=impedance)

    # Add a few more cross-connections
    for _ in range(20):
        a, b = np.random.randint(0, n, 2)
        if a != b and not G.has_edge(a, b):
            impedance = np.random.uniform(0.01, 0.15)
            G.add_edge(a, b, weight=impedance)

    # Build edge_index and edge_weight
    edges = list(G.edges(data=True))
    src_list, dst_list, weights = [], [], []
    for u, v, d in edges:
        src_list.extend([u, v])
        dst_list.extend([v, u])
        weights.extend([d["weight"], d["weight"]])

    edge_index = torch.tensor([src_list, dst_list], dtype=torch.long)
    edge_weight = torch.tensor(weights, dtype=torch.float32)

    return edge_index, edge_weight


def generate_weather(start="2021-01-01", end="2024-01-01"):
    print("Generating weather data...")
    timestamps = pd.date_range(start, end, freq="h", inclusive="left")
    n = len(timestamps)
    np.random.seed(123)

    temp_f = np.zeros(n)
    humidity = np.zeros(n)
    solar = np.zeros(n)

    for i, ts in enumerate(timestamps):
        month = ts.month
        hour = ts.hour
        day_of_year = ts.dayofyear

        # Seasonal base temperatures (Phoenix, AZ)
        if month in [6, 7, 8, 9]:  # Summer
            daily_high = np.random.uniform(105, 115)
            daily_low = np.random.uniform(85, 95)
        elif month in [12, 1, 2]:  # Winter
            daily_high = np.random.uniform(65, 75)
            daily_low = np.random.uniform(45, 55)
        elif month in [3, 4, 5]:  # Spring
            daily_high = np.random.uniform(80, 95)
            daily_low = np.random.uniform(60, 75)
        else:  # Fall (10, 11)
            daily_high = np.random.uniform(80, 100)
            daily_low = np.random.uniform(60, 80)

        # Diurnal cycle: peak at 3pm (hour 15), low at 5am (hour 5)
        diurnal = 0.5 * (1 + np.cos(2 * np.pi * (hour - 15) / 24))
        temp_f[i] = daily_low + (daily_high - daily_low) * (1 - diurnal)

        # Day-to-day variance
        temp_f[i] += np.random.normal(0, 2.5)

        # Heat dome event: July 10-31, 2023
        if ts.year == 2023 and ts.month == 7 and 10 <= ts.day <= 31:
            temp_f[i] += np.random.uniform(8, 12)

        # Humidity (inverse of temp for AZ - monsoon exception)
        if month in [7, 8]:  # Monsoon
            humidity[i] = np.random.uniform(30, 60)
        else:
            humidity[i] = np.random.uniform(5, 25)

        # Solar irradiance
        if 6 <= hour <= 18:
            solar_peak = 1000 if month in [4, 5, 6, 7, 8] else 700
            solar_frac = np.sin(np.pi * (hour - 6) / 12)
            solar[i] = solar_peak * solar_frac * np.random.uniform(0.8, 1.0)
        else:
            solar[i] = 0.0

    weather_df = pd.DataFrame({
        "timestamp": timestamps,
        "temp_f": np.round(temp_f, 1),
        "humidity_pct": np.round(humidity, 1),
        "solar_irradiance_wm2": np.round(solar, 1),
    })
    return weather_df


def generate_load_array(weather_df, bus_types):
    """Generate load data directly as (T, N) numpy array. Much faster than CSV."""
    print("Generating load traces as array...")
    np.random.seed(456)
    timestamps = weather_df["timestamp"].values
    n_times = len(timestamps)
    n_buses = len(bus_types)

    temp_arr = weather_df["temp_f"].values
    # Pre-compute hours and dows vectorized
    ts_pd = pd.DatetimeIndex(timestamps)
    hours = ts_pd.hour.values
    dows = ts_pd.dayofweek.values

    load_array = np.zeros((n_times, n_buses), dtype=np.float32)

    for bus_id in range(n_buses):
        bt = bus_types[bus_id]
        if bt == "residential":
            base_load = np.random.uniform(15, 25) * 20
        elif bt == "commercial":
            base_load = np.random.uniform(200, 400)
        else:
            base_load = np.random.uniform(800, 1500)

        loads = np.full(n_times, base_load, dtype=np.float64)

        if bt == "residential":
            # Peak factors
            peak = np.ones(n_times)
            peak[(hours >= 7) & (hours <= 9)] = 1.3
            peak[(hours >= 18) & (hours <= 22)] = 1.5
            peak[(hours >= 0) & (hours <= 5)] = 0.6
            loads *= peak

            # Summer AC
            ac_mask = (temp_arr > 95) & (hours >= 12) & (hours <= 20)
            loads[ac_mask] *= 1.4

            # Temp sensitivity
            hot_mask = temp_arr > 95
            loads[hot_mask] *= 1 + 0.025 * (temp_arr[hot_mask] - 95)

        elif bt == "commercial":
            peak = np.full(n_times, 0.25)  # weekend default
            weekday = dows < 5
            peak[weekday & (hours >= 8) & (hours <= 18)] = 1.4
            peak[weekday & ~((hours >= 8) & (hours <= 18))] = 0.4
            loads *= peak

            hot_work = (temp_arr > 95) & (hours >= 10) & (hours <= 18)
            loads[hot_work] *= 1.2

        else:  # industrial
            peak = np.where((hours >= 8) & (hours <= 17), 1.15, 0.9)
            loads *= peak

        # Noise
        noise = np.random.uniform(0.92, 1.08, n_times)
        loads *= noise
        loads = np.maximum(loads, 0)
        load_array[:, bus_id] = loads.astype(np.float32)

        if (bus_id + 1) % 40 == 0:
            print(f"  Generated bus {bus_id + 1}/{n_buses}")

    return load_array


def build_feature_matrix_from_arrays(weather_df, load_array):
    """Build (T, N, 6) feature matrix directly from arrays."""
    print("Building feature matrix...")
    timestamps = weather_df["timestamp"].values
    T, N = load_array.shape

    load_mean = float(load_array.mean())
    load_std = float(load_array.std())
    load_norm = (load_array - load_mean) / load_std

    temp_mean = float(weather_df["temp_f"].mean())
    temp_std = float(weather_df["temp_f"].std())
    temp_norm = ((weather_df["temp_f"].values - temp_mean) / temp_std).astype(np.float32)

    ts_pd = pd.DatetimeIndex(timestamps)
    hours = ts_pd.hour.values.astype(np.float32)
    dows = ts_pd.dayofweek.values.astype(np.float32)

    hour_sin = np.sin(2 * np.pi * hours / 24)
    hour_cos = np.cos(2 * np.pi * hours / 24)
    dow_sin = np.sin(2 * np.pi * dows / 7)
    dow_cos = np.cos(2 * np.pi * dows / 7)

    features = np.zeros((T, N, 6), dtype=np.float32)
    features[:, :, 0] = load_norm
    features[:, :, 1] = temp_norm[:, np.newaxis]
    features[:, :, 2] = hour_sin[:, np.newaxis]
    features[:, :, 3] = hour_cos[:, np.newaxis]
    features[:, :, 4] = dow_sin[:, np.newaxis]
    features[:, :, 5] = dow_cos[:, np.newaxis]

    return features, load_mean, load_std


def main():
    print("=" * 60)
    print("GridSense AZ — Synthetic Data Generator")
    print("=" * 60)

    # 1. Bus types and coordinates
    bus_types = assign_bus_types()
    bus_coords = generate_bus_coordinates()

    type_counts = {}
    for t in bus_types:
        type_counts[t] = type_counts.get(t, 0) + 1
    print(f"\nBus types: {type_counts}")

    # 2. Graph
    print("\nBuilding network graph...")
    edge_index, edge_weight = build_graph(bus_types=bus_types)

    thermal_limits = []
    for bt in bus_types:
        if bt == "residential":
            thermal_limits.append(500.0)
        elif bt == "commercial":
            thermal_limits.append(1200.0)
        else:
            thermal_limits.append(3000.0)

    graph_data = {
        "edge_index": edge_index,
        "edge_weight": edge_weight,
        "bus_coords": torch.tensor(bus_coords, dtype=torch.float32),
        "bus_types": bus_types,
        "thermal_limits_kw": torch.tensor(thermal_limits, dtype=torch.float32),
    }
    torch.save(graph_data, DATA_DIR / "graph.pt")
    print(f"  Saved graph: {edge_index.shape[1]} directed edges")

    # 3. Weather
    weather_df = generate_weather()
    weather_df.to_csv(SYNTHETIC_DIR / "weather_2021_2024.csv", index=False)
    print(f"  Saved weather: {len(weather_df)} hourly records")
    print(f"  Temp range: {weather_df['temp_f'].min():.1f}°F - {weather_df['temp_f'].max():.1f}°F")

    # 4. Load traces (as array, not CSV)
    load_array = generate_load_array(weather_df, bus_types)
    print(f"  Load array shape: {load_array.shape}")

    # 5. Build and save feature matrix
    features, load_mean, load_std = build_feature_matrix_from_arrays(weather_df, load_array)
    feature_data = {
        "features": torch.tensor(features, dtype=torch.float32),
        "load_mean": load_mean,
        "load_std": load_std,
        "timestamps": weather_df["timestamp"].values,
    }
    torch.save(feature_data, DATA_DIR / "features.pt")
    print(f"  Saved feature matrix: {features.shape}")
    print(f"  Load mean: {load_mean:.2f}, std: {load_std:.2f}")

    # Also save load array for scenarios
    torch.save({
        "load_array": torch.tensor(load_array, dtype=torch.float32),
    }, DATA_DIR / "load_array.pt")

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"  Weather file:   {SYNTHETIC_DIR / 'weather_2021_2024.csv'}")
    print(f"  Features file:  {DATA_DIR / 'features.pt'}")
    print(f"  Graph file:     {DATA_DIR / 'graph.pt'}")
    print(f"  Total buses:    {NUM_BUSES}")
    print(f"  Time range:     2021-01-01 to 2024-01-01 ({len(weather_df)} hours)")
    print(f"  Heat dome:      July 10-31, 2023")
    print("=" * 60)
    print("Done! Next: cd backend && python -m model.train")


if __name__ == "__main__":
    main()
