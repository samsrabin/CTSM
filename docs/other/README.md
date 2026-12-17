# ORCHIDEE and Druel et al. (2017) reference material

- **`ORC-HL-VEG/`** (git-ignored, so not in every checkout): ORCHIDEE source as used by Druel et al. (2017)
  - Commit `b74ae16` (2017-03-27) of https://github.com/ArseneD/ORC-HL-VEG: the commit named in the paper's code availability statement (ORC-HL-VEGv1.0, based on ORCHIDEE rev1322)
  - Recreate from the top of a checkout: `git init docs/other/ORC-HL-VEG && cd docs/other/ORC-HL-VEG && git remote add origin https://github.com/ArseneD/ORC-HL-VEG.git && git fetch --depth 1 origin b74ae16747e656ddff5f9929cad46ec714f6235c && git checkout FETCH_HEAD`
  - Non-vascular plant (moss/lichen) is MTC 14; `vascular_mtc` is false there
  - Per-PFT defaults: `src_parameters/constantes_mtc.f90`; global constants: `src_parameters/constantes_var.f90`; run.def keys that override them: `src_parameters/pft_parameters.f90`
  - Maintenance respiration, incl. the leaf canopy-nitrogen factor and the NVP desiccation multiplier: `src_stomate/stomate_resp.f90`
  - Photosynthesis, incl. the Vcmax nitrogen profile and Rd: `src_sechiba/diffuco.f90`
  - Leaf age classes and turnover: `src_stomate/stomate_npp.f90`, `stomate_vmax.f90`, `stomate_data.f90`, `stomate_turnover.f90`
  - No run configuration in the repo; see the next item
- **`emails-with-arsene-druel/toprunv5.16-05v5.def`**: Druel's run configuration (run.def), received by email
  - Any key set here overrides the code default (e.g., `CM_ZERO_LEAF__14`); any key absent here takes the code default
- **`fvpd_vs_vpd.png`** (git LFS): ORCHIDEE's humidity factor `fvpd` and `a1 − b1 × VPD` vs. VPD for b₁ = 0.14 (grass) and 0.41 (NVP), computed from the formula in `diffuco.f90`, not from model output
- **The paper:** Druel et al. (2017), Geosci. Model Dev. 10, 4693–4722, https://doi.org/10.5194/gmd-10-4693-2017 (open access)
  - Supplement: https://gmd.copernicus.org/articles/10/4693/2017/gmd-10-4693-2017-supplement.pdf
