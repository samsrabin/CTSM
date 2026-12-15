#### Step 4: leaf N:C and the respiration baserate

- [ ] **Step 4: N:C.** Find a realistic moss leaf N:C (0.04 today, a grass value). The generator recomputes the baserate from it (Task 3), so only N:C is set by hand. The generator's `MOSS_PFT_OVERRIDES` sets the moss element of every row of a parameter, which for `fates_stoich_nitr` (organ × PFT) would write the leaf value to every organ, so extend the generator to override only the leaf row of `fates_stoich_nitr`.
