#### Step 3: implement the code

- [ ] **Step 3 (implementer).** Invoke `pfunit-tests` first. Do not edit any test file.
  - `dbh_from_bleaf`: invert `bleaf` exactly as `bleaf` computes it under leaf mode 2, including `canopy_trim`, `elongf_leaf`, and the crown-damage reduction; stop with `endrun` for any other leaf mode.
  - **The deficit draw,** in phase 1 of `DailyPRTAllometricCarbon`, before the negative-balance storage draw, for a non-vascular PFT with a negative balance: take `min(−carbon_balance, leaf_c(1) − moss_leaf_floor)`, never negative, from `leaf_c(1)` and add it to the balance; then set `dbh` with `dbh_from_bleaf` from the new leaf, so height does not lag a day. `moss_leaf_floor` is a named constant of 1e-11 kgC, below the 1e-10 kgC leaf + sapwood + fine-root termination threshold, so a cohort that reaches it is culled as C-starved the next day; what the floor leaves undrawn goes to storage as today. Comments cite the spec's design-line reasons, and say that the draw must follow the `leaf_c0` snapshot for PARTEH's mass check.
  - **Recruit trim:** implement `recruit_canopy_trim` and use it at the five sites listed in this task's summary.
  - **Startup check,** in `FatesCheckParams`, for each non-vascular PFT: leaf mode 2 with `fates_allom_d2bl2` = 1, `fates_alloc_store_priority_frac` = 0, `fates_trim_limit` = 1, evergreen leaf habit, and one leaf age class. Each failure's message names the parameter and the reason the moss code needs it.

  Run the unit suites (all green), build, review, and commit FATES.
