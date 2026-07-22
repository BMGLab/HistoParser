# Software Comparison Strategy (component-matched, not a leaderboard)

**Why there is no single "winner" score.** No established package duplicates the
proposed pathology → genomics → MRI workflow end to end. Comparing HistoParser's
integrated workflow against, say, a QC tool or a segmentation network with one
number would be a category error. HistoParser is therefore evaluated as a
*workflow* (integration, interpretability, biological validity, reproducibility,
compute efficiency), while individual algorithms are compared **at the component
level** on matched inputs.

## Comparator matrix and scopes

| Component | HistoParser role | Component comparators | Fairness constraint | Status here |
|---|---|---|---|---|
| Tissue mask / QC | legacy RGB rule + hardened Otsu-saturation | HistoQC, TIAToolbox (opt. QuPath) | same patch thumbnails; agreement only (no GT) | RGB vs Otsu **agreement** run on 720 real patches; HistoQC/TIAToolbox = failure records |
| Nuclear segmentation | HistomicsTK/Kofahi (canonical) | StarDist, HoVer-Net/TIAToolbox | same patches/MPP/test annotations; no test tuning | not executed (no HistomicsTK/WSIs/annotations) → failure records |
| Handcrafted features | HistoParser/HistomicsTK 72 features | CellProfiler, QuPath batch | same nuclei/coordinates where possible | features reused; comparators = failure records |
| WSI representation | interpretable 72-feature vector | ImageNet ResNet50 mean embedding | same patches & patient split | optional; failure record unless torch present |
| MRI radiomics | imported CaPTk features (primary) | PyRadiomics from raw MRI | harmonized IBSI settings | CaPTk used; PyRadiomics needs raw volumes (absent) |
| End-to-end prediction | pathomic targets + MRI model | alternative pathomic representations, same MRI eval | identical outer patient folds + metric code | HistoParser targets run under LOPO |

## What "fair" means operationally

* **Matched inputs.** Component comparators, when run, receive the *same* patches,
  scale, patient split, and metric code as HistoParser.
* **No test-set tuning.** Segmentation/feature parameters are frozen on a validation
  subset; models are tuned only inside outer training folds.
* **Agreement ≠ accuracy.** Without expert annotations, tissue/segmentation
  comparisons report agreement (Dice/IoU between methods), explicitly not accuracy.
* **Honest failure records.** A comparator that cannot run in this environment leaves
  a structured record (`reports/tables/comparator_status.tsv`) with the exact reason,
  version, and install hint — it is never silently omitted or given a fabricated
  score.

## Defensible positioning for the manuscript

HistoParser's contribution is the **integrated, interpretable, reproducible,
patient-aware pipeline** that (a) derives quantitative morphology phenotypes,
(b) tests their biological relevance with proper multiplicity control, and
(c) evaluates whether they are inferable from MRI under leakage-resistant validation.
Claims of superiority over any single segmentation or feature-extraction algorithm
are **not** supported by this evidence and should not be made.
