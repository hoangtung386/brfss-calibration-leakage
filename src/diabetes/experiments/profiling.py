"""Wall-clock time and peak GPU memory, for the budget check (sec. 11)."""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def timer() -> Iterator[dict[str, float]]:
    """Context manager that fills ``seconds`` on exit."""
    record: dict[str, float] = {}
    start = time.perf_counter()
    try:
        yield record
    finally:
        record["seconds"] = time.perf_counter() - start


def peak_gpu_memory_mb() -> float:
    """Peak CUDA memory in MB, or NaN when torch or CUDA is unavailable."""
    try:
        import torch
    except ImportError:
        return float("nan")
    if not torch.cuda.is_available():
        return float("nan")
    return torch.cuda.max_memory_allocated() / 2**20
