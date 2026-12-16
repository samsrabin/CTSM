### Task 2: Make the shared paths safe for zero storage and a zero crown-area exponent

Guard work that must leave every answer bit-for-bit, moss included: none of the guarded cases is reached at the current moss parameters. It exists so that Task 3's parameters can run. Four changes: a floor on the storage target in the refill fraction, a zero-exponent return in the crown-area inverse, a moss exemption from the storage termination test, and a startup error for moss under CNP mode. It also commits the phase-3 unit test written 2026-12-14 (spec §5.9), which is uncommitted in the FATES tree today.

**Files (FATES, paths relative to `src/fates/`):**
- Modify: `parteh/PRTAllometricCarbonMod.F90` (the storage-target fraction in phase 1 of `DailyPRTAllometricCarbon`, `store_target_fraction  = max(0.0_r8, store_c/target_store_c )`)
- Modify: `biogeochem/FatesAllometryMod.F90` (`carea_2pwr`, before the inverse `dbh = (c_area / spreadterm) ** (1./crown_area_to_dbh_exponent)`)
- Modify: `biogeochem/EDCohortDynamicsMod.F90` (`terminate_cohorts`, the storage disjunct `store_c  < 1e-10_r8`)
- Modify: `main/EDPftvarcon.F90` (`FatesCheckParams`, after the moss/vascular consistency check, the `if ( (hlm_use_moss == itrue) .neqv. any(prt_params%vascular(1:npft) == ifalse) )` block just before `select case (hlm_parteh_mode)`)
- Test: `testing/tests/unit/moss_prt_phase3_test/` (existing, untracked) and its registrations in `testing/CMakeLists.txt` and `testing/config/unit.cfg` (existing, uncommitted)
- Test (new): `testing/tests/unit/moss_overlay_test/` with `CMakeLists.txt`, the shared fixture `MossOverlayFixtureMod.F90`, `test_MossCrownAreaInverse.pf`, `test_MossStorageRefill.pf`, and `test_MossCnpStop.pf`; register it as `moss_overlay` in `testing/CMakeLists.txt` and `testing/config/unit.cfg`

**Files (CTSM, orchestrator):** `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.2, the termination-test line. The main spec's §3 `store_c` termination-floor clause stays true after this task, because the exemption covers only a PFT with a storage cushion of 0 and moss keeps its cushion until Task 3, which amends the clause.

**Interfaces:**
- Produces: `carea_allom(dbh, nplant, site_spread, ipft, crowndamage, c_area, inverse=.true.)` sets `dbh = fates_unset_r8` when `fates_allom_d2bl2 + fates_allom_blca_expnt_diff` is 0, for leaf modes 1, 2, 3, and 5 (those using `carea_2pwr`), which fusion's existing fallback (`if (abs(dbh-fates_unset_r8)<nearzero)` after the `inverse=.true.` call in `fuse_cohorts`) turns into the number-weighted mean dbh. The phase-1 storage refill sends nothing to storage when the storage target is 0. A cohort of a non-vascular PFT with a storage cushion of 0 is never terminated for low storage. A run with a non-vascular PFT and `hlm_parteh_mode == prt_cnp_flex_allom_hyp` stops at startup.
- Produces for later tasks: the `moss_overlay` unit-test directory and its once-per-executable fixture `MossOverlayFixtureMod`, which Tasks 3, 5, 6, 7, 8, and 10 add `.pf` files to.
