"""Shared fixtures: tiny synthetic data designed to exercise leakage/grouping logic."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def rng():
    return np.random.default_rng(0)


@pytest.fixture
def grouped_classification(rng):
    """Synthetic multiclass data with a real per-group signal.

    12 groups (patients), 3 observations each, 3 classes. Features carry a genuine
    class signal so a correct pipeline beats chance, and a label-shuffle collapses it.
    """
    n_groups, per_group, n_classes, n_feat = 12, 3, 3, 20
    rows_X, rows_y, rows_g = [], [], []
    for g in range(n_groups):
        cls = g % n_classes
        center = np.zeros(n_feat)
        center[cls] = 3.0
        for _ in range(per_group):
            rows_X.append(center + rng.normal(0, 1.0, n_feat))
            rows_y.append(cls + 1)  # labels 1..3
            rows_g.append(f"patient_{g}")
    X = pd.DataFrame(rows_X, columns=[f"f{i}" for i in range(n_feat)])
    return X, np.array(rows_y), np.array(rows_g)


@pytest.fixture
def id_table():
    """A small identifier table mimicking the corrupted PatientID situation."""
    return pd.DataFrame({
        "ImageID": ["s1", "s2", "s3", "s4", "s5"],
        "preferred_sample_name": ["C100-TP", "C100-TR1", "C200-TP", None, None],
        "case_id": ["C100", "C100", "C200", None, None],
        "PatientID": ["CX", "CX", "C200", "C300", "C300"],
        "Cluster": [1, 2, 3, 4, 1],
    })
