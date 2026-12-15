#### Step 3: implement

- [ ] **Step 3 (implementer).** Apply the cap once, between `endif if_not_prescribed` and `any_recruits: if (cohort_n > min_n_safemath) then`, for a non-vascular PFT only, so it limits both the seed-limited and the prescribed count, and so the seed-pool draw and `recruitment_rate`, which both use `cohort_n`, see the capped value. Comment the seed-mass behaviour in this task's item 1. Unit suites, build, review, commit FATES, then CTSM.
