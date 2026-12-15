#### Step 3: mutations of the new guards

- [ ] **Step 3 (test-writing agent, re-dispatched).** Invoke `writing-tests-before-the-implementer`, `pfunit-tests`, and `designing-unit-test-cases` first. Do not edit any test file. After Step 2's FATES commit, run each mutation of code Step 2 wrote: commit it, run the `moss_overlay` executable directly with `--filter <test name>`, show the named test red, and `git revert` the mutation.
  - `carea_inverse_nonzeroExponent_roundTrips`: make the new zero-exponent return in `carea_2pwr` unconditional.
  - `phase1_positiveStorageTarget_refillUnchanged`: raise the `nearzero` floor in the storage-target fraction to a value above the test's target.
  - The exemption test's grass mirror, if Step 1 wrote it: apply the `terminate_cohorts` storage exemption to every PFT.

  Report which assertion each mutation reddened, or the abort it caused. Then commit CTSM (pointer, `fxtag`, ticks).
