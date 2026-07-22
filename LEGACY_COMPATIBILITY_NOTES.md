# Legacy Compatibility Notes

The original scripts under `Sampling/`, `Feature_Extraction/`, `Feature_selection/`,
`Clustering/`, `MR/`, `HistoandMR/`, and `Cluster_result_analysis/` are preserved
**unchanged**. This note records the exact translations and compatibility facts
needed to run them as a chain, and flags where legacy results are exploratory or
potentially optimistic. The hardened package re-implements the science under
`src/histoparser/`; it does not overwrite these scripts.

## File-name translations required to connect legacy stages

The legacy scripts do not connect end-to-end without manual renaming (audit issue 6):

| Producer | Writes | Consumer | Reads | Fix needed |
|---|---|---|---|---|
| `Feature_Extraction/mean_features.py` | `all_density_features_histopathology.csv` | `Feature_selection/feature_selection.py` | `all_density_mean_features.csv` | rename / symlink |
| `Feature_selection/feature_selection.py` | `selected_features.csv` | `Clustering/clustering_selected_features.py` | `histopathology_selected_features.csv` | rename / symlink |
| `Clustering/clustering_selected_features.py` | (needs) | — | `thesis_codes_deneme/radiology_mapping.csv` | **missing file**; reconstructed as `data/manifests/*` |
| `HistoandMR/all_features.py` | `mr_and_histo.csv` | — | `HistomicsTK/all_density_mean_features.csv`, `MR/cleaned_subjects_data.csv` | path `HistomicsTK/...` does not exist in repo |

The hardened package sidesteps these by loading directly from the canonical tables
(`Cluster_result_analysis/cluster_genetic.csv`, `output_density/`,
`MR/radiomic_features_CaPTk/`) with a schema-validated loader layer.

## Compatibility facts (not changes) about legacy behaviour

1. **Sampler** (`Sampling/sampling.py`): `random.shuffle` is unseeded, so the patch
   set is non-deterministic across runs; the `slide_path` is a hard-coded absolute
   macOS path. The script only samples ONE slide (the example call at the bottom).
   To run it on the cohort you must loop over WSIs and set a seed. Patch filenames
   are `patch_{y}_{x}.png` (row then column) — note the y/x order.
2. **Tissue rule**: a pixel is tissue iff all three RGB channels are `< 200`. On the
   720 real patches this labels ~36% of pixels as tissue on average, versus ~49%
   under an Otsu-saturation rule (mean Dice ≈ 0.68) — i.e. the legacy rule is
   systematically more conservative. Reported as agreement, not accuracy.
3. **Feature aggregation** (`feature_extraction_density.py`): the five feature
   category frames are appended as separate frames and downsampled to the global
   minimum nuclei count with `random_state=42`, then `concat(axis=0).mean()`
   column-wise. Because the frames have disjoint columns, the mean is effectively
   per-feature over that category's nuclei, but the min-count downsampling discards
   nuclei from richer patches. `output/` uses a plain (non-downsampled) mean.
4. **Feature selection** (`Feature_selection/feature_selection.py`): builds
   `KMeans(k=3)` pseudo-labels on the full standardized matrix, then selects the
   union of top-20 features by ANOVA F, mutual information, and Random-Forest
   importance that reproduce those labels — a **circular** procedure that inflates
   apparent separability (audit issue 7). k=3 here conflicts with the downstream
   4-cluster Ward result.
5. **Clustering** (`Clustering/clustering_selected_features.py`): Ward linkage on
   standardized selected features, cut at `0.39 * max(linkage distance)`. On the
   circularly-selected feature subset this reproduces the published cluster count;
   on the full/filtered 72-feature matrix the same 0.39 cut yields a different
   number of clusters — i.e. the cut point is not robust to feature choice.
6. **MRI** (`MR/mr_feature_list.py` + `MR/feature_selection.py`): filters 18
   subjects, merges all CaPTk CSVs side-by-side, then `dropna(axis=1)` — which
   silently drops the entire **NC** region (NC columns had missing values), leaving
   ET+ED only. The MRI feature selection repeats the same circular KMeans(k=3)
   procedure. There is **no** LOPO/cross-validation or cluster-merge code.
7. **Associations** (`Cluster_result_analysis/*.py`): asymptotic `chi2_contingency`
   on small R×C tables (many expected counts < 5), no exact test, no multiple-
   comparison correction, no effect sizes. Genomic booleans are Turkish
   `DOĞRU`/`YANLIŞ`. Comments and print output are in Turkish.

## Why legacy results are labelled exploratory / optimistic

- Circular feature selection (item 4) means the reported cluster separability is not
  independent evidence of cluster validity.
- Global (non-fold) scaling/selection and no patient grouping (items 4–6) leak
  information and inflate any predictive or separability metric.
- Uncorrected asymptotic association p-values (item 7) overstate significance.

The hardened package reports the corrected versions alongside the legacy ones so the
manuscript can trace exactly what changed.
