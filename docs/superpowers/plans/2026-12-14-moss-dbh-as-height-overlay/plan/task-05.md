### Task 5: Height falls with leaf

The overlay's central change: dbh follows leaf down as well as up, so a loss lowers the mat the same day and there is never a deficit to refill (spec, "dbh follows leaf in both directions"). For moss, `EvaluateAndCorrectDBH` sets dbh from leaf with `dbh_from_bleaf` whenever the two disagree, in either direction; other PFTs keep the one-way `ForceDBH` push. The task also adds the standalone script that checks the overlay identity on history output (spec, finding 11 of the 2026-11-12 review; Sam, 2026-12-14), which is deleted before merge ([main-plan Task 13](docs/superpowers/plans/2026-08-19-moss-grass-pft/plan/task-13.md)).

1. **The step is invisible to `FATES_DDBH`-type rates.** `EvaluateAndCorrectDBH` runs before `dbh_old` is saved (`main/EDMainMod.F90:594-598`), so its changes, up or down, do not enter `ddbhdt`; Task 3's phase-1 step does. That is today's behaviour for the upward push and is not changed here.

**Files:**
- Modify (FATES): `biogeochem/EDCohortDynamicsMod.F90` (`EvaluateAndCorrectDBH`, the non-woody branch at `:1317-1332`)
- Test (FATES): `testing/tests/unit/moss_overlay_test/test_MossDbhCorrection.pf`
- Create (CTSM): `diagnostics/moss-overlay-identity/check_identity.py` and `README.md`
- Modify (orchestrator): main spec §4

**Interfaces:**
- Consumes: `dbh_from_bleaf` (Task 3).
- Produces: after `EvaluateAndCorrectDBH`, a moss cohort's leaf equals its target to `calloc_abs_error`. `check_identity.py` with arguments for the history files and the moss parameter file, exit status 0 when the identity holds on every checked day.
