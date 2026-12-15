### Task 6: Stress turnover (Eq. 3) and its counter `d_cum`

New moss state and a new loss. Each moss cohort carries `d_cum`, the number of consecutive days its NPP has been at or below 0, and loses leaf at Druel's Eq. 3 rate `k_l(d_cum)`, which is 0 until `d0`, rises linearly to `k_l_max` at `dm`, falls linearly back to 0 at `df`, and stays 0 beyond (spec, "Decline"; companion design, design lines 48-59). `k_l_max` is 0.005 d⁻¹ (Sam, 2026-12-04), `d0` 20, `dm` 60, and `df` 130 days. The loss goes into the leaf turnover slot in `MaintTurnoverSimpleRetranslocation`, so the litter code receives it and Task 5's step lowers height the same day.

1. **The threshold is NPP ≤ 0, not ORCHIDEE's `min_stomate`.** ORCHIDEE counts NPP below a tiny positive number so that NPP of exactly 0 counts; in FATES moss NPP is exactly 0 under snow ([main-plan Step 3e](docs/superpowers/plans/2026-08-19-moss-grass-pft/plan/task-12-step-03e.md)), so `npp_acc <= 0._r8` counts the same days without a unit-bearing constant.
2. **`d_cum` must be updated before `PRTMaintTurnover`.** `npp_acc` holds the day's NPP from `EDMainMod.F90:552-553`; turnover is at `:569`. The update goes between them, inside `if_not_newlyrecovered`.
3. **A fused cohort takes the larger-biomass parent's `d_cum`,** reading each parent's `n` × leaf carbon before the PRT pools are mixed at `EDCohortDynamicsMod.F90:825`. A recruit never fuses with an established cohort on its first day, since fusion requires matching `isnew` (`:784`).

**Files (FATES):**
- Create: `biogeochem/FatesMossGrowthMod.F90` (and add it to that directory's source list)
- Modify: `biogeochem/FatesCohortMod.F90` (`d_cum`: declaration, `NanValues`, `ZeroValues`, `Copy`, `Dump`), `biogeochem/EDCohortDynamicsMod.F90` (fusion), `main/FatesRestartInterfaceMod.F90` (cohort real under `hlm_use_moss`), `main/EDMainMod.F90` (update and rate), `parteh/PRTLossFluxesMod.F90` (extra turnover argument), `main/FatesInterfaceTypesMod.F90` and `main/FatesInterfaceMod.F90` (four `hlm_moss_*` reals), `main/FatesHistoryInterfaceMod.F90` (two variables)
- Test: `testing/tests/unit/moss_overlay_test/test_MossStressTurnover.pf`

**Files (CTSM):** the four namelist reals through `bld/namelist_files/namelist_definition_ctsm.xml`, `namelist_defaults_ctsm.xml`, `bld/CLMBuildNamelist.pm`, `src/main/clm_varctl.F90`, `src/main/controlMod.F90`, and `src/utils/clmfates_interfaceMod.F90`, following `fates_moss_vcmax_fwet_thresh`; `cime_config/testdefs/testmods_dirs/clm/FatesNvp/user_nl_clm`; main spec §9 (orchestrator).

**Interfaces:**
- Produces, in `FatesMossGrowthMod`: `pure function MossStressDays(d_cum, npp) result(d_cum_new)` (all `real(r8)`; `npp` in kgC per plant per day), and `pure function MossStressTurnoverRate(d_cum, d0, dm, df, k_l_max) result(rate)` (`real(r8)`, rate in d⁻¹).
- Produces: `PRTMaintTurnover(prt, ipft, icanlayer, is_drought, extra_leaf_turnover)` with `real(r8), intent(in), optional :: extra_leaf_turnover`, a daily fraction of leaf added to the leaf-longevity fraction and the sum clamped at 1, passed through to `MaintTurnoverSimpleRetranslocation`. Task 7 adds its rate to the same argument.
- Produces: `currentCohort%d_cum` (`real(r8)`, whole days). Namelist reals `fates_moss_stress_turnover_max`, `fates_moss_stress_onset_days`, `fates_moss_stress_peak_days`, and `fates_moss_stress_end_days`, as `hlm_moss_stress_turnover_max` and so on. History `FATES_MOSS_DCUM_PF` (days, number-weighted mean over moss cohorts) and `FATES_MOSS_STRESS_TURNOVER_PF` (kg m⁻² s⁻¹).
