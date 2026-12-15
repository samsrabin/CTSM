#### Step 6: settle the moss fuel-bed bulk density, and the two other moss fire fuel parameters copied with it

- [ ] **Step 6 (formerly 4a): settle the moss fuel-bed bulk density, and the two other moss fire
  fuel parameters copied with it (Sam, 2026-09-02).** SPITFIRE's moss fuel bed is
  4.0 kg/m3 (`fates_fire_FBD` indices 7-8 in `fates_params_moss.json`). Nobody chose
  that for moss: `make_moss_params.py` grows every `fates_litterclass`-dimensioned
  parameter by copying the "dead leaves" value (`DEAD_LEAVES_INDEX = 4`) into both new
  slots unless `LITTERCLASS_OVERRIDE` says otherwise, and `fates_fire_FBD` is not
  overridden. The NVP branch, meanwhile, carries `fates_nvp_bulk_density = 75.0 kg/m3`
  and uses it in `NVP_allom` to turn LAI into mat thickness; that routine's header
  attributes its parameters to Porada et al. (2013) and related literature.

  These are the same physical quantity — mass of mat per unit volume of mat, pore space
  included. NVP not modelling fire does not make its number a bad fuel-bed density, and
  a factor of roughly 19 between the two is too large to leave unexamined.

  It is not a cosmetic difference. `SFMainMod.F90:302` forms the packing ratio as
  `beta = fuel%bulk_density_notrunks/SF_val_part_dens`, which then feeds
  `OptimumPackingRatio`, `PropagatingFlux` and `ForwardRateOfSpread`, so the moss
  contribution to modelled rate of spread moves substantially.

  Do this: find the source behind NVP's 75 rather than adopting the number on trust —
  75 kg/m3 is at the high end of published moss bulk densities, and living Sphagnum and
  feather-moss layers are usually quoted well below it. Then decide the moss fuel-bed
  density on that evidence and add it to `LITTERCLASS_OVERRIDE`. While there, revisit
  the other two moss fire entries that arrived by the same dead-leaves copy and have had
  no moss-specific thought: `fates_fire_SAV` (66.0 /cm) and
  `fates_fire_low_moisture_Coeff` (1.15). Note that SAV also sets the moisture of
  extinction that Step 9(a) reasons about, so the two steps interact and SAV should be
  settled first.

  Do **not** treat the removed `fates_moss_bulk_density` namelist default of 10 kg/m3 as
  evidence for anything. It was introduced in CTSM commit `66266d8` purely to feed the
  mat-thickness height allometry, was never sourced, and went away with it.
