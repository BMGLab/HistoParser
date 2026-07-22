# HistoParser: interpretable, reproducible multimodal pathology → genomics → MRI workflow

HistoParser is an open, interpretable workflow that derives quantitative pathology
phenotypes from H&E whole-slide images, tests their biological relevance against
genomic/clinical variables, and evaluates whether those phenotypes can be inferred
non-invasively from MRI radiomics — all with **patient-aware validation** and
**transparent reproducibility**. It is positioned as a *workflow integration*
contribution, not a claim to out-perform any single segmentation or feature tool;
specialized tools are compared at the component level.

> **Note on the name.** This repository is `HistoParser`. Earlier documentation and
> clone instructions referred to "HistoPath"; that was a naming inconsistency and is
> corrected here (audit issue 1). Historical scripts are preserved unchanged.

## What this repository contains

* **Legacy research scripts** (preserved, unchanged) under `Sampling/`,
  `Feature_Extraction/`, `Feature_selection/`, `Clustering/`, `MR/`, `HistoandMR/`,
  `Cluster_result_analysis/`.
* **A modern package** `src/histoparser/` implementing two named modes:
  * `legacy_reproduction` — reproduces the original choices (circular selection,
    0.39 Ward cut) with limitations labelled;
  * `hardened_primary` — leakage-resistant, deterministic, patient-aware analysis
    used for the primary benchmark.
* **A benchmarking layer** (`benchmarks/`), a **Snakemake workflow** (`workflow/`),
  **tests** (`tests/`), and **audit + manuscript reports** (`reports/`).

The full audit of the codebase and data — including twelve confirmed issues and a
**critical patient-identifier corruption** (issue 13) — is in
[`reports/audit/REPOSITORY_AUDIT.md`](reports/audit/REPOSITORY_AUDIT.md).

## Installation

```bash
git clone https://github.com/BMGLab/HistoParser.git
cd HistoParser
pip install -e ".[dev,stats,parquet]"        # core analysis + tests
# OR, with conda:
conda env create -f environment.yml && conda activate histoparser
```

The core analysis (clustering, associations, radiomics LOPO) needs only the
scientific-Python stack. Whole-slide-image stages additionally need OpenSlide
(`sudo apt-get install openslide-tools` / `brew install openslide`) and HistomicsTK
(`pip install histoparser[wsi] && pip install histomicstk`). If OpenSlide's system
library is missing you get a clear, actionable error rather than a cryptic import
failure.

## Data placement

Only small, redistributable tables, manifests, and (historically) pre-extracted
patch features live in git. You provide the rest locally and point a config at them:

| Input | Present in repo? | Where to put it |
|---|---|---|
| Cluster + genomics/clinical tables | ✅ `Cluster_result_analysis/*.csv` | — |
| Per-slide histology features (72) | ✅ `output_density/` | — |
| CaPTk MRI radiomics CSVs | ✅ `MR/radiomic_features_CaPTk/` | — |
| Whole-slide images (`.ndpi`/`.svs`) | ❌ | set `data.wsi_dir` in a config |
| Expert tissue/nuclear annotations | ❌ | `data/annotations/` (see its README) |
| Raw MRI volumes/masks | ❌ | optional; CaPTk CSVs are the primary source |

See [`reports/audit/MISSING_INPUTS.md`](reports/audit/MISSING_INPUTS.md) for the
exact consequence of each missing input.

## 10-minute smoke example (no WSIs, no large data)

```bash
make smoke
# equivalently:
histoparser benchmark --config configs/smoke.yaml   # tiny resample counts
histoparser report    --config configs/smoke.yaml
python -c "from histoparser.plotting.figures import build_all_figures; build_all_figures()"
```

This runs the whole chain — cohort flow → clustering (with stability) →
patient-aware associations → tissue-rule agreement → radiomics LOPO nested CV →
figures → manuscript reports — on the data already in the repo, in a few minutes.

## Full real-data example

```bash
# 1. (optional) place WSIs and set data.wsi_dir in a copy of configs/data_paths.example.yaml
# 2. run the complete hardened benchmark (one documented command):
make benchmark CONFIG=configs/hardened_primary.yaml
make figures
make report
# or, via the resumable workflow engine:
snakemake -s workflow/Snakefile --cores 4 --config CONFIG=configs/hardened_primary.yaml
```

### CLI

```bash
histoparser audit                                  # regenerate data-derived audit tables
histoparser cluster         --config <cfg>         # morphology clustering + stability
histoparser associate       --config <cfg>         # patient-aware genomic/clinical tests
histoparser model-radiomics --config <cfg>         # MRI -> cluster LOPO nested CV
histoparser tissue          --config <cfg>         # tissue-rule agreement on real patches
histoparser benchmark       --config <cfg>         # all stages
histoparser report          --config <cfg>         # manuscript reports from metrics
```

## Expected outputs

* `reports/metrics/*.json` — tidy machine-readable metrics (the **source of truth**).
* `reports/tables/*.tsv` — cohort flow, feature dictionary, associations, radiomics
  performance/selection-frequency, tissue agreement, comparator status, failures.
* `reports/figures/*.{pdf,svg,png}` — colourblind-safe publication figures.
* `reports/manuscript/` — `METHODS_FROM_CODE.md`, `RESULTS_FROM_CODE.md` (every
  number annotated with its source key), `FINAL_RUN_SUMMARY.json`, and prose docs.
* `reports/audit/` — the repository/data/ID/claims audit.

## Testing

```bash
make test         # unit + integration; uses synthetic fixtures, no large data
make lint
```

Tests specifically target leakage, patient grouping, global-scaling, aggregation,
metric aggregation, cluster alignment, sampling determinism, a **label-shuffle
regression** (shuffling labels must collapse predictive performance to chance), and
a **results-provenance** check (every reported number resolves to a source key).

## Key limitations (read before citing any number)

* **Patient identity is ambiguous** (issue 13): `PatientID` disagrees with the
  sample-embedded identity in 59/69 rows, giving 34 vs 25 patients. Grouping is
  configurable; the hardened default is a leakage-safe conservative grouping, and
  the legacy grouping is reported as a sensitivity. *Author confirmation required.*
* **WSIs, MPP metadata, ground-truth annotations, and segmentation comparators are
  absent** here, so tissue/segmentation/feature-robustness claims are limited to
  method **agreement** (never accuracy) and the upstream stages are executable but
  not executed. See `reports/audit/MISSING_INPUTS.md`.
* The MRI→cluster task uses **38 observations from 18 patients**, 14 of whom carry
  slides with *different* clusters — the target is genuinely heterogeneous, so
  results are reported cautiously with CIs and permutation nulls.
* **No license** is set; see `reports/audit/LICENSE_DECISION.md` (authors must choose).

## Acknowledgements

HistomicsTK, OpenSlide, scikit-learn, SciPy, pandas/NumPy, matplotlib, CaPTk, and the
public UPENN-GBM cohort. See `reports/manuscript/CITATIONS_TO_ADD.bib`.
