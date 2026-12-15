### Task 9: Fire kills moss plants instead of defoliating them

Fire mortality for moss equals the fraction of the live-moss fuel class SPITFIRE consumes; survivors keep their leaf, and the dead plants' leaf goes to the combustion flux, not to litter (spec §5.5; companion design, design line 86; Sam, 2026-11-11). Today non-woody cohorts get no fire mortality (`fire/SFMainMod.F90:610-632` computes it for woody PFTs only) and lose a fraction of every plant's leaf instead (`biogeochem/EDPatchDynamicsMod.F90:1104-1105`). The fraction consumed is at most `1 − SF_val_miner_total`, 0.945 in the moss file, because `CalculateFuelBurnt` scales every class by it (`fire/FatesFuelMod.F90:512`).

**Files (FATES):** `fire/SFMainMod.F90` (`CalculatePostFireMortality`: a non-vascular branch setting `fire_mort = frac_burnt(fuel_classes%live_moss())` and `fraction_crown_burned = 1`); `biogeochem/EDPatchDynamicsMod.F90` (`leaf_burn_frac = 0` for a non-vascular survivor); tests per Step 0. Main spec §6 (orchestrator).

**Interfaces:**
- Produces: in a burned patch, a moss cohort's plant number falls by the live-moss fraction burnt and its leaf per plant is unchanged; `fire_litter_fluxes` (`EDPatchDynamicsMod.F90:2323-2348`) sends all of the dead plants' leaf and reproductive carbon to `burn_flux_to_atm`.
