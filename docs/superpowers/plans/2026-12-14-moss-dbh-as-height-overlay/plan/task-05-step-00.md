#### Step 0: check the call and its outputs

- [ ] **Step 0 (orchestrator).** Confirm `EvaluateAndCorrectDBH(currentCohort, delta_dbh, delta_height)` sets only `dbh`, `height`, and the two deltas, and that nothing else cached from dbh needs refreshing before `canopy_structure` (crown area is independent of dbh under the overlay). Confirm `FATES_MOSS_HEIGHT` is crown-area-weighted over non-vascular cohorts (`FatesHistoryInterfaceMod.F90:3062-3068`, `:3114-3117`), which the identity script relies on.
