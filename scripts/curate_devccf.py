#!/usr/bin/env python3
"""Reproducible curation script for TemplateFlow 2.0 staging of tpl-DevCCF.

Stages the 7 developmental cohorts (E11.5, E13.5, E15.5, E18.5, P04, P14, P56)
of the Developmental Mouse Brain Common Coordinate Framework version 1 (DevCCFv1)
from the primary Kim Lab Figshare deposit (CC-BY-4.0, RRID:SCR_025544):
  - Dataset DOI: https://doi.org/10.6084/m9.figshare.26377171.v1
  - Manuscript:  Kronman et al. (2024), Nature Communications 15:9072
                 https://doi.org/10.1038/s41467-024-53254-w

Included valid TemplateFlow 2.0 modalities per cohort (native MRI grid, res-1):
  - T2w  (*_MRI-T2_<res>.nii.gz)
  - FA   (*_MRI-fa_<res>.nii.gz)
  - ADC  (*_MRI-adc_<res>.nii.gz)
  - desc-brain_mask (*_MRI-MaskBrain_<res>.nii.gz)
  - desc-head_mask  (*_MRI-MaskHead_<res>.nii.gz; cohorts 1-4 embryonic)
  - atlas-DevCCF_res-1_dseg (*_DevCCF_Annotations_<res>.nii.gz) + cohort-exact dseg.tsv

Excluded from this initial submission:
  - Warped Allen CCFv3 and MolecularAtlas files inside P04/P14/P56 (excluded to
    keep tpl-DevCCF strictly pure Kim Lab / BICCN CC-BY-4.0 with zero Allen ToU
    dependencies).
  - Non-MRI / unsupported BIDS suffixes in current tfmanager suffixes.yaml:
    LSFM (20 um), STPT (20 um), trace DWI, MTR, a0, M0, and StereotaxicCoords
    (documented in docs/suffix_roadmap.md for follow-up once suffixes are added).

Usage:
  python3 curate_devccf.py --input-dir <downloads/devccf> --output-dir <staging/tpl-DevCCF>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import nibabel as nib
import numpy as np

FIGSHARE_FILES = {
    "zips/E11.5.zip": (
        "https://ndownloader.figshare.com/files/48169828",
        "c447b34c58c3303354119513a451d135",
    ),
    "zips/E13.5.zip": (
        "https://ndownloader.figshare.com/files/48169831",
        "7c8a2d332539ad940b3f709a3ff2a22b",
    ),
    "zips/E15.5.zip": (
        "https://ndownloader.figshare.com/files/48169834",
        "0efdb5abf63757a0c0c973c9ec9c59ca",
    ),
    "zips/E18.5.zip": (
        "https://ndownloader.figshare.com/files/48169837",
        "a9e44a9abab3f097bf547155688888f1",
    ),
    "zips/P04.zip": (
        "https://ndownloader.figshare.com/files/48169840",
        "07faa5fbae0d9c60fce9b5b22e1dafe4",
    ),
    "zips/P14.zip": (
        "https://ndownloader.figshare.com/files/48169846",
        "05c617c9f57a6101aff16a7285231d5b",
    ),
    "zips/P56.zip": (
        "https://ndownloader.figshare.com/files/48169843",
        "9acc8b145745f920549bd2d6804e734c",
    ),
    "DevCCFv1_OntologyStructure.xlsx": (
        "https://ndownloader.figshare.com/files/48169825",
        "91c948371bc4a3ca35610edb65d31f8a",
    ),
}

COHORT_SPECS = [
    {
        "id": "1",
        "folder": "E11.5",
        "prefix": "E11-5",
        "res_str": "31.5um",
        "name": "E11.5 (embryonic day 11.5)",
        "age": [1.64, 1.64],
        "units": "weeks",
        "age_reference": "postmenstrual",
        "has_head_mask": True,
    },
    {
        "id": "2",
        "folder": "E13.5",
        "prefix": "E13-5",
        "res_str": "34um",
        "name": "E13.5 (embryonic day 13.5)",
        "age": [1.93, 1.93],
        "units": "weeks",
        "age_reference": "postmenstrual",
        "has_head_mask": True,
    },
    {
        "id": "3",
        "folder": "E15.5",
        "prefix": "E15-5",
        "res_str": "37.5um",
        "name": "E15.5 (embryonic day 15.5)",
        "age": [2.21, 2.21],
        "units": "weeks",
        "age_reference": "postmenstrual",
        "has_head_mask": True,
    },
    {
        "id": "4",
        "folder": "E18.5",
        "prefix": "E18-5",
        "res_str": "40um",
        "name": "E18.5 (embryonic day 18.5)",
        "age": [2.64, 2.64],
        "units": "weeks",
        "age_reference": "postmenstrual",
        "has_head_mask": True,
    },
    {
        "id": "5",
        "folder": "P04",
        "prefix": "P04",
        "res_str": "50um",
        "name": "P04 (postnatal day 4)",
        "age": [0.57, 0.57],
        "units": "weeks",
        "age_reference": "postnatal",
        "has_head_mask": False,
    },
    {
        "id": "6",
        "folder": "P14",
        "prefix": "P14",
        "res_str": "50um",
        "name": "P14 (postnatal day 14)",
        "age": [2.0, 2.0],
        "units": "weeks",
        "age_reference": "postnatal",
        "has_head_mask": False,
    },
    {
        "id": "7",
        "folder": "P56",
        "prefix": "P56",
        "res_str": "50um",
        "name": "P56 (postnatal day 56)",
        "age": [8.0, 8.0],
        "units": "weeks",
        "age_reference": "postnatal",
        "has_head_mask": False,
    },
]

AUTHORS = [
    "Kronman FN",
    "Liwang JK",
    "Betty R",
    "Vanselow DJ",
    "Wu YT",
    "Tustison NJ",
    "Bhandiwad A",
    "Manjila SB",
    "Minteer JA",
    "Shin D",
    "Lee CH",
    "Patil R",
    "Duda JT",
    "Xue J",
    "Lin Y",
    "Cheng KC",
    "Puelles L",
    "Gee JC",
    "Zhang J",
    "Ng L",
    "Kim Y",
]


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_inputs(input_dir: Path) -> Path:
    unpacked = input_dir / "unpacked"
    unpacked.mkdir(parents=True, exist_ok=True)
    for rel, (url, expected_md5) in FIGSHARE_FILES.items():
        dst = input_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists() or md5_file(dst) != expected_md5:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=300) as resp, dst.open("wb") as out:
                out.write(resp.read())
            got = md5_file(dst)
            if got != expected_md5:
                raise RuntimeError(f"MD5 mismatch for {rel}: {got} != {expected_md5}")
        if rel.endswith(".zip"):
            folder = rel.split("/")[1].replace(".zip", "")
            if not (unpacked / folder).exists():
                with zipfile.ZipFile(dst) as zf:
                    zf.extractall(unpacked)
    return unpacked


def parse_ontology(xlsx_path: Path) -> dict[int, dict[str, str]]:
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(xlsx_path) as zf:
        ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
        ss = [
            "".join(t.text or "" for t in si.findall(".//m:t", ns))
            for si in ss_root.findall("m:si", ns)
        ]
        sroot = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
        rows: list[dict[str, str]] = []
        for row in sroot.findall(".//m:sheetData/m:row", ns):
            vals: dict[str, str] = {}
            for c in row.findall("m:c", ns):
                col = re.match(r"^([A-Z]+)", c.attrib["r"]).group(1)
                t = c.attrib.get("t")
                v = c.find("m:v", ns)
                vals[col] = "" if v is None else (ss[int(v.text)] if t == "s" else v.text)
            rows.append(vals)

    def clean(val: str) -> str:
        s = re.sub(r"[\t\r\n]+", " ", val).strip()
        return s if s else "n/a"

    ont: dict[int, dict[str, str]] = {}
    for r in rows[2:]:
        id16_s = r.get("I", "").strip()
        if not id16_s.isdigit():
            continue
        idx = int(id16_s)
        hx = r.get("F", "").strip().lower()
        color = f"#{hx}" if re.match(r"^[0-9a-f]{6}$", hx) else "n/a"
        parent16 = clean(r.get("O", ""))
        if parent16 == "[]":
            parent16 = "n/a"
        ont[idx] = {
            "index": str(idx),
            "name": clean(r.get("K", "")),
            "abbreviation": clean(r.get("B", "")),
            "color": color,
            "parent_index": parent16,
            "structure_id_path": clean(r.get("M", "")),
            "ontology_source": clean(r.get("P", "")),
            "admba_acronym": clean(r.get("A", "")),
            "admba_name": clean(r.get("J", "")),
        }
    return ont


def canonicalize_and_save(
    src_path: Path,
    out_path: Path,
    dtype: np.dtype,
    kind: str,
) -> nib.Nifti1Image:
    src = nib.load(str(src_path))
    canon = nib.as_closest_canonical(src)
    arr = np.asarray(canon.dataobj)
    if kind == "dseg":
        assert np.all(arr == np.round(arr)), f"Non-integer labels in {src_path}"
        arr_out = np.round(arr).astype(np.int16)
    elif kind == "mask":
        arr_out = (arr > 0.5).astype(np.uint8)
    else:
        arr_out = arr.astype(dtype)

    aff = np.array(canon.affine, dtype=np.float64)
    # Eliminate negative zeros in affine translation/diagonal
    aff[np.abs(aff) == 0.0] = 0.0

    hdr = nib.Nifti1Header()
    if kind == "anat":
        hdr.set_data_dtype(np.int16)
        hdr.set_slope_inter(np.nan, np.nan)
    else:
        hdr.set_data_dtype(dtype)
        hdr.set_slope_inter(1.0, 0.0)
    hdr.set_xyzt_units("mm", "unknown")
    out_img = nib.Nifti1Image(arr_out, aff, header=hdr)
    out_img.set_sform(aff, code=1)
    out_img.set_qform(aff, code=1)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    nib.save(out_img, str(out_path))
    return out_img


def write_dseg_tsv(
    ont: dict[int, dict[str, str]], vol_ids: set[int], out_tsv: Path
) -> None:
    missing = sorted(vol_ids - set(ont))
    if missing:
        raise ValueError(f"Volume label IDs missing from ontology: {missing[:10]}")
    cols = [
        "index",
        "name",
        "abbreviation",
        "color",
        "parent_index",
        "structure_id_path",
        "ontology_source",
        "admba_acronym",
        "admba_name",
    ]
    with out_tsv.open("w", encoding="utf-8", newline="\n") as fp:
        fp.write("\t".join(cols) + "\n")
        for idx in sorted(vol_ids):
            row = ont[idx]
            fp.write("\t".join(row[c] for c in cols) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--cc-by-text",
        type=Path,
        default=Path("/home/gdevenyi/projects/templateflow/docs/licenses/CC-BY-4.0.txt"),
    )
    args = parser.parse_args()

    unpacked = ensure_inputs(args.input_dir)
    ont = parse_ontology(args.input_dir / "DevCCFv1_OntologyStructure.xlsx")

    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    (out / "docs" / "atlases").mkdir(parents=True, exist_ok=True)
    (out / "scripts").mkdir(parents=True, exist_ok=True)

    cohort_meta: dict[str, dict] = {}
    summary_rows: list[str] = []

    for spec in COHORT_SPECS:
        cid = spec["id"]
        cdir_src = unpacked / spec["folder"]
        cdir_dst = out / f"cohort-{cid}"
        cdir_dst.mkdir(parents=True, exist_ok=True)
        pref = spec["prefix"]
        rstr = spec["res_str"]

        t2_img = canonicalize_and_save(
            cdir_src / f"{pref}_MRI-T2_{rstr}.nii.gz",
            cdir_dst / f"tpl-DevCCF_cohort-{cid}_res-1_T2w.nii.gz",
            np.float32,
            "anat",
        )
        canonicalize_and_save(
            cdir_src / f"{pref}_MRI-fa_{rstr}.nii.gz",
            cdir_dst / f"tpl-DevCCF_cohort-{cid}_res-1_FA.nii.gz",
            np.float32,
            "anat",
        )
        canonicalize_and_save(
            cdir_src / f"{pref}_MRI-adc_{rstr}.nii.gz",
            cdir_dst / f"tpl-DevCCF_cohort-{cid}_res-1_ADC.nii.gz",
            np.float32,
            "anat",
        )
        canonicalize_and_save(
            cdir_src / f"{pref}_MRI-MaskBrain_{rstr}.nii.gz",
            cdir_dst / f"tpl-DevCCF_cohort-{cid}_res-1_desc-brain_mask.nii.gz",
            np.uint8,
            "mask",
        )
        if spec["has_head_mask"]:
            canonicalize_and_save(
                cdir_src / f"{pref}_MRI-MaskHead_{rstr}.nii.gz",
                cdir_dst / f"tpl-DevCCF_cohort-{cid}_res-1_desc-head_mask.nii.gz",
                np.uint8,
                "mask",
            )
        dseg_img = canonicalize_and_save(
            cdir_src / f"{pref}_DevCCF_Annotations_{rstr}.nii.gz",
            cdir_dst / f"tpl-DevCCF_cohort-{cid}_atlas-DevCCF_res-1_dseg.nii.gz",
            np.int16,
            "dseg",
        )
        vol_ids = set(int(x) for x in np.unique(np.asarray(dseg_img.dataobj)) if x != 0)
        write_dseg_tsv(
            ont,
            vol_ids,
            cdir_dst / f"tpl-DevCCF_cohort-{cid}_atlas-DevCCF_dseg.tsv",
        )

        zooms = [round(float(z), 6) for z in t2_img.header.get_zooms()[:3]]
        shape = [int(s) for s in t2_img.shape[:3]]
        origin = [round(float(o), 6) for o in t2_img.affine[:3, 3]]
        cohort_meta[cid] = {
            "name": spec["name"],
            "age": spec["age"],
            "units": spec["units"],
            "age_reference": spec["age_reference"],
            "res": {
                "1": {
                    "zooms": zooms,
                    "shape": shape,
                    "origin": origin,
                }
            },
        }
        summary_rows.append(
            f"| cohort-{cid} | {spec['folder']} | {zooms[0]} mm | {shape} | {len(vol_ids)} |"
        )

    # Shared dseg.json documenting extra columns in every cohort's dseg.tsv
    dseg_json = {
        "parent_index": {
            "Description": "16-bit DevCCF integer ID (ID16) of the parent structure in the developmental ontology hierarchy."
        },
        "structure_id_path": {
            "Description": "Slash-delimited hierarchical path of 16-bit DevCCF structure IDs from root (15564) to this structure."
        },
        "ontology_source": {
            "Description": "Provenance of the ontology entry (ADMBA or DevCCF modification)."
        },
        "admba_acronym": {
            "Description": "Original Allen Developing Mouse Brain Atlas (ADMBA) acronym prior to DevCCF updates, if applicable."
        },
        "admba_name": {
            "Description": "Original Allen Developing Mouse Brain Atlas (ADMBA) structure name prior to DevCCF updates, if applicable."
        },
    }
    (out / "tpl-DevCCF_atlas-DevCCF_dseg.json").write_text(
        json.dumps(dseg_json, indent=2) + "\n", encoding="utf-8"
    )

    tpl_desc = {
        "Identifier": "DevCCF",
        "Name": "Developmental Mouse Brain Common Coordinate Framework (DevCCF v1)",
        "Description": (
            "Multimodal ex-vivo symmetric MRI templates (T2w, FA, ADC) and 3D "
            "developmental neuroanatomical atlases spanning seven embryonic and "
            "postnatal C57BL/6J mouse stages (E11.5 to P56)."
        ),
        "Authors": AUTHORS,
        "Curators": ["Devenyi GA"],
        "License": "CC-BY-4.0",
        "Species": "Mus musculus",
        "Version": "1.0",
        "RRID": "RRID:SCR_025544",
        "Funding": [
            "NIH RF1MH12460501",
            "NIH R01NS108407",
            "NIH R01MH116176",
            "NIH R01EB031722",
        ],
        "HowToAcknowledge": (
            "Please cite Kronman et al. (2024) Nature Communications 15:9072 and "
            "the DevCCFv1 Figshare dataset (https://doi.org/10.6084/m9.figshare.26377171.v1), "
            "and acknowledge the BRAIN Initiative Cell Census Network (BICCN) and the Kim Lab."
        ),
        "ReferencesAndLinks": [
            "https://doi.org/10.1038/s41467-024-53254-w",
            "https://doi.org/10.6084/m9.figshare.26377171.v1",
            "https://doi.org/10.5281/zenodo.12853683",
            "https://kimlab.io/brain-map/DevCCF/",
        ],
        "BIDSVersion": "1.11.0",
        "TemplateFlowVersion": "2.0.0",
        "cohort": cohort_meta,
    }
    (out / "template_description.json").write_text(
        json.dumps(tpl_desc, indent=2) + "\n", encoding="utf-8"
    )

    # LICENSE (CC-BY-4.0)
    cc_body = args.cc_by_text.read_text(encoding="utf-8")
    (out / "LICENSE").write_text(
        "SPDX-License-Identifier: CC-BY-4.0\n\n" + cc_body, encoding="utf-8"
    )

    # tpl-DevCCF_atlases.tsv
    atlas_cols = [
        "atlas_id",
        "name",
        "license",
        "description",
        "authors",
        "references_and_links",
        "species",
        "rrid",
        "readme",
    ]
    atlas_row = {
        "atlas_id": "atlas-DevCCF",
        "name": "Developmental Mouse Brain Common Coordinate Framework Ontology Atlas (DevCCF v1)",
        "license": "CC-BY-4.0",
        "description": (
            "Age-specific 3D prosomeric developmental mouse brain anatomical "
            "parcellations defined across seven stages (E11.5 to P56) using "
            "16-bit DevCCF ontology IDs (75 to 283 active structures per cohort)."
        ),
        "authors": json.dumps(AUTHORS),
        "references_and_links": json.dumps(
            [
                "https://doi.org/10.1038/s41467-024-53254-w",
                "https://doi.org/10.6084/m9.figshare.26377171.v1",
                "https://kimlab.io/brain-map/DevCCF/",
            ]
        ),
        "species": "Mus musculus",
        "rrid": "RRID:SCR_025544",
        "readme": "docs/atlases/DevCCF.md",
    }
    with (out / "tpl-DevCCF_atlases.tsv").open("w", encoding="utf-8", newline="\n") as fp:
        fp.write("\t".join(atlas_cols) + "\n")
        fp.write("\t".join(atlas_row[c] for c in atlas_cols) + "\n")

    # docs/atlases/DevCCF.md
    table_md = "\n".join(summary_rows)
    (out / "docs" / "atlases" / "DevCCF.md").write_text(
        f"""# DevCCF v1 Developmental Mouse Brain Atlas

The Developmental Mouse Brain Common Coordinate Framework (`DevCCF`, version 1;
Kronman et al., 2024; `RRID:SCR_025544`) provides symmetric 3D developmental
anatomical parcellations across seven embryonic and postnatal mouse stages
(`E11.5`, `E13.5`, `E15.5`, `E18.5`, `P04`, `P14`, and `P56`), following the
prosomeric developmental ontology framework (`DevCCFv1_OntologyStructure.xlsx`).

## Cohort Parcellations (Native MRI Grid, `res-1`)

| Cohort | Stage | Voxel Size | RAS Shape | Active Labels |
|---|---|---|---|---|
{table_md}

## Curation Notes

- Every cohort's `dseg` volume uses 16-bit DevCCF structure IDs (`ID16`, range
  `15564`-`21558`, lossless unscaled `int16`) reoriented to RAS+ with millimeter
  units and synchronized `sform`/`qform`.
- Each `cohort-<N>/tpl-DevCCF_cohort-<N>_atlas-DevCCF_dseg.tsv` lists the exact
  active structures present in that cohort's `res-1` volume, with `#RRGGBB`
  colors, acronyms, parent indices, and full hierarchical paths from
  `DevCCFv1_OntologyStructure.xlsx`.
- Warped adult Allen CCFv3 and MolecularAtlas annotations bundled in the upstream
  P04/P14/P56 archives were excluded so that `tpl-DevCCF` remains strictly
  `CC-BY-4.0`.
""",
        encoding="utf-8",
    )

    # docs/suffix_roadmap.md
    (out / "docs" / "suffix_roadmap.md").write_text(
        """# Upstream DevCCF Modalities Deferred Pending TemplateFlow Suffix Support

The upstream DevCCFv1 Figshare archive (`https://doi.org/10.6084/m9.figshare.26377171.v1`,
`CC-BY-4.0`) contains additional co-registered modalities that do not yet have
permitted suffixes in `tfmanager/schema/suffixes.yaml` (`TemplateFlowVersion 2.0.0`):

1. **Light-Sheet Fluorescence Microscopy (`LSFM` / `SPIM`, 20 um isotropic, all 7 cohorts):**
   Requires adding a microscopy/SPIM suffix (e.g., `SPIM` or `LSFM`) to `suffixes.yaml`
   before adding the 20 um `res-2` templates and 20 um `atlas-DevCCF_res-2_dseg` volumes.
2. **Serial Two-Photon Tomography (`STPT`, 20 um isotropic, P04 and P14 `Extras/`):**
   Requires adding `STPT` to `suffixes.yaml` (also needed for standalone Allen CCFv3).
3. **Additional MRI Contrasts (`MRI-dwi` trace DWI, `MRI-MTR`, `MRI-a0`, `MRI-M0`):**
   `MTR` (magnetization transfer ratio), `dwi` (trace diffusion-weighted average),
   and `a0`/`M0` are not currently listed in `suffixes.yaml` (`FA` and `ADC` are
   already supported and included here).
4. **Stereotaxic Coordinate Grids (`StereotaxicCoords`, P04/P14/P56):**
   Non-anatomical coordinate reference grids without a standard BIDS/TemplateFlow suffix.

Once `tfmanager/schema/suffixes.yaml` adds `SPIM` (or `LSFM`), `STPT`, and `MTR`,
those CC-BY-4.0 files can be added directly into `tpl-DevCCF` via `curate_devccf.py`.
""",
        encoding="utf-8",
    )

    # README.md
    (out / "README.md").write_text(
        f"""# Developmental Mouse Brain Common Coordinate Framework (`tpl-DevCCF`)

## Overview

`tpl-DevCCF` packages the Developmental Mouse Brain Common Coordinate Framework
version 1 (`DevCCFv1`; Kronman et al., 2024; `RRID:SCR_025544`), a BRAIN
Initiative Cell Census Network (BICCN) open-access resource released under
`CC-BY-4.0` by the Yongsoo Kim Lab (Penn State College of Medicine) and
collaborators.

Across seven developmental stages of C57BL/6J mice (`E11.5`, `E13.5`, `E15.5`,
`E18.5`, `P04`, `P14`, and `P56`), DevCCFv1 provides morphologically undistorted
symmetric ex-vivo MRI templates constructed from 66 pooled male and female mouse
brain specimens (paired upstream with 70 LSFM brains) alongside age-specific 3D
prosomeric anatomical parcellations.

## Cohorts and Modalities

| Cohort | Stage | Voxel Size | RAS Shape | Active Labels |
|---|---|---|---|---|
{table_md}

Every cohort provides native-resolution (`res-1`) `T2w`, `FA`, and `ADC` MRI
templates, a binary brain mask (`desc-brain_mask`), and the `atlas-DevCCF`
discrete segmentation (`dseg` + cohort-exact `dseg.tsv`). Embryonic cohorts
(`cohort-1` through `cohort-4`) also include a whole-head mask (`desc-head_mask`).

## Curation and License Notes

- **Source:** Official Figshare release `DevCCFv1`
  (`https://doi.org/10.6084/m9.figshare.26377171.v1`, MD5-verified), released
  explicitly under `CC-BY-4.0` in `DevCCFv1_ReadMe.md` and BICCN data-sharing terms.
- **Standardization:** All NIfTI volumes were canonically reoriented from upstream
  `RIA` to TemplateFlow standard `RAS+` with millimeter units and synchronized
  `sform`/`qform` (`code=1`). Masks are stored as unscaled `uint8`; discrete
  segmentations are stored as unscaled `int16` (`ID16` values `15564`-`21558`).
- **Age encoding:** Per TemplateFlow 2.0 `cohort` schema (`units: weeks`),
  embryonic stages E11.5-E18.5 are encoded in gestational weeks
  (`age_reference: postmenstrual`) and postnatal stages P04-P56 in postnatal weeks
  (`age_reference: postnatal`), with exact embryonic/postnatal day labels in `name`.
- **Deferred upstream files:** Warped adult Allen CCFv3 and MolecularAtlas files
  were excluded to preserve strict `CC-BY-4.0` provenance. Non-MRI modalities
  (`LSFM`, `STPT`) and unsupported MRI suffixes (`MTR`, `dwi`) are documented in
  `docs/suffix_roadmap.md` pending `tfmanager` suffix additions.
""",
        encoding="utf-8",
    )

    # CHANGES
    (out / "CHANGES").write_text(
        """1.0.0 2026-12-14
  - Initial TemplateFlow 2.0 staging of DevCCFv1 (CC-BY-4.0) across all 7
    developmental mouse cohorts (E11.5, E13.5, E15.5, E18.5, P04, P14, P56) with
    T2w, FA, ADC, brain/head masks, and age-specific atlas-DevCCF parcellations.
""",
        encoding="utf-8",
    )

    print("Staged tpl-DevCCF successfully at", out)


if __name__ == "__main__":
    main()
