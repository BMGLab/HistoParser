# License Decision Note

**Status: UNRESOLVED — no license file exists in the repository, and none has
been added by this work.**

As of commit `2b4e176`, the repository contains no `LICENSE`, `LICENSE.md`,
`COPYING`, or SPDX header in any source file. Under default copyright law this
means the code is **all-rights-reserved**: third parties have no legal right to
use, copy, modify, or redistribute it, which is almost certainly not the intent
for a method the authors wish to publish as "open and reproducible."

Per the task's non-negotiable rule, **a license must not be chosen on the authors'
behalf.** This note records the issue and options; the authors must decide.

## Why it matters for the manuscript

The manuscript's positioning is "an open, interpretable, reproducible workflow."
Reviewers and readers cannot legally reuse an unlicensed codebase, which
undercuts that claim. A license should be added before or at submission.

## Options (for author decision, not a recommendation to act on now)

| License | Character | Fit |
|---|---|---|
| MIT / BSD-3-Clause | Permissive, minimal conditions | Maximizes reuse and citation; common for academic tools |
| Apache-2.0 | Permissive + explicit patent grant | Good if any patentable method is involved |
| GPL-3.0 | Copyleft; derivatives must stay open | If the authors want to force downstream openness |
| CC-BY-4.0 | For data/figures, **not** code | Consider separately for `data/` manifests and figures |

## Dependency-compatibility note

Key dependencies are permissive/compatible: NumPy/pandas/scikit-learn/SciPy (BSD),
matplotlib (PSF-based), HistomicsTK (Apache-2.0), OpenSlide (LGPL-2.1). None forces
a particular choice, though bundling LGPL components (OpenSlide) argues mildly
against the most restrictive copyleft for the *distribution*.

## Action required

1. Authors select a license.
2. Add `LICENSE` at repo root and an SPDX header policy.
3. Decide separately whether redistributable data/figures carry CC-BY-4.0.

Until then, all new code added by this work inherits the repository's current
(unlicensed) status and is intended solely for the authors' internal use.
