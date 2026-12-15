#### Step 2: tests

- [ ] **Step 2 (test-writing agent).** Invoke `writing-tests-before-the-implementer`, `pfunit-tests`, and `designing-unit-test-cases` first. Use parameter values that are not the defaults and not symmetric, for example `d0` 10, `dm` 30, `df` 90, `k_l_max` 0.02, so that rise and fall slopes differ.
  - `MossStressDays`: NPP of exactly 0 and of −1e-9 each add one day; any positive NPP resets to 0. Red-first.
  - `MossStressTurnoverRate`: 0 at `d_cum` 0 and at `d0`; `k_l_max` × 0.5 halfway up; `k_l_max` at `dm`; `k_l_max` × 0.25 three quarters of the way down; 0 at `df` and at `df` + 100. Red-first.
  - `maintTurnover_extraLeafTurnover_addsToLongevity`: on a moss cohort, after `ZeroRates()`, `PRTMaintTurnover` with an extra fraction of 0.01 removes `(1 ÷ (leaf_long × 365) + 0.01)` × leaf, writes the same mass to the leaf turnover slot, and passes the mass check. Red-first.
  - `maintTurnover_noExtraArgument_unchanged`: the call without the argument removes the longevity fraction only. Green-throughout; its mutation applies a fixed extra fraction when the argument is absent.
  - `maintTurnover_extraAboveOne_stopsAtLeafFloor`: an extra fraction of 2 leaves leaf at exactly `moss_leaf_floor`, writes the removed mass to the leaf turnover slot, and passes the mass check. Red-first.
  - `MossFusedDcum`: parents with `d_cum` 12 and 47 and leaf masses 3e-4 and 7e-4 return 47; swapping the leaf masses returns 12; equal leaf masses return the first argument's value. Red-first against the scaffold.
  - `cohortCopy_mossDcum_copied`: a cohort with `d_cum` 37 copied through `Copy` carries 37. Red-first against the scaffold if `Copy` was scaffolded without the assignment; otherwise green-throughout with a mutation that drops it.

  Run, confirm the new tests ran, and commit the tests alone in FATES.
