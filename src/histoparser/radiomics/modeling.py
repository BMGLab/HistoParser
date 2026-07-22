"""Model and preprocessing factory for the radiomics benchmark.

Every learned transform lives inside a scikit-learn ``Pipeline`` so it can only be
fit on training-fold data. Feature selection (ANOVA F) is a pipeline step, hence
also fit inside folds. The prespecified primary model is L2 multinomial logistic
regression with balanced class weights and a fixed C (nested tuning is unstable at
n=38/18).
"""
from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import SelectKBest, VarianceThreshold, f_classif
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

PRIMARY_MODEL = "logreg_l2"


def _base_preprocess(k_features: int, random_state: int) -> list[tuple[str, Any]]:
    """Constant removal -> median impute -> scale -> top-k ANOVA selection."""
    return [
        ("variance", VarianceThreshold(threshold=1e-10)),
        ("impute", SimpleImputer(strategy="median")),
        ("scale", StandardScaler()),
        ("select", SelectKBest(score_func=f_classif, k=k_features)),
    ]


def make_estimator(name: str, *, k_features: int = 15, random_state: int = 20240722) -> Pipeline:
    """Return a full preprocessing+model pipeline for a named estimator."""
    pre = _base_preprocess(k_features, random_state)
    if name == "majority":
        clf: Any = DummyClassifier(strategy="most_frequent")
        return Pipeline([("impute", SimpleImputer(strategy="median")), ("clf", clf)])
    if name == "stratified":
        clf = DummyClassifier(strategy="stratified", random_state=random_state)
        return Pipeline([("impute", SimpleImputer(strategy="median")), ("clf", clf)])
    if name == "logreg_l2":
        # L2 is the default penalty; setting it explicitly is deprecated in sklearn>=1.8.
        clf = LogisticRegression(
            C=1.0, class_weight="balanced", max_iter=5000, random_state=random_state,
        )
    elif name == "linear_svc_calibrated":
        svc = SVC(kernel="linear", class_weight="balanced", probability=False, random_state=random_state)
        clf = CalibratedClassifierCV(svc, method="sigmoid", cv=2)
    elif name == "random_forest":
        clf = RandomForestClassifier(
            n_estimators=200, class_weight="balanced_subsample",
            max_depth=None, random_state=random_state, n_jobs=-1,
        )
    else:
        raise ValueError(f"Unknown estimator: {name!r}")
    return Pipeline([*pre, ("clf", clf)])


MODEL_NAMES = ["majority", "stratified", "logreg_l2", "linear_svc_calibrated", "random_forest"]


def selected_feature_names(pipe: Pipeline, feature_cols: list[str]) -> list[str]:
    """Recover the names of features surviving VarianceThreshold + SelectKBest."""
    names = np.array(feature_cols)
    if "variance" in pipe.named_steps:
        vmask = pipe.named_steps["variance"].get_support()
        names = names[vmask]
    if "select" in pipe.named_steps:
        smask = pipe.named_steps["select"].get_support()
        names = names[smask]
    return names.tolist()
