#### Step 1: tests

- [ ] **Step 1 (test-writing agent).** Invoke `writing-tests-before-the-implementer`, `pfunit-tests`, and `designing-unit-test-cases` first. With the overlay parameters (now in the moss file), build a moss cohort with the phase-3 test's factory, then:
  - `correctDbh_mossLeafBelowTarget_stepsDown`: leaf set to 70% of the target at dbh 3 cm. After the call, dbh is `leaf ÷ (d2bl1 ÷ c2b)`, height is dbh ÷ 100 m, and `delta_dbh` and `delta_height` are the (negative) changes. Red-first.
  - `correctDbh_mossLeafAboveTarget_stepsUpExactly`: leaf at 130% of the target: dbh is on the identity to 1e-12 relative. Red-first only if `ForceDBH`'s iteration misses that tolerance; otherwise green-throughout with a mutation that drops the moss branch's upward case.
  - `correctDbh_mossLeafOnTarget_unchanged`: green-throughout; its mutation removes the `calloc_abs_error` tolerance from the moss test.
  - `correctDbh_grassLeafBelowTarget_unchanged`: a grass mirror: dbh does not move down. Green-throughout; its mutation makes the downward step apply to every non-woody PFT.

  Run, confirm the new tests ran, and commit the tests alone in FATES.
