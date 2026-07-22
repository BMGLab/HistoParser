"""Leakage- and grouping-detection tests for the nested CV harness.

These are the safety net for the whole predictive benchmark:
* held-out groups never appear in training,
* preprocessing is fit on the training fold only,
* shuffling labels collapses performance toward chance (regression test).
"""
from __future__ import annotations

import numpy as np
from sklearn.model_selection import LeaveOneGroupOut

from histoparser.radiomics.modeling import make_estimator
from histoparser.radiomics.nested_cv import run_region_model


def test_lopo_holds_groups_out(grouped_classification):
    X, y, groups = grouped_classification
    logo = LeaveOneGroupOut()
    for train_idx, test_idx in logo.split(X, y, groups):
        train_groups = set(groups[train_idx])
        test_groups = set(groups[test_idx])
        assert train_groups.isdisjoint(test_groups)


def test_signal_beats_chance(grouped_classification):
    X, y, groups = grouped_classification
    res = run_region_model(X, y, groups, model_name="logreg_l2", region="t", k_features=10)
    # With a real per-group signal, balanced accuracy should be clearly above 1/3.
    assert res.obs_metrics["balanced_accuracy"] > 0.55


def test_label_shuffle_collapses_performance(grouped_classification):
    """Regression: permuting labels must drop performance toward chance."""
    X, y, groups = grouped_classification
    rng = np.random.default_rng(1)
    real = run_region_model(X, y, groups, model_name="logreg_l2", region="t",
                            k_features=10).obs_metrics["balanced_accuracy"]
    shuffled = []
    for _ in range(15):
        yp = rng.permutation(y)
        shuffled.append(run_region_model(X, yp, groups, model_name="logreg_l2", region="t",
                                         k_features=10).obs_metrics["balanced_accuracy"])
    assert real > np.mean(shuffled) + 0.1
    assert np.mean(shuffled) < 0.55  # chance-ish for 3 classes


def test_preprocessing_fits_on_training_only(grouped_classification):
    """The scaler inside the pipeline must learn train statistics, not global ones."""
    X, y, groups = grouped_classification
    pipe = make_estimator("logreg_l2", k_features=10)
    train = X.iloc[: len(X) // 2]
    pipe.fit(train, y[: len(X) // 2])
    scaler = pipe.named_steps["scale"]
    # scaler mean should match the (variance-filtered) TRAIN mean, not the full mean.
    vt = pipe.named_steps["variance"]
    imp = pipe.named_steps["impute"]
    train_proc = imp.transform(vt.transform(train))
    np.testing.assert_allclose(scaler.mean_, train_proc.mean(axis=0), rtol=1e-6)
