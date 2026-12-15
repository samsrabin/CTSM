## Review Focus

1. **A moss cohort whose daily deficit exceeds its leaf.** A dying mat must not reach dbh ≤ 0, which two sites abort on; the draw stops at a floor, the cohort is culled by the leaf test in `terminate_cohorts` later the same day, and mass is conserved. *Task 3 Step 2: unit test.*
2. **A non-moss PFT passing through the shared guards.** A positive storage target must give exactly today's refill, and a nonzero crown-area exponent today's inverse. *Task 2 Step 1: mirror unit tests.*
3. **Moss under snow.** NPP exactly 0 must count as a stress day, so a long winter integrates Eq. 3 to its full loss. *Task 6 Step 2: unit test.*
4. **A VPD above a₁ ÷ b₁.** Druel's conductance term must be 0, not negative, and no light or a non-positive Ci − Γ* must give 0 rather than a division. *Task 10 Step 2: unit test.*
5. **A patch split, a fusion, or a restart in the middle of a stress run.** `d_cum` must survive all three: copied on split, taken from the larger-biomass parent on fusion, restored on restart. *Task 6 Step 2: unit tests of `Copy` and `MossFusedDcum`; Task 6 Step 6: the nocomp `ERS_Ld731` moss test.*
