# Developmental Mouse Brain Common Coordinate Framework (`tpl-DevCCF`)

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
| cohort-1 | E11.5 | 0.0315 mm | [198, 229, 320] | 75 |
| cohort-2 | E13.5 | 0.034 mm | [223, 323, 188] | 97 |
| cohort-3 | E15.5 | 0.0375 mm | [256, 320, 220] | 137 |
| cohort-4 | E18.5 | 0.04 mm | [272, 320, 256] | 140 |
| cohort-5 | P04 | 0.05 mm | [256, 320, 224] | 184 |
| cohort-6 | P14 | 0.05 mm | [256, 320, 224] | 283 |
| cohort-7 | P56 | 0.05 mm | [256, 360, 182] | 282 |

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
