#### Step 0: choose how to sum the layer

- [ ] **Step 0 (orchestrator).** `CanopyLayerArea` (`EDCanopyStructureMod.F90:1637-1665`) recomputes each cohort's `c_area` through `carea_allom` as it sums. Decide whether calling it from `recruitment` could change a non-moss PFT's answers (it runs only for a non-vascular PFT, but it touches every cohort in the layer, which under full competition includes other PFTs' cohorts). If it could, the implementer adds a routine that only sums. Also confirm that layer capacity is the patch area (`imperfect_fraction` 0, `:106`, `:245-247`).
