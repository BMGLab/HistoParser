"""QuPath comparator adapter (tissue classifier + handcrafted features).

QuPath (https://qupath.github.io) is a Java desktop application for
whole-slide-image analysis. It competes with HistoParser at two component
stages: a pixel/tissue **classifier** for tissue-vs-background, and
**handcrafted feature** measurements on detected objects.

QuPath is **not a pip package** -- it is a standalone binary. In reproducible
batch use it is invoked headlessly against a fixed Groovy script and a QuPath
project::

    QuPath script <analysis.groovy> --project <project.qpproj>

Neither the QuPath binary, the ``.groovy`` script, nor the ``.qpproj`` project is
present here. This adapter detects the binary on ``PATH`` and returns a
structured failure record instead of raising.
"""
from __future__ import annotations

import shutil

from . import failure_record


def component_role() -> str:
    """Return the pipeline stage(s) this comparator competes at."""
    return "tissue classifier + handcrafted features (headless via project files)"


def run(groovy_script: str | None = None, project_file: str | None = None) -> dict:
    """Detect a QuPath binary and return a failure record when it cannot run.

    Args:
        groovy_script: Optional path to the fixed ``.groovy`` analysis script.
        project_file: Optional path to the ``.qpproj`` QuPath project.

    Returns:
        A failure record (``status == "unavailable"``). Detection is by locating
        a ``QuPath`` executable on ``PATH`` -- QuPath is not importable from
        Python. Never a fabricated metric.
    """
    binary = shutil.which("QuPath") or shutil.which("qupath")
    if binary is None:
        reason = (
            "QuPath binary not found on PATH; it is a standalone application "
            "(not a pip package) run headlessly via a fixed .groovy script + "
            ".qpproj project, none of which are present"
        )
    else:
        reason = (
            f"QuPath binary found at {binary} but the fixed analysis .groovy "
            "script and .qpproj project (and the WSIs) are absent"
        )
    return failure_record(
        comparator="QuPath",
        reason=reason,
        install_hint=(
            "Install the QuPath application (not pip); run headless with "
            "`QuPath script <analysis.groovy> --project <project.qpproj>`"
        ),
        component_role=component_role(),
    )
