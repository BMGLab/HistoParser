"""Deterministic, tissue-aware, spatially-stratified patch sampling (hardened).

The scientific core is pure and testable without a WSI: given candidate grid
coordinates and their tissue fractions, :func:`select_patches` returns a
reproducible, spatially-stratified selection and a full candidate ledger recording
every coordinate's tissue fraction, stratum, seed, and inclusion/exclusion reason.

This replaces the legacy unseeded ``random.shuffle`` + hard-coded path sampler.
"""
from __future__ import annotations

import dataclasses

import numpy as np
import pandas as pd


@dataclasses.dataclass
class SamplingResult:
    selected: pd.DataFrame       # chosen coordinates
    ledger: pd.DataFrame         # every candidate with reason
    seed: int
    budget: int
    n_candidates: int
    n_tissue_pass: int


def select_patches(
    coords: np.ndarray,
    tissue_fraction: np.ndarray,
    *,
    budget: int = 10,
    tissue_threshold: float = 0.05,
    n_strata: int = 3,
    seed: int = 20240722,
) -> SamplingResult:
    """Select ``budget`` patches, tissue-aware and spatially stratified.

    Parameters
    ----------
    coords:
        ``(N, 2)`` array of ``(x, y)`` candidate top-left coordinates.
    tissue_fraction:
        ``(N,)`` tissue fraction per candidate.
    budget:
        Number of patches to select.
    tissue_threshold:
        Minimum tissue fraction to be eligible.
    n_strata:
        Spatial grid strata per axis (``n_strata**2`` cells) for even coverage.
    seed:
        RNG seed (recorded).
    """
    coords = np.asarray(coords)
    tissue_fraction = np.asarray(tissue_fraction, dtype=float)
    n = len(coords)
    rng = np.random.default_rng(seed)

    eligible = tissue_fraction >= tissue_threshold
    reason = np.where(eligible, "eligible", f"tissue<{tissue_threshold}")

    # Assign spatial strata by quantile bins on x and y.
    strat = np.full(n, -1)
    if n > 0:
        xb = _bin(coords[:, 0], n_strata)
        yb = _bin(coords[:, 1], n_strata)
        strat = xb * n_strata + yb

    selected_idx: list[int] = []
    elig_idx = np.where(eligible)[0]
    # Round-robin over occupied strata, choosing highest-tissue candidate first,
    # with deterministic RNG tie-breaking.
    by_stratum: dict[int, list[int]] = {}
    for i in elig_idx:
        by_stratum.setdefault(int(strat[i]), []).append(i)
    for s in by_stratum:
        order = sorted(by_stratum[s], key=lambda i: (-tissue_fraction[i], rng.random()))
        by_stratum[s] = order
    strata_cycle = sorted(by_stratum.keys())
    pos = {s: 0 for s in strata_cycle}
    while len(selected_idx) < budget and strata_cycle:
        progressed = False
        for s in list(strata_cycle):
            if pos[s] < len(by_stratum[s]):
                selected_idx.append(by_stratum[s][pos[s]])
                pos[s] += 1
                progressed = True
                if len(selected_idx) >= budget:
                    break
            else:
                strata_cycle.remove(s)
        if not progressed:
            break

    chosen = set(selected_idx)
    status = np.array(["candidate"] * n, dtype=object)
    for i in range(n):
        if not eligible[i]:
            status[i] = "excluded"
        elif i in chosen:
            status[i] = "selected"
        else:
            status[i] = "not_selected"

    ledger = pd.DataFrame({
        "x": coords[:, 0] if n else [],
        "y": coords[:, 1] if n else [],
        "tissue_fraction": tissue_fraction,
        "stratum": strat,
        "eligible": eligible,
        "reason": reason,
        "status": status,
        "seed": seed,
    })
    selected = ledger[ledger["status"] == "selected"].reset_index(drop=True)
    return SamplingResult(
        selected=selected, ledger=ledger, seed=seed, budget=budget,
        n_candidates=n, n_tissue_pass=int(eligible.sum()),
    )


def _bin(vals: np.ndarray, n_bins: int) -> np.ndarray:
    if len(vals) == 0:
        return np.array([], dtype=int)
    ranks = pd.Series(vals).rank(method="first").to_numpy()
    edges = np.linspace(0, len(vals), n_bins + 1)
    return np.clip(np.digitize(ranks, edges[1:-1]), 0, n_bins - 1)
