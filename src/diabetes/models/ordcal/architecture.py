"""Network of ORDCAL: one component per feature plus fixed pair components.

logit(x) = bias + sum_j f_j(x_j) + sum_pairs g_p(x_a, x_b)

Each component is a one-hidden-layer GELU network with ``hidden`` units.
"""

from __future__ import annotations

import numpy as np
import torch
from torch import nn


class Component(nn.Module):
    """One small network: input -> hidden -> GELU -> scalar."""

    def __init__(self, in_dim: int, hidden: int) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, hidden), nn.GELU(), nn.Linear(hidden, 1)
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x).squeeze(-1)


class AdditiveNet(nn.Module):
    """Sum of per-feature components plus fixed pairwise components."""

    def __init__(self, sizes: dict[str, int], pairs: tuple, hidden: int):
        super().__init__()
        self.main = nn.ModuleDict(
            {name: Component(size, hidden) for name, size in sizes.items()}
        )
        self.pairs = tuple(pairs)
        self.inter = nn.ModuleList(
            [Component(sizes[a] + sizes[b], hidden) for a, b in self.pairs]
        )
        self.bias = nn.Parameter(torch.zeros(()))

    def forward(self, blocks: dict[str, torch.Tensor]) -> torch.Tensor:
        logit = self.bias + sum(
            self.main[name](blocks[name]) for name in self.main
        )
        for component, (a, b) in zip(self.inter, self.pairs, strict=True):
            logit = logit + component(torch.cat([blocks[a], blocks[b]], 1))
        return logit


def to_tensors(blocks: dict[str, np.ndarray]) -> dict[str, torch.Tensor]:
    """Convert encoded feature blocks to float32 tensors."""
    return {
        k: torch.as_tensor(v, dtype=torch.float32) for k, v in blocks.items()
    }
