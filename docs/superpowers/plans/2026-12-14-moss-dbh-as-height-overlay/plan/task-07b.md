### Task 7b: Record moss leaf-loss diagnostics as the leaf actually removed

A correction to the diagnostics of Tasks 6 and 7, with no change to the leaf a moss cohort loses (Sam, 2026-12-18). `MossMaintTurnover` (`FatesMossGrowthMod`) records the day's stress loss and self-shading loss as each rate × the leaf before turnover, and the longevity loss as the rest of the day's leaf turnover, floored at 0. On a day when `PRTMaintTurnover`'s leaf floor (`moss_leaf_floor`) cuts the day's loss short, the leaf removed is less than the fractions imply, so the stress and self-shading diagnostics, and the history fields `FATES_MOSS_STRESS_TURNOVER_PF` and `FATES_MOSS_SELFSHADE_TURNOVER_PF` built from them, record more than was removed, and the three no longer sum to the leaf turnover. After this task each diagnostic records its share of the leaf actually removed, so that on every day the three sum to that day's leaf turnover.

**Files (FATES):** `biogeochem/FatesMossGrowthMod.F90` (`MossMaintTurnover`); `testing/tests/unit/moss_overlay_test/test_MossMaintTurnover.pf`. Possibly `parteh/PRTLossFluxesMod.F90`, if Step 0 finds the split needs a value only `PRTMaintTurnover` knows.

**Interfaces:**
- Consumes: Task 6's and Task 7's diagnostics and `MossMaintTurnover`.
- Produces: no new interface. The three diagnostics keep their names, units, and meaning on days the floor does not bind.
