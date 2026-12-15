### Task 4: A closed-mat start test

Test-configuration work: a new testmod that starts moss as a closed mat of a given height instead of a token cover, and one new 2-year nocomp test that uses it (spec, "Recruitment, mortality and fusion"; Sam, 2026-11-11 and 2026-12-09). The cold-start moss tests stay as they are, so both establishment and a full mat are tested. Under the overlay, a negative `fates_recruit_init_density` is read as a dbh, so −4 starts a 4 cm mat covering the whole moss patch, with leaf from the identity (`main/EDInitMod.F90:1337-1356`). At Druel's SLA and ρ that mat has an LAI of 1.68, below Eq. 4's `LAI_lim` of 2.4.

1. **The moss file is shared, so the testmod edits a copy.** Its `shell_commands` copies `fates_params_moss.json` into the case, sets the moss PFT's `fates_recruit_init_density` to −4 with `tools/modify_fates_paramfile.py`, and points `fates_paramfile` at the copy, as `FatesColdPRT2/shell_commands` does for the default file. `FatesNvp` has already set `fates_paramfile`, so the testmod must replace that line in the case's `user_nl_clm`, not append a second one.

**Files (CTSM):**
- Create: `cime_config/testdefs/testmods_dirs/clm/FatesMossClosedMat/` (`include_user_mods` naming `../FatesSetupParamBuild`, which makes the modify script runnable, and `shell_commands`)
- Modify: `cime_config/testdefs/testlist_clm.xml` (one entry)
- Modify (orchestrator): main spec §10

**Interfaces:**
- Consumes: Task 3's parameters.
- Produces: `SMS_Ly2_D_Mmpi-serial.1x1_ALP2.I2000Clm60Fates.derecho_intel.clm-FatesColdNoCompFixedBioGeo--clm-FatesNvp--clm-FatesALP2BareGrassMoss--clm-FatesMossClosedMat`, in categories `fates_nvp` and `fates_nvp_long`. Later tasks' verify steps name it as "the closed-mat test".
