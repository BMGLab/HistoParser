"""Generate publication figures from tidy metrics (PDF + SVG + 300-dpi PNG).

Colourblind-safe Okabe-Ito palette, editable text, sample counts and uncertainty
shown, no decorative 3D. Each function tolerates missing inputs and skips with a note.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from ..config import repo_root  # noqa: E402
from ..logging_utils import get_logger  # noqa: E402

LOG = get_logger("histoparser.figures")

OKABE_ITO = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#000000"]
plt.rcParams.update({"pdf.fonttype": 42, "svg.fonttype": "none", "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False})


def _fig_dir() -> Path:
    d = repo_root() / "reports" / "figures"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _metrics(name: str):
    p = repo_root() / "reports" / "metrics" / name
    return json.loads(p.read_text()) if p.exists() else None


def _table(name: str):
    p = repo_root() / "reports" / "tables" / name
    return pd.read_csv(p, sep="\t") if p.exists() else None


def _save(fig, stem: str) -> list[str]:
    out = []
    for ext in ("pdf", "svg", "png"):
        path = _fig_dir() / f"{stem}.{ext}"
        fig.savefig(path, dpi=300, bbox_inches="tight")
        out.append(str(path.relative_to(repo_root())))
    plt.close(fig)
    LOG.info("wrote figure %s.{pdf,svg,png}", stem)
    return out


def fig_k_selection() -> list[str] | None:
    d = _metrics("clustering.json")
    if not d or "k_selection" not in d:
        return None
    ks = d["k_selection"]
    krange = [int(k) for k in ks["k_range"]]
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
    for i, (metric, label) in enumerate([("silhouette", "Silhouette"),
                                         ("consensus_ari", "Bootstrap consensus ARI")]):
        vals = [ks[metric].get(str(k), ks[metric].get(k)) for k in krange]
        vals = [np.nan if v is None else v for v in vals]
        ax[0].plot(krange, vals, "-o", color=OKABE_ITO[i], label=label)
    ax[0].axvline(int(ks["chosen_k"]), ls="--", color=OKABE_ITO[3],
                  label=f"chosen k={ks['chosen_k']}")
    ax[0].set_xlabel("Number of clusters k"); ax[0].set_ylabel("Index value")
    ax[0].legend(fontsize=8)
    # right: CH and DB
    ch = [ks["calinski_harabasz"].get(str(k)) for k in krange]
    db = [ks["davies_bouldin"].get(str(k)) for k in krange]
    ax2 = ax[1]; ax2b = ax2.twinx()
    ax2.plot(krange, ch, "-o", color=OKABE_ITO[2], label="Calinski-Harabasz")
    ax2b.plot(krange, db, "-s", color=OKABE_ITO[1], label="Davies-Bouldin")
    ax2.set_xlabel("Number of clusters k"); ax2.set_ylabel("Calinski-Harabasz")
    ax2b.set_ylabel("Davies-Bouldin")
    ax2.legend(loc="upper left", fontsize=8); ax2b.legend(loc="upper right", fontsize=8)
    fig.suptitle(f"Cluster-number selection (n={d.get('n_slides','?')} slides)", fontsize=11)
    return _save(fig, "fig_cluster_k_selection")


def fig_consensus_matrix() -> list[str] | None:
    p = repo_root() / "reports" / "metrics" / "consensus_matrix.npy"
    if not p.exists():
        return None
    cons = np.load(p)
    fig, ax = plt.subplots(figsize=(4.2, 3.8))
    im = ax.imshow(cons, cmap="viridis", vmin=0, vmax=1)
    ax.set_xlabel("Sample"); ax.set_ylabel("Sample")
    fig.colorbar(im, ax=ax, label="Co-clustering frequency")
    return _save(fig, "fig_consensus_matrix")


def fig_radiomics_performance() -> list[str] | None:
    perf = _table("radiomics_performance.tsv")
    ci = _table("radiomics_primary_ci.tsv")
    rad = _metrics("radiomics.json")
    if perf is None:
        return None
    obs = perf[perf["level"] == "observation"]
    regions = sorted(obs["region"].unique())
    models = ["majority", "stratified", "logreg_l2", "linear_svc_calibrated", "random_forest"]
    fig, ax = plt.subplots(figsize=(8.5, 3.8))
    width = 0.15
    for mi, model in enumerate(models):
        vals, xs = [], []
        for ri, reg in enumerate(regions):
            row = obs[(obs["region"] == reg) & (obs["model"] == model)]
            if len(row):
                vals.append(float(row["balanced_accuracy"].iloc[0]))
                xs.append(ri + mi * width)
        ax.bar(xs, vals, width, label=model, color=OKABE_ITO[mi % len(OKABE_ITO)])
    # overlay primary-model CI whiskers (observation level)
    if ci is not None:
        cio = ci[ci["level"] == "observation"]
        for ri, reg in enumerate(regions):
            r = cio[cio["region"] == reg]
            if len(r) and pd.notna(r["point"].iloc[0]):
                x = ri + models.index("logreg_l2") * width
                lo = float(str(r["ci"].iloc[0]).strip("[]").split(",")[0])
                hi = float(str(r["ci"].iloc[0]).strip("[]").split(",")[1])
                ax.plot([x, x], [lo, hi], color="black", lw=1.2)
    n = rad["dataset_meta"]["n_observations"] if rad else "?"
    ax.axhline(1 / 4, ls=":", color="grey", label="chance (4-class)")
    ax.set_xticks([i + width * 2 for i in range(len(regions))])
    ax.set_xticklabels(regions)
    ax.set_ylabel("Balanced accuracy (out-of-fold)")
    ax.set_title(f"MRI radiomics -> cluster prediction, LOPO (n={n} obs / 18 patients)")
    ax.legend(fontsize=7, ncol=3)
    return _save(fig, "fig_radiomics_performance")


def fig_confusion() -> list[str] | None:
    rad = _metrics("radiomics.json")
    if not rad or "confusions" not in rad:
        return None
    conf = rad["confusions"]
    keys = [k for k in conf if k.split(":")[1] == rad["primary_model"]]
    if not keys:
        return None
    fig, axes = plt.subplots(1, len(keys), figsize=(3.4 * len(keys), 3.2))
    if len(keys) == 1:
        axes = [axes]
    for ax, k in zip(axes, keys):
        cmat = np.array(conf[k]["observation"])
        classes = conf[k]["classes"]
        ax.imshow(cmat, cmap="Blues")
        ax.set_xticks(range(len(classes))); ax.set_xticklabels(classes)
        ax.set_yticks(range(len(classes))); ax.set_yticklabels(classes)
        ax.set_xlabel("Predicted"); ax.set_ylabel("True")
        ax.set_title(k.split(":")[0])
        for i in range(len(classes)):
            for j in range(len(classes)):
                ax.text(j, i, int(cmat[i, j]), ha="center", va="center",
                        color="white" if cmat[i, j] > cmat.max() / 2 else "black")
    fig.suptitle("Out-of-fold confusion (primary model)", fontsize=11)
    return _save(fig, "fig_radiomics_confusion")


def fig_associations() -> list[str] | None:
    tab = _table("associations_full.tsv")
    if tab is None:
        return None
    sub = tab[(tab["grouping"] == "conservative_group") & (tab["family"] == "genomic")].copy()
    sub = sub[sub["cramers_v"].notna()].sort_values("cramers_v", ascending=True)
    if sub.empty:
        return None
    fig, ax = plt.subplots(figsize=(6.5, max(3.5, 0.32 * len(sub))))
    y = np.arange(len(sub))
    colors = [OKABE_ITO[3] if h == "prespecified" else OKABE_ITO[0] for h in sub["hypothesis"]]
    ax.barh(y, sub["cramers_v"], color=colors)
    ax.set_yticks(y); ax.set_yticklabels(sub["variable"], fontsize=8)
    ax.set_xlabel("Cramér's V (effect size)")
    for yi, (_, r) in zip(y, sub.iterrows()):
        q = r["bh_q"]
        star = "*" if (pd.notna(q) and q < 0.05) else ""
        ax.text(r["cramers_v"] + 0.01, yi, f"p={r['raw_p']:.2g} q={q:.2g}{star}"
                if pd.notna(r["raw_p"]) else "NA", va="center", fontsize=7)
    ax.set_title("Cluster–genomic associations (patient-level, BH-FDR)\norange=prespecified")
    return _save(fig, "fig_associations_genomic")


def fig_tissue_agreement() -> list[str] | None:
    tab = _table("tissue_rule_agreement.tsv")
    if tab is None or "dice" not in tab:
        return None
    ok = tab[tab["dice"].notna()]
    fig, ax = plt.subplots(1, 2, figsize=(8, 3.4))
    ax[0].scatter(ok["legacy_fraction"], ok["otsu_fraction"], s=10, alpha=0.5, color=OKABE_ITO[0])
    lim = [0, max(ok["legacy_fraction"].max(), ok["otsu_fraction"].max())]
    ax[0].plot(lim, lim, "--", color="grey")
    ax[0].set_xlabel("Legacy RGB tissue fraction"); ax[0].set_ylabel("Otsu-saturation tissue fraction")
    ax[0].set_title(f"Per-patch tissue fraction (n={len(ok)})")
    ax[1].hist(ok["dice"], bins=20, color=OKABE_ITO[2])
    ax[1].set_xlabel("Dice (legacy vs Otsu masks)"); ax[1].set_ylabel("Patches")
    ax[1].set_title(f"Mask agreement (mean Dice={ok['dice'].mean():.2f})")
    fig.suptitle("Tissue-rule AGREEMENT (no ground truth -> not accuracy)", fontsize=10)
    return _save(fig, "fig_tissue_agreement")


def fig_modality_contribution() -> list[str] | None:
    tab = _table("radiomics_modality_contribution.tsv")
    if tab is None or tab.empty:
        return None
    piv = tab.pivot(index="modality", columns="region", values="frequency").fillna(0)
    fig, ax = plt.subplots(figsize=(5.5, 3.6))
    im = ax.imshow(piv.to_numpy(), cmap="magma", aspect="auto")
    ax.set_xticks(range(len(piv.columns))); ax.set_xticklabels(piv.columns)
    ax.set_yticks(range(len(piv.index))); ax.set_yticklabels(piv.index)
    fig.colorbar(im, ax=ax, label="Mean OOF selection frequency")
    ax.set_title("Fold-stable feature selection frequency\nby modality x region (primary model)")
    return _save(fig, "fig_modality_contribution")


def build_all_figures() -> dict:
    out = {}
    for fn in [fig_k_selection, fig_consensus_matrix, fig_radiomics_performance,
               fig_confusion, fig_associations, fig_tissue_agreement, fig_modality_contribution]:
        try:
            res = fn()
            out[fn.__name__] = res if res else "skipped (missing input)"
        except Exception as e:  # noqa: BLE001
            out[fn.__name__] = f"error: {e}"
            LOG.error("figure %s failed: %s", fn.__name__, e)
    return out
