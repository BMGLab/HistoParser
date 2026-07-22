"""End-to-end smoke tests on tiny synthetic fixtures (no repo data required).

These exercise the real analysis code paths (clustering, associations, radiomics
LOPO) on generated data so CI can pass without WSIs or large inputs.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from histoparser.analysis import associations as assoc
from histoparser.analysis.clustering import select_k, ward_labels_k
from histoparser.radiomics.nested_cv import (
    bootstrap_ci_subjects,
    permutation_test,
    run_region_model,
)


def test_clustering_k_selection_runs():
    rng = np.random.default_rng(0)
    a = rng.normal(0, 1, (20, 5))
    b = rng.normal(6, 1, (20, 5))
    X = np.vstack([a, b])
    sel = select_k(X, k_range=(2, 3, 4), n_bootstrap=20, random_state=0)
    assert sel.chosen_k in (2, 3, 4)
    labels = ward_labels_k(X, sel.chosen_k)
    assert len(np.unique(labels)) == sel.chosen_k


def test_association_family_smoke():
    rng = np.random.default_rng(0)
    n = 40
    df = pd.DataFrame({
        "Cluster": rng.integers(1, 4, n),
        "mut": rng.choice(["Yes", "No"], n),
        "case_id": [f"C{i}" for i in range(n)],
    })
    group = df["case_id"].astype("string")
    out = assoc.run_association_family(df, ["mut"], group, n_boot=50, n_mc=200, seed=0)
    assert "bh_q" in out.columns
    assert len(out) == 1


def test_radiomics_lopo_smoke(grouped_classification):
    X, y, groups = grouped_classification
    res = run_region_model(X, y, groups, model_name="logreg_l2", region="ET", k_features=8)
    assert res.n_folds == len(np.unique(groups))
    ci = bootstrap_ci_subjects(res, level="observation", n_boot=50)
    assert ci["ci"][0] is not None
    perm = permutation_test(X, y, groups, model_name="logreg_l2", n_perm=20)
    assert 0.0 < perm["perm_p_value"] <= 1.0
