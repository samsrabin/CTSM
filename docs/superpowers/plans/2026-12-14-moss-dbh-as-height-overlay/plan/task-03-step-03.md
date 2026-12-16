#### Step 3: implement the code

- [ ] **Step 3 (implementer).** Invoke `pfunit-tests` first. Do not edit any test file.
  - `dbh_from_bleaf`: invert `bleaf` exactly as `bleaf` computes it under leaf mode 2, including `canopy_trim`, `elongf_leaf`, and the crown-damage reduction; stop with `endrun` for any other leaf mode.
  - **The deficit draw,** in phase 1 of `DailyPRTAllometricCarbon`, before the negative-balance storage draw, for a non-vascular PFT with a negative balance: take `min(−carbon_balance, leaf_c(1) − moss_leaf_floor)`, never negative, from `leaf_c(1)` and add it to the balance; then set `dbh` with `dbh_from_bleaf` from the new leaf, so height does not lag a day. `moss_leaf_floor`, Step 1's constant in `FatesConstantsMod`, is 1e-11 kgC, below the 1e-10 kgC leaf + sapwood + fine-root termination threshold, so a cohort that reaches it is culled as C-starved by `terminate_cohorts` later the same day; what the floor leaves undrawn goes to storage as today. Comments give the reasons in their own words (from spec §5.2: moss has no storage, its maintenance respiration is leaf dark respiration only, and the floor keeps dbh above 0, which two places abort on), and say that the draw must follow the `leaf_c0` snapshot for PARTEH's mass check.
  - **Recruit trim:** implement `recruit_canopy_trim` and use it at every site listed in this task's summary.

  Run the unit suites (all green), build, and commit FATES. Review follows Step 4.
