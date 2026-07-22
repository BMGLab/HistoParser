# HistoParser Snakemake workflow

A thin, transparent [Snakemake](https://snakemake.github.io/) wrapper around the
installed `histoparser` CLI. Every rule simply shells out to the same subcommand
you would run by hand, so nothing about the pipeline is hidden. The Snakefile
itself lives at [`workflow/Snakefile`](../Snakefile).

## The DAG

```
                         audit
                           |
        +----------+-------+--------+-------------+
        v          v                v             v
    cluster    associate         tissue       radiomics      (+ input data tables)
        \__________ \______________ /_____________/
                         v
                      figures        (drawn from the metrics JSON / TSV)
                         |
                         v
                      report         (needs the metrics AND the figures)
```

* **audit** regenerates the data-inventory / id-mapping audit tables and is the
  upstream node of every analysis stage.
* **cluster**, **associate**, **tissue**, **radiomics** run in parallel. Each
  depends on the audit output *and* on the concrete repository input tables it
  consumes (e.g. `Cluster_result_analysis/cluster_genetic.csv`,
  `output_density/`, `MR/radiomic_features_CaPTk/`), and each writes its metrics
  under `reports/metrics/` and tables under `reports/tables/`.
* **figures** consumes those metrics and writes publication figures to
  `reports/figures/`; because the concrete figure filenames vary, it records a
  sentinel `reports/figures/.figures_done`.
* **report** assembles `reports/manuscript/FINAL_RUN_SUMMARY.json` and
  `RESULTS_FROM_CODE.md` strictly from the metrics, and depends on the figures
  sentinel so the report is never built ahead of the artifacts it cites.

## Running it

Invoke Snakemake **from the repository root** (all paths are repo-root relative):

```bash
snakemake -s workflow/Snakefile --cores 4
```

The default target (`rule all`) requests the manuscript report and the figures
sentinel, which pulls in every upstream stage.

### Overriding the configuration

Every analysis/report stage is pointed at a single histoparser YAML config via
the `CONFIG` variable, which defaults to `configs/hardened_primary.yaml`.
Override it on the command line without editing the Snakefile:

```bash
# fast smoke run
snakemake -s workflow/Snakefile --cores 4 --config CONFIG=configs/smoke.yaml

# legacy reproduction
snakemake -s workflow/Snakefile --cores 4 --config CONFIG=configs/legacy_reproduction.yaml
```

### Resumability

The workflow is **resumable**: each rule declares the concrete files it writes,
so Snakemake skips any stage whose outputs are already up-to-date and re-runs
only what changed (or what you delete). Interrupted runs pick up where they left
off. A dry run shows exactly what would execute:

```bash
snakemake -s workflow/Snakefile --cores 4 -n
```

## Profiles

A local execution profile is provided at
[`workflow/profiles/local/config.yaml`](../profiles/local/config.yaml)
(4 cores, keep-going, print shell commands, rerun-incomplete). Use it with:

```bash
snakemake -s workflow/Snakefile --workflow-profile workflow/profiles/local
```

An **optional** SLURM cluster profile stub lives at
[`workflow/profiles/slurm/config.yaml`](../profiles/slurm/config.yaml); it is a
template that must be adapted to your cluster before use.
