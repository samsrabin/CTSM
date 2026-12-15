#### Step 1: tests

- [ ] **Step 1 (test-writing agent).** Invoke `writing-tests-before-the-implementer`, `pfunit-tests`, and `designing-unit-test-cases` first.
  - **Commit the phase-3 test as it stands,** with its two registrations. It is green-throughout, so it owes a mutation: for example, make `AllomCGrowthDeriv` use `seed_alloc` alone on the mature branch (`PRTAllometricCarbonMod.F90:1077`), commit, show the 95/5 assertions red, and revert. Do not edit the test.
  - **`test_MossCrownAreaInverse.pf`**, calling public `carea_allom` with the moss column's parameters overridden in memory (leaf mode 2, `d2bl2` 1, `blca_expnt_diff` −1, `d2ca_coefficient_min` = `_max` = 0.005):
    - `carea_inverse_zeroExponent_returnsUnset`: inverse at a crown area of 0.01 m² for 3 plants returns `dbh == fates_unset_r8`. Red-first: today the division by zero traps under the harness's `-fpe0` build, and the abort is the red.
    - `carea_forward_zeroExponent_isFootprintAtAnyDbh`: forward crown area per plant is 0.005 m² at dbh 0.7 and at dbh 13. Green-throughout; owes a mutation.
    - `carea_inverse_nonzeroExponent_roundTrips`: a mirror with `blca_expnt_diff` −0.5: forward then inverse returns the starting dbh to 1e-12 relative. Green-throughout; its mutation makes the new zero-exponent return unconditional.
  - **`test_MossStorageRefill.pf`**, running phase 1 of `DailyPRTAllometricCarbon` on a cohort built as the phase-3 test builds one (call `prt%ZeroRates()` after setting state, and `PRTDerivedParams()` after reading parameters, or phase 1 silently reads uninitialised turnover):
    - `phase1_zeroStorageTarget_positiveBalance_storesNothing`: storage cushion 0, storage 0, a positive balance; after phase 1 storage is exactly 0 and the balance unchanged. Red-first: the 0 ÷ 0 traps today.
    - `phase1_positiveStorageTarget_refillUnchanged`: a mirror on a grass column with a positive target and storage below it: the storage flux equals the value computed from the refill formula at `:603-607` by hand in the test. Green-throughout; its mutation raises the floor to a value above the target.
  - **Exemption test**, only if Step 0 found `terminate_cohorts` reachable: a moss cohort with storage 0 and positive leaf survives a level-2 call, and a grass mirror with storage 0 is terminated as C-starved.

  Run `run_unit_tests.py -t moss_overlay` and `-t moss_prt_phase3`; confirm the new tests ran. Commit the tests alone, in FATES.
