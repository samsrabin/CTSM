#### Step 0: check the testmod mechanics

- [ ] **Step 0 (orchestrator).** Confirm: CIME applies a testmod's `user_nl_clm` lines before its `shell_commands`, so editing the case's `user_nl_clm` in `shell_commands` sees `FatesNvp`'s `fates_paramfile` line; the moss PFT is index 15 for `modify_fates_paramfile.py --indices`; and the negative-density path at `EDInitMod.F90:1337-1356` is taken under `FatesColdNoCompFixedBioGeo`.
