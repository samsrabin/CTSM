# Moss as a grass-like FATES PFT: design

**Date:** 2026-08-19
**Author:** Sam Rabin, with Claude
**Base:** CTSM `ctsm5.4.028` (FATES `sci.1.91.1_api.43.1.0`)
**Reference implementation harvested from:** branch `ctsm5.4.028_nvp` (CTSM `997cb054a`, FATES `33640d372`; Hui Tang's NVP-layer port)

## 1. Motivation and goals

Moss is a major component of boreal surface fuel loads, and its moisture behavior differs
sharply from vascular vegetation. CTSM-FATES has no moss. This project adds a minimal
moss representation whose purpose is realistic moss contribution to **fuel loading** and
**fuel moisture** in SPITFIRE.

Requirements:

- Moss carbon, nitrogen, and water fluxes are fully **prognostic and conserving**
  (establishment, photosynthesis, respiration, death, decomposition, transpiration).
- Moss **fuel moisture is diagnostic**, driven by a soil-moisture proxy — consistent with
  how FATES treats all fuel moisture (no vegetation water content is prognostic anywhere
  in CTSM-FATES).
- The model reports moss **fractional area coverage**, the one variable for which we have
  site observations (two moss species at a few boreal sites).

Non-goals (this phase): prognostic vegetation water content; moss as a vertical column
layer with its own energy/water balance (the `ctsm5.4.028_nvp` approach); moss effects on
ground evaporation, soil insulation, or surface albedo; emergent (competitive) moss cover.

## 2. Approach and scope

Moss is implemented as a **new non-woody FATES PFT** — "a very special kind of grass" —
defined almost entirely on the FATES parameter file, piggybacking on grass code paths for
demography, competition, litter, and fuel, with targeted FATES-side changes for
physiology and fire. CTSM changes are limited to namelist plumbing.

Primary target configuration: **nocomp fixed-biogeography** at boreal sites, SPITFIRE on,
no plant hydraulics. Full competition mode is a later phase, but parameter and code
choices must not foreclose it (see §11).

**Satellite phenology (FATES-SP) is also supported.** Moss must run in both nocomp
fixed-biogeography and SP mode. SP is not where the science lives — LAI is prescribed
there, and CTSM's build-namelist makes `fates_spitfire_mode > 0` a fatal error whenever
`use_fates_sp` is true, so **no SP configuration can exercise the fire pathway at all**.
Its value is as a cheap, fast smoke test that the moss PFT initializes, allocates, and
conserves. Consequence for testing: every fuel and fire behaviour in §6 must be verified
in the non-SP nocomp fixed-biogeography configuration, which is the only one where
SPITFIRE can be on.

Why nocomp first: full-competition FATES is numerically and parametrically hostile to a
centimeter-scale PFT (strict-PPA shortest-first demotion, termination past
`nclmax` layers, state variables near termination floors). In nocomp, moss owns its own
patches, sits in canopy layer 1, and `FATES_NOCOMP_PATCHAREA_PF` provides a true
non-overlapping fractional cover. Cover is prescribed rather than emergent in this mode;
that is accepted for the initial implementation.

## 3. Moss PFT parameterization

A 15th PFT column on the FATES parameter file, harvested from
`fates_params_default_moss.json` on the NVP branch (Porada et al. 2013-based vcmax, SLA,
etc.), with these deliberate settings:

- `fates_woody = 0` — routes moss through all non-woody (grass) code paths: live biomass
  into the live fuel pool, stem litter into leaf fines, no treefall disturbance, dbh
  forced from leaf carbon.
- **Identification:** adopt the NVP branch's `fates_vascular` per-PFT parameter
  (currently unread there) as the flag that marks moss/NVP PFTs. Grass = `woody==0 &&
  vascular==1`; moss = `woody==0 && vascular==0`. Per-PFT parameters necessarily live on
  the parameter file.
- **Reproduction fixed (moss column only):** reproductive allocation is `seed_alloc`
  below the dbh reproduction threshold and `seed_alloc + seed_alloc_mature` above it
  (`PRTAllometricCarbonMod.F90:1074-1078`). Grass survives its `seed_alloc = 0` because it
  clears its 3 cm threshold and then collects `seed_alloc_mature = 0.25`; moss
  (dbh ~0.03 cm) never crosses 3 cm, so it would sit on the immature branch at zero
  forever and go extinct. **The fix is to drop the dbh threshold to ~0 — that alone is
  sufficient**, because it puts moss on the mature branch where the inherited
  `seed_alloc_mature = 0.25` applies. `fates_recruit_seed_alloc` is deliberately left at
  the grass/NVP value of 0: there is no positivity requirement on it (the only constraint
  is `seed_alloc + seed_alloc_mature <= 1`, `PRTParamsFATESMod.F90:722`), and the one
  other consumer — the Tree Recruitment Scheme branch — is unreachable for moss, being
  gated on `allom_dbh_maxheight > 15 cm`. Raising it would be a pure tuning increase, so
  it stays aligned with the NVP branch. Both `seed_alloc` and `seed_alloc_mature` are
  therefore inherited and must not be "tidied" out of the moss column. These are per-PFT
  (`fates_pft`-dimensioned) parameters, and all other PFTs keep their defaults. ("Seed" is
  a mass pool with first-order germination; representationally fine for spores/fragments.)

  *(Amended 2026-08-21. The original text said to "set `fates_recruit_seed_alloc > 0` and
  drop the dbh threshold to ~0". That rested on an incomplete premise — it treated
  `seed_alloc` as the operative lever and did not account for `seed_alloc_mature` carrying
  the mature branch.)*

  *(Amended 2026-12-16. Moss no longer inherits `seed_alloc_mature`: the dbh-as-height overlay sets it to 0.05, so reproduction is 5% of growth, and the maturity threshold of 0.001 cm makes every moss cohort mature (`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.2). The 0.25 above, and the instruction not to tidy it out of the moss column, describe the column before the overlay.)*

  *(Amended 2026-12-18 (orchestrator, Sam away). The 2026-12-16 note above says the 0.001 cm maturity threshold makes every moss cohort mature. It makes every moss cohort above 0.001 cm mature: a cohort at or below it, which has lost more than 99.95% of a 2 cm recruit's leaf, can survive (termination comes only at about 4 × 10⁻⁷ cm) and is then immature (overlay spec §5.2).)*

  *(Amended 2026-12-18. Moss recruitment is now capped: for a non-vascular PFT, `recruitment` limits the day's recruit count to the open area of the canopy layer recruits enter (`currentPatch%NCL_p`) divided by one recruit's crown area, the open area being the patch area less the crown area of every cohort already in that layer, recomputed from current state, and never below 0. A closed mat therefore stops recruiting. The cap draws from the germinated seed pool only the mass of the recruits it allows; the rest stays in that pool and decays to litter as unrecruited seed always does, except under prescribed physiology, where the whole pool is sent out whenever a cohort is created (overlay spec §5.4).)*

  *(Amended 2026-12-19. The reason given above was false: moss's `fates_allom_dbh_maxheight` is 20 cm and nothing refused moss under TRS, so under either TRS model moss passed the `> 15 cm` test and took the TRS branch, where `seed_alloc` is consumed. The conclusion now holds for a different reason: a non-vascular PFT is a TRS non-tree whatever its maximum dbh, because the TRS tree and non-tree tests are the predicates `is_trs_tree` and `is_trs_nontree` (`biogeochem/FatesAllometryMod.F90`), which class every non-vascular PFT as a non-tree, so moss never reaches the TRS reproductive-allocation branch.)*
- `fates_allom_dbh_maxheight` is **inherited from grass (20 cm), not made moss-specific.**
  An earlier version of this spec set it below 15 cm so germination would take the simple
  non-tree path rather than the tree-recruitment-scheme (TRS) machinery. That reason does
  not apply: every TRS gate is conjoined with a `hlm_regeneration_model` test, and
  `fates_regeneration_model` defaults to `default`, so with TRS off the parameter has no
  recruitment effect at all — and this project will not run TRS while it remains
  experimental. The parameter's other job is real but is accepted as a limitation: it is
  the diameter at which height and max-leaf-biomass saturate, entering `d2h_*` and
  `d2blmax_*` only as `min(d, dbh_maxh)`, so inheriting 20 cm leaves moss height
  effectively unbounded under the grass power-law allometry (§4, §12).

  *(Amended 2026-12-16. Under the dbh-as-height overlay the cap stays 20 cm but now bounds moss at a 0.2 m mat, since height in meters is dbh in centimeters ÷ 100 (§4). Only the height allometry saturates there; the overlay's linear leaf allometry does not, so above the cap leaf would keep growing at fixed height. The cap must therefore stay above any mat moss can reach, and is revisited once the mat carbon density is chosen (overlay spec §5.1).)*
- Recruit height (`hgt_min`): a **realistic** moss height — a taller recruit inflates
  the allometric per-plant target biomass. Raise it only as a fallback if cohort
  termination floors (`store_c` and number-density minima, which apply in all modes, not
  just full competition) actually cull moss in testing; watch the termination-mortality
  history diagnostics (`FATES_MORTALITY_TERMINATION_*`).

  *(Amended 2026-12-16. The `store_c` floor no longer applies to moss. The dbh-as-height overlay sets moss's `fates_alloc_storage_cushion` to 0, so moss has no storage target and carries no storage, and the termination test exempts a non-vascular PFT with a zero cushion from its storage disjunct. The leaf + sapwood + fine-root disjunct still applies, and is what culls a moss cohort whose leaf is exhausted (overlay spec §5.2).)*
- **A shallow rooting profile with ZERO root carbon, and still NOT the NVP branch's
  no-root profile mode 4.** Moss transpiration is extracted from soil through the
  FATES-supplied root profile (`rootr`), so moss needs a rooting *profile*. It does not
  need a fine-root *carbon* pool: `fates_allom_l2fr = 0` for the moss column, so moss
  builds and maintains no fine roots at all. Mode 4 remains unused simply because it is the
  NVP branch's representation and this design does not want it: an all-zero profile is not
  what moss needs, since the intent is a profile concentrated in the top soil layer so that
  moss water status tracks surface moisture — the right signal through an admittedly
  fictitious pathway. **Uptake is now genuinely there:** moss carries
  `fates_allom_fnrt_prof_mode = 5`, a top-layer profile that is exactly 1.0 in soil layer 1
  and exactly 0.0 below, added for this purpose. It is numbered 5 rather than 4 to keep the
  parameter-file encoding free of a collision with NVP's no-roots mode. Its shape parameters
  `fates_allom_fnrt_prof_a` and `_b` are unread under that mode, and moss's `_a` override
  was dropped accordingly. See the plan's Task 12 Step 3f, and
  `docs/superpowers/plans/2026-09-08-moss-top-layer-roots.md`.

  *(Amended 2026-09-08, second amendment. Two things. **The water-budget claim below, and
  the version of this bullet that carried it, are wrong** — an all-zero profile does not
  break the water budget. CTSM gates transpiration on `btran(p) > btran0` with
  `btran0 = 0.0` (`CanopyFluxesMod.F90:279`), and under nocomp fixed biogeography a moss
  patch's `btran_pa` is `btran_ft(moss)` bit-exactly, so the same condition that produces an
  all-zero profile also produces `btran_pa == 0`, whereupon CTSM contributes nothing to
  either `rootr_col` or `qflx_tran_veg_col`. Moss's floored stomatal conductance is real but
  inert: its demand is order 1e-7 mm per timestep against `error_thresh = 1e-5 mm`
  (`BalanceCheckMod.F90:65`). So mode 4's disqualification was never a water-budget matter.
  Second, what the previous version described as the parameterization — mode 3 with `_a` at
  30.0 and `_b` left at grass's 2.0, putting only 24.5% of uptake in the top 2 cm — was
  accurate, and is what Step 3f replaced. One caveat on that figure worth carrying: it
  describes year 2 onward of a cold-start run. FATES's host supplies a zero-deep active soil
  column for the whole first model year, and at zero depth every profile mode collapses to
  layer 1 regardless, so year 1 of any cold-start run was already top-layer-only for every
  PFT.)*

  *(Amended 2026-12-18. Moss's stomatal conductance is no longer inert. The dbh-as-height overlay gives moss a stomatal intercept of 83,000 µmol H₂O m⁻² s⁻¹, multiplied by btran, plus an assimilation-driven term (§5), so moss transpires wherever it is not covered by snow and its btran is above 0. The gate on `btran(p) > btran0` described above still applies.)*

  *(Amended 2026-09-08. The original text said "Shallow grass-style roots", left
  `fates_allom_l2fr` at the inherited grass value of 0.67, and attributed the water-budget
  constraint to roots in general. Two corrections. First, the profile and the carbon pool
  are independent: FATES builds `bc_out%rootr_pasl` in `btran_ed` from the profile mode
  and its parameters, PFT-weighted by leaf-area-weighted stomatal conductance, with
  fine-root biomass entering nowhere (`EDBtranMod.F90:151-214`,
  `FatesAllometryMod.F90:2759`). Zero root carbon therefore leaves the water pathway
  bit-for-bit unchanged, and the water-budget argument attaches only to
  `fnrt_prof_mode = 4`. Second, the inherited root carbon was fatal: maintenance
  respiration on fictitious fine roots, charged every day of the year including the ~400
  days with no exposed leaf, drained moss storage to exactly zero and got the cohort
  terminated by C-starvation on day 402 of an ALP2 nocomp run. See the plan's Task 12
  Step 3e.)*
- **No hydraulic-failure mortality:** `fates_mort_scalar_hydrfailure = 0` for the moss
  column, with `fates_mort_hf_sm_threshold` left at its inherited 1e-6. §12 has the
  reasoning for the pair, what actually fired the term in the run that measured it, and
  what moss thereby loses.
- Standard grass allometry modes otherwise (`allom_lmode=5`, `allom_amode=5`,
  `allom_smode=2`, `allom_dmode=1`). The resulting "sapwood" pool is an allocation sink: under `allom_smode=2` its target is `bsap = bagw`, which the allocator fills as the cohort grows, so it takes carbon that would otherwise build leaf. Computed from the moss column's `agb` and `d2bl` coefficients and the grass height power law (full trim, no elongation reduction), sapwood takes about 10% of growth carbon at 2 cm height, 19% at 5 cm, 29% at 10 cm and 42% at 20 cm. The share rises with height because the sapwood target scales as `h^1.248` against leaf's `h^0.342`. The pool costs no maintenance respiration (live-stem respiration is zero for non-woody PFTs, `FatesPlantRespPhotosynthMod.F90`) and no turnover (`fates_turnover_branch = 0`), and it burns as live fuel. Its size is a tuning question, through `fates_allom_agb1`–`agb3` or the sapwood mode. The cost does not arise in SP runs: they prescribe leaf area, stem area and height from the host's inputs and never allocate carbon, so the sapwood pool is never filled and the prescribed stem area does not depend on it.

  *(Amended 2026-10-20. The original text called the sapwood pool "a labeled carbon pool only; harmless without plant hydraulics", which missed its allocation cost.)*

  *(Amended 2026-12-16. Moss no longer uses grass allometry. The dbh-as-height overlay sets `allom_lmode = 2`, so leaf carbon is linear in dbh, fixes crown area at a 0.005 m² footprint, and sets `fates_allom_agb1 = 0`, which zeroes woody mass and with it the sapwood target, so the allocation sink above no longer exists; `fates_allom_sai_scaler = 0` zeroes stem area too. Every pool but leaf and reproduction is zero by parameter. The percentages above describe the column before the overlay (overlay spec §5.1, §5.2, §5.7).)*

  *(Amended 2026-12-19. Moss's woody mass, and with it its sapwood target, is now also zero by an in-code skip, not only through `fates_allom_agb1 = 0`: `bagw_allom` returns zero above-ground woody mass and derivative for a non-vascular PFT whatever `agb1` is (overlay spec §5.2).)*

## 4. Height allometry

Moss height is dynamic for free (height = allometric function of dbh; dbh is continuously
forced from leaf carbon for non-woody PFTs). **Moss uses the grass power law** — the
existing `allom_hmode = 3` (`d2h_2pwr`) with the `arctic_c3_grass` coefficients
`d2h1 = 0.1812`, `d2h2 = 0.6384` that the moss column is seeded from. Zero new allometry
code, and nothing on the namelist selects it.

*(Amended 2026-12-16. Moss no longer uses the grass power law. The dbh-as-height overlay keeps `allom_hmode = 3` but sets `d2h1 = 0.01` and `d2h2 = 1`, so height in meters is dbh in centimeters ÷ 100: dbh is the mat height, and leaf carbon is footprint × height × mat carbon density. Height therefore saturates at 0.2 m, at the inherited `dbh_maxheight` of 20 cm, not at the 1.23 m given below (`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.1).)*

*(Amended 2026-09-02. This section previously specified a second, namelist-selectable
"mat thickness" mode — height = mat depth from leaf carbon and a moss bulk density,
harvested from the NVP branch's `NVP_allom`. It was implemented and then abandoned; the
decision is recorded in the plan's Task 11. The reason: the NVP branch's mat thickness
exists only to support treating the moss mat as a distinct CTSM layer between snow and
soil. This design deliberately does not do that — that simplification is the point of the
branch — so a concept of mat thickness is not needed at all. The NVP branch does not give
its moss PFT a special height either: its moss column also uses `fates_allom_hmode = 3`
with the same `d2h1`/`d2h2`, and carries thickness as a separate cohort field `nvp_dz`,
computed one-way in `NVP_allom` from the cohort's actual leaf carbon — not from a diameter
allometry — and consumed by moss photosynthesis, by `bc_out%nvp_dz_pa`, and by a history
variable. Nothing in NVP inverts thickness back to a diameter.)*

Two claims in that removed text were wrong on their own terms, recorded here so they are
not resurrected:

- **Specific leaf area does not enter a mat-thickness relation.** It cancels out of
  `leaf dry mass / crown area / bulk density` — visible in `NVP_allom` itself, where the
  leaf-carbon → LAI step multiplies by SLA and the LAI → thickness step divides by it. The
  planned mode would also have taken its mass from the allometric *target* `blmax(d)`
  rather than from the cohort's actual leaf carbon, which is not what NVP does.
- **`ForceDBH` never calls `h2d_allom`,** so "the new mode must be invertible so `ForceDBH`
  works" was not a real constraint on it. `h2d_allom`'s callers are `PRTParamsFATESMod`
  (init from `hgt_min`), `EDPhysiologyMod` (recruitment, cold start, and FATES-SP
  prescribed `htop`), `FatesInventoryInitMod` (inventory init) and `EDInitMod` (cold
  start). `ForceDBH` instead pushes diameter toward actual leaf carbon one-way, converging
  on the trimmed target `bleaf = blmax*canopy_trim*elongf_leaf`.
  *(Amended 2026-12-17. Moss no longer goes through `ForceDBH`. Under the dbh-as-height overlay, `EvaluateAndCorrectDBH` sets a moss cohort's dbh from its actual leaf carbon with the exact inverse `dbh_from_bleaf` whenever the two differ by more than `calloc_abs_error`, in either direction, so moss height follows leaf mass down as well as up and the mat lowers on the day leaf is lost. Every other non-woody PFT keeps the one-way `ForceDBH` push described above (`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.2).)*

Height feeds snow occlusion of leaf and stem area: `EDCanopyStructureMod` compares
`currentSite%snow_depth` against canopy-layer top and bottom heights derived from cohort
height. Under the grass power law moss saturates at 1.23 m (§12).
Moss height parametrization is
an open science question, deferred to the plan's Task 12.

## 5. Physiology

All in FATES (`FatesPlantRespPhotosynthMod`, `LeafBiophysicsMod`):

- **Per-PFT conductance/photosynthesis model dispatch.** The stomatal model is currently
  a single global switch set from the CTSM namelist, which is why the NVP branch's
  moss formulation is dead code there. Add a per-PFT dispatch so moss uses its own path
  while vascular PFTs keep Ball-Berry/Medlyn.
- **Moss CO₂ path** (harvest from NVP branch `LeafBiophysicsMod` `nvp_model=3`): no
  stomatal solve; CO₂ diffuses through the leaf boundary layer with a water-film
  resistance factor `(1 − fwet)^12` (Porada et al. 2013).

  *(Amended 2026-12-18. Moss now has a conductance for water, though its carbon solve still has no stomatal term. Under the dbh-as-height overlay, moss's `fates_leaf_stomatal_intercept` is Druel et al.'s (2017) non-vascular g₀, 0.052 mol CO₂ m⁻² s⁻¹ bar⁻¹ × 1.6 for H₂O at 1 bar, rounded to 83,000 µmol H₂O m⁻² s⁻¹, and it is multiplied by btran as for every PFT. After the carbon solve, `LeafLayerPhotosynthesis` adds Druel's assimilation-driven term to moss `gs`: `1.6 × agross × can_press ÷ (ci − co2_cpoint) × max(0, x ÷ (1 − x))`, with `x = a₁ − b₁ × VPD`, VPD in kPa clamped at 0, and a₁ and b₁ on the namelist (§8). The term is 0 with no light or with `ci` at or below `co2_cpoint`, and it is not scaled by btran, since `agross` already carries the wetness scaler. Neither part enters the moss Ci residual, so neither feeds back on carbon within the leaf-level solve, except that the intercept, through `CiMinMax`, sets the first bracket `CiBisection` tries, so wherever bisection runs it can move the solved Ci, and so moss carbon, within the solver's Ci tolerance. Together the two parts set moss transpiration, so moss carbon also responds through leaf temperature and soil water.)*
- **Wetness-limited capacity and respiration:** `vcmax × min(1, fwet/0.6)` (full capacity
  above 60% saturation; Porada et al. 2013), and the **same scaler applied to leaf
  maintenance respiration** (Sam, 2026-09-01). The respiration half is a deliberate
  divergence from the NVP branch, which scales `vcmax` only: FATES leaf maintenance
  respiration depends on leaf nitrogen and temperature with no wetness term, so scaling
  capacity alone would leave dry moss respiring at full rate against zero gross
  photosynthesis — a permanent dry-period carbon drain. The threshold (0.6) is a CTSM
  namelist scalar (§8), not a hard-coded constant, and the respiration half is switchable
  from the namelist so the divergence can be tested against NVP's behaviour.
- **fwet proxies:** `fwet = max(top-soil-layer saturation, canopy ingredient)` for
  the moss patch, in two variants that differ only in the soil ingredient's water phase
  (Sam, 2026-10-02; design in `2026-10-02-moss-fwet-subdaily-design.md`). The **liquid**
  proxy drives the capacity and respiration scaler: frozen moss is inactive. The **total**
  (liquid + ice) proxy drives moss fuel moisture (§6), and the CO₂ water-film term reads the total proxy's canopy ingredient alone (Sam, 2026-12-15). Both are
  refreshed every timestep ahead of photosynthesis on exposed patches; the total proxy is
  also refreshed in the daily sequence ahead of fire. The liquid soil part comes from the
  liquid water already in `bc_in`, the total soil part from a new total-water `bc_in`
  field; the canopy ingredient's water and storage capacities are new `bc_in` fields too (§7).
  *(Amended 2026-12-19. The original text said the total proxy drove the CO₂ water-film term as well as fuel moisture. The film then read the combined total proxy, so a wet top soil layer alone could set it however dry the moss canopy was.)*
- **Interception supplies the thallus-wetness signal.** Moss interception comes free and
  unchanged from CTSM (`CanopyHydrologyMod`, no FATES branch): intercepted water enters
  the patch canopy store (`liqcan`/`snocan`, capacity ~ LAI+SAI) and exits only by
  evaporation from the wetted canopy fraction or by drip/throughfall to the ground —
  never entering the plant, fully conserving. Because this is an existing
  prognostic-water mechanism, the moss fwet proxies read its store directly (no new water state is created), and drip additionally feeds the soil half of the proxy. The canopy ingredient is the filled fraction of the canopy's interception storage: `liqcan/liqcanmx` for the liquid proxy and `max(liqcan/liqcanmx, snocan/snocanmx)` for the total, each clamped to [0, 1] and formed in FATES from host-supplied water and capacity. It is not CTSM's wetted fraction, which `maximum_leaf_wetted_fraction` caps at 0.05 for evaporation's sake, so it could never beat the soil ingredient (Sam, 2026-10-23). FATES decides from its own unfloored leaf and stem area whether a patch has exposed area or foliage, because `calc_areaindex` floors both. On a snow-buried patch (foliage present, none exposed) the liquid ingredient is 0, so the liquid proxy falls back to the soil, and the total is 1, so buried moss reads wet for the CO₂ film and fuel moisture. On a patch with no foliage at all, such as a moss patch after extinction that holds only `moss_fines` litter, both canopy ingredients are 0: the host's store there sits on the phantom canopy that the floor creates. Both proxies are then top-soil saturation, and the litter is wetted only through the soil. Explicit dead-moss water content is out of scope (Sam, 2026-10-26).
- **Gas parameters use `t_veg`** (patch vegetation temperature) for moss initially. The
  NVP branch's per-cohort gas-parameter separation (FATES `33640d372`) is the drop-in
  pattern if a ground-temperature proxy is added later (§11).
- **btran** comes through the standard shallow-root pathway (§3); no override needed. What
  removes btran from moss photosynthesis is a parameter, not Fortran:
  `fates_leaf_agross_btran_model = 0` stops btran multiplying moss vcmax/jmax, so the fwet
  scaler above is the sole water limitation and nothing is double-counted. That leaves
  btran two consumers for moss: soil-water extraction, and hydraulic-failure mortality.
  The mortality is switched off for moss by a second parameter, so a zero btran under the
  surface-concentrated rooting profile now costs moss nothing (§9 validation), and what
  moss consequently cannot do is recorded in §12.

  *(Amended 2026-12-18. btran now has a third consumer for moss. It multiplies moss's nonzero stomatal intercept (the moss CO₂ path bullet above), so it sets moss conductance and transpiration, and CTSM transpires nothing from a moss patch whose btran is 0. Through the intercept it also sets the first bracket of the moss Ci bisection, which can move moss carbon within the solver's Ci tolerance, but it still does not limit moss photosynthetic capacity.)*
- Plant hydraulics is unsupported for moss (pre-existing FATES divide-by-zero for PFTs
  under ~10 cm); `use_fates_moss` + `use_fates_planthydro` is a fatal namelist error.

Conservation: moss C/N flows through standard PARTEH pools and litter fluxes; moss water
through the standard root-uptake/transpiration pathway. fwet only scales vcmax, the CO₂
water-film term, and fuel moisture — it stores no water. Existing CTSM/FATES balance
checks remain fatal.

## 6. Fire

All in FATES `fire/` plus the biomass routing points:

- **Two new fuel classes — "live moss" and "dead moss (duff)"** — growing
  `num_fuel_classes` from 6 to 8, each with its own SAV and bulk density (new entries on
  the `fates_litterclass` dimension). `num_fuel_classes` becomes a runtime value read from
  the size of the parameter file's `fates_litterclass` dimension, and the length-6
  `SF_val_*` parameter arrays and `fuel_type` members become allocatable. Because the moss
  classes are *appended*, indices 1–6 keep their meanings, and the fragile CWD-index
  aliasing in `EDPatchDynamicsMod` (burnt-litter loop assumes fuel classes 1–4 are CWD 1–4)
  needs no change — verified: every one of those loops is `do c = 1,ncwd`, so a longer fuel
  array never reaches them.
- **Live routing:** live biomass of moss PFTs (`vascular==0`) goes to the live-moss class
  instead of live grass (`UpdateLiveGrass` in `FatesPatchMod`).
- **Dead routing:** FATES litter carries no PFT tag — `litter%leaf_fines` is dimensioned
  by decomposability pool only (`FatesLitterMod.F90`) — so dead moss gets parallel
  `moss_fines` / `moss_fines_in` / `moss_fines_frag` pools on the litter object, threaded
  through allocation, init, copy, fuse, burn, and fragmentation. Moss-PFT leaf and stem
  turnover routes there instead of `leaf_fines`; the `moss_fines` pool feeds the
  dead-moss fuel class; fragmentation feeds the same CTSM-BGC decomposition flux as leaf
  fines, so carbon conservation holds end to end.
- **Moss fuel moisture is diagnostic from the total-water fwet proxy** (§5), read
  instantaneously at the daily fire call, not from the Nesterov index,
  via moss branches in `UpdateFuelMoisture`. Initial functional form: a simple monotonic
  mapping `moisture = a + b·fwet`, with separate coefficient pairs for the live-moss and
  dead-moss classes (all four on the CTSM namelist, §8); refinable if a better-supported
  form emerges. On a patch with no foliage, the proxy, and so dead-moss fuel moisture, is top-soil total saturation (§5).
- **Burn response mirrors grass, except for the burn-fraction cap:** each moss class
  burns per its own effective moisture. Moss cohorts take `leaf_burn_frac` from the
  live-moss class's `frac_burnt` (analogous to the existing live-grass keying in
  `EDPatchDynamicsMod`), combusting leaf + sapwood + structure, defoliating without
  individual mortality — regrowth from storage stands in for regrowth from surviving
  fragments. The `moss_fines` litter pool burns per the dead-moss class's `frac_burnt`,
  alongside the existing burnt-litter accounting.
  *(Amended 2026-12-18. Moss no longer defoliates without mortality. Under the dbh-as-height overlay, `CalculatePostFireMortality` gives a non-vascular cohort a fire mortality equal to the live-moss class's `frac_burnt` and a `fraction_crown_burned` of 1, so `fire_litter_fluxes` burns the dead plants' leaf, sapwood, structure, and reproductive carbon to the atmosphere and sends their fine-root and storage carbon (both zero under the overlay) to litter. Moss survivors lose nothing: `SurvivorLeafBurnFrac` gives a non-vascular PFT a leaf burn fraction of 0. Fire therefore lowers moss cover through plant number, and cover recovers through recruitment rather than regrowth (`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.5).)*
- **Moss does NOT inherit grass's 0.8 maximum burn fraction.** Grass is capped by a
  hardcoded `max_grass_frac = 0.8` applied to the live-grass fuel class only, on the stated
  grounds that "we can't ever kill all of the grass" — FATES gives no mechanism beyond that.
  Moss carries no such assumption, and a moss mat can burn off completely. Live moss instead gets its own cap on the CTSM namelist (§8), defaulting to
  1.0 — i.e. no cap by default, with the knob present so it can be tightened during
  tuning without a code change. Grass's cap is untouched. Because moss cohort
  `leaf_burn_frac` is keyed off the live-moss class's `frac_burnt`, the cohort-level
  combustion inherits this limit automatically.
  *(Amended 2026-12-18. Two statements above are untrue. A moss mat cannot burn off completely: after the caps, `CalculateFuelBurnt` scales every fuel class's burnt fraction by `1 − SF_val_miner_total`, so at most 0.945 of the live moss burns at the moss file's mineral fraction of 0.055. And moss cohort combustion no longer runs through `leaf_burn_frac`: under the dbh-as-height overlay the live-moss `frac_burnt`, capped and then scaled, is moss's fire mortality, so the cap and the mineral scaling bound the fraction of a moss cohort's plants that die in a burn (overlay spec §5.5).)*

## 7. CTSM–FATES interface

Five new coupler fields, each a new `bc_in` field via the standard 4-touch recipe (declare
in `FatesInterfaceTypesMod`, allocate in `allocate_bcin`, flush in `zero_bcs`, fill in
`clmfates_interfaceMod`): the per-patch canopy liquid and snow water and their two storage capacities [kg H2O m-2], from which FATES forms the thallus-wetness half of the fwet proxies (§5); and per-layer total
volumetric soil water (CTSM's `h2osoi_vol_col`, liquid plus ice), which gives the
total-water proxy its soil ingredient (`2026-10-02-moss-fwet-subdaily-design.md`). The
soil field is filled daily and sub-daily, the canopy fields sub-daily only. That design also brings in ESCOMP/CTSM#4198, which makes
`bc_in%h2o_liqvol_sl` liquid-only at both of its host fills, with a local fix that keeps
the daily fill valid on snow-buried columns. New scalar controls cross
via the existing `set_fates_ctrlparms` mechanism.

## 8. CTSM namelist

Per project convention, **all new scalar settings — switches and science constants — go
on the CTSM namelist**, not the FATES parameter file. (Reconsider individual constants
only at upstream-FATES merge time.) Standard seven-step plumbing (XML definition,
defaults, `CLMBuildNamelist.pm` logic, `clm_varctl`, `controlMod` read/broadcast,
`clmfates_interfaceMod` `set_fates_ctrlparms`, FATES-side `case` + is-set check):

- `use_fates_moss` (logical, default `.false.`) → `hlm_use_moss`. Gates the moss fuel class
  and moss physiology dispatch. Fatal errors: `use_fates_moss` true with
  no `vascular==0` PFT on the parameter file (and vice versa); `use_fates_moss` with
  `use_fates_planthydro`.

  *(Amended 2026-12-19. The list above is not exhaustive. Build-namelist also refuses `use_fates_moss` with `use_fates_inventory_init` and with two-stream radiation; FATES itself refuses moss with plant hydraulics, with inventory initialization, and under CNP, in `FatesCheckParams`, so that a host or a hand-edited `lnd_in` cannot bypass the namelist refusals; and FATES stops a run in which a non-vascular PFT's reproduction threshold is not below its recruit dbh.)*
- Moss science scalars: at minimum, the
  fuel-moisture coefficient pairs for the live-moss and dead-moss classes (`a`, `b` each;
  §6), and the live-moss maximum burn fraction (§6; default 1.0).
  Any further scalars discovered during implementation follow the same convention.
- Moss physiology settings, added under that rule during implementation (Sam, 2026-09-01):
  the wetness threshold for full photosynthetic capacity (default 0.6; §5); a logical for
  whether the same scaler also multiplies leaf maintenance respiration (default true — the
  divergence from NVP described in §5, switchable so it can be tested); and the outer floor
  `f` (default 1e-6) of the water-film CO₂ resistance `max((max(1 − fwet, c))^n, f)`.
  **The exponent `n` (12) and the dry-fraction floor `c` (0.1) are deliberately *not* on the
  namelist** — they are the interior shape of the harvested relation, not tuning knobs, and
  at `n = 12` the floor `c` cannot bind at all, because `0.1^12` is below `f`. `f` is what
  binds, from fwet ≈ 0.685 upward, not at saturation as the NVP source comment claims. `c`
  stays in the code regardless: lowering `f` below 1e-12 makes it the operative guard
  against a zero factor. This is the one place the convention above yields — exposing a
  constant that cannot act under any supported setting would be worse than keeping it in
  Fortran.
  (SAV and fuel bulk density for the two new classes are *array* entries on the existing
  `fates_litterclass` parameter-file dimension, which must grow to 8 regardless — they
  stay on the parameter file like other array parameters.)
- Moss stress turnover settings: the peak daily fraction of leaf lost to prolonged carbon stress (`fates_moss_stress_turnover_max`, default 0.005 d⁻¹) and the counts of consecutive days with NPP at or below 0 at which that loss starts, peaks, and ends (`fates_moss_stress_onset_days`, `fates_moss_stress_peak_days`, and `fates_moss_stress_end_days`, defaults 20, 60, and 130). *(Amended 2026-12-17. Added with the dbh-as-height overlay's stress turnover, Druel et al.'s Eq. 3.)*
- Moss self-shading turnover settings: the leaf area per crown area above which moss loses leaf to self-shading (`fates_moss_selfshade_lai_lim`, default 2.4 m² leaf m⁻² crown) and the coefficient on the excess in the exponent of that daily loss fraction (`fates_moss_selfshade_coef`, default 0.014 per unit LAI). *(Amended 2026-12-17. Added with the dbh-as-height overlay's self-shading turnover, Druel et al.'s Eq. 4.)*
- Moss conductance settings: the coefficients of the VPD factor in moss's assimilation-driven conductance (§5), `fates_moss_cond_vpd_a1` (default 0.85, ORCHIDEE's default, dimensionless, 0 < a₁ < 1) and `fates_moss_cond_vpd_b1` (default 0.41 kPa⁻¹, ≥ 0, the value in Druel et al.'s (2017) Table 2 and in a run configuration from that work that A. Druel shared, probably slightly later than the paper's). *(Amended 2026-12-18. Added with the dbh-as-height overlay's moss conductance.)*

## 9. Diagnostics and validation

- `FATES_NOCOMP_PATCHAREA_PF`: true per-PFT fractional cover in nocomp (prescribed;
  validates bookkeeping). `FATES_CROWNAREA_PF` etc. come free (requires
  `fates_history_dimlevel(2) >= 2`) and become the emergent-cover variables under full
  competition later.
- New history variables for debugging and evaluation, at minimum:
  - `FATES_MOSS_FWET_LIQ` and `FATES_MOSS_FWET_TOT` — the two fwet proxies (§5), plus
    their ingredients `FATES_MOSS_FWET_SOIL_LIQ`, `FATES_MOSS_FWET_SOIL_TOT`,
    `FATES_MOSS_FWET_CANOPY_LIQ` and `FATES_MOSS_FWET_CANOPY_TOT`, so proxy behavior can be decomposed. These are
    high-frequency history fields, since the proxies change every timestep
    (`2026-10-02-moss-fwet-subdaily-design.md` §3.4);
  - `FATES_MOSS_WETNESS_SCALER` — the `min(1, fwet_liq/threshold)` wetness scalar actually
    applied to photosynthetic capacity and to leaf maintenance respiration. Its long name
    must also say it is *not* applied to moss fuel moisture or the CO₂ film, which read the
    total-water proxy;
    *(Amended 2026-12-19. The CO₂ film no longer reads the total-water proxy: it reads that proxy's canopy ingredient alone (§5). Fuel moisture still reads the total-water proxy.)*
  - fuel load and fuel moisture for the live-moss and dead-moss classes
    (fuel-class-dimensioned history variables extend automatically when the dimension
    grows to 8);
  - moss height and the `moss_fines` litter pool.
  - `FATES_MOSS_DCUM_PF` (the number-weighted mean count of consecutive days with moss NPP at or below 0), `FATES_MOSS_STRESS_TURNOVER_PF` (the day's leaf loss to stress turnover), and `FATES_MOSS_LONGEVITY_TURNOVER_PF` (the day's leaf loss to leaf longevity alone), so that the stress loss can be told apart from background turnover. *(Amended 2026-12-17. Added with the dbh-as-height overlay's stress turnover.)*
  - `FATES_MOSS_SELFSHADE_TURNOVER_PF` (the day's leaf loss to self-shading turnover) and `FATES_MOSS_TREELAI_PF` (the crown-area-weighted mean leaf area per crown area that the self-shading loss read, over moss cohorts not created that day). *(Amended 2026-12-17. Added with the dbh-as-height overlay's self-shading turnover.)*
- Standard per-PFT biomass/GPP/crown-area variables come automatically.
- Validation target: observed fractional cover of two moss species at boreal sites; plus
  qualitative fuel-load and fuel-moisture behavior.
- Two moss-specific things to check rather than assume, both consequences of design
  choices made elsewhere in this spec.
  - **Moss hydraulic-failure mortality** (`FATES_MORTALITY_HYDRAULIC_SZPF`) — checked, and
    now moot. The shallow rooting profile of §3 makes moss's btran a top-soil index, which
    can carry moss over the mortality threshold, and at ALP2 it did: the term fired on 37
    of 730 days, 18 of them attributable to the profile. Every one of the 37 had a
    sub-freezing layer 1, and not one was because the surface had dried. The term is now
    switched off by parameter, so the field reads zero for moss whatever the soil does;
    §12 records what fired it and what switching it off costs.
  - **The diurnal cycle of moss GPP** — still open. The daily fwet proxy holds moss's
    wetness limitation constant through each day, so only light varies it. `2026-10-02-moss-fwet-subdaily-design.md` gives the proxies a sub-daily path;
    check the cycle once that lands.

## 10. Testing

- Existing balance checks (C/N/water/energy) remain fatal and must pass with `use_fates_moss`
  on and off.
- `use_fates_moss = .false.` must be bit-for-bit with baseline (all changes gated). One
  deliberate exception: ESCOMP/CTSM#4198, brought in by
  `2026-10-02-moss-fwet-subdaily-design.md`, changes answers for every FATES run. From
  then on, "baseline" means one generated after that change.
- `use_fates_moss = .true.` with a parameter file lacking a moss PFT must abort cleanly.
- Site-level smoke/exact-restart tests in nocomp-fixedbiogeo with a moss parameter file;
  new testmods dir + ExpectedTestFails hygiene.
  *(Amended 2026-12-16. Those tests cold-start moss from a token cover, so they exercise establishment but never a full-FATES moss canopy that covers its patch. Under the dbh-as-height overlay a negative `fates_recruit_init_density` is read as an initial mat height in cm, so the `FatesALP2MossClosedMat` testmod starts moss as a closed 4 cm mat (LAI 2.0) instead, through a case copy of the moss parameter file. The closed-mat test, `SMS_Ly2_D_Mmpi-serial.1x1_ALP2.I2000Clm60Fates.derecho_intel.clm-FatesColdNoCompFixedBioGeo--clm-FatesNvp--clm-FatesALP2MossClosedMat`, runs beside its cold-start sibling, so both establishment and a full mat are tested (overlay spec §5.4, §5.9).)*
- Unit-testable pieces (the moss fuel-moisture function) get FATES functional/unit tests
  where the harness allows.

## 11. Later extensions (explicitly out of scope now)

- fwet proxy upgrades: standing water; water-table depth (new `bc_in` fields via the
  standard 4-touch recipe). (Per-timestep refresh is no longer a later extension; see
  `2026-10-02-moss-fwet-subdaily-design.md`.)
- **Moss fuel moisture from a daily mean of the total-water proxy** (Sam, 2026-10-02).
  Every other fuel class's moisture comes from the fire-weather index, which is fed 24-hour
  running means (`tveg24`, `precip24_pa`, `relhumid24_pa`, `wind24_pa`; `UpdateFireWeather`
  in `SFMainMod`). Moss fuel moisture instead reads the total-water proxy at one instant at
  the daily fire call. Once the proxy is refreshed every timestep, a 24-hour running mean
  of it (one more running-mean patch member, restarted and fused like `tveg24`) would put
  moss on the same footing as the other classes.
- Moss temperature proxy (`t_grnd`/top-soil temperature) for gas parameters, consuming
  the per-cohort gas-parameter separation pattern.
- Full competition: revisit `nclmax`, strict-PPA demotion, `comp_excln` weighting,
  termination-floor headroom; watch `FATES_MORTALITY_CANLEVEL_*`.
- Moss effects on ground evaporation (e.g., exporting a per-patch surface resistance),
  soil insulation, albedo — the NVP-layer branch's territory.
- A height/leaf-biomass ceiling for moss that does not collide with the TRS tree test.
  Today `fates_allom_dbh_maxheight` is both the saturation diameter and the TRS
  tree/non-tree discriminator, so moss cannot be given a mat-scale ceiling without also
  being classified a non-tree, or inherit grass's classification without also inheriting
  grass's 1.2 m ceiling (§12). Upstream, splitting the tree test onto `woody` or its own
  parameter would decouple these; see the upstream-observations note in the plan.

  *(Amended 2026-12-19. The collision is gone for moss: a non-vascular PFT is now a TRS non-tree whatever its maximum dbh, because the TRS tree and non-tree tests are the predicates `is_trs_tree` and `is_trs_nontree` (`biogeochem/FatesAllometryMod.F90`), which class every non-vascular PFT as a non-tree. `fates_allom_dbh_maxheight` is still the saturation diameter, but it no longer classifies moss, so moss can be given a mat-scale ceiling without consequence for TRS.)*

## 12. Accepted fictions and limitations

- Moss "roots" in soil layer 1 and a carbon pool labeled sapwood: conserving carbon/water
  plumbing, not mechanism claims.
- One patch-level leaf boundary layer for all cohorts (moss exchange overestimated).
- The moss wetness proxy is patch-level, so under full competition a patch holding moss
  and vascular cohorts together gives moss a patch-mean wetness shared with taller
  vegetation that may be shading and drying the moss beneath it. The wetness scaler
  derived from it is still applied only to moss cohorts.
- Moss lumped with grass in fire wind-attenuation and tree/grass area accounting.
- Snow > moss height fully occludes photosynthesis (real bryophytes photosynthesize under
  thin snow).
- Interception capacity uses the standard LAI-scaled formulation, which understates
  moss's real water-holding capacity.
- Dead moss decomposes at standard leaf-fines rates (its fuel identity is separate via
  `moss_fines`, but its decomposition is not moss-specific).
- In nocomp, moss cover is prescribed, not emergent.
- **The moss parameter file cannot be run with `use_fates_moss = .false.`, nor the default
  file with it on.** Both abort at initialization, deliberately (§8). Neither weakens the
  bit-for-bit constraint, which is scoped to a standard 6-litterclass file.

  Two independent mechanisms produce that abort, and it is worth knowing which does the work:
  - **The litterclass agreement check** (§6, the runtime fuel-class count) is what actually
    stops the real files. The count is read from the size of the file's own `fates_litterclass`
    dimension, then required to be 8 when `use_fates_moss` is on and 6 when it is off — so the
    8-class moss file with moss off fails 8 ≠ 6, and the 6-class default file with moss on
    fails 6 ≠ 8. The error names the dimension and the mode it expected.
  - **The `fates_vascular` biconditional** (§3) covers the case the count cannot see: a
    file whose litterclass count agrees but whose PFT content does not — e.g. a hand-built
    8-class file with `use_fates_moss = .true.` that omits the moss column. Without it, FATES
    would run "with moss" while no moss PFT exists.

  So the biconditional does **not**, on its own, foreclose isolating a dimension change from a
  physics change: the agreement check forecloses that for any real moss parameter file
  regardless. The only file the biconditional uniquely rejects is a 15-PFT-but-6-litterclass
  one, which this project does not produce.

  Two implementation notes, both non-obvious:
  - **The agreement check cannot live in the parameter read**, where the count is established.
    CTSM reads the FATES parameter file in `CLMFatesGlobals1` but does not pass the namelist
    switches until `CLMFatesGlobals2`, so at read time `hlm_use_moss` is still the unset
    sentinel. The check therefore sits in `SpitFireCheckParams`, reached after the switches
    arrive — the same placement, for the same reason, as the §3 biconditional.
  - **No per-array size check is needed.** The parameter reader already aborts if any 1-D
    parameter's data length disagrees with its declared dimension, so reading the count *from*
    that dimension makes every `SF_val_*` allocation and whole-array fill conforming by
    construction. The mode-agreement check above is the only one this project adds.

  Historical note: before the fuel-class count became a runtime value, an 8-class file was not
  safely fatal at all. The `SF_val_*` arrays were fixed length-6 and filled by whole-array
  assignment, so an 8-entry array was a non-conforming assignment — trapping in a
  bounds-checked build and silently wrong otherwise. Making the count runtime is what converted
  that into a clean, explained error.
- **Moss height is effectively unbounded under the grass power-law height allometry.**
  Moss inherits grass's `fates_allom_dbh_maxheight` of 20 cm, and that parameter is the
  only ceiling in that mode: `d2h_2pwr` computes `h = p1*min(d,dbh_maxh)**p2`, so moss
  saturates only at 1.23 m, versus ~4.2 cm had a moss-specific 0.1 cm been kept. Moss
  recruits at 2 cm height (dbh ~0.032 cm), so nothing stops it growing well past mat-like
  dimensions if it accumulates leaf carbon; `dh2blmax_3pwr_grass` caps target leaf biomass
  at the same diameter, so that is unbounded in practice too. Read the grass power law as a
  conservation-correct but dimensionally unconstrained baseline, and watch diagnosed
  `FATES_MOSS_HEIGHT`. Deciding what moss height should be, and how to get it without
  moving the TRS tree classification, is deferred to the plan's Task 12. (An earlier version
  of this bullet named the `mat_thickness` mode of §4 as the principled fix; that mode was
  abandoned — see §4.) A second consequence: with 20 cm, moss sits above
  `min_max_dbh_for_trees` (15 cm), so if TRS is ever enabled moss would be classified a
  tree and routed through the tree-recruitment path.

  *(Amended 2026-12-16. The unbounded height no longer holds under the dbh-as-height overlay: height is dbh ÷ 100 m, so the 20 cm `dbh_maxheight` caps moss at a 0.2 m mat, and leaf carbon is tied to height through the footprint and mat carbon density rather than through `dh2blmax_3pwr_grass` (§4; `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.1). The TRS consequence still stands, because moss's maximum dbh is still 20 cm.)*

  *(Amended 2026-12-19. The TRS consequence no longer stands, and moss height can now be worked out without regard to the TRS tree classification: a non-vascular PFT is now a TRS non-tree whatever its maximum dbh, because the TRS tree and non-tree tests are the predicates `is_trs_tree` and `is_trs_nontree` (`biogeochem/FatesAllometryMod.F90`), which class every non-vascular PFT as a non-tree. If TRS is enabled, moss takes the default regeneration and reproductive-allocation branches, not the tree-recruitment path.)*
- **Moss displaces an existing HLM PFT rather than adding one.** The host's `natpft`
  dimension is bare ground plus 14 natural PFTs, and `fates_hlm_pftno` stays 14, so there
  is no free HLM index to give moss. `fates_params_moss.json` therefore hands HLM PFT 4
  (broadleaf evergreen tropical tree) to moss, leaving that FATES column orphaned. The
  file is only sensible where HLM 4 carries no real area — true at the arctic ALP2 site,
  but at a tropical site it would silently convert broadleaf evergreen tropical tree into
  moss. HLM 4 is chosen over the NVP branch's HLM 12 so that `arctic_c3_grass` keeps its
  mapping and a grass-only surface dataset stays a grass run under either parameter file.
- **Moss carries no hydraulic-failure mortality, at any dryness.**
  `fates_params_moss.json` sets moss's `fates_mort_scalar_hydrfailure` to zero (§3).
  FATES's non-hydro hydraulic-failure term is a proxy keyed to `btran`, and moss's
  `fates_leaf_agross_btran_model = 0` keeps `btran` out of moss's photosynthetic
  capacity entirely (§5), so `btran` reaches moss through soil-water extraction and this
  one mortality term and nowhere else — a vascular mechanism with no moss counterpart.
  It is not inert if left alone: it fired on 37 of the 730 days of the ALP2 run, at
  moss's grass-inherited 0.6/yr, leaving moss 5.9% smaller in density, LAI and biomass at
  day 730 than with it off. What it
  responded to there was ice, not drought: on 19 of those days CTSM's effective-porosity
  clamp handed FATES exactly zero liquid volume for a near-saturated frozen layer still
  holding 0.79-1.24 kg/m² of liquid, and on the other 18 the wilting point was reached
  with 98% or more of the layer's water already frozen. Layer-1 temperature was below
  freezing on all 37 days (-3.0 to -0.4 C), and on the 335 days the layer was drier than
  half saturation `btran` was exactly 1.0.
  **Only 18 of the 37 belong to the layer-1 rooting profile; the other 19 predate it.**
  The run from before the profile change fires on the same 19 days, every one of them in
  year 1, and on none in year 2 — year 1's column has no thawed depth on record yet, so
  the older profile was already confined to layer 1 there, and the two runs are
  bit-identical through day 436. Year 2 is the first time the older profile would have
  reached deeper water, so confining moss to layer 1 is what exposed it, and all 18 of
  the days it added are of the effective-porosity-clamp kind, falling in the final three
  weeks of the run. Not one of the wilting-point days is attributable to the profile.
  Nothing replaces it, so drying cannot kill
  moss *directly* here; it still suppresses moss through the fwet scalers on capacity and
  on the CO₂ film, and C-starvation — now moss's only mortality term, 0.0412 plants/m²
  over the two years — is the route by which sustained suppression still kills it. If
  moss should be killable by drying, that mortality has to be built on moss's own
  wetness metric rather than on `btran`, and it belongs with the wetness
  window rather than with the rooting profile. `fates_mort_hf_sm_threshold` is left at
  its inherited 1e-6 rather than also zeroed: the gate is `btran <= threshold`, which
  moss's exactly-zero `btran` still satisfies at a zero threshold, and the magnitude
  `(threshold − btran)/threshold` would then evaluate 0/0.
  *(Amended 2026-12-19. Drying no longer reaches the CO₂ film: the film reads the canopy's water alone (§5), so soil drying suppresses moss through the fwet scaler on capacity only.)*

  *(Amended 2026-12-18. `btran` no longer reaches moss through soil-water extraction and this mortality term alone. Under the dbh-as-height overlay it also multiplies moss's nonzero stomatal intercept (§5), so it sets moss conductance and transpiration. The mortality term is unaffected.)*

## 13. Harvest list from `ctsm5.4.028_nvp`

| Piece | Location (NVP branch) | Use |
|---|---|---|
| Moss PFT parameter column | `fates_params_default_moss.json` | §3, adapted (roots, repro, mortality) |
| `fates_vascular` per-PFT flag | parameter files (unread there) | §3, wired up as moss identifier |
| `NVP_allom` leaf-C ↔ LAI/thickness | `FatesAllometryMod` | **Not harvested** — mat thickness abandoned (§4) |
| `vcmax × min(1, fwet/0.6)` | `FatesPlantRespPhotosynthMod` | §5 |
| Boundary-layer-only Ci, `(1−fwet)^12` | `LeafBiophysicsMod` (`nvp_model=3`) | §5, behind per-PFT dispatch |
| Per-cohort gas-params separation | FATES `33640d372` | §11 (temperature proxy, later) |
| Wet/dry albedo interpolation | `FatesRadiationDriveMod` | later, if moss albedo wanted |

Not harvested: everything keyed to the vertical moss layer (`jbot_sno`, layer-0 energy/
hydrology, snow reindexing, SNICAR coupling) — ~3300 of the branch's ~4100 CTSM lines.
