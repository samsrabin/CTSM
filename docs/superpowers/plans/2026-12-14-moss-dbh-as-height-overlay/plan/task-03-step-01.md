#### Step 1: scaffold the new routines

- [ ] **Step 1 (implementer): scaffold.** Add `dbh_from_bleaf` with the Interfaces signature and a body that sets `d = 0._r8`, and `recruit_canopy_trim` returning `init_recruit_trim`, and add `moss_leaf_floor` to `FatesConstantsMod`, beside `calloc_abs_error`, as a public parameter of 1e-11 kgC (spec §5.2), so that Step 2's tests compile. Build, run the unit suites, commit FATES. Do not wire either into any caller yet.
