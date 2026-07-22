"""Determinism of sampling and correctness of aggregation weighting."""
from __future__ import annotations

import numpy as np
import pandas as pd

from histoparser.analysis.feature_filtering import filter_features
from histoparser.pathology.aggregation import aggregate_to_patient
from histoparser.wsi.sampling import select_patches


def _grid(n=100):
    xs, ys = np.meshgrid(np.arange(10), np.arange(10))
    coords = np.stack([xs.ravel(), ys.ravel()], axis=1)
    rng = np.random.default_rng(3)
    tissue = rng.random(len(coords))
    return coords, tissue


def test_sampling_is_deterministic_with_seed():
    coords, tissue = _grid()
    a = select_patches(coords, tissue, budget=10, seed=42)
    b = select_patches(coords, tissue, budget=10, seed=42)
    pd.testing.assert_frame_equal(a.selected, b.selected)


def test_sampling_records_every_candidate():
    coords, tissue = _grid()
    res = select_patches(coords, tissue, budget=10, tissue_threshold=0.5, seed=1)
    assert len(res.ledger) == len(coords)
    assert set(res.ledger["status"].unique()) <= {"selected", "not_selected", "excluded"}
    # excluded rows are exactly those below threshold
    excluded = res.ledger[res.ledger["status"] == "excluded"]
    assert (excluded["tissue_fraction"] < 0.5).all()


def test_sampling_respects_budget_and_threshold():
    coords, tissue = _grid()
    res = select_patches(coords, tissue, budget=5, tissue_threshold=0.0, seed=7)
    assert len(res.selected) == 5
    assert res.n_tissue_pass == len(coords)  # threshold 0 -> all eligible


def test_patient_aggregation_weights_slides_equally():
    slide_df = pd.DataFrame({
        "ImageID": ["a", "b", "c"],
        "feat": [0.0, 10.0, 4.0],
    })
    id_map = pd.DataFrame({"ImageID": ["a", "b", "c"], "PatientID": ["P1", "P1", "P2"]})
    agg = aggregate_to_patient(slide_df, id_map, ["feat"], patient_key="PatientID")
    p1 = agg.loc[agg["PatientID"] == "P1", "feat"].iloc[0]
    # equal-weight mean of 0 and 10 = 5 (not dominated by either slide)
    assert abs(p1 - 5.0) < 1e-9


def test_filter_removes_constant_and_redundant():
    df = pd.DataFrame({
        "a": [1.0, 2.0, 3.0, 4.0],
        "a_copy": [2.0, 4.0, 6.0, 8.0],  # perfectly correlated with a
        "const": [1.0, 1.0, 1.0, 1.0],
        "b": [4.0, 1.0, 3.0, 2.0],
    })
    res = filter_features(df, ["a", "a_copy", "const", "b"], corr_threshold=0.95)
    assert "const" in res.removed
    assert ("a_copy" in res.removed) or ("a" in res.removed)
    assert "b" in res.kept
