# Annotation package: tissue and nuclei ground truth for UPENN-GBM patches

This directory is the drop point for **expert ground-truth annotations**. Without
them the tissue-mask and nuclear-segmentation benchmarks can only report
inter-method **agreement**, never **accuracy** (see
[`reports/audit/MISSING_INPUTS.md`](../../reports/audit/MISSING_INPUTS.md), item 5).
Once >=1 blinded expert annotation set lands here, the sampling and segmentation
benchmarks can compute Dice/IoU/sensitivity/specificity (tissue) and
PQ/DQ/SQ/AJI/Dice/F1 (nuclei) against a real reference.

The task is small and stratified by design: annotate a representative subset of
the extracted UPENN-GBM thumbnails/patches, not whole slides.

## Who annotates

- **>=1 blinded expert** is required to produce any accuracy number.
- **>=2 blinded experts** additionally enable inter-rater agreement
  (**Cohen's kappa** for tissue-vs-background; pairwise object matching for
  nuclei). Strongly preferred.
- Annotators must be **blinded**: they must not see the algorithm masks, the
  cluster labels, or each other's annotations while working.

## What to annotate

For each selected patch, provide one or both label types:

1. **Tissue vs background** — a binary mask over the whole patch
   (1 = tissue, 0 = background/glass/artifact).
2. **Nuclei** — an instance mask where each nucleus has a distinct positive
   integer label (0 = not a nucleus). Touching nuclei must get different labels.

## Stratified subset selection

Do not annotate patches at random. Stratify so the reference spans the hard
cases, drawing patches across the levels of each factor:

- **Tissue density** — low / medium / high (bin by the legacy tissue fraction).
- **Stain appearance** — light / normal / dark H&E.
- **Artifact presence** — clean vs artifact (pen marking, blur, fold, bubble,
  coverslip edge).

Aim for a balanced grid across these strata rather than a convenience sample.
Record the stratum of each chosen patch in the manifest.

## File format and naming

Save PNG masks (lossless) next to a manifest. Use these exact name patterns so
files can be matched back to their source patch programmatically:

- Tissue mask: `<ImageID>__<patch>__tissue.png`
  (binary, values `{0, 255}`; e.g. `7316UP-1206__patch_2048_5120__tissue.png`).
- Nuclei instance mask: `<ImageID>__<patch>__nuclei.png`
  (16-bit or 8-bit integer labels, one value per nucleus).

Here `<patch>` is the source patch stem (e.g. `patch_<y>_<x>`), so
`<ImageID>/<patch>.png` under `slides/` uniquely identifies the annotated image.

## Manifest schema

Record one row per annotation file in `data/annotations/manifest.tsv`
(tab-separated, UTF-8) with this schema:

| Column | Meaning |
|---|---|
| `annotator_id` | Stable pseudonymous ID of the blinded expert (e.g. `A01`). |
| `patch_id` | Source patch identifier, `<ImageID>__<patch>`. |
| `label_type` | `tissue` or `nuclei`. |
| `path` | Repo-relative path to the mask PNG. |
| `date` | Annotation date, `YYYY-MM-DD`. |
| `stratum` | Stratum tags, e.g. `density=high;stain=dark;artifact=pen` (recommended). |

Example rows:

```
annotator_id	patch_id	label_type	path	date	stratum
A01	7316UP-1206__patch_2048_5120	tissue	data/annotations/7316UP-1206__patch_2048_5120__tissue.png	2026-07-22	density=high;stain=normal;artifact=none
A01	7316UP-1206__patch_2048_5120	nuclei	data/annotations/7316UP-1206__patch_2048_5120__nuclei.png	2026-07-22	density=high;stain=normal;artifact=none
```

## After annotations arrive

The sampling and segmentation benchmarks (`configs/benchmarks/sampling.yaml`,
`configs/benchmarks/segmentation.yaml`) flip from agreement-only to
accuracy-capable once this manifest is populated. Keep annotator identities
blinded and never overwrite an existing annotator's masks — add each expert
under a distinct `annotator_id` so inter-rater kappa can be computed.
