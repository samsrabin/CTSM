### Task 7: Self-shading turnover (Eq. 4)

A second loss, the one that limits standing biomass: when a moss cohort's LAI per crown area exceeds `LAI_lim`, it loses `exp(l_coef × (LAI − LAI_lim)) − 1` of its leaf per day; at or below `LAI_lim` the loss is 0, not negative (companion design, "Self-shading turnover"). `LAI_lim` is 2.4 and `l_coef` 0.014. The LAI is the cohort's `treelai`, which at turnover time holds the previous day's end-of-day value (`wrap_update_hlmfates_dyn`'s `call canopy_summarization(this%fates(nc)%nsites, &` in `clmfates_interfaceMod.F90`, and `UpdateCohortLAI`'s `call  tree_lai_sai(leaf_c, currentCohort%pft, currentCohort%c_area, currentCohort%n, …` in `EDCanopyStructureMod.F90`); a one-day lag in a loss that acts on a slowly growing mat is accepted.

**Files (FATES):**
- Modify: `biogeochem/FatesMossGrowthMod.F90` (`MossSelfShadingTurnoverRate`), `biogeochem/FatesCohortMod.F90` (`moss_selfshade_turnover` and `moss_selfshade_lai`: declaration, `NanValues`, `ZeroValues`, `Copy`, `Dump`), `biogeochem/EDCohortDynamicsMod.F90` (fusion), `main/EDMainMod.F90` (the rate, the stored loss, and the stored LAI), `main/FatesInterfaceTypesMod.F90` and `main/FatesInterfaceMod.F90` (two `hlm_moss_*` reals), `main/FatesHistoryInterfaceMod.F90` (two variables). No restart variable.
- Test: `testing/tests/unit/moss_overlay_test/test_MossSelfShading.pf`
- Modify (FATES): `testing/tests/unit/moss_overlay_test/CMakeLists.txt` (`pfunit_sources`)

**Files (CTSM):** the two namelist reals through the same files as Task 6's four, following `fates_moss_vcmax_fwet_thresh`; `cime_config/testdefs/testmods_dirs/clm/FatesNvp/user_nl_clm`; main spec §8 and §9 (orchestrator).

**Interfaces:**
- Consumes: Task 6's `extra_leaf_turnover` argument and module.
- Produces: `pure function MossSelfShadingTurnoverRate(lai, lai_lim, l_coef) result(rate)` (`real(r8)`, d⁻¹).
- Produces: `currentCohort%moss_selfshade_turnover` (`real(r8)`, kgC per plant per day), the day's Eq. 4 loss, set in `EDMainMod` from the `treelai` and leaf the rate was applied to, and `currentCohort%moss_selfshade_lai` (`real(r8)`, m² m⁻²), the `treelai` that rate read. Both go in `NanValues` and `ZeroValues` (so the history call at cold start and restart reads 0), `Copy`, and `Dump`; fusion takes their `n`-weighted mean; neither is restarted. They are needed because `canopy_summarization` recomputes `treelai` from the new leaf before history is written, and the leaf turnover slot does not separate Eq. 4 from the other leaf losses. Namelist reals `fates_moss_selfshade_lai_lim` and `fates_moss_selfshade_coef`. History `FATES_MOSS_SELFSHADE_TURNOVER_PF` (kg m⁻² s⁻¹, `moss_selfshade_turnover` × `n` per m² of land ÷ `sec_per_day`), kept separate from the longevity and Eq. 3 losses because Task 11 asks whether it ever acts (spec §5.8), and `FATES_MOSS_TREELAI_PF` (m² m⁻², crown-area-weighted mean over moss cohorts of `moss_selfshade_lai`, the `treelai` Eq. 4 read that day).
