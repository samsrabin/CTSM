#### Step 2: implement the guards

- [ ] **Step 2 (implementer).** Invoke `pfunit-tests` first. Do not edit any test file.
  - Floor the divisor in the storage-target fraction at `nearzero`: `store_c / max(target_store_c, nearzero)`. Do not reorder the refill's operations. For any target above `nearzero` the value is unchanged.
  - In `carea_2pwr`, when the inverse is requested and `crown_area_to_dbh_exponent` is 0 (compare with `abs(...) < nearzero`), set `dbh = fates_unset_r8` and return before the division. A comment says that a zero exponent is a crown area independent of dbh, which moss's fixed footprint uses, so no dbh can be recovered and fusion falls back to the number-weighted mean.
  - In `terminate_cohorts`, apply the `store_c < 1e-10_r8` disjunct only to vascular PFTs. The leaf + sapwood + fine-root disjunct still applies to moss, and is what culls a moss cohort whose leaf is exhausted. The comment says moss has no storage pool (spec §5.2).
  - In `FatesCheckParams`, after the moss/vascular consistency check, stop with `call endrun(msg='Non-vascular (moss) PFTs require hlm_parteh_mode = prt_carbon_allom_hyp')` when `hlm_parteh_mode == prt_cnp_flex_allom_hyp` and any PFT is non-vascular: the moss branches exist only in the carbon-only allocation. The stop passes this message, not `errMsg(sourcefile, __LINE__)` as the existing stops do, so that Step 1's test can match it.

  Run both unit suites (all green), build, review, and commit FATES, then CTSM (pointer, `fxtag`, ticks).
