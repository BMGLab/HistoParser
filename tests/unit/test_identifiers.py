"""Tests for patient-identifier resolution and leakage-safe grouping."""
from __future__ import annotations

import pandas as pd

from histoparser.io import identifiers as ids


def test_conservative_group_keeps_shared_identifiers_together(id_table):
    df = id_table.copy()
    df["name_prefix"] = ids.sample_name_prefix(df["preferred_sample_name"])
    g = ids.conservative_group(df, ["case_id", "PatientID", "name_prefix"])
    # s1 and s2 share case_id C100 -> same group
    assert g.iloc[0] == g.iloc[1]
    # s4 and s5 share PatientID C300 -> same group
    assert g.iloc[3] == g.iloc[4]


def test_conservative_group_is_leakage_safe_never_splits_a_case(id_table):
    df = id_table.copy()
    df["name_prefix"] = ids.sample_name_prefix(df["preferred_sample_name"])
    g = ids.conservative_group(df, ["case_id", "PatientID", "name_prefix"])
    tmp = df.assign(g=g.values)
    # every non-null case_id lies wholly inside one conservative group
    per_case = tmp.dropna(subset=["case_id"]).groupby("case_id")["g"].nunique()
    assert (per_case == 1).all()


def test_grouping_summary_counts(id_table):
    summary = ids.grouping_summary(id_table)
    assert summary["PatientID_legacy"] == 3  # CX, C200, C300
    assert summary["case_id"] == 2           # C100, C200


def test_normalize_boolean_turkish_tokens():
    s = pd.Series(["DOĞRU", "YANLIŞ", "DOGRU", "TRUE", None, "weird"])
    out = ids.normalize_boolean(s)
    assert out.tolist()[:4] == [True, False, True, True]
    assert pd.isna(out.iloc[4]) and pd.isna(out.iloc[5])


def test_resolve_patient_key_variants(id_table):
    assert ids.resolve_patient_key(id_table, "PatientID_legacy").nunique() == 3
    assert ids.resolve_patient_key(id_table, "case_id").nunique() == 2
    cons = ids.resolve_patient_key(id_table, "conservative_group")
    # s1,s2 (C100) merge; s3 (C200) alone; s4,s5 (C300) merge -> 3 groups
    assert cons.nunique() == 3
