#### Step 0: re-check the guarded sites

- [ ] **Step 0 (orchestrator).** Re-check, at the FATES head:
  - The refill at `PRTAllometricCarbonMod.F90:603-607` is `store_target_fraction = max(0.0_r8, store_c/target_store_c)` and runs whenever `carbon_balance >= 0`, so a zero target is 0 ÷ 0.
  - `carea_2pwr` is private and its inverse is `dbh = (c_area / spreadterm) ** (1./crown_area_to_dbh_exponent)`; `carea_allom`'s own `fates_unset_r8` check is skipped for leaf mode 2 (`:552-555`, `:575-586`), so the return must be set inside `carea_2pwr`.
  - The termination disjunct is `store_c < 1e-10_r8` at `EDCohortDynamicsMod.F90:367-368`.
  - Nothing rejects a non-vascular PFT under CNP yet; `FatesCheckParams` has `hlm_parteh_mode` in scope.
  - Whether `terminate_cohorts` can be reached from the FATES unit harness with the existing patch and cohort factories (see `count_cohorts_test`, `insert_cohort_test`). If it can, Step 1 tests the exemption; if not, the exemption's evidence is Task 3's verify step (moss survives with zero storage), and Step 1 says so.
