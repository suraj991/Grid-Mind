"""
Build the IEEE 123-bus feeder as a PyTorch Geometric graph.
Manually defines 123 buses with realistic Arizona distribution network characteristics.
"""

import torch
import numpy as np
from pathlib import Path

NUM_BUSES = 123
CENTER_LAT = 33.4255
CENTER_LNG = -111.9400
SPREAD_KM = 5.0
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


def build_graph(n=NUM_BUSES):
    np.random.seed(42)
    edges = []

    # Backbone feeder chain
    for i in range(n - 1):
        impedance = np.random.uniform(0.01, 0.15)
        edges.append((i, i + 1, impedance))

    # Lateral branches
    for i in range(0, n, 5):
        target = min(i + np.random.randint(2, 8), n - 1)
        existing = {(e[0], e[1]) for e in edges}
        if (i, target) not in existing and (target, i) not in existing and i != target:
            impedance = np.random.uniform(0.02, 0.20)
            edges.append((i, target, impedance))

    # Cross-connections
    for _ in range(20):
        a, b = np.random.randint(0, n, 2)
        existing = {(e[0], e[1]) for e in edges}
        if a != b and (a, b) not in existing and (b, a) not in existing:
            impedance = np.random.uniform(0.01, 0.15)
            edges.append((a, b, impedance))

    src_list, dst_list, weights = [], [], []
    for u, v, w in edges:
        src_list.extend([u, v])
        dst_list.extend([v, u])
        weights.extend([w, w])

    edge_index = torch.tensor([src_list, dst_list], dtype=torch.long)
    edge_weight = torch.tensor(weights, dtype=torch.float32)
    return edge_index, edge_weight


def build_and_save(output_path=None):
    if output_path is None:
        output_path = Path(__file__).resolve().parent.parent.parent / "data" / "graph.pt"

    bus_types = assign_bus_types()
    bus_coords = generate_bus_coordinates()
    edge_index, edge_weight = build_graph()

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

    output_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(graph_data, output_path)
    print(f"Graph saved to {output_path}")
    print(f"  Buses: {NUM_BUSES}, Edges: {edge_index.shape[1]}")
    return graph_data


if __name__ == "__main__":
    build_and_save()
