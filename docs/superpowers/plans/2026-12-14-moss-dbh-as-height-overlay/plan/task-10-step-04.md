#### Step 4: CTSM namelist

- [ ] **Step 4 (implementer).** Plumb the two reals with defaults 0.85 and 0.41; range checks `0 < a1 < 1` (so `x < 1` at any VPD ≥ 0) and `b1 ≥ 0`; descriptions give units and say b₁ is under question (Task 1). Build; run `bld/unit_testers/build-namelist_test.pl` and confirm no new failures; review, commit CTSM (pointer, `fxtag`, ticks).
