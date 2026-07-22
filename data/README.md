# `data/` and the HistoParser data layout

This document explains **what data ships inside the git repository** versus
**what must be provided locally** before the full workflow can be re-run end to
end. Nothing missing is fabricated or worked around silently: each dependent
analysis is gated behind a validator that fails with an actionable message, and
every missing input is catalogued in
[`reports/audit/MISSING_INPUTS.md`](../reports/audit/MISSING_INPUTS.md).

## What lives in git (small, versioned)

Only small manifests and derived tables are tracked. These are enough to run the
entire **downstream** workflow (clustering, associations, the radiomics nested
LOPO CV) and the tissue-rule **agreement** comparison, with no large binaries.

| Table | Path | What it is |
|---|---|---|
| `cluster_genetic.csv` | `Cluster_result_analysis/cluster_genetic.csv` | Per-sample genomic alterations + `ImageID`/`PatientID`/`Cluster`; source of morphology cluster targets. |
| `cluster_mmc2.csv` | `Cluster_result_analysis/cluster_mmc2.csv` | Per-sample clinical metadata (grade, MGMT, survival, demographics) + `Cluster`. |
| CaPTk radiomic-feature CSVs | `MR/radiomic_features_CaPTk/*.csv` | Precomputed CaPTk MRI radiomics (one CSV per `segmentation x modality x region`); the primary radiomics source. |
| `radiomics_id_map.tsv` | `data/manifests/radiomics_id_map.tsv` | `PatientID` -> legacy `ImageID` -> MRI `SubjectID` bridge for the 18 radiomics patients. |
| Derived report tables | `reports/tables/*.tsv` | Machine-readable outputs (feature dictionary, cluster labels, radiomics performance, tissue-rule agreement, associations). |

The per-slide handcrafted feature tables under `output_density/` are also
tracked historically (see below) and are what let the downstream analyses run
without recomputing anything from images.

## What must be provided locally (large / restricted)

These are **not** in the checkout and are needed only for the upstream /
component benchmarks. Provide them via `configs/data_paths.example.yaml` ->
`data_paths.yaml`.

| Missing input | Needed for | Notes |
|---|---|---|
| Whole-slide images (`.ndpi`/`.svs`) | WSI sampling, tissue masking, HistomicsTK segmentation + feature re-extraction | Only 10 pre-extracted patches/slide exist (720 PNGs total). |
| MPP / objective-power metadata | physical-resolution harmonization | Read from OpenSlide, or supply `data/manifests/mpp_overrides.tsv`. |
| Raw MRI volumes + masks (NIfTI) | PyRadiomics IBSI re-extraction, MRI QC | Absent; only the CaPTk feature CSVs are present. |
| Ground-truth tissue / nuclear annotations | *accuracy* (not just agreement) for tissue masking and segmentation | Collect via [`data/annotations/README.md`](annotations/README.md). |
| Segmentation/QC comparator installs | StarDist, HoVer-Net, HistoQC, QuPath, CellProfiler, TIAToolbox | Provided as isolated adapters that return explicit failure records (`benchmarks/adapters/`). |

## Large trees (do not add more; some tracked historically)

The following directories are **large** and are listed in `.gitignore` to prevent
adding new bulky files. Some were committed before that ignore existed (audit
issue 17), so they remain tracked; do not commit additional raw slides, MRI
volumes, or patient exports.

- `slides/` — extracted patch PNGs (720 patches across ~71 slide folders).
- `output/` — legacy per-slide extraction outputs.
- `output_density/` — per-slide handcrafted feature tables consumed downstream.
- `MR/radiomic_features_CaPTk/` — CaPTk radiomic-feature CSVs (small individually,
  but a broad tree of 66 files).

See `reports/audit/DATA_INVENTORY.tsv` for a file-level inventory and
`reports/audit/MISSING_INPUTS.md` for the consequence + required action of every
absent input.
