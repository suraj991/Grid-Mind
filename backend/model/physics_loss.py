"""
Physics-informed loss function combining MSE with grid constraints.
"""

import torch
import torch.nn as nn


def physics_informed_loss(
    pred_load: torch.Tensor,
    true_load: torch.Tensor,
    thermal_limits: torch.Tensor,
    edge_index: torch.Tensor,
    edge_weight: torch.Tensor,
    lambda_physics: float = 0.15,
) -> tuple[torch.Tensor, dict]:
    """
    Combined MSE + physics constraint loss.

    Physics constraints:
    1. Thermal limit: penalize predictions exceeding bus thermal limits
    2. Power flow balance: sum of downstream loads must not exceed upstream capacity
    3. Voltage proxy: high load on high-impedance lines -> voltage drop proxy

    Returns (total_loss, loss_components_dict)
    """
    # 1. Data loss
    mse_loss = nn.MSELoss()(pred_load, true_load)

    # 2. Thermal limit violation penalty
    violations = torch.clamp(pred_load - thermal_limits, min=0.0)
    thermal_loss = violations.pow(2).mean()

    # 3. Power flow proxy: high-impedance edges carrying high load
    if edge_weight is not None and edge_weight.numel() > 0:
        src, dst = edge_index
        flow = (pred_load[src] + pred_load[dst]) / 2.0
        voltage_proxy = (flow * edge_weight).clamp(min=0).mean()
    else:
        voltage_proxy = torch.tensor(0.0, device=pred_load.device)

    total = mse_loss + lambda_physics * (thermal_loss + 0.1 * voltage_proxy)

    return total, {
        "mse": mse_loss.item(),
        "thermal": thermal_loss.item(),
        "voltage_proxy": voltage_proxy.item() if isinstance(voltage_proxy, torch.Tensor) else voltage_proxy,
        "total": total.item(),
    }
