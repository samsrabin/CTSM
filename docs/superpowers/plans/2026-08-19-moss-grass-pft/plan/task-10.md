### Task 10: Moss physiology — no stomatal solve, wetness-limited vcmax and respiration, scaler history

**Restores six deferred moss parameters** (see Task 5 Step 4(C)): delete the six physiology
keys (`fates_leaf_vcmax25top`, `fates_leaf_stomatal_intercept`,
`fates_leaf_stomatal_slope_ballberry`, `fates_leaf_stomatal_slope_medlyn`,
`fates_leaf_agross_btran_model`, `fates_phen_leaf_habit`) from `DEFERRED_PFT_OVERRIDES` in
`tools/make_moss_params.py`, regenerate `fates_params_moss.json`, and commit both. This
task is exactly where the zeroed stomatal parameters stop being a hazard, because it is
what replaces the stomatal solve; and where `fates_leaf_agross_btran_model = 0` stops btran
multiplying moss vcmax, which is what keeps the fwet scaler from double-counting water
limitation.

**The six radiation keys moved to Task 10b** (Sam, 2026-09-01). They change absorbed PAR
and therefore GPP on their own, so leaving them here would make it impossible to attribute
a GPP change to the new moss physiology rather than to moss suddenly having near-opaque
leaves and a clumping index of 10.

#### Step 0 findings (orchestrator, 2026-09-01) — read before implementing

- **Split: decided.** Radiation → Task 10b (above). Physiology parameters stay here because
  they are entangled with the Fortran: zeroing the stomatal slopes is only safe once the
  stomatal solve is bypassed, and `fates_leaf_agross_btran_model` is what prevents
  double-counted water limitation.
- **The branch key cannot be `prt_params%vascular(ft)` inside `CiFunc`.**
  `LeafBiophysicsMod` is deliberately standalone — it has no `use PRTParametersMod` and
  carries its own `lb_params`, so the vascular flag is not visible there. **Dispatch at the
  caller instead:** `FatesPlantRespPhotosynthMod` already has `prt_params`, so it passes the
  optional `fwet_moss` argument *only* for cohorts with `prt_params%vascular(ft)==ifalse`,
  and `CiFunc` takes the moss path on `present(fwet_moss)`. This keeps moss-ness decided in
  exactly one place and leaves `LeafBiophysicsMod` free of moss parameters; Fortran
  propagates an absent optional down the `LeafLayerPhotosynthesis` → `CiFunc`/`CiBisection`
  chain for free. Cost: physics keyed on argument presence, which **must** carry a loud
  comment at each of the three signatures. (The rejected alternative — a `vascular(:)` array
  on `lb_params` — would mean claiming `fates_vascular` from a second module and
  maintaining the field in the standalone `leaf_biophys` harness's `LeafBiophysSuppMod.F90`
  too.)
- **`gs = gs0` is safe with `fates_leaf_stomatal_intercept = 0`.** No extra floor is needed:
  `LeafLayerBiophysicalRates` already returns `gs0 = max(gsmin0, intercept*btran)`
  (`LeafBiophysicsMod.F90:1997-2005`), and `gsmin0` is the conductance reciprocal of
  `rsmax0`, so downstream CTSM `rssun/rssha` stay finite.
- **btran needs no Fortran override — confirmed, and the mechanism is a parameter restored
  by this task.** `fates_leaf_agross_btran_model = 0` (`btran_on_ag_none`) stops btran
  multiplying vcmax/jmax at `LeafBiophysicsMod.F90:1975`. `fates_leaf_stomatal_btran_model`
  stays 1, but with a zero intercept the `gsmin0` floor makes btran irrelevant there too. So
  btran leaves the moss photosynthesis path entirely. **Do not port the NVP branch's
  `btran_eff = 1.0_r8` hack** (`FatesPlantRespPhotosynthMod.F90:603` on `33640d372`): NVP
  needed it because its moss had no fine roots at all and hence `btran_ft = 0`; ours has a
  shallow rooting profile.
- **Moss `btran_ft` is sane.** `EDBtranMod.F90:154-176` builds it as
  `Σ_j rootfrac_j · rresis_j` with `rresis ∈ [0,1]` and `rootfrac` normalized, so it is
  bounded in [0,1] by construction; moss's `fnrt_prof_mode = 3, fnrt_prof_a = 30` (Task 2)
  concentrates it in soil layer 1, making it a top-soil water-stress index. Consequence to
  watch, not to fix here: btran still drives hydraulic-failure mortality
  (`EDMortalityFunctionsMod.F90:193`), so surface-concentrated roots mean moss crosses
  `hf_sm_threshold` whenever the top layer dries. Flag it in Task 13 Step 3.
- **`fwet_moss` is a daily value read at the sub-daily photosynthesis timestep.** Task 8
  confined `UpdateMossFwet` to the daily dynamics sequence because `wrap_btran` overwrites
  `bc_in%h2o_liqvol_sl(1)` with liquid-only water during the canopy flux steps
  (`FatesPatchMod.F90:890-897`). Reading it sub-daily is correct — it is a read, not a
  recompute — but moss GPP is then constant across the diurnal cycle. Say so in a comment at
  the read site. Fixing it is **Task 12 Step 3a**.
- **The scaler is placed at the call site, not inside `LeafLayerBiophysicalRates`.** Inside,
  it would land before the `do_mincap_vcjmax` floor
  (`vcmax = max(min_vcmax_frac*vcmax25top_ft, vcmax)`, `LeafBiophysicsMod.F90:1987-1993`),
  which would partly undo it. That floor is `.false.` today; the ordering must not depend on
  that.
- **Respiration is scaled too (Sam, 2026-09-01), which diverges from the NVP branch.** Leaf
  maintenance respiration in FATES depends only on leaf nitrogen and temperature
  (`LeafLayerMaintenanceRespiration_Ryan_1991` / `_Atkin_etal_2017`) with no wetness term,
  so capacity-only scaling would leave dry moss respiring at full rate against zero gross
  photosynthesis — a permanent dry-period carbon drain. The NVP branch scales `vcmax_z`
  only and accepts that; this project does not. **The divergence must be recorded in a code
  comment at the scaling site and in the commit message.** Apply the scaler to
  `lmr_z(iv,ft,cl)` immediately after it is filled
  (`FatesPlantRespPhotosynthMod.F90:594-621`): that single site feeds both `CiFunc`'s
  `anet = agross − lmr` and, via `ScaleLeafLayerFluxToCohort`, `currentCohort%rdark` in the
  carbon budget — so one edit keeps the solve and the budget consistent. The respiration
  half is switchable from the namelist (`fates_moss_scale_resp_by_fwet`, Step 1) so the
  divergence can be A/B'd in Task 12 without a code change; capacity scaling is not
  switchable.
- **New namelist settings (Sam, 2026-09-01),** per spec §8 — two reals and one logical;
  see Step 1. **The water-film exponent and the dry-fraction floor stay Fortran parameters,
  not namelist settings** (Sam, 2026-09-01): they are interior details of the shape of the
  harvested Porada relation, not tuning knobs. The namelist therefore carries only the
  things that change moss behaviour under normal use.
- **The two clamps in the harvested water-film expression `max((max(1-fwet, 0.1))**12,
  1.e-6)` do not do what the NVP comment says.** That comment claims the factor is "clamped
  to 0.1^12" at saturation. Both halves are wrong: `0.1**12 = 1e-12` sits *below* the outer
  `1e-6` floor, so the inner 0.1 clamp never binds at the fixed exponent of 12, and the
  outer floor is what binds — from `fwet ≈ 0.685` upward, not at saturation. **Do not copy
  that comment; write one that says what actually happens.** The inner clamp is nevertheless
  kept in the code, because `fates_moss_co2_film_min` is settable: lower that floor below
  1e-12 and the inner clamp becomes the operative guard against `factor = 0` and a division
  by zero in `gb * factor`. Its Fortran comment must say exactly that, or a future reader
  will delete it as dead code.

**Files:**
- Modify (CTSM): `bld/namelist_files/namelist_definition_ctsm.xml`,
  `bld/namelist_files/namelist_defaults_ctsm.xml`, `bld/CLMBuildNamelist.pm`,
  `src/main/clm_varctl.F90`, `src/main/controlMod.F90`,
  `src/utils/clmfates_interfaceMod.F90` (the standard seven-step scalar plumbing from
  Task 1, for the two new scalars plus the new logical)
- Modify (FATES): `main/FatesInterfaceTypesMod.F90`, `main/FatesInterfaceMod.F90`
  (receive + is-set check for the two new scalars plus the new logical, following the
  Task 1 pattern)
- Modify (FATES): `biogeophys/LeafBiophysicsMod.F90` (`CiFunc` ~lines 901–1079,
  `CiBisection`, `LeafLayerPhotosynthesis`)
- Modify (FATES): `biogeophys/FatesPlantRespPhotosynthMod.F90` (thread
  `currentPatch%fwet_moss` down; moss branch selection; vcmax and lmr scaling)
- Modify (FATES): `biogeochem/FatesPatchMod.F90` (add `moss_wetness_scaler` patch member,
  init 0, beside `fwet_moss` from Task 8; set it in `UpdateMossFwet`)
- Modify (FATES): `main/FatesHistoryInterfaceMod.F90` (`FATES_MOSS_WETNESS_SCALER`)
- Modify (FATES): `tools/make_moss_params.py` (drop the six physiology keys from
  `DEFERRED_PFT_OVERRIDES`; retag the radiation group's comment from "Task 10 as well" to
  "Task 10b"), `parameter_files/fates_params_moss.json` (regenerate)
- Modify: `cime_config/testdefs/testmods_dirs/clm/FatesNvp/user_nl_clm` (add the new
  history variable to the output list, using the `hist_fincl1 +=` append form)

**Interfaces:**
- Consumes: `prt_params%vascular` (Task 3), `currentPatch%fwet_moss` (Task 8).
- Produces: for moss cohorts only — (a) `vcmax_z` scaled by
  `min(1._r8, fwet_moss/hlm_moss_vcmax_fwet_thresh)`, and `lmr_z` scaled by the same factor
  when `hlm_moss_scale_resp_by_fwet` is on; (b) Ci solved with no stomatal
  conductance: CO₂ through the boundary layer with water-film factor, harvested from the
  NVP branch (`git -C src/fates show 33640d372:biogeophys/LeafBiophysicsMod.F90`, the
  `nvp_model=3` branch at ~lines 1075–1105), with `gs` reported as the existing minimum
  (`gs0`). Vascular PFTs bit-for-bit unchanged. History `FATES_MOSS_WETNESS_SCALER`; patch
  member `currentPatch%moss_wetness_scaler`. Two new `hlm_moss_*` scalars plus
  `hlm_moss_scale_resp_by_fwet` (Step 1).

- [x] **Step 0 (orchestrator): completed 2026-09-01** — see the findings block above.
- [x] **Step 1: three new CTSM namelist settings,** standard seven-step plumbing (spec §8),
  each `(only relevant if use_fates_moss is true)` like the Task 1 scalars:
  - `fates_moss_vcmax_fwet_thresh` (real, default 0.6) → `hlm_moss_vcmax_fwet_thresh`.
    Wetness at and above which moss reaches its full photosynthetic capacity — and, when
    the switch below is on, its full leaf maintenance respiration.
  - `fates_moss_scale_resp_by_fwet` (logical, default `.true.`) →
    `hlm_moss_scale_resp_by_fwet`. Whether the wetness scaler also multiplies leaf
    maintenance respiration. `.true.` is this project's choice; `.false.` reproduces the NVP
    branch's capacity-only behaviour, so the divergence can be A/B'd in Task 12 without a
    code change.
  - `fates_moss_co2_film_min` (real, default 1.0e-6) → `lb_params%moss_co2_film_min`. Floor
    on the whole water-film factor; this is the one that actually binds, from
    `fwet ≈ 0.685` up.

    **Ruling (orchestrator, 2026-09-01):** this one lands on `lb_params`, not in
    `FatesInterfaceTypesMod` as the other two do. `LeafBiophysicsMod` is compiled
    standalone by `functional_unit_testing/leaf_biophys/build_leafbiophys_objects.sh`
    against only `FatesConstantsMod`, `FatesUtilsMod` and the WrapShrMod stubs; a
    `use FatesInterfaceTypesMod` there would drag that module plus a new `shr_infnan_mod`
    stub into the harness build — the same harness-maintenance cost that made Step 0
    reject a `vascular(:)` array on `lb_params`. FATES already routes every CTSM-namelist
    scalar `LeafBiophysicsMod` consumes (`stomatal_model`, `stomatal_assim_model`,
    `dayl_switch`, `electron_transport_model`) through `lb_params` for exactly this
    reason. The namelist name is unchanged. Cost if wrong: one rename plus the harness
    build-script work.

  **Not on the namelist (Sam, 2026-09-01):** the water-film exponent (12) and the
  dry-fraction floor (0.1). Both stay named Fortran parameters in `LeafBiophysicsMod`
  beside the other harvested constants — they are the interior shape of the relation, and
  with the exponent fixed the dry-fraction floor cannot bind at all unless
  `fates_moss_co2_film_min` is pushed below 1e-12, so exposing it would be a permanently
  caveated knob.
- [x] **Step 2: thread fwet.** Add `fwet_moss` (r8) as an optional argument through
  `LeafLayerPhotosynthesis` and into `CiFunc`/`CiBisection`, following the NVP branch's
  threading (same routine names at `33640d372`). Pass it from
  `FatesPlantRespPhotosynthMod` only when `prt_params%vascular(ft)==ifalse`.
- [x] **Step 3: moss Ci branch.** Inside `CiFunc`, when `present(fwet_moss)`, replace the
  stomatal-model residual with the boundary-layer-only form
  `fval = ci - (can_co2_ppress - anet*can_press*h2o_co2_bl_diffuse_ratio /
  (gb * max((max(1-fwet_moss, co2_film_dryfrac_min))**co2_film_exponent,
  lb_params%moss_co2_film_min)))`, and set `gs = gs0` so downstream CTSM `rssun/rssha` stay
  finite. `co2_film_exponent` (= 12) and `co2_film_dryfrac_min` (= 0.1) are named Fortran
  parameters in `LeafBiophysicsMod`, not namelist settings; only the outer floor is.
- [x] **Step 4: vcmax and lmr scaling + history.** Compute
  `min(1, fwet_moss/hlm_moss_vcmax_fwet_thresh)` in `UpdateMossFwet` beside `fwet_moss`
  and store it in `currentPatch%moss_wetness_scaler` — one definition, and the daily history
  frequency is then exactly right. It needs **no restart field**: it is a pure function of
  `fwet_moss`, which Task 8 already restarts. In `FatesPlantRespPhotosynthMod`, for moss
  cohorts, multiply `vcmax_z` by that scaler at the `LeafLayerBiophysicalRates` call site,
  and `lmr_z(iv,ft,cl)` where it is filled **when `hlm_moss_scale_resp_by_fwet` is on**.
  Register/fill `FATES_MOSS_WETNESS_SCALER` per the Task 6 pattern (`use_default='active'`
  with the standing pre-merge TODO), with this `long=` string verbatim (194 of the 199
  characters `fates_long_string_length` allows):

      moss wetness scaler applied to photosynthetic capacity, and to leaf maintenance
      respiration unless hlm_moss_scale_resp_by_fwet is false; not applied to moss fuel
      moisture, which uses its own map

  It must name all three consumers (Sam, 2026-09-01): the same wetness proxy drives moss
  photosynthesis, moss respiration and moss fuel moisture, and nothing else in the history
  file tells a reader that this scaler governs the first two and not the third. Note the
  one-moss-PFT-per-patch nocomp assumption and the full-comp refinement in a code comment.
- [x] **Step 5: restore the six physiology parameters** and regenerate
  `fates_params_moss.json` (canonical invocation in `make_moss_params.py`'s header —
  byte-reproducibility is verified every round).
- [x] **Step 6: verify.** Claude: CTSM-FATES builds; FATES functional/unit suites covering
  the touched code. Sam (post-commit review): moss ALP2 tests PASS; in history, moss-PFT
  GPP (`FATES_GPP_PF`) is nonzero and covaries with `FATES_MOSS_FWET`;
  `FATES_MOSS_WETNESS_SCALER` equals `min(1, FATES_MOSS_FWET/0.6)`; vascular-PFT GPP in the
  BareGrass baseline is b4b (ALP2 baseline compare).
- [x] **Step 7: reviews, then commit.**
