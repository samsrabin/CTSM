### Task 4: A closed-mat start test

Test-configuration work: a new testmod that starts moss as a closed mat of a given height instead of a token cover, and one new 2-year nocomp test that uses it (spec §5.4; Sam, 2026-11-11 and 2026-12-09). The cold-start moss tests stay as they are, so both establishment and a full mat are tested. Under the overlay, a negative `fates_recruit_init_density` is read as a dbh, so −4 starts a 4 cm mat covering the whole moss patch, with leaf from the identity (`init_cohorts` in `main/EDInitMod.F90`: the `else ! interpret as initial diameter and calculate density` branch of `if_init_dens` sets `dbh = abs(EDPftvarcon_inst%initd(pft))` and `cohort_n = patch_in%area/c_area`, then calls `bleaf` with `canopy_trim = 1.0_r8`). The −4 cm start is from spec §5.9 (Claude's call, 2026-12-14). At the moss SLA (0.01 m² gC⁻¹) and Druel's ρ that mat has an LAI of 2.0, below Eq. 4's `LAI_lim` of 2.4.

1. **The moss file is shared, so the testmod edits a copy.** Its `shell_commands` copies `fates_params_moss.json` into the case, sets the moss PFT's `fates_recruit_init_density` to −4 with `tools/modify_fates_paramfile.py`, and points `fates_paramfile` at the copy, as `FatesColdPRT2/shell_commands` does for the default file. `FatesNvp` has already set `fates_paramfile`, so the testmod must replace that line in the case's `user_nl_clm`, not append a second one.

**Files (CTSM):**
- Create: `cime_config/testdefs/testmods_dirs/clm/FatesMossClosedMat/` (`include_user_mods` naming `../FatesSetupParamBuild`, which checks at case creation whether the modify script can run and prints advice if not, as `FatesColdPRT2` does; and `shell_commands`, which calls `$FATESDIR/tools/modify_fates_paramfile.py` directly, as `FatesColdPRT2/shell_commands` does)
- Modify: `cime_config/testdefs/testlist_clm.xml` (one entry)
- Modify (orchestrator): main spec §10

**Interfaces:**
- Consumes: Task 3's parameters.
- Produces: `SMS_Ly2_D_Mmpi-serial.1x1_ALP2.I2000Clm60Fates.derecho_intel.clm-FatesColdNoCompFixedBioGeo--clm-FatesNvp--clm-FatesALP2BareGrassMoss--clm-FatesMossClosedMat`, in categories `fates`, `fates_nvp`, and `fates_nvp_long`, with the cold-start sibling's wallclock of `00:30:00` (the `SMS_Ly2_D_Mmpi-serial` `1x1_ALP2` entry with testmods `clm/FatesColdNoCompFixedBioGeo--clm/FatesNvp--clm/FatesALP2BareGrassMoss`) and a `comment` option naming the closed-mat start and why the entry exists: it is the only test that starts moss as a full mat. Later tasks' verify steps name it as "the closed-mat test".
