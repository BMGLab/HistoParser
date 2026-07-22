"""Tests for predictive metrics, association stats, clustering utilities."""
from __future__ import annotations

import numpy as np

from histoparser.analysis.associations import bh_fdr, cramers_v, monte_carlo_pvalue
from histoparser.analysis.clustering import merge_clusters
from histoparser.evaluation.clustering_metrics import agreement
from histoparser.evaluation.predictive_metrics import compute_metrics


def test_auroc_none_when_single_class_present():
    y = np.array([1, 1, 1, 1])
    pred = np.array([1, 1, 2, 1])
    proba = np.tile([0.6, 0.4], (4, 1))
    m = compute_metrics(y, pred, proba, classes=[1, 2])
    assert m["auroc_ovr_macro"] is None
    assert "undefined" in m["auroc_note"].lower()


def test_perfect_prediction_metrics():
    y = np.array([1, 2, 3, 1, 2, 3])
    m = compute_metrics(y, y, None, classes=[1, 2, 3])
    assert m["accuracy"] == 1.0
    assert m["balanced_accuracy"] == 1.0
    assert m["mcc"] == 1.0


def test_bh_fdr_monotone_and_bounded():
    p = [0.001, 0.01, 0.02, 0.5, 0.9]
    q = bh_fdr(p)
    assert all(0 <= x <= 1 for x in q)
    # q-values are >= raw p-values for BH
    assert all(qi >= pi - 1e-9 for qi, pi in zip(q, p))


def test_bh_fdr_preserves_nan():
    q = bh_fdr([0.01, float("nan"), 0.2])
    assert np.isnan(q[1])
    assert not np.isnan(q[0])


def test_cramers_v_bounds():
    independent = np.array([[10, 10], [10, 10]])
    assert abs(cramers_v(independent)) < 1e-6
    perfect = np.array([[20, 0], [0, 20]])
    assert cramers_v(perfect) > 0.9


def test_monte_carlo_pvalue_reasonable():
    strong = np.array([[20, 0, 0], [0, 20, 0], [0, 0, 20]])
    p = monte_carlo_pvalue(strong, n_resamples=500, seed=0)
    assert p < 0.05


def test_merge_clusters_merges_1_and_4():
    labels = np.array([1, 2, 3, 4, 1, 4])
    merged = merge_clusters(labels, [[1, 4]])
    # 1 and 4 collapse to one label; result relabelled to contiguous 1..K
    assert len(np.unique(merged)) == 3
    assert merged[0] == merged[3]  # a '1' and a '4' now share a label


def test_agreement_identity():
    a = np.array([1, 1, 2, 2, 3, 3])
    ag = agreement(a, a)
    assert ag["adjusted_rand"] == 1.0
    assert ag["variation_of_information"] == 0.0
