### Task 2: Make the shared paths safe for zero storage and a zero crown-area exponent

Guard work that must leave every answer bit-for-bit, moss included: none of the guarded cases is reached at the current moss parameters. It exists so that Task 3's parameters can run. Four changes: a floor on the storage target in the refill fraction, a zero-exponent return in the crown-area inverse, a moss exemption from the storage termination test, and a startup error for moss under CNP mode. It also commits the phase-3 unit test written 2026-12-14 (spec, open question 6), which is uncommitted in the FATES tree today.

**Files (FATES, paths relative to `src/fates/`):**
- Modify: `parteh/PRTAllometricCarbonMod.F90` (the storage-target fraction in phase 1, `:604`)
- Modify: `biogeochem/FatesAllometryMod.F90` (`carea_2pwr`, before the inverse at `:2676`)
- Modify: `biogeochem/EDCohortDynamicsMod.F90` (`terminate_cohorts`, the storage disjunct at `:366-367`)
- Modify: `main/EDPftvarcon.F90` (`FatesCheckParams`, after the moss/vascular consistency check at `:1007-1020`)
- Test: `testing/tests/unit/moss_prt_phase3_test/` (existing, untracked) and its registrations in `testing/CMakeLists.txt` and `testing/config/unit.cfg` (existing, uncommitted)
- Test (new): `testing/tests/unit/moss_overlay_test/` with `CMakeLists.txt`, `test_MossCrownAreaInverse.pf`, and `test_MossStorageRefill.pf`; register it as `moss_overlay` in `testing/CMakeLists.txt` and `testing/config/unit.cfg`

**Interfaces:**
- Produces: `carea_allom(dbh, nplant, site_spread, ipft, crowndamage, c_area, inverse=.true.)` sets `dbh = fates_unset_r8` when `fates_allom_d2bl2 + fates_allom_blca_expnt_diff` is 0, which fusion's existing fallback (`EDCohortDynamicsMod.F90:887-889`) turns into the number-weighted mean dbh. The phase-1 storage refill sends nothing to storage when the storage target is 0. A cohort of a non-vascular PFT is never terminated for low storage. A run with a non-vascular PFT and `hlm_parteh_mode == prt_cnp_flex_allom_hyp` stops at startup.
- Produces for later tasks: the `moss_overlay` unit-test directory, which Tasks 3, 5, 6, 7, and 10 add `.pf` files to.
