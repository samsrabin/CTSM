### Task 7: `moss_fines` litter pool — dead-moss biomass, decomposition, burning, history

**Files:**
- Modify (FATES): `biogeochem/FatesLitterMod.F90` (type members, `InitAllocate`,
  `ZeroFlux`/init, `FuseLitter` ~lines 200–216, `CopyLitter` ~lines 242–249)
- Modify (FATES): `biogeochem/EDPhysiologyMod.F90` (leaf/stem fines routing,
  ~lines 2951–2990; fragmentation)
- Modify (FATES): `biogeochem/EDPatchDynamicsMod.F90` (litter burn ~lines 2057–2096;
  disturbance litter transfer)
- Modify (FATES): `main/FatesRestartInterfaceMod.F90` (restart the new pools)
- Modify (FATES): mass-accounting sites that sum litter (e.g. `SiteMassStock` /
  patch litter totals in `EDTypesMod.F90` / `FatesUtilsMod` — Step 0 enumerates)
- Modify (FATES): `fire/SFMainMod.F90` (`loading(dead_moss) = sum(litt%moss_fines(:))`)
- Modify (FATES): `main/FatesHistoryInterfaceMod.F90` (`FATES_MOSS_FINES`)
- Modify: `cime_config/testdefs/testmods_dirs/clm/FatesNvp/user_nl_clm` (add the new
  history variable to the output list)

**Interfaces:**
- Consumes: `prt_params%vascular` (Task 3), `fuel_classes%dead_moss()` (Task 6).
- Produces: on `litter_type`: `moss_fines(ndcmpy)`, `moss_fines_in(ndcmpy)`,
  `moss_fines_frag(ndcmpy)` (all r8, kg m-2 and kg m-2 day-1), behaving exactly as the
  `leaf_fines` triplet; `loading(dead_moss)` populated; history `FATES_MOSS_FINES`
  (site-level kg m-2). Task 9 needs `dead_moss` loading populated.

- [x] **Step 0 (orchestrator):** Enumerate ALL touch points of `leaf_fines` (`grep -rn
  leaf_fines src/fates --include=*.F90`) — every site must be evaluated for a
  `moss_fines` twin: init/allocate/zero, fuse, copy, turnover input, fragmentation,
  burn, disturbance-driven litter transfer between patches, seed/litter mass checks,
  restart, history, and the CTSM-BGC flux export (`FatesSoilBGCFluxMod` /
  `flux_diags`). Missing any conservation-accounting site is a mass-balance error —
  this enumeration is the core of the task. Confirm with Sam: moss fine-ROOT litter
  stays in ordinary `root_fines` (roots are a plumbing fiction; suggested: yes).
  Forward check: Task 9 moisture for `dead_moss`; the moss ALP2 ERS test is the
  conservation proof.
- [x] **Step 1: type + threading.** Add the three members mirroring the `leaf_fines`
  triplet at every site enumerated in Step 0 (allocation `ndcmpy`, zeroing, fuse with
  the same weighting arithmetic, copy, restart registration mirroring the existing
  `leaf_fines` restart pattern).
- [x] **Step 2: routing.** In `EDPhysiologyMod` where non-woody cohorts' leaf and stem
  turnover/mortality carbon enters `leaf_fines_in`, route moss cohorts
  (`vascular==ifalse`) to `moss_fines_in` instead. Fragmentation: mirror the
  `leaf_fines_frag` computation for `moss_fines_frag` using `SF_val_max_decomp(
  fuel_classes%dead_moss())` as its decay modifier, and add `moss_fines_frag` into the
  same aggregate fragmentation flux that `leaf_fines_frag` feeds (so CTSM-BGC sees one
  combined fines flux — no CTSM-side change).
- [x] **Step 3: fuel + burn.** `loading(fuel_classes%dead_moss()) =
  sum(litt%moss_fines(:))` beside the dead-leaves loading; in the
  `EDPatchDynamicsMod` burnt-litter block, burn `moss_fines` by
  `frac_burnt(fuel_classes%dead_moss())` with the same bookkeeping
  (`burned_mass` accounting) as `leaf_fines`.
- [x] **Step 4: history.** Register and fill `FATES_MOSS_FINES` per the Task 6 pattern.
- [ ] **Step 5: verify.** (a) Fuel functional test: nonzero `moss_fines` →
  `loading(8)` matches; (b) FATES unit/patch tests (`python run_unit_tests.py`,
  `MPLBACKEND=Agg python run_functional_tests.py --save-figs -t patch`); (c) moss ALP2 SMS +
  **ERS** tests PASS —
  the exact-restart test now covers the restarted `moss_fines` pools, and fatal
  balance checks prove the routing conserves; `FATES_MOSS_FINES` accumulates over the
  run and dead-leaves fuel drops correspondingly for the moss patch; (d) ALP2
  baselines b4b.
- [x] **Step 6: reviews, then commit.**
