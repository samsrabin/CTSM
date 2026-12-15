#### Step 2: tests

- [ ] **Step 2 (test-writing agent).** Invoke `writing-tests-before-the-implementer`, `pfunit-tests`, and `designing-unit-test-cases` first. Apply the overlay parameters to the moss column in memory, as the phase-3 test does: leaf mode 2, `d2bl1` 5e-4, `d2bl2` 1, `c2b` 2, `agb1` 0, `l2fr` 0, storage cushion 0, `fates_alloc_store_priority_frac` 0.
  - **`test_MossDbhFromLeaf.pf`:** for dbh 0.4, 2, and 13 cm, `bleaf` then `dbh_from_bleaf` returns the starting dbh to 1e-12 relative, at trim 1 and at trim 0.8, with `elongf_leaf` 1. Red-first against the scaffold.
  - **`test_MossDeficitDraw.pf`,** phase 1 on a moss cohort on the identity (with `ZeroRates()` and `PRTDerivedParams()` as in Task 2):
    - `phase1_mossDeficit_drawsFromLeaf`: a deficit of a quarter of the leaf. After phase 1, leaf has fallen by exactly the deficit, storage is still 0, the balance is 0, dbh is `leaf ÷ (d2bl1 ÷ c2b)`, and `CheckMassConservation` passes. Red-first: today the deficit goes to storage.
    - `phase1_mossDeficitExceedsLeaf_stopsAtFloor`: a deficit twice the leaf. Leaf ends at the floor Step 3 defines, dbh is positive and on the identity, the rest of the deficit is in storage, and mass is conserved. Red-first.
    - `phase1_mossSurplus_leafUnchanged`: a positive balance leaves leaf and dbh unchanged in phase 1. Green-throughout; its mutation applies the draw to any nonzero balance.
    - `phase1_grassDeficit_drawsFromStorage`: a grass mirror with storage: the deficit comes from storage, as today. Green-throughout; its mutation removes the vascular test from the draw.

  Run, confirm the new tests ran, and commit the tests alone in FATES.
