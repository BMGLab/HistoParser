"""Generate data-derived audit tables from the tracked repository contents.

Produces:
  reports/audit/DATA_INVENTORY.tsv     - every tracked data artifact with size + sha256(head) + role
  reports/audit/ID_MAPPING_AUDIT.tsv   - per-slide identifier map with disagreement flags

This script only reads tracked files; it never modifies data. Run from repo root.
"""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def sha256_prefix(path: Path, nbytes: int = 1 << 20) -> str:
    """sha256 over the first nbytes of a file (fast fingerprint for large files)."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        h.update(fh.read(nbytes))
    return h.hexdigest()[:16]


def classify(rel: str) -> str:
    if rel.startswith("slides/"):
        return "wsi_patch_png"
    if rel.startswith("output_density/"):
        return "histo_features_density"
    if rel.startswith("output/"):
        return "histo_features_normal"
    if "radiomic_features_CaPTk" in rel:
        return "mri_radiomics_captk"
    if rel.endswith(".py"):
        return "legacy_script"
    if rel.endswith((".csv", ".tsv")):
        return "table"
    if rel.endswith((".pdf", ".png")):
        return "figure"
    return "other"


def data_inventory() -> pd.DataFrame:
    files = subprocess.check_output(["git", "ls-files"], cwd=ROOT).decode().splitlines()
    rows = []
    # Roll up the very large per-file trees into one summary row each to stay readable.
    tree_prefixes = {"slides/": [], "output_density/": [], "output/": [],
                     "MR/radiomic_features_CaPTk/": []}
    singles = []
    for rel in files:
        matched = False
        for pref in tree_prefixes:
            if rel.startswith(pref):
                tree_prefixes[pref].append(rel)
                matched = True
                break
        if not matched:
            singles.append(rel)

    for pref, members in tree_prefixes.items():
        total_bytes = sum((ROOT / m).stat().st_size for m in members if (ROOT / m).exists())
        rows.append({
            "artifact": pref + "**",
            "role": classify(pref + "x"),
            "n_files": len(members),
            "total_bytes": total_bytes,
            "total_mb": round(total_bytes / 1e6, 2),
            "sha256_head": "(tree)",
            "tracked": "yes",
            "committable": "no (regenerable/large; keep manifests only)",
        })
    for rel in sorted(singles):
        p = ROOT / rel
        if not p.exists():
            continue
        size = p.stat().st_size
        rows.append({
            "artifact": rel,
            "role": classify(rel),
            "n_files": 1,
            "total_bytes": size,
            "total_mb": round(size / 1e6, 4),
            "sha256_head": sha256_prefix(p),
            "tracked": "yes",
            "committable": "yes" if size < 2_000_000 else "review",
        })
    return pd.DataFrame(rows)


def id_mapping_audit() -> pd.DataFrame:
    cg = pd.read_csv(ROOT / "Cluster_result_analysis" / "cluster_genetic.csv")
    cg["name_prefix"] = cg["preferred_sample_name"].str.extract(r"^(C\d+)")
    cg["name_suffix"] = cg["preferred_sample_name"].str.extract(r"-([A-Za-z0-9]+)$")
    # radiomics 18-patient map (from HistoandMR/all_features.py, embedded)
    rad_patients = {
        "C1245129", "C204057", "C207624", "C208854", "C219555", "C224106",
        "C229764", "C231855", "C234192", "C287328", "C289419", "C298152",
        "C317832", "C330255", "C760878", "C761370", "C827913", "C846363",
    }
    out = pd.DataFrame({
        "ImageID": cg["ImageID"],
        "preferred_sample_name": cg["preferred_sample_name"],
        "case_id": cg["case_id"],
        "PatientID_legacy": cg["PatientID"],
        "name_prefix": cg["name_prefix"],
        "recurrence_suffix": cg["name_suffix"],
        "Cluster": cg["Cluster"],
        "patientID_eq_caseid": cg["PatientID"] == cg["case_id"],
        "patientID_eq_nameprefix": cg["PatientID"] == cg["name_prefix"],
        "caseid_eq_nameprefix": cg["case_id"] == cg["name_prefix"],
        "in_radiomics_subset": cg["PatientID"].isin(rad_patients),
    })
    return out.sort_values("ImageID").reset_index(drop=True)


def main() -> None:
    audit_dir = ROOT / "reports" / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)

    inv = data_inventory()
    inv.to_csv(audit_dir / "DATA_INVENTORY.tsv", sep="\t", index=False)
    print(f"DATA_INVENTORY.tsv: {len(inv)} rows")

    idm = id_mapping_audit()
    idm.to_csv(audit_dir / "ID_MAPPING_AUDIT.tsv", sep="\t", index=False)
    print(f"ID_MAPPING_AUDIT.tsv: {len(idm)} rows")
    print("  PatientID==case_id:", int(idm["patientID_eq_caseid"].sum()), "/", len(idm))
    print("  PatientID==name_prefix:", int(idm["patientID_eq_nameprefix"].sum()), "/", len(idm))
    print("  n patients by PatientID:", idm["PatientID_legacy"].nunique(),
          "| by case_id:", idm["case_id"].nunique(),
          "| by name_prefix:", idm["name_prefix"].nunique())


if __name__ == "__main__":
    main()
