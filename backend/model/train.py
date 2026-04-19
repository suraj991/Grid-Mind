"""
Usage: python -m model.train

Trains T-GCN on synthetic AZ load + weather data.
Saves best checkpoint to checkpoints/best_model.pt
"""

import sys
import torch
import numpy as np
from pathlib import Path
from torch.utils.data import Dataset, DataLoader

from model.tgcn import TGCN
from model.physics_loss import physics_informed_loss
from data.loader import load_graph, load_features

sys.stdout.reconfigure(line_buffering=True)

# Config
SEQ_LEN = 8          # 8 timesteps of history
HIDDEN_DIM = 32
NUM_LAYERS = 2
BATCH_SIZE = 16
EPOCHS = 30
LR = 1e-3
LAMBDA_PHYSICS = 0.15
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
CHECKPOINT_DIR = Path("checkpoints")
CHECKPOINT_DIR.mkdir(exist_ok=True)


class TimeSeriesDataset(Dataset):
    """Lazy dataset that creates sequences on-the-fly to save memory."""

    def __init__(self, feature_matrix: torch.Tensor, seq_len: int = 12):
        self.data = feature_matrix  # (T, N, F)
        self.seq_len = seq_len
        self.n_samples = feature_matrix.shape[0] - seq_len

    def __len__(self):
        return self.n_samples

    def __getitem__(self, idx):
        x = self.data[idx : idx + self.seq_len]  # (seq_len, N, F)
        y = self.data[idx + self.seq_len, :, 0]  # (N,) - next step load
        return x, y


def train():
    print(f"Device: {DEVICE}")
    print("Loading data...")

    # 1. Load graph
    graph_data = load_graph()
    edge_index = graph_data["edge_index"].to(DEVICE)
    edge_weight = graph_data["edge_weight"].to(DEVICE)
    thermal_limits = graph_data["thermal_limits_kw"].to(DEVICE)

    # 2. Load pre-built features
    print("Loading pre-built feature matrix...")
    feature_matrix, load_mean, load_std = load_features()
    print(f"Feature matrix shape: {feature_matrix.shape}")

    # Subsample every 12 hours for fast CPU training
    feature_matrix = feature_matrix[::12]
    print(f"After subsampling (every 12h): {feature_matrix.shape}")

    # Save normalization params
    torch.save({"load_mean": load_mean, "load_std": load_std}, CHECKPOINT_DIR / "norm_params.pt")

    # 3. Split train/val
    T_total = feature_matrix.shape[0]
    train_end = int(T_total * 0.75)

    train_data = feature_matrix[:train_end]
    val_data = feature_matrix[train_end:]

    train_dataset = TimeSeriesDataset(train_data, SEQ_LEN)
    val_dataset = TimeSeriesDataset(val_data, SEQ_LEN)

    print(f"Train samples: {len(train_dataset)}, Val samples: {len(val_dataset)}")

    train_loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

    # 4. Model
    model = TGCN(in_features=6, hidden_dim=HIDDEN_DIM, num_layers=NUM_LAYERS).to(DEVICE)
    optimizer = torch.optim.Adam(model.parameters(), lr=LR)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=5, factor=0.5)

    thermal_limits_norm = (thermal_limits - load_mean) / load_std

    # 5. Training loop
    best_val_loss = float("inf")
    patience = 10
    patience_counter = 0

    for epoch in range(EPOCHS):
        model.train()
        epoch_loss = 0.0
        n_batches = 0

        for X_batch, y_batch in train_loader:
            X_batch = X_batch.to(DEVICE)  # (B, T, N, F)
            y_batch = y_batch.to(DEVICE)  # (B, N)

            batch_loss = torch.tensor(0.0, device=DEVICE, requires_grad=True)
            for b in range(X_batch.shape[0]):
                pred = model(X_batch[b], edge_index, edge_weight).squeeze(-1)
                loss, _ = physics_informed_loss(
                    pred, y_batch[b], thermal_limits_norm,
                    edge_index, edge_weight, LAMBDA_PHYSICS
                )
                batch_loss = batch_loss + loss

            batch_loss = batch_loss / X_batch.shape[0]
            optimizer.zero_grad()
            batch_loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

            epoch_loss += batch_loss.item()
            n_batches += 1

        avg_train_loss = epoch_loss / max(n_batches, 1)

        # Validation
        model.eval()
        val_loss = 0.0
        val_batches = 0
        with torch.no_grad():
            for X_batch, y_batch in val_loader:
                X_batch = X_batch.to(DEVICE)
                y_batch = y_batch.to(DEVICE)
                for b in range(X_batch.shape[0]):
                    pred = model(X_batch[b], edge_index, edge_weight).squeeze(-1)
                    loss, _ = physics_informed_loss(
                        pred, y_batch[b], thermal_limits_norm,
                        edge_index, edge_weight, LAMBDA_PHYSICS
                    )
                    val_loss += loss.item()
                    val_batches += 1

        avg_val_loss = val_loss / max(val_batches, 1)
        scheduler.step(avg_val_loss)

        print(f"Epoch {epoch + 1:3d}/{EPOCHS} | Train: {avg_train_loss:.6f} | Val: {avg_val_loss:.6f} | LR: {optimizer.param_groups[0]['lr']:.6f}")

        if avg_val_loss < best_val_loss:
            best_val_loss = avg_val_loss
            patience_counter = 0
            torch.save({
                "model_state_dict": model.state_dict(),
                "epoch": epoch,
                "val_loss": best_val_loss,
                "hidden_dim": HIDDEN_DIM,
                "num_layers": NUM_LAYERS,
                "in_features": 6,
            }, CHECKPOINT_DIR / "best_model.pt")
            print(f"  -> Saved best model (val_loss={best_val_loss:.6f})")
        else:
            patience_counter += 1
            if patience_counter >= patience:
                print(f"Early stopping at epoch {epoch + 1}")
                break

    # 6. Final evaluation
    print("\n" + "=" * 60)
    print("FINAL EVALUATION")
    print("=" * 60)

    checkpoint = torch.load(CHECKPOINT_DIR / "best_model.pt", weights_only=False)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    all_preds = []
    all_true = []
    with torch.no_grad():
        for X_batch, y_batch in val_loader:
            X_batch = X_batch.to(DEVICE)
            y_batch = y_batch.to(DEVICE)
            for b in range(X_batch.shape[0]):
                pred = model(X_batch[b], edge_index, edge_weight).squeeze(-1)
                all_preds.append(pred.cpu())
                all_true.append(y_batch[b].cpu())

    preds = torch.stack(all_preds)
    trues = torch.stack(all_true)

    preds_kw = preds * load_std + load_mean
    trues_kw = trues * load_std + load_mean

    mae = torch.abs(preds_kw - trues_kw).mean().item()
    rmse = torch.sqrt(torch.mean((preds_kw - trues_kw) ** 2)).item()

    rel_error = torch.abs(preds_kw - trues_kw) / (trues_kw.abs() + 1e-6)
    within_10pct = (rel_error < 0.10).float().mean().item() * 100

    print(f"MAE:  {mae:.2f} kW")
    print(f"RMSE: {rmse:.2f} kW")
    print(f"Buses within 10% error: {within_10pct:.1f}%")
    print(f"Best val loss: {best_val_loss:.6f}")
    print(f"Checkpoint: {CHECKPOINT_DIR / 'best_model.pt'}")


if __name__ == "__main__":
    train()
