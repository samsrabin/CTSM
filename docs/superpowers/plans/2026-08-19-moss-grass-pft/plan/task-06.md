### Task 6: Moss fuel-class indices, live-moss fuel routing, cohort burn keying, and live-moss history

**Files:**
- Modify (FATES): `fire/FatesFuelClassesMod.F90` (the moss indices and accessors, moved
  here from Task 4 on 2026-08-24 — see that task's preamble)
- Modify (FATES): `biogeochem/FatesPatchMod.F90` (`UpdateLiveGrass`, ~lines 814–842;
  add `livemoss` patch member beside `livegrass`)
- Modify (FATES): `fire/SFMainMod.F90` (`UpdateFuelCharacteristics`, ~lines 164–186)
- Modify (FATES): `biogeochem/EDPatchDynamicsMod.F90` (cohort burn keying, ~lines
  1096–1103)
- Modify (FATES): `main/FatesHistoryInterfaceMod.F90` (`FATES_LIVEMOSS_FUEL`)
- Modify: `cime_config/testdefs/testmods_dirs/clm/FatesNvp/user_nl_clm` (add the new
  history variable to the output list)

**Interfaces:**
- Consumes: `prt_params%vascular` (Task 3), `num_fuel_classes` as a runtime value (Task 4).
- Produces: `fuel_classes%live_moss()` → 7 and `fuel_classes%dead_moss()` → 8, from private
  indices `live_moss_i = 7`/`dead_moss_i = 8`, both accessors `endrun`ing if
  `num_fuel_classes < 8`. Tasks 7 and 9 consume `dead_moss()` from here, not from Task 4.
  The guard is exercised for the first time by this task, which is why the accessors live
  here rather than in Task 4.
- Produces: `currentPatch%livemoss` (r8, kgC m-2), filled alongside `livegrass`;
  `loading(fuel_classes%live_moss()) = currentPatch%livemoss`; history variable
  `FATES_LIVEMOSS_FUEL` (site-level kgC m-2, registered only when `hlm_use_moss` —
  this task establishes the conditional-registration pattern later tasks follow).

- [x] **Step 0 (orchestrator):** Re-read `UpdateLiveGrass` and the burn-keying block;
  confirm `UpdateTreeGrassArea` (accepted: moss stays lumped as "grass" for wind
  attenuation, spec §12) needs no change. Identify the conditional-registration
  precedent in `FatesHistoryInterfaceMod` (e.g., hydro-only variables) for the history
  step. Forward check: Task 7 must NOT double-count moss in `livegrass`; the history
  pattern here is reused by Tasks 7, 8, 10.
- [x] **Step 0b: moss fuel-class indices.** In `fire/FatesFuelClassesMod.F90`, add private
  indices `live_moss_i = 7` and `dead_moss_i = 8` with public accessor functions
  `live_moss()`/`dead_moss()` that `endrun` if `num_fuel_classes < 8`. Also fix that module's
  header comment, which still says "There are six fuel classes". Do this first — Steps 2 and 3
  below both call the accessors.
- [x] **Step 1: split live pools.** In `UpdateLiveGrass`, for non-woody cohorts branch
  on `prt_params%vascular(pft)`:

```fortran
if (prt_params%woody(pft) == ifalse) then
   biomass = (leaf_c + sapw_c + struct_c)*currentCohort%n/this%area
   if (hlm_use_moss == itrue .and. prt_params%vascular(pft) == ifalse) then
      this%livemoss = this%livemoss + biomass
   else
      this%livegrass = this%livegrass + biomass
   end if
end if
```

  (initialize/zero `livemoss` wherever `livegrass` is; add to patch init/flush.)
- [x] **Step 2: loading.** In `UpdateFuelCharacteristics`, where
  `loading(live_grass)` is set from `livegrass`, add (guarded by
  `hlm_use_moss == itrue`): `loading(fuel_classes%live_moss()) = currentPatch%livemoss`.
- [x] **Step 3: cohort burn keying.** In `EDPatchDynamicsMod` where non-woody cohorts
  take `leaf_burn_frac = frac_burnt(fuel_classes%live_grass())`, moss cohorts
  (`vascular==ifalse`) instead take `frac_burnt(fuel_classes%live_moss())`.
- [x] **Step 4: history.** Register and fill `FATES_LIVEMOSS_FUEL` (patch `livemoss`
  area-weighted to site), guarded by `hlm_use_moss`.
- [ ] **Step 5: verify.** (a) Fuel functional test: with a moss live pool in the driver
  data, `loading(7)` equals the input moss biomass and `SumLoading` includes it; 6-class
  run unchanged; (b) moss ALP2 tests: PASS, and `FATES_LIVEMOSS_FUEL` in the history
  file is nonzero and equals what previously appeared in the live-grass fuel class for
  the moss patch (loading moved classes, total conserved); (c) ALP2 baselines b4b.
- [ ] **Step 6: reviews, then commit.**
