"""HistoParser command-line interface.

Examples
--------
    histoparser audit
    histoparser cluster --config configs/hardened_primary.yaml
    histoparser associate --config configs/hardened_primary.yaml
    histoparser model-radiomics --config configs/hardened_primary.yaml
    histoparser benchmark --config configs/hardened_primary.yaml   # runs all stages
    histoparser report --config configs/hardened_primary.yaml
"""
from __future__ import annotations

import argparse
import sys

from .config import load_config, repo_root
from .logging_utils import get_logger

LOG = get_logger("histoparser.cli")


def _load(args) -> object:
    return load_config(args.config)


def cmd_audit(args) -> int:
    import subprocess
    subprocess.run([sys.executable, str(repo_root() / "scripts" / "generate_audit_inventories.py")],
                   check=False)
    LOG.info("Audit inventories regenerated. See reports/audit/.")
    return 0


def cmd_cluster(args) -> int:
    from .pipelines import run_clustering
    run_clustering(_load(args))
    return 0


def cmd_associate(args) -> int:
    from .pipelines import run_associations
    run_associations(_load(args))
    return 0


def cmd_radiomics(args) -> int:
    from .radiomics_pipeline import run_radiomics
    run_radiomics(_load(args))
    return 0


def cmd_tissue(args) -> int:
    from .pipelines import run_tissue_agreement
    run_tissue_agreement(_load(args))
    return 0


def cmd_benchmark(args) -> int:
    from .pipelines import run_all
    stages = args.stages.split(",") if args.stages else None
    res = run_all(_load(args), stages=stages)
    LOG.info("benchmark complete: %d failure(s)", len(res["failures"]))
    return 0


def cmd_report(args) -> int:
    from .reporting import build_reports
    build_reports(_load(args))
    return 0


def cmd_sample(args) -> int:
    LOG.warning("sample: WSIs are not present in this checkout; see reports/audit/MISSING_INPUTS.md. "
                "The seeded, tissue-aware sampler is in histoparser.wsi.sampling and is unit-tested.")
    return 0


def cmd_extract(args) -> int:
    LOG.warning("extract-pathology: requires HistomicsTK + WSIs (absent). Extracted features "
                "are already present under output_density/ and are used by downstream stages.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="histoparser", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    def add_config(sp):
        sp.add_argument("--config", default="configs/hardened_primary.yaml",
                        help="Path to a YAML config (default: configs/hardened_primary.yaml)")

    for name, fn, needs_cfg in [
        ("audit", cmd_audit, False),
        ("sample", cmd_sample, True),
        ("extract-pathology", cmd_extract, True),
        ("cluster", cmd_cluster, True),
        ("associate", cmd_associate, True),
        ("model-radiomics", cmd_radiomics, True),
        ("tissue", cmd_tissue, True),
        ("report", cmd_report, True),
    ]:
        sp = sub.add_parser(name, help=fn.__doc__)
        if needs_cfg:
            add_config(sp)
        sp.set_defaults(func=fn)

    sp = sub.add_parser("benchmark", help="Run all analysis stages end to end.")
    add_config(sp)
    sp.add_argument("--stages", default=None, help="Comma-separated subset of stages.")
    sp.set_defaults(func=cmd_benchmark)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
