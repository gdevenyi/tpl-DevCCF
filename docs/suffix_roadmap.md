# Upstream DevCCF Modalities Deferred Pending TemplateFlow Suffix Support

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
