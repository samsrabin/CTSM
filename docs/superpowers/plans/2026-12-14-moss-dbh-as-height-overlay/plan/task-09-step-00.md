#### Step 0: find a test route

- [ ] **Step 0 (orchestrator).** No ALP2 test has ever burned ([the 2026-09-07 findings in main-plan Task 13's Step 3](docs/superpowers/plans/2026-08-19-moss-grass-pft/plan/task-13.md)), so system tests cannot show this rule. Find whether the FATES fire unit tests (`fire_fuel_test`, `fire_equations_test`) or the cohort and patch factories can drive `CalculatePostFireMortality` on a patch with a moss cohort and a set `frac_burnt`. If no route exists, stop and ask Sam how the rule is to be verified before dispatching anything.
