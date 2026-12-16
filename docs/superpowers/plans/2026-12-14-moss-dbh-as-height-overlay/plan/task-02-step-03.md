#### Step 3: mutations of the new guards

- [x] **Step 3 (test-writing agent, re-dispatched).** Invoke `writing-tests-before-the-implementer`, `pfunit-tests`, and `designing-unit-test-cases` first. Do not edit any test file. After Step 2's FATES commit, run each mutation of code Step 2 wrote: commit it, run the `moss_overlay` executable directly with `--filter <test name>`, show the named test red, and `git revert` the mutation.
  - `carea_inverse_nonzeroExponent_roundTrips`: make the new zero-exponent return in `carea_2pwr` unconditional.
  - `phase1_positiveStorageTarget_refillUnchanged`: raise the `nearzero` floor in the storage-target fraction to a value above the test's target.
  - The exemption test's grass mirror, if Step 1 wrote it: delete `prt_params%vascular(currentCohort%pft) /= ifalse .or.` from the storage disjunct in `terminate_cohorts`, leaving the cushion test, so that a vascular PFT with no storage target is exempt too.
  - `carea_forward_zeroExponent_isFootprintAtAnyDbh`, its second (dbh 13) assertion: a mutation right at dbh 0.7 and wrong at dbh 13, such as multiplying the forward crown area by `max(dbh, 1 cm)`. (Clamping dbh before the power does not work: at a zero exponent the power is 1 whatever the dbh.)
  - The leaf-exhausted moss test: wrap the whole carbon-starvation condition, not only its storage disjunct, in the exemption.
  - The CNP mirrors: drop the non-vascular conjunct of the new stop (the all-vascular mirror), and drop its `hlm_parteh_mode` conjunct (the carbon-mode mirror).

  Report which assertion each mutation reddened, or the abort it caused. Then commit CTSM (pointer, `fxtag`, ticks).
