"""Recursive conversion of analysis objects to strictly-JSON-serialisable form.

Handles the two things that break ``json.dump`` on scientific outputs:
* numpy scalar *keys* (e.g. ``np.int64`` cluster ids) - coerced to native types;
* numpy scalars/arrays and non-finite floats as *values* - coerced; NaN -> null.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np


def _key(k: Any) -> str | int | float | bool | None:
    if isinstance(k, (np.integer,)):
        return int(k)
    if isinstance(k, (np.floating,)):
        return float(k)
    if isinstance(k, (np.bool_,)):
        return bool(k)
    if isinstance(k, (str, int, float, bool)) or k is None:
        return k
    return str(k)


def to_jsonable(obj: Any) -> Any:
    """Return a deep copy of ``obj`` that ``json.dump`` can serialise strictly."""
    if isinstance(obj, dict):
        return {_key(k): to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [to_jsonable(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return to_jsonable(obj.tolist())
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        f = float(obj)
        return None if math.isnan(f) or math.isinf(f) else f
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, float):
        return None if math.isnan(obj) or math.isinf(obj) else obj
    return obj
