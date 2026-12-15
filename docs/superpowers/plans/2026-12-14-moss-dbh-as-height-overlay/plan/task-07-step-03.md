#### Step 3: implement

- [ ] **Step 3 (implementer).** Implement the function; in `EDMainMod`, add the rate for non-vascular cohorts to the extra fraction passed to `PRTMaintTurnover`; add the two reals (defaults 2.4 and 0.014; range checks `lai_lim > 0`, `l_coef ≥ 0`) through FATES and CTSM, and the two history variables, appended to `FatesNvp`. Unit suites, build, review, commit FATES, then CTSM.
