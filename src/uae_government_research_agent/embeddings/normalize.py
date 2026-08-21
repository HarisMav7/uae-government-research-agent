"""L2 normalization used by every provider (default: on)."""

from __future__ import annotations

import math


def l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0.0:
        return list(vector)
    return [value / norm for value in vector]


def is_unit_vector(vector: list[float] | tuple[float, ...], *, places: int = 5) -> bool:
    norm = math.sqrt(sum(value * value for value in vector))
    return round(norm, places) == 1.0
