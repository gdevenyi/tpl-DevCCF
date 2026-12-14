# DevCCF v1 Developmental Mouse Brain Atlas

The Developmental Mouse Brain Common Coordinate Framework (`DevCCF`, version 1;
Kronman et al., 2024; `RRID:SCR_025544`) provides symmetric 3D developmental
anatomical parcellations across seven embryonic and postnatal mouse stages
(`E11.5`, `E13.5`, `E15.5`, `E18.5`, `P04`, `P14`, and `P56`), following the
prosomeric developmental ontology framework (`DevCCFv1_OntologyStructure.xlsx`).

## Cohort Parcellations (Native MRI Grid, `res-1`)

| Cohort | Stage | Voxel Size | RAS Shape | Active Labels |
|---|---|---|---|---|
| cohort-1 | E11.5 | 0.0315 mm | [198, 229, 320] | 75 |
| cohort-2 | E13.5 | 0.034 mm | [223, 323, 188] | 97 |
| cohort-3 | E15.5 | 0.0375 mm | [256, 320, 220] | 137 |
| cohort-4 | E18.5 | 0.04 mm | [272, 320, 256] | 140 |
| cohort-5 | P04 | 0.05 mm | [256, 320, 224] | 184 |
| cohort-6 | P14 | 0.05 mm | [256, 320, 224] | 283 |
| cohort-7 | P56 | 0.05 mm | [256, 360, 182] | 282 |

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
