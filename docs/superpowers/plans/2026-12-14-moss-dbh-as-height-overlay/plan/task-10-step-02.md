#### Step 2: tests

- [ ] **Step 2 (test-writing agent).** Invoke `writing-tests-before-the-implementer`, `pfunit-tests`, and `designing-unit-test-cases` first. With a₁ 0.8 and b₁ 0.3, `agross` 4, `ci` 30 Pa, `co2_cpoint` 4 Pa, `can_press` 90,000 Pa:
  - at VPD 1 kPa, `g = 1.6 × 4 × 90000 ÷ 26 × (0.5 ÷ 0.5)`; red-first;
  - at VPD 0, `fvpd = 0.8 ÷ 0.2`; red-first;
  - at VPD 3 kPa, above a₁ ÷ b₁, `g = 0`, not negative; green against the scaffold, owing a mutation that removes the clamp;
  - with `ci` equal to `co2_cpoint`, and with `agross` 0, `g = 0` with no trap; the first is green against the scaffold, owing a mutation that removes the guard.

  Commit the tests alone in FATES.
