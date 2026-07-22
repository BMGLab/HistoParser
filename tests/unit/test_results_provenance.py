"""Every [src: key] in RESULTS_FROM_CODE.md must resolve in FINAL_RUN_SUMMARY.json.

This enforces the rule that no manuscript number is hand-copied without provenance.
The test skips when reports have not been generated (e.g. before a run), but fails
loudly if an annotation is present yet unresolvable, or if a denominator conflicts.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "reports" / "manuscript" / "RESULTS_FROM_CODE.md"
BUNDLE = ROOT / "reports" / "manuscript" / "FINAL_RUN_SUMMARY.json"

SRC_RE = re.compile(r"\[src:\s*([A-Za-z0-9_.]+)\]")


def _resolve(bundle, dotted):
    node = bundle
    for part in dotted.split("."):
        if isinstance(node, list):
            try:
                node = node[int(part)]
                continue
            except (ValueError, IndexError):
                return (False, None)
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return (False, None)
    return (True, node)


@pytest.mark.skipif(not (RESULTS.exists() and BUNDLE.exists()),
                    reason="reports not generated yet (run `histoparser report`)")
def test_all_src_keys_resolve():
    bundle = json.loads(BUNDLE.read_text())
    text = RESULTS.read_text()
    keys = SRC_RE.findall(text)
    assert keys, "RESULTS_FROM_CODE.md contains no [src: ...] annotations"
    unresolved = [k for k in keys if not _resolve(bundle, k)[0]]
    assert not unresolved, f"Unresolvable source keys: {unresolved}"


@pytest.mark.skipif(not (RESULTS.exists() and BUNDLE.exists()),
                    reason="reports not generated yet")
def test_cohort_denominator_consistency():
    bundle = json.loads(BUNDLE.read_text())
    ok, n_slides = _resolve(bundle, "cohort.n_slides_clustered")
    if ok:
        # cluster distribution must sum to the slide count (exact denominators).
        ok2, dist = _resolve(bundle, "cohort.cluster_distribution")
        if ok2 and dist:
            assert sum(int(v) for v in dist.values()) == int(n_slides)
