"""ORDCAL estimator: trained from scratch with the cell-wise penalty.

Loss per batch is BCE + lam * smooth_ece_penalty. Early stopping uses
validation log-loss only, so the penalty never decides when to stop.
"""

from __future__ import annotations

import copy

import numpy as np
import pandas as pd
import torch
from torch.nn import functional

from diabetes.data.groups import cell_index, load_group_specs, n_cells
from diabetes.models.base import BaseModel, require_validation
from diabetes.models.ordcal.architecture import AdditiveNet, to_tensors
from diabetes.models.ordcal.encoding import PAIRS, FeatureEncoder
from diabetes.models.ordcal.penalty import (
    EPS,
    MIN_CELL_ROWS,
    N_BINS,
    cell_counts,
    smooth_ece_penalty,
)

MAX_EPOCHS = 200
PATIENCE = 10


class ORDCAL(BaseModel):
    """Trained from scratch with the cell-wise calibration penalty.

    Params: hidden, learning_rate, weight_decay, batch_size, lam, encoding
    ("thermometer" or "rank"), use_pairs, seed.
    """

    def __init__(
        self,
        hidden: int = 16,
        learning_rate: float = 1e-3,
        weight_decay: float = 1e-5,
        batch_size: int = 4096,
        lam: float = 1.0,
        encoding: str = "thermometer",
        use_pairs: bool = True,
        seed: int = 0,
    ) -> None:
        super().__init__(
            hidden=hidden,
            learning_rate=learning_rate,
            weight_decay=weight_decay,
            batch_size=batch_size,
            lam=lam,
            encoding=encoding,
            use_pairs=use_pairs,
            seed=seed,
        )

    def fit(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        X_val: pd.DataFrame | None = None,
        y_val: np.ndarray | None = None,
    ) -> ORDCAL:
        require_validation(X_val, y_val, "ORDCAL")
        p = self.params
        torch.manual_seed(p["seed"])
        generator = torch.Generator().manual_seed(p["seed"])
        self.encoder_ = FeatureEncoder(p["encoding"]).fit(X)
        train = to_tensors(self.encoder_.transform(X))
        val = to_tensors(self.encoder_.transform(X_val))
        y_t = torch.as_tensor(np.asarray(y, dtype=np.float32))
        yv_t = torch.as_tensor(np.asarray(y_val, dtype=np.float32))
        cell = torch.as_tensor(cell_index(X, load_group_specs()))
        n_total = n_cells()
        pairs = PAIRS if p["use_pairs"] else ()
        self.net_ = AdditiveNet(
            self.encoder_.block_sizes(), pairs, p["hidden"]
        )
        optimiser = torch.optim.Adam(
            self.net_.parameters(),
            lr=p["learning_rate"],
            weight_decay=p["weight_decay"],
        )
        best_loss, best_state, best_epoch, stale = np.inf, None, 0, 0
        self.history_: list[dict[str, float]] = []
        for epoch in range(MAX_EPOCHS):
            stats = self._train_epoch(
                train, y_t, cell, n_total, optimiser, generator
            )
            val_loss = self._logloss(val, yv_t)
            self.history_.append(
                {"epoch": epoch, "val_logloss": val_loss, **stats}
            )
            if val_loss < best_loss - 1e-7:
                best_loss, best_epoch, stale = val_loss, epoch, 0
                best_state = copy.deepcopy(self.net_.state_dict())
            else:
                stale += 1
                if stale >= PATIENCE:
                    break
        if best_state is None:
            raise RuntimeError("ORDCAL validation log-loss is never finite")
        self.net_.load_state_dict(best_state)
        self.best_iteration = best_epoch + 1
        return self

    def _train_epoch(self, train, y_t, cell, n_total, optimiser, generator):
        p = self.params
        self.net_.train()
        n = len(y_t)
        order = torch.randperm(n, generator=generator)
        bce_sum, pen_values, cells_seen = 0.0, [], []
        batches = 0
        for start in range(0, n, p["batch_size"]):
            idx = order[start : start + p["batch_size"]]
            logit = self.net_({k: v[idx] for k, v in train.items()})
            bce = functional.binary_cross_entropy_with_logits(logit, y_t[idx])
            loss = bce
            if p["lam"] > 0:
                prob = torch.sigmoid(logit)
                pen = smooth_ece_penalty(
                    prob,
                    y_t[idx],
                    cell[idx],
                    n_total,
                    N_BINS,
                    EPS,
                    MIN_CELL_ROWS,
                )
                loss = bce + p["lam"] * pen
                pen_values.append(float(pen.detach()))
            counts = cell_counts(cell[idx], n_total)
            cells_seen.append(float((counts >= MIN_CELL_ROWS).sum()))
            optimiser.zero_grad()
            loss.backward()
            optimiser.step()
            bce_sum += float(bce.detach())
            batches += 1
        pen_arr = np.asarray(pen_values) if pen_values else np.zeros(1)
        return {
            "train_bce": bce_sum / batches,
            "penalty_mean": float(pen_arr.mean()),
            "penalty_std": float(pen_arr.std()),
            "valid_cells_mean": float(np.mean(cells_seen)),
        }

    def _logloss(self, blocks, y_t) -> float:
        self.net_.eval()
        with torch.no_grad():
            logit = self.net_(blocks)
            return float(
                functional.binary_cross_entropy_with_logits(logit, y_t)
            )

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        self.net_.eval()
        blocks = to_tensors(self.encoder_.transform(X))
        with torch.no_grad():
            prob = torch.sigmoid(self.net_(blocks))
        return prob.numpy().astype(float)

    def parameter_count(self) -> int:
        """Trainable parameters of the fitted network."""
        return sum(p.numel() for p in self.net_.parameters())
