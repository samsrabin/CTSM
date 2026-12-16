#### Step 2: tests

- [ ] **Step 2 (test-writing agent).** Invoke `writing-tests-before-the-implementer`, `pfunit-tests`, and `designing-unit-test-cases` first. With a₁ 0.8 and b₁ 0.3, `agross` 4, `ci` 30 Pa, `co2_cpoint` 4 Pa, `can_press` 90,000 Pa:
  - at VPD 2 kPa, `g = 1.6 × 4 × 90000 ÷ 26 × (0.2 ÷ 0.8)`; red-first;
  - at VPD 0, `fvpd = 0.8 ÷ 0.2`; red-first;
  - at VPD −1 kPa, the VPD-0 value; red-first; the mutation that removes the clamp on VPD inside the function turns it into a division-by-zero trap or a 0;
  - at VPD 3 kPa, above a₁ ÷ b₁, `g = 0`, not negative; green against the scaffold, owing a mutation that removes the `fvpd` clamp;
  - with `ci` below `co2_cpoint` (3 Pa) and `agross` 4, at VPD 2 kPa, `g = 0`; green against the scaffold, owing the mutation of the guard from `<= 0` to `== 0`;
  - with `agross` 0 at `ci` equal to `co2_cpoint`, `g = 0` with no trap; green against the scaffold, owing the mutation that removes the guard.

  Also test `LeafLayerPhotosynthesis` itself, setting `lb_params` as `moss_fwet_test/test_MossFwet.pf` does: with `is_moss` true, light, and known `veg_esat`, `can_vpress`, and `gs0`, assert `gs = gs0 + MossDruelConductance(...)` evaluated with the returned `agross` and `ci`; green against the scaffold, which returns 0, owing mutations after Step 3 that remove the new `if (is_moss)` block, that replace `gs` with the term instead of adding it, and that drop the `* 1.e-3_r8`. Choose `gs0` nonzero and a VPD at which `fvpd` is neither 0 nor 1, so each of those mutations moves `gs`. Its mirror, with `is_moss` false and the same inputs, asserts `gs` is unchanged; green throughout, owing the mutation that makes the new block unconditional.

  Add `test_MossConductance.pf` to `moss_overlay_test/CMakeLists.txt`'s `pfunit_sources` and delete the suite's stale driver object before running; run, confirm from the `moss_overlay` executable's test count that the new tests ran, and commit the tests alone in FATES. Every mutation above acts on code Step 3 writes, so all of them run after Step 3's commit.
