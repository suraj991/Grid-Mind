"""
T-GCN (Temporal Graph Convolutional Network) architecture.
Graph convolution replaces linear transforms in GRU cells.
"""

import torch
import torch.nn as nn
from torch_geometric.nn import GCNConv


class TGCNCell(nn.Module):
    """Single T-GCN cell: graph conv replaces the linear transform in GRU."""

    def __init__(self, in_channels: int, out_channels: int):
        super().__init__()
        self.in_channels = in_channels
        self.out_channels = out_channels
        # Reset gate
        self.conv_r = GCNConv(in_channels + out_channels, out_channels)
        # Update gate
        self.conv_u = GCNConv(in_channels + out_channels, out_channels)
        # Candidate
        self.conv_c = GCNConv(in_channels + out_channels, out_channels)

    def forward(self, x: torch.Tensor, h: torch.Tensor, edge_index: torch.Tensor, edge_weight: torch.Tensor = None) -> torch.Tensor:
        # x: (N, in_channels), h: (N, out_channels)
        xh = torch.cat([x, h], dim=1)
        r = torch.sigmoid(self.conv_r(xh, edge_index, edge_weight))
        u = torch.sigmoid(self.conv_u(xh, edge_index, edge_weight))
        xrh = torch.cat([x, r * h], dim=1)
        c = torch.tanh(self.conv_c(xrh, edge_index, edge_weight))
        h_new = (1 - u) * h + u * c
        return h_new


class TGCN(nn.Module):
    """
    Temporal Graph Convolutional Network.
    Input: x of shape (T, N, F)
    Output: predictions of shape (N, 1) — next timestep load per bus
    """

    def __init__(self, in_features: int = 6, hidden_dim: int = 64, num_layers: int = 2, dropout: float = 0.1):
        super().__init__()
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers

        self.cells = nn.ModuleList()
        for i in range(num_layers):
            in_ch = in_features if i == 0 else hidden_dim
            self.cells.append(TGCNCell(in_ch, hidden_dim))

        self.dropout = nn.Dropout(dropout)
        self.output_fc = nn.Linear(hidden_dim, 1)

    def forward(self, x: torch.Tensor, edge_index: torch.Tensor, edge_weight: torch.Tensor = None) -> torch.Tensor:
        # x: (T, N, F)
        T, N, F = x.shape

        # Initialize hidden states
        h = [torch.zeros(N, self.hidden_dim, device=x.device) for _ in range(self.num_layers)]

        for t in range(T):
            x_t = x[t]  # (N, F)
            for layer_idx, cell in enumerate(self.cells):
                h[layer_idx] = cell(x_t, h[layer_idx], edge_index, edge_weight)
                x_t = self.dropout(h[layer_idx])

        # Final prediction from last hidden state
        out = self.output_fc(h[-1])  # (N, 1)
        return out
