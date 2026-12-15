### Task 5: Height falls with leaf

The overlay's central change: dbh follows leaf down as well as up, so a loss lowers the mat the same day and there is never a deficit to refill (spec §5.2). For moss, `EvaluateAndCorrectDBH` sets dbh from leaf with `dbh_from_bleaf` whenever the two disagree, in either direction; other PFTs keep the one-way `ForceDBH` push. The task also adds the standalone script that checks the overlay identity on history output (spec §5.8; Sam, 2026-12-14), which is deleted before merge ([main-plan Task 13](docs/superpowers/plans/2026-08-19-moss-grass-pft/plan/task-13.md)).

1. **The step is invisible to `FATES_DDBH`-type rates.** `EvaluateAndCorrectDBH` runs before `dbh_old` is saved (`ed_integrate_state_variables` in `main/EDMainMod.F90`: `call EvaluateAndCorrectDBH(currentCohort,delta_dbh,delta_height)` is followed by `dbh_old  = currentCohort%dbh`, and `currentCohort%ddbhdt    = (currentCohort%dbh-dbh_old)/hlm_freq_day` comes after phase 3), so its changes, up or down, do not enter `ddbhdt`; Task 3's phase-1 step does. That is today's behaviour for the upward push and is not changed here.

**Files:**
- Modify (FATES): `biogeochem/EDCohortDynamicsMod.F90` (`EvaluateAndCorrectDBH`, the `else` branch of `if( prt_params%woody(currentCohort%pft) == itrue)`, which calls `ForceDBH( ..., bl=leaf_c )` when `( leaf_c - target_leaf_c ) > calloc_abs_error`)
- Test (FATES): `testing/tests/unit/moss_overlay_test/test_MossDbhCorrection.pf`
- Modify (FATES): `testing/tests/unit/moss_overlay_test/CMakeLists.txt` (`pfunit_sources`)
- Modify (FATES, test infrastructure): `parteh/CMakeLists.txt`, add `PRTLossFluxesMod.F90` to the unit-test-only list
- Create (CTSM): `diagnostics/moss-overlay-identity/check_identity.py` and `README.md`
- Modify (CTSM): `cime_config/testdefs/testmods_dirs/clm/FatesNvp/user_nl_clm` (`hist_fincl1 += 'FATES_NPLANT_SZPF'`)
- Modify (orchestrator): main spec §4

**Interfaces:**
- Consumes: `dbh_from_bleaf` (Task 3).
- Produces: after `EvaluateAndCorrectDBH`, a moss cohort's leaf equals its target to `calloc_abs_error`. `check_identity.py` with arguments for the history files, the moss parameter file, and the case's `lnd_in`, exit status 0 when the identity holds on every checked day.
