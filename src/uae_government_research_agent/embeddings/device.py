"""Local device selection. CUDA is used when present; CPU otherwise."""

from __future__ import annotations


def select_device() -> str:
    try:
        import torch
    except ImportError:
        return "cpu"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"
