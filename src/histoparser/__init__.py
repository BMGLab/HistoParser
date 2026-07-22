"""HistoParser: interpretable, reproducible multimodal pathology workflow.

Two named analysis modes are preserved throughout the package:

* ``legacy_reproduction`` - reproduces the original scripts and their scientific
  choices as closely as possible, with known limitations labelled.
* ``hardened_primary`` - leakage-resistant, deterministic, patient-aware analysis
  used for the primary benchmark.

The package is organised so that every scientific parameter and path is
configurable (see :mod:`histoparser.config`) and every run is provenance-stamped
(see :mod:`histoparser.provenance`).
"""
from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
