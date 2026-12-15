#### Step 0: check the LAI

- [ ] **Step 0 (orchestrator).** Confirm that `treelai` is restarted and set at cohort creation (`FatesCohortMod.F90:662-664`), so the rate never reads an unset value on a recruit's first day or after restart.
