### Task 8: fwet proxy — canopy wetted fraction `bc_in` field, patch `fwet_moss`, and fwet history

**Files:**
- Modify (FATES): `main/FatesInterfaceTypesMod.F90` (declare `fwet_veg_pa` in
  `bc_in_type`, patch-dimensioned), `main/FatesInterfaceMod.F90` (`allocate_bcin`
  with `maxpatch_total`, `zero_bcs`)
- Modify: `src/utils/clmfates_interfaceMod.F90` (fill `fwet_veg_pa` from
  `waterdiagnosticbulk_inst%fwet_patch`, ungated; fill `watsat_sl` daily from
  `soilstate_inst%watsat_col`, gated on `use_fates_moss` since `wrap_btran` is
  otherwise its only writer; wire the instance into the wrapper that runs before
  fire/photosynthesis — per Step 0)
- Modify (FATES): `biogeochem/FatesPatchMod.F90` (add `fwet_moss` patch member) and the
  site-level update loop (`EDMainMod` daily driver or `SFMainMod` entry — Step 0 picks
  the single update point)
- Modify (FATES): `main/FatesHistoryInterfaceMod.F90` (`FATES_MOSS_FWET`,
  `FATES_MOSS_FWET_SOIL`, `FATES_MOSS_FWET_CANOPY`)
- Modify (FATES): `main/FatesRestartInterfaceMod.F90` (restart `fwet_moss` and its two
  ingredients, gated on `hlm_use_moss`, following the Task 7 `moss_fines` conditional
  pattern)
- Modify: `cime_config/testdefs/testmods_dirs/clm/FatesNvp/user_nl_clm` (add the new
  history variables to the output list)

**Interfaces:**
- Consumes: `bc_in%h2o_liqvol_sl(:)`, `bc_in%watsat_sl(:)` (existing;
  `FatesInterfaceTypesMod.F90:533-548`), CTSM `fwet_patch`
  (`WaterDiagnosticBulkType.F90:78`).
- Produces: `bc_in(s)%fwet_veg_pa(ifp)` (r8, 0–1) and
  `currentPatch%fwet_moss = max(min(h2o_liqvol_sl(1)/watsat_sl(1), 1._r8),
  bc_in%fwet_veg_pa(ifp))`, updated once per day before fire; history variables for
  the proxy and both ingredients. Tasks 9 and 10 read `currentPatch%fwet_moss`.

**Step 0 resolutions (Sam, 2026-09-01):**
- The soil half uses TOTAL volumetric water (liquid + ice), not liquid only — a frozen top
  soil layer means frozen moss, which damps fire. This keeps spec §7's single new coupler
  field. `bc_in%h2o_liqvol_sl` carries total water only at the daily `dynamics_driv` fill;
  `wrap_btran` overwrites it with liquid-only water sub-daily, which is why the proxy must be
  diagnosed in the daily sequence — see the upstream-observations bullet on that field.
- `watsat_sl` is filled daily in `dynamics_driv`, gated on `use_fates_moss`, because
  `wrap_btran` sets it to -999 outside the exposed-vegetation filter and the proxy needs a
  valid porosity at the daily call.
- The single update point is `ed_ecosystem_dynamics`, outside the SP/ST3 gate and ahead of
  `DailyFireModel` — unlike grass's fuel quantities, which are computed only when SPITFIRE is
  on — because moss physiology needs the proxy too. Deliberately one writer.
- Three patch members rather than one: `update_history_dyn_sitelevel` takes no `bc_in`, so the
  two ingredients spec §9 asks for must ride on the patch. `fwet_moss_soil` stays there too,
  for uniformity, though it is site-uniform by construction.
- Bareground patches are skipped, and history is area-weighted over all patches including
  bareground, matching the existing intensive fuel diagnostics (`FATES_FUEL_EFF_MOIST`,
  `_BULKD`, `_SAV`, `_MEF`), which are likewise computed only for vegetated patches and then
  diluted by bareground area.
- The three patch members are on the FATES restart file, gated on `hlm_use_moss`. Without them
  the first post-restart history record is zero, because `restart()` calls `update_history_dyn`
  before the first daily dynamics — the moss `ERS` tests would fail. Later tasks adding
  daily-diagnosed patch state should follow this.
- **`maximum_leaf_wetted_fraction` is a candidate for eventual tuning, and will be awkward
  to tune.** The canopy ingredient of the proxy can never exceed it (0.05 on the standard
  parameter file), so it sets a hard ceiling on how much interception can move the proxy —
  the reason the soil ingredient dominates in practice. Retuning it for moss alone is not
  possible today: it is a single global scalar read from the CTSM parameter file
  (`readNcdioScalar`, `biogeophys/CanopyHydrologyMod.F90:53,162`) and applied uniformly to
  every patch at `:1171`, with no PFT dimension to key off. Any change to it therefore moves
  leaf wetting for all 14 PFTs, not just moss. Making it moss-specific would mean giving it
  a PFT dimension upstream in CTSM — out of scope here. Recorded so it is not rediscovered
  in Task 9 or Task 10.

- [x] **Step 0 (orchestrator):** Choose the fill site in `clmfates_interfaceMod`: it
  must run before `wrap_spitfire` each FATES dynamics step — inspect where
  `precip24_pa`-style fire weather inputs are filled and co-locate. Confirm
  `waterdiagnosticbulk_inst` is reachable there (otherwise add it to the call
  signature from `clm_driver.F90`). Confirm top soil layer index 1 is correct for
  `h2o_liqvol_sl`. Ask Sam: should the soil half use liquid only (suggested: yes —
  frozen layer-1 water should read as "dry" fuel-wise)? Forward check: Tasks 9, 10
  read `fwet_moss` by that exact name.
- [x] **Step 1: 4-touch `bc_in` field.** Declare, allocate (`maxpatch_total`), zero, and
  fill `fwet_veg_pa` from `fwet_patch(p)` for exposed-veg patches.
- [x] **Step 2: patch member + update.** Add `fwet_moss` to `fates_patch_type` (init
  0), compute it at the chosen daily update point, guarded by `hlm_use_moss`.
- [x] **Step 3: history.** Register and fill `FATES_MOSS_FWET` (the max),
  `FATES_MOSS_FWET_SOIL` (soil ingredient), `FATES_MOSS_FWET_CANOPY` (canopy wetted
  fraction as received) per the Task 6 pattern.
- [x] **Step 4: verify — SKIPPED (Sam, 2026-09-01); remaining checks DEFERRED TO TASK 13 (Sam's call, 2026-12-14).** Closed by doing what could be done once a machine was back and moving the rest to Task 13. Done: the CTSM-FATES case built and the new `moss_fwet` pFUnit suite passed (CTSM `d17080fa4`, 2026-09-04), and the 2026-09-07 `fates_nvp` suite at CTSM `e3f12fa18` passed every build, run, and exact-restart comparison, including both moss ERS tests. Moved: the rain-tracking expectation, restated for the current liquid and total proxies in Task 13 Step 3; the b4b expectation is Task 13 Step 2. The text below is the original skip, kept as written; its field names predate the proxy split. Every machine Sam could build or run
  on was down, so verification (build, run, FATES functional/unit tests, ALP2 b4b) is
  deferred until a machine is back. When run, expect: moss ALP2 tests PASS; in the
  history, `FATES_MOSS_FWET` tracks rain events (canopy ingredient spikes with
  precipitation and decays; soil ingredient varies smoothly; the max is always ≥ both);
  ALP2 baselines b4b.
- [x] **Step 5: reviews, then commit. COMPLETE (2026-09-01).** Spec review passed; code
  review found one Important issue (the three new patch members were missing from the FATES
  restart file, which would have failed the moss `ERS_Ld731` tests as soon as this task
  landed, because `restart()` calls `update_history_dyn` before the first daily dynamics)
  plus three minor ones. All five fixed in fix round 1 and confirmed ADDRESSED by a scoped
  re-review, with no new breakage. Three further rounds followed: round 2 applied Sam's
  change requests after he reviewed the Step 0 rulings (gate the `watsat_sl` fill on
  `use_fates_moss`; say in the code why the update sits outside the fire path; record the
  resolutions and correct the Global Constraints history-variable bullet). Rounds 3 and 4
  were comment-only, making that rationale self-contained for upstream — no task numbers,
  no plan-file pointers, no hardcoded line numbers — and restating the proxy's consumers as
  a contract rather than as a call graph that does not exist until Tasks 9 and 10.
