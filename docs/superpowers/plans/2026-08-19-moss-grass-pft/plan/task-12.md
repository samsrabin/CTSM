### Task 12: Moss science — diagnosis, parametrization and tuning

- [ ] **Step 3a: give moss photosynthesis a sub-daily wetness signal (carried forward from
  Task 10, 2026-09-01) — SUPERSEDED (Sam, 2026-10-02)** by
  `docs/superpowers/specs/2026-10-02-moss-fwet-subdaily-design.md` and its plan
  `docs/superpowers/plans/2026-10-02-moss-fwet-subdaily.md`. That design splits the
  proxy into liquid (capacity, respiration) and total (CO₂ film, fuel moisture), refreshes
  both sub-daily, and brings in ESCOMP/CTSM#4198. It answers the consumer question
  below: fuel moisture stays a daily read. The original text follows for the record.
  As shipped by Task 10, moss GPP is **constant across the diurnal
  cycle**, which is a science defect to fix, not a limitation to accept. The cause is that
  `currentPatch%fwet_moss` is diagnosed once a day: Task 8 confined `UpdateMossFwet` to the
  daily dynamics sequence because `wrap_btran` overwrites `bc_in%h2o_liqvol_sl(1)` with
  liquid-only water during the sub-daily canopy flux steps, so calling it from there would
  silently change the proxy's meaning (`FatesPatchMod.F90:890-897`). Photosynthesis runs
  sub-daily and reads the stale daily value, so an afternoon rain event does not reach moss
  until the next day, and both the vcmax scaler and the respiration scaler inherit the same
  flatness. The fix has to make the top-soil water available sub-daily *without* changing
  what the proxy means — most likely a separate `bc_in` field carrying total (liquid+ice)
  top-layer water at canopy-flux frequency, so `UpdateMossFwet` can be called sub-daily and
  the fire path can keep using the daily value it was designed around. Confirm with Sam
  which of the two consumers (photosynthesis, fire) should move to sub-daily before
  implementing — fuel moisture may well want to stay daily.
- [x] **Step 3e: diagnose why moss goes extinct — COMPLETE (2026-09-08).** Task 13 Step 3 established that
  the moss cohort declines monotonically from cold start and is gone by day 402 with no
  recruitment behind it. Find out why, and fix it. This is the central science question
  the branch now faces: a moss PFT that cannot hold the patch it is given does not have a
  fuel-loading or fuel-moisture problem yet.

  **Ordering is load-bearing: this runs before Steps 4 and 8.** Each of those tunes
  a parameter against diagnosed moss — the wetness window against moss GPP, height against
  `FATES_MOSS_HEIGHT`, leaf allometry against moss LAI. Run them first and every number
  they read comes from a single recruit-size cohort that is starving, or from days when no
  moss exists at all, so they would be tuned against an artifact and the tuning would have
  to be redone once establishment works. Step 3a (the sub-daily wetness signal) is
  independent and may run in either order.

  A standalone handoff brief for this step, with the tape numbers, the code citations, the
  per-PFT diagnostics to add and how to build a case that restarts just before the cull,
  is at `docs/superpowers/briefs/2026-09-08-moss-extinction-diagnosis.md`.

  Places to look, most diagnostic first:
  - **What actually removes the cohort — narrowed to carbon-starvation termination
    (2026-09-08).** `FATES_MORTALITY_TERMINATION_PF` reading zero on day 402 is not
    evidence that no termination happened: `FATES_MORTALITY_TERMINATION_SZPF`, which
    the `_PF` variant sums, is accumulated from `i_term_mort_type_canlev` upward
    (`FatesHistoryInterfaceMod.F90:4374-4377`) and so excludes
    `i_term_mort_type_cstarv = 1` (`FatesConstantsMod.F90:379-381`), as its own long
    name says. The two types it does cover are exactly zero, and
    `FATES_MORTALITY_CFLUX_CANOPY` spikes on day 402 by the whole cohort's carbon,
    from a path only `terminate_cohort` writes
    (`EDCohortDynamicsMod.F90:468`). So the cohort went through `terminate_cohorts`
    level 2 on one of the two absolute per-plant carbon thresholds at
    `EDCohortDynamicsMod.F90:367-375`. Confirm which — `FATES_MORTALITY_CSTARV_CFLUX_PF`
    minus `FATES_MORT_CSTARV_CONT_CFLUX_PF` isolates the event per PFT — and hold open
    that a 1e-10 kg threshold chosen for trees may simply be too large for a moss
    individual, which would make the fix size-relative rather than about growth.
  - **Recruitment.** Nothing replaces the cohort after day 402, which is the more
    diagnostic half of the finding — a starving cohort that is continuously replaced looks
    very different from one that is not replaced at all. Spec §3's reproduction fix (drop
    the dbh reproduction threshold to ~0 so moss sits on the mature branch and collects
    `seed_alloc_mature`) is the thing to confirm is actually firing: check
    `FATES_SEED_BANK_PF`, `FATES_SEEDS_IN_PF` and `FATES_RECRUITMENT_PF` for the moss PFT.
    If the seed bank is empty, the fix did not take; if it is full and nothing germinates,
    the germination or establishment gate is the problem.
  - **Carbon balance.** Whether moss is net-negative from day 1, and if so which term
    dominates — the leaf maintenance respiration that Task 10 chose to scale by the
    wetness scaler (spec §5, a deliberate divergence from the NVP branch) is a candidate,
    as is growth respiration against near-zero GPP.

  Diagnosing this was out of scope for the session that found it (Sam, 2026-09-07), not
  out of scope for the plan.

  **OUTCOME (2026-09-08). Route confirmed, cause found, fixed.** The cohort was removed by
  termination-by-C-starvation through the `store_c < 1e-10_r8` disjunct at
  `EDCohortDynamicsMod.F90:368`. A new per-PFT diagnostic settles it:
  `FATES_MORTALITY_CSTARV_PF` spikes to 49.89 m-2 yr-1 on day 402 — the whole cohort in one
  step — while `FATES_MORTALITY_TERMINATION_PF` stays zero, as its "excluding
  C-starvation" long name requires.

  **The "1e-10 kg is too large for a moss individual" hypothesis is dead, not merely
  unproven.** Moss per-plant live biomass at the cull was ~1.7e-7 kgC, 1700x the threshold,
  and its recruit live biomass is 2500x it. More decisively,
  `PRTAllometricCarbonMod.F90:564-596` drives `store_c` to *exactly* 0.0 in one step once
  it can no longer fund the prioritized replacement of turnover, so any strictly positive
  threshold — absolute or size-relative — fires on the same day. A size-relative criterion
  would not have saved this cohort.

  **The cause was maintenance respiration on fictitious fine roots.** For a non-woody PFT
  `resp_m_tstep = froot_mr + rdark` (`FatesPlantRespPhotosynthMod.F90:1129-1132`), and
  `rdark` is largely cancelled by GPP on days with exposed leaf, so `froot_mr` — charged
  every day of the year — was essentially the whole daily deficit. **Fix:**
  `fates_allom_l2fr = 0` for the moss column (FATES `522ec26b5`, outer `b3298d1e8`), which
  removes the fine-root turnover-replacement demand along with the respiration. Moss now
  survives 730 days with no cull, and its NPP is *exactly* zero on all 402 zero-GPP days:
  with no fine roots and `fates_woody = 0` there is no maintenance respiration left to pay
  while leaves are unexposed. The winter bleed did not shrink, it vanished. Spec §3 amended
  2026-09-08; the availability of `l2fr = 0` was verified first, and the water pathway is
  untouched because the root profile is built from the profile mode and stomatal
  conductance, never from root biomass.

  **Residual, and Sam's call.** Moss no longer dies but is still in slow decline: crown
  area falls from 0.024% to 0.018% of its 0.5 patch over two years, storage ends at 36% of
  its day-1 value, and chronic mild C-starvation mortality on 599 of 730 days erodes 25% of
  plant density. Moss also produces no seed at all — its best day yields ~5e-10 kgC/plant
  against the `calloc_abs_error = 1e-9` gate on reproductive allocation
  (`PRTAllometricCarbonMod.F90:718`), short by roughly a factor of two. **Sam, 2026-09-08:
  "no longer culled" in a two-year run is this step's deliverable and is met; the residual
  decline goes to Step 8**, whose CO2-film / wetness-window question is what still pins
  moss GPP. Spec §3's `dbh_repro_threshold = 0.001` override is correct but not yet
  observable — recorded and left, not chased.

  **Three facts in the 2026-09-08 handoff brief are wrong, and are corrected here.** Site
  `FATES_NPP` is not negative every day — it is positive on 182 of 730; what is negative
  every day is `FATES_NEP`, driven by heterotrophic respiration integrating to 236x total
  GPP, i.e. cold-start soil rather than vegetation. `FATES_SEED_BANK` is not identically
  zero — it is zero for 610 days, then grass seeds and recruits nine cohorts, which
  reconciles with grass collecting `seed_alloc_mature` only above its 3 cm
  `dbh_repro_threshold`. And `FATES_NCOHORTS` does not stay at 1 after the cull; it reaches
  9. Relatedly, grass is **not** a healthy control on this tape: it is 100-200x short of a
  closed alpine sward on annual GPP, peak LAI and peak leaf carbon, and is still
  establishing at day 730.

  **The two nocomp patches are hydrologically coupled.** A moss-column-only parameter
  change moved grass from day 61 onward through the shared CTSM soil column — moss
  quantities move on day 1, no grass quantity until day 61, and `FATES_MOSS_FWET_SOIL` and
  site conductance move first. Moss changes are not b4b-isolable for grass in this
  configuration, so a grass difference is not by itself evidence of a leak.

- [x] **Step 3f: put moss's rooting profile in the top soil layer, and switch off moss's
  hydraulic-failure mortality (Sam, 2026-09-08) — COMPLETE (2026-09-22).** Rooting
  profile: FATES `5c94a9052`, CTSM `a8ff4a378`. Mortality: FATES `0e7727c86`, CTSM
  `3f275604b`. Two things, in that order because the
  second exists to make the first safe: get moss's soil-water uptake genuinely into layer 1
  — exactly 1.0 there and 0.0 below — and stop moss being killed by hydraulic-failure
  mortality when that layer dries.

  Spec §3 says moss's uptake is already concentrated at the surface. It is not: moss
  carries `fates_allom_fnrt_prof_mode = 3` with `fates_allom_fnrt_prof_a` raised from
  grass's 11.0 to 30.0, but `fates_allom_fnrt_prof_b` left at the grass value of 2.0. That
  mode sums two exponentials half and half, so the `b` limb keeps half the profile at a
  0.5 m e-folding depth: only 24.5% of moss uptake sits in the top 2 cm, and below 0.5 m
  moss and grass are numerically indistinguishable. Raising `a` alone cannot fix it.

  The mortality half is needed because moss is evergreen and so never qualifies for FATES's
  existing deciduous-dormant exemption. Concentrating uptake in a 2 cm layer does **not**
  risk a water-balance failure — an earlier version of this step claimed it did, and the
  brief records why that was wrong — but it does make every warm dry spell a 0.6/yr
  mortality event, which is enough to undo Step 3e. **Sam, 2026-09-08: this is done by
  zeroing moss's `fates_mort_scalar_hydrfailure`, not by building a dormancy state.** For
  moss, btran feeds only soil-water extraction and `hmort` — `fates_leaf_agross_btran_model
  = 0` keeps it out of moss capacity entirely — so the non-hydro hydraulic-failure proxy is
  a vascular mechanism with no moss counterpart, and once uptake is in layer 1 a dormancy
  flag triggered on "layer 1 desiccated while thawed" would be true on exactly the days
  `hmort` fires. There is no `fates_moss_dormancy` namelist variable, no new Fortran state
  and no restart field. A genuine quiescent state would have to key on `fwet_moss`, which is
  Step 8's knob; the sub-plan records why.

  **Ordering is load-bearing: this runs before Step 8, for the same reason Step 3e did.**
  Step 8 tunes the wetness window against the distribution of `FATES_MOSS_FWET`, and this step
  changes which soil layer moss draws from and therefore that distribution. Run Step 8 first
  and its tuning is against a wetness signal this step then moves.

  This step has its own implementation plan, two tasks with a review gate between them, at
  `docs/superpowers/plans/2026-09-08-moss-top-layer-roots.md`. The handoff brief it grew
  from — code citations, the trap that makes the obvious steep-exponential approach
  silently useless, the case to run and what the run can and cannot establish — is at
  `docs/superpowers/briefs/2026-09-08-moss-top-layer-roots-and-dormancy.md`; its dormancy
  section is superseded by the sub-plan, which also cuts two of its claims as false.

  **What the mortality half bought, measured on the ALP2 730-day cold start.** Same case,
  same executable, same namelist, the parameter file the only difference; the hmort-on
  tapes are preserved at
  `/glade/derecho/scratch/samrabin/mosstoplayer_run_hmort_on_20260922/` and the comparison
  is `diagnostics/2026-09-08-moss-top-layer-roots/compare_pft_timeseries.py`. Moss
  `FATES_MORTALITY_HYDRAULIC_PF` is now exactly zero on all 730 days, against 37 nonzero
  days and 0.0105 plants/m² removed with it on. Moss ends the run 6.3% larger on every
  measure — `FATES_NPLANT_PF` 0.1536 against 0.1445, `FATES_LAI_PF` and `FATES_VEGC_PF`
  the same 6.3% — with two-year GPP up 3.1%. C-starvation mortality takes back about an
  eighth of what hydraulic failure gave up (0.0412 against 0.0400 plants/m²), so total
  moss mortality falls 16% rather than 19%. **The decline is not stopped, only shallower:**
  moss density is still falling monotonically at day 730, ending 23% below day 1 rather
  than 28%, and LAI and biomass still lose about 62% over the two years. That residual is
  Step 8's, as Step 3e already assigned it. Grass moves as the shared soil column implies
  and no further: its own hydraulic mortality fires on the same two days at the same rate
  to within 1e-8, its density differs by at most 1e-5 relative, and it ends 0.009% lower
  in biomass. The run completed cleanly with all balance checks fatal;
  `FATES_CBALANCE_ERROR` peaks at 2.7e-20 kg/s (2.2e-20 with hmort on) and
  `FATES_PRIMARY_PATCHFUSION_ERR` is identically zero in both.

- [x] **Step 3g: make the moss proxies' canopy ingredient the filled fraction of canopy storage (Sam, 2026-10-23).** The canopy ingredient is CTSM's wetted fraction, `(liqcan/liqcanmx)^(2/3)`, capped at `maximum_leaf_wetted_fraction` = 0.05. The cap binds once the store is about 1% full, so interception never moves the proxies. Raising the cap would change canopy evaporation for every PFT. Instead, CTSM passes FATES canopy liquid and snow and their storage capacities, and FATES forms `liqcan/liqcanmx` for the liquid proxy and `max(liqcan/liqcanmx, snocan/snocanmx)` for the total, with a snow-buried patch reading 0 and 1 respectively. `fwet` is left alone.

  **Ordering is load-bearing: this runs before Step 8**, for the reason Step 3f did. Step 8 tunes the wetness window against the proxies' distribution, and this step lets the canopy ingredient win `max(soil, canopy)` for the first time. Run Step 8 first and its tuning is against a distribution this step then moves. Step 8's note that the clean area-fraction rescaling holds "throughout this run, CTSM capping the canopy wetted fraction at 0.05" stops holding once this lands.

  This step has its own implementation plan, three tasks with a review gate between each, at `docs/superpowers/plans/2026-10-23-moss-canopy-storage-fraction.md`.

- [x] **Step 3h: decide what wets `moss_fines` litter on a patch with no moss foliage (Sam, 2026-10-23).** Runs immediately after Step 3g. On a patch with no foliage at all, such as the moss patch after the extinction Step 3e diagnosed, the moss total proxy's canopy ingredient has nothing real to read. The host's interception store there sits on the phantom canopy that FATES's 0.1 area-index floor creates (see the upstream-observations entry on `ai_min`). Decision (Sam, 2026-10-26): keep the canopy ingredient at 0 there, so both proxies, and the litter's fuel moisture, follow top-soil saturation and the litter is wetted only through the soil. Explicit dead-moss water content is out of scope. Answers do not change: the step pins the existing branch with unit tests, shown to bite by committed-and-reverted mutations, and documents it in code comments and spec §5 and §6. Because nothing moves, its position relative to Step 8 is conventional, not load-bearing.

  This step has its own implementation plan at `docs/superpowers/plans/2026-10-26-moss-litter-only-wetness.md`.

- [ ] **Step 4 (formerly 3c and 3d): settle moss allometry as one fit (carried forward from Task 11, 2026-09-02; the height and leaf-biomass steps merged, Sam, 2026-11-10).** Apart from its fine-root profile mode, `fates_allom_l2fr = 0` and its 2 cm recruit height, moss carries every `arctic_c3_grass` allometry parameter, and none has had moss-specific thought. The parameters are linked, so they are settled together. FATES grows carbon, not height: dbh advances as the carbon pools reach their allometric targets, so the height moss reaches for a given amount of carbon depends on what every target costs per unit dbh, not on the height curve alone. The groups, at their shipped moss values:
  - **Height:** `fates_allom_hmode = 3`, `h = d2h1*min(d,dbh_maxh)**d2h2` with `d2h1 = 0.1812`, `d2h2 = 0.6384`. The 2 cm recruit height fixes the recruit dbh (~0.032 cm) through this curve's inverse, so the curve also sets how much carbon a moss recruit is.
  - **Leaf:** `dh2blmax_3pwr_grass`, `blmax = d2bl1*min(d,dbh_maxh)**d2bl2 * h**d2bl3 / c2b` with `d2bl1 = 0.0004`, `d2bl2 = 1.7092`, `d2bl3 = 0.3417`, `c2b = 2`. Height enters through `d2bl3`, so the height and leaf allometries cannot be fitted apart.
  - **Crown:** `carea_2pwr`, with both spread coefficients 0.0408 and `blca_expnt_diff = -0.487`. Crown depth is `h2cd1*h` (`allom_dmode = 1`, `h2cd1 = 1.0`), so the moss crown runs from the ground to its top, which sets how a deepening snowpack buries it.
  - **Stem:** the grass forms `allom_amode = 5` (`agb1`–`agb3`, with `agb_frac` splitting above- from belowground) and `allom_smode = 2`, under which sapwood is that stem biomass. Moss sapwood is an allocation sink (spec §3).

  **What the shipped values give.** Moss reaches **LAI 0.0065 at recruit size and 0.61 at maximum size** — cohort leaf area per unit crown area, i.e. `treelai`. Both figures are robust: every input is a shipped parameter of `fates_params_moss.json`, and the two crown spread coefficients are equal, so site spread does not enter. For scale, the ALP2 moss surface datasets prescribe LAI 2.0 in SP mode. On the nocomp moss ALP2 run `tests_1026-100746de`, `FATES_MOSS_HEIGHT` is 0.02 m on every day and `treelai` is 0.0029–0.0065: moss has never grown past recruit size, so its diagnosed height and leaf area cannot test the fit until Step 8 makes it grow. Report them alongside the result anyway; Task 11 added `FATES_MOSS_HEIGHT` for this.

  **The height cap does not enter the fit.** The grass value `fates_allom_dbh_maxheight = 20` cm reaches height, the leaf target and crown area only through `min(d, dbh_maxh)` (`biogeochem/FatesAllometryMod.F90`), so below 20 cm dbh, a moss height of 1.23 m, its value has no effect. Its only other uses are the TRS tree test, each gated on `hlm_regeneration_model`. It was inherited deliberately because it doubles as that test (spec §3, §11; see the upstream-observations note).

  Work in this order:
  (a) **NVP's moss allometry.** The NVP branch's moss column carries the identical `d2bl1 = 0.0004`. Find out whether NVP ever needed moss leaf area to be right — its moss LAI feeds `NVP_allom` and hence its mat thickness — or inherited the grass value as we did, and likewise for any other allometry parameter its moss column shares with grass. That decides how much weight NVP's values carry.
  (b) **Observed targets.** From the literature, for the mosses these sites represent: mat height, moss carbon or dry mass per m² of moss cover, LAI or VAI, and whether moss sits beneath the vascular canopy. Record each source. **If the literature yields no defensible targets, stop and report to Sam.** Do not fit to placeholders: whether to search further, keep the grass values or proceed some other way is Sam's call.
  (c) **The joint fit.** Choose the moss allometry parameters so that a moss cohort at the observed carbon per m² has the observed height and leaf area, and record the reasoning for each parameter that moves. A parameter with no evidence keeps its grass value, and the step says so. If moss dimensions move, revisit `fates_recruit_seed_dbh_repro_threshold = 0.001` (Task 11).
  (d) **The clumping index.** Task 10b Step 2 hands this step the question of whether the clumping index of 10.0 plus an SLA-derived multi-layer VAI asserts the mat's optical thickness twice (Sam, 2026-11-10). FATES leaf layers are 1.0 VAI wide, so at LAI 0.61 moss occupies a single leaf layer and the clumping index has nothing to redistribute; raise moss LAI past 1.0 and the concave-light-response penalty Task 10b describes switches on. Settle it once (c) has fixed moss LAI.
- **Step 5: merged into Step 4 (Sam, 2026-11-10).**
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
- [ ] **Step 7: find, in the literature, the wetness at which a moss mat stops carrying fire (Sam, 2026-10-28; split out of Step 9(a)).** Step 9 sets the slope of the moss fuel-moisture map so that moss reaches SPITFIRE's moisture of extinction at this wetness, so this one number decides when moss burns. It sits at fwet ~ 0.354 today only because the slope was set to 0.7 for simplicity.

  Look for measured moisture limits on moss burning, such as ignition or sustained-combustion thresholds for moss mats. Keep flaming and smouldering limits apart: SPITFIRE's Rothermel spread models flaming surface fire. Sources usually report gravimetric moisture (water mass per dry mass), while `fwet_moss` is a saturation fraction, so converting needs the same mosses' water-holding capacity; record its source too. If the sources give live and dead moss different limits, record both, since that is evidence for Step 9(b).

  **If the literature yields no defensible number, stop and report to Sam.** Do not fall back to tuning the threshold in Step 9: whether to tune it, keep a placeholder or search further is Sam's call.
- [ ] **Step 8 (formerly 3b): check that moss actually visits its productive wetness window (carried
  forward from Task 10, 2026-09-01; Sam confirmed the deferral 2026-09-01 — leave the
  Task 10 defaults alone and revisit here).** Task 10's code review established that the
  two wetness responses do not overlap at the shipped defaults. The water film caps **net**
  assimilation at `A_max = (ca - cp)*gb*co2_film_factor/(h2o_co2_bl_diffuse_ratio*can_press)`,
  which falls below leaf maintenance respiration at `fwet ~ 0.39-0.50`, while full capacity
  needs `fwet >= fates_moss_vcmax_fwet_thresh = 0.6`. So the `min(1, fwet/0.6)` plateau is
  never reached in a state with meaningful net uptake, and the response is humped with its
  productive window near `fwet ~ 0.3-0.4`.

  **Those `fwet` figures are indicative only.** They come from assumed values for boundary
  layer resistance (30-100 s/m), leaf maintenance respiration, canopy CO2 and the
  compensation point, none of which has a source — the assumed `rb` range in particular was
  never cited. They also depend on the shipped defaults for
  `fates_moss_vcmax_fwet_thresh` and `fates_moss_co2_film_min`. What is robust without any
  of those assumptions is the shape: the film cap collapses with wetness far faster than
  the capacity scaler climbs, so the plateau is unreachable and the response is humped.
  Take the actual window from the plotted output below, not from these numbers.

  **One of those estimates has since been replaced by a measurement (Step 3f,
  2026-09-08).** On the days moss's btran is exactly zero, the moss *patch's* top-layer
  saturation (total layer-1 water over porosity, ice included by design) measures
  **0.75-1.00**, not the 0.2-0.3 previously estimated from the wilting point. Zero btran at
  this site never means dry soil; it means frozen soil, and moss is at full capacity on
  those days rather than a third of it. The drought route to zero btran is never entered
  here at all: on all 335 days when the patch's layer was drier than half saturation, btran
  was exactly 1.0, and the driest it ever got was 0.399. Tune against that distribution,
  not against the wilting-point estimate.

  **But the history fields are not those patch numbers.** Every `FATES_MOSS_FWET*` variable
  — including the `FATES_MOSS_FWET` this step plots — is an area-weighted mean over all
  patches, and bareground, where the proxy is never diagnosed and stays 0, dilutes it
  (`FatesHistoryInterfaceMod.F90`, at the `hlm_use_moss` block in the patch loop). The soil
  ingredient is a soil-column quantity, identical on every vegetated patch, so the field is
  exactly the vegetated area fraction times the patch value; at this site that factor is
  0.8, and `FATES_MOSS_FWET_SOIL` reads **0.6005-0.8000** on the zero-btran days, bottoms
  out at **0.3194**, and is below 0.5 on **393** days. Divide by the factor before comparing
  the field against anything expressed as patch saturation, such as the 0.6 full-capacity
  threshold or the 0.3-0.4 window above: undivided, the field sits inside that window on 335
  days of the run, while the patch value it stands for is inside it on one. Read the factor
  off `FATES_NOCOMP_PATCHAREA_PF` on the same tape (sum over the PFTs present) rather than
  assuming 0.8 — the prescribed cover fractions are a property of the testmod's `fsurdat`
  and are not portable to another surface dataset. The canopy ingredient is a per-patch
  quantity, so for `FATES_MOSS_FWET` and `FATES_MOSS_WETNESS_SCALER` the clean rescaling
  holds only while the soil ingredient dominates — which it does throughout this run, CTSM
  capping the canopy wetted fraction at 0.05.

  That shape is intended physiology, not a bug — moss photosynthesis does peak at
  intermediate water content. The open question is whether **this** `fwet_moss` ever visits
  the window. Because the cap binds net rather than gross assimilation, wet moss does not
  drain carbon; it stalls, with `agross -> lmr` and net leaf uptake near zero. But Task 8
  defines `fwet_moss = max(top-layer saturation, fwet_veg)`, and in wet arctic soil that may
  sit high nearly all the time, which would park moss permanently in the suppressed limb —
  contributing nothing to NPP year-round while stem and root respiration and growth costs
  continue. That is slow starvation, not a fast conservation failure, so it will show up as
  moss that never accumulates biomass rather than as a crashing test.

  Do this: from the moss ALP2 run, plot moss `FATES_GPP_PF` against `FATES_MOSS_FWET`, and
  plot the distribution of `FATES_MOSS_FWET` itself. Confirm a productive window is actually
  visited. If it is not, the choice is between lowering `fates_moss_vcmax_fwet_thresh`
  toward ~0.3, raising `fates_moss_co2_film_min` by two or three orders of magnitude, and
  reopening the Task 8 question of whether `max(top-layer saturation, fwet_veg)` is the
  right quantity to feed a relation calibrated against thallus water content — the NVP
  branch feeds the same two relations a host-supplied `fwet_nvp` describing thallus water
  status, which is not the same variable. Decide against the plotted distribution, not in
  the abstract. Pairs with Step 3a, now superseded by
  `2026-10-02-moss-fwet-subdaily.md`, which runs first: it changes the distribution this
  step measures, and it splits the single proxy above into two. Capacity reads
  `FATES_MOSS_FWET_LIQ` and the film reads `FATES_MOSS_FWET_TOT`, so the window is set by
  two variables that diverge on frozen days, not one. In particular, Step 3f's frozen-day
  saturation of 0.75-1.00 is a total-water figure. Under the liquid proxy those days read
  near-dry.

  **Ordering is load-bearing: this runs after Steps 4–7 (Sam, 2026-10-28).** Everything that can be settled from the literature is settled before anything is tuned against model output. Step 4 moves the moss GPP this step plots: height decides how deep snow buries moss, and leaf allometry sets its LAI. Tune the window first and it is tuned against a canopy that step then changes. Steps 6 and 7 are fire-only, so their place ahead of this step follows from the principle rather than from a dependency.
- [ ] **Step 9 (formerly 4): tune the four moss fuel-moisture coefficients (carried forward from
  Task 9, 2026-09-01).** All four have been placeholders since Task 1 Step 0 and none has a
  source. They now sit at intercept 0, slope 0.7 for **both** classes, chosen for simplicity
  after the original live intercept of 0.3 turned out to exceed the moss moisture of
  extinction and make live moss structurally unburnable. Two things to settle:
  (a) **the extinction threshold.** With this map moss stops carrying fire at
  fwet ~ 0.354, since extinction sits at `MEF/slope` = 0.2475/0.7. Set the slope from the extinction
  wetness Step 7 found, with the MEF that follows from Step 6's SAV; there is no evidence
  behind 0.7.
  (b) **whether live and dead moss should differ at all.** They are currently identical, so
  the two namelist pairs are redundant at default. If dead moss should be the drier of the
  two — the conventional ordering for dead versus live fuel — that argues for a lower dead
  slope. If the living mat is the sun- and wind-exposed surface while dead fines sit beneath
  it, the reverse may hold for moss specifically. Decide and record the reasoning.
  The perturbed-coefficient comparison Task 13 Step 3 describes is the instrument for (b) and the check on (a).

  **Ordering is load-bearing: this runs after Steps 4–8 (Sam, 2026-10-28)**, for the reason Step 8 gives. Step 7 supplies the wetness (a) solves for. Step 6 settles SAV, which sets the MEF in (a)'s `MEF/slope`, and the fuel-bed density, which sets the packing ratio and so the rate of spread the perturbed-coefficient comparison measures. Steps 4 and 8 set how much moss there is to burn, and Step 8 may change the wetness proxy these coefficients map from. Tune first and the coefficients are fitted to a fuel bed those steps then change.
- [ ] **Step 10 (formerly 5): finish range validation of the moss namelist scalars (carried forward from
  Task 9, 2026-09-01; rescoped 2026-09-02).** There are **seven** moss reals: the five from
  Tasks 1/9 (the four fuel-moisture coefficients and `fates_moss_max_burn_frac`) plus the
  two added by Task 10 (`fates_moss_vcmax_fwet_thresh`, `fates_moss_co2_film_min`).
  (`fates_moss_bulk_density` was a sixth from Task 1 until Task 11 removed it with the
  mat-thickness allometry; `fates_moss_scale_resp_by_fwet` is a logical and needs no range.)

  **Three of the seven are already checked**, in `src/main/controlMod.F90` inside the
  `if (use_fates_moss)` block: `fates_moss_max_burn_frac` (0–1),
  `fates_moss_vcmax_fwet_thresh` (>0 and ≤1) and `fates_moss_co2_film_min` (>0 and ≤1),
  each with its rationale stated at the check. Task 9's framing of this step is therefore
  **out of date**: it said a negative `fates_moss_max_burn_frac` would surface as the
  generic "unexpected fire fractions" abort in `EDPatchDynamicsMod` and that a
  `fates_moss_vcmax_fwet_thresh` of 0 would divide by zero. Both now abort with a namelist
  error first.

  What is actually left:
  - **The four fuel-moisture coefficients are unchecked, deliberately.** The form is
    `moisture = max(0, intercept + slope*fwet)`, so a negative intercept is a legitimate
    way to express "dry until a wetness threshold" rather than an error. Revisit after
    Step 9 picks real values: if the tuned form fixes a sign for either coefficient, say so
    and check it; if not, the deliberate absence stands and this step closes on that.
  - **Nothing is expressed in `bld/namelist_files/namelist_definition_ctsm.xml`,** and
    before proposing `valid_values` there, note that it is an enumerated list and that
    **no** `type="real"` entry in that file uses it (91 real entries, none). Real ranges
    are conventionally enforced in `controlMod` or `CLMBuildNamelist.pm`. What the XML can
    do is state the bounds in each `<entry>`'s description text, which the three checked
    scalars do not — a documentation gap rather than a validation one.

  (The other Task 9 gap, the untested burn-fraction cap, was closed on 2026-09-01 — see
  Task 9's Step 0 findings.)
- [ ] **Step 11 (formerly 6): make moss moisture visible in the fuel functional test (carried forward
  from Task 9, 2026-09-01).** The test cannot currently show it. `FatesTestFuel.F90` passes
  `fuel_moisture(time, fuel_model)` to `WriteFireData`, and that is
  `average_moisture_notrunks` — the loading-weighted mean over every non-trunk class — so
  the two moss classes appear only as a constant buried inside an average, and a moss
  moisture regression would have to shift that average enough to be noticed in a plot.
  Three small pieces:
  (a) add a `(time, litter_class, fuel_model)` per-class moisture array in `FatesTestFuel.F90`
  and register it in `WriteFireData` (`testing/tests/functional/fire/shr/FatesTestFireMod.F90`)
  — all three dimensions already exist in the output file and are used by `fuel_loading`
  and `frac_loading`, so no new dimension is needed;
  (b) add a per-class moisture plot to `testing/tests/functional/fire/fuel/fuel_test.py`,
  reusing the 8-class litter-class names and colors already in `plot_barchart`;
  (c) replace the driver's fixed `test_fwet_moss = 0.5_r8` with a value that varies over the
  365-day run, or the moss lines are flat by construction and show nothing.
  Worth doing because it is the only way the functional suite displays what Task 9 added:
  one figure showing flat moss lines against the classes tracking the Nesterov index.
