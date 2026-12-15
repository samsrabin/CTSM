#### Step 2: implement the two-way step

- [ ] **Step 2 (implementer).** Invoke `pfunit-tests` first. Do not edit any test file. In the non-woody branch, for a non-vascular PFT, when `abs(leaf_c − target_leaf_c) > calloc_abs_error`, set dbh with `dbh_from_bleaf` from `leaf_c`, height with `h_allom`, and the deltas. The comment says why moss steps both ways (spec, "dbh follows leaf in both directions") and that `fates_alloc_store_priority_frac` must stay 0 while the step sits here (spec, open question 3). Run the unit suites, build, review, and commit FATES, then CTSM.
