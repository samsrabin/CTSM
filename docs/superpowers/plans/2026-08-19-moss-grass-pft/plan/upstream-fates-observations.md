## Upstream FATES observations (report when this work goes upstream)

Not defects in our work; things noticed while implementing that upstream may want to know.

- **The Tree Recruitment Scheme's tree test misclassifies 8 of 14 default PFTs.** Every TRS
  gate (`PRTAllometricCarbonMod.F90:1069`, `PRTAllometricCNPMod.F90:1500/2354/2490`,
  `EDPhysiologyMod.F90:2175/2278/2290/2404/2657`) discriminates trees with
  `allom_dbh_maxheight > min_max_dbh_for_trees` (15 cm) rather than with `woody`, even though
  `prt_params%woody(` is used 54 times elsewhere in FATES and appears nowhere in either
  PARTEH allocation module. Against `woody` that proxy is wrong in both directions: the five
  shrubs are `woody = 1` but `dbh_maxheight` 1.9–3.0, so they are excluded; the three grasses
  are `woody = 0` but `dbh_maxheight` 20–30, so they are included. Only the six trees are
  classified correctly. Excluding shrubs may well be deliberate — a 2 cm-max-dbh shrub may
  not suit a tree recruitment scheme regardless of woodiness — but including grasses looks
  accidental, since a grass's `dbh` is a fiction derived from leaf carbon and nobody reading
  "grass reaches max height at 20 cm dbh" would infer "this makes grass a tree". Latent in
  practice: `fates_regeneration_model` defaults to `default`, and every gate is conjoined
  with a regeneration-model test, so nothing fires unless TRS is explicitly enabled.
- **`npft` is computed before the non-master early return in `FatesCheckParams`.**
  `EDPftvarcon.F90:977` does `npft = size(EDPftvarcon_inst%freezetol,1)` two lines above the
  `if(.not.is_master) return` at `:979`. With `use_fates = .false.` CTSM still calls
  `SetFatesGlobalElements2` (`clmfates_interfaceMod.F90:705-708`), so that `size()` is
  evaluated on an unallocated allocatable — undefined behaviour. Pre-existing and harmless
  today only because every use of `npft` sits below the return. Anyone moving code above that
  return, upstream or here, will trip it.
- **`fates_allom_dbh_maxheight` carries two unrelated jobs.** It is the diameter at which
  height and max-leaf-biomass saturate (entering `d2h_*` and `d2blmax_*` purely as
  `min(d, dbh_maxh)`), and it is separately the TRS tree test above. A PFT cannot tune its
  height/leaf-biomass ceiling without also moving itself across that classification, or vice
  versa. Splitting the tree test onto its own parameter (or onto `woody`) would decouple them.
  This bit us concretely: moss wants a mat-scale ceiling — a moss-specific 0.1 cm caps height
  at ~4.2 cm — but we inherit grass's 20 cm to stay aligned and to avoid asserting a TRS
  classification, which leaves moss height saturating only at 1.23 m under the grass power law.
  Accepted as a limitation in spec §12, with the intended fix in §11.
- **The two `*_NoTrunks` fallback branches include trunks.** `AverageBulkDensity_NoTrunks`
  and `AverageSAV_NoTrunks` (`fire/FatesFuelMod.F90:349,381`) exclude the trunk class in
  their normal branch, exactly as their names promise, but their near-zero-loading fallback
  is `sum(x(1:num_fuel_classes))/num_fuel_classes` — an unweighted mean over *every* class
  including trunks, whose `fates_fire_FBD` is 999.0. Latent today because the branch only
  fires on patches with essentially no fuel, where nothing downstream burns. Relevant to us
  because the value moves when the class count grows: see Task 4 Step 3b.
- **`fates_maxElementsPerPatch` does not account for the fuel-class count.**
  `main/FatesInterfaceMod.F90:945` takes a `max()` over the cohort and CWD-by-soil-layer
  terms but omits both `num_fuel_classes` and `numpft`, even though the patch-level restart
  variable `fates_litter_moisture_pa_nfsc` packs `num_fuel_classes` values into that utility
  dimension (`main/FatesRestartInterfaceMod.F90:2828-2832,3872-3876`). It fits only because
  `ncwd*hlm_maxlevsoil` dominates. True at 6 and still true at 8, so this is a documentation
  gap rather than a bug — but the assumption is unstated and would break silently.
- **The soil-water boundary condition disagrees with itself between its two host fills.**
  `bc_in%h2o_liqvol_sl` declares itself "Liquid volume in soil layer (m3/m3)"
  (`main/FatesInterfaceTypesMod.F90:572`), and CTSM's `wrap_btran` fills it from
  `h2osoi_liqvol_col` — liquid only — as it has since that routine was introduced (CTSM
  `85b9d5b83`, clm4_5_12_r192, Aug 2016). Nine months later `dynamics_driv` gained a *second*
  fill of the same field from `h2osoi_vol_col`, which is total water, liquid plus ice (CTSM
  `2c68a254f`, clm4_5_16_r238, May 2017). Neither commit mentions the other, no comment marks
  the difference, and the tech note never states the field's phase — though it does describe
  btran as handling the ice fraction separately via effective porosity over total porosity,
  which is only coherent if the water term is liquid. So the phase FATES sees depends on which
  host routine wrote last: total water during the daily dynamics call, liquid-only during the
  sub-daily canopy flux steps. Two of the three daily-path consumers are protected by accident,
  because `check_layer_water` (`biogeophys/EDBtranMod.F90:42-57`) tests `tempk` independently of
  the water value, so `get_active_suction_layers` and the `smp_memory` accumulation
  (`biogeochem/EDPhysiologyMod.F90:1228`) drop frozen layers either way. The unguarded consumer
  is `liqvol_memory` (`biogeochem/EDPhysiologyMod.F90:1223`), a raw root-weighted mean feeding
  drought-deciduous phenology. It is latent only because all 14 default PFTs set
  `fates_phen_drought_threshold` negative (-152957.4), selecting the matric-potential branch at
  `:1250-1253`; a PFT switching to a positive volumetric threshold would silently compare
  ice+liquid against a liquid-water threshold. What is *not* latent is the diagnostic:
  `FATES_MEANLIQVOL_DROUGHTPHEN_PF`, long name "PFT-level mean liquid water volume for drought
  phenolgy", reports total water today. The fix is a choice between making the daily fill use
  liquid volumetric water (an answer change for any PFT on the volumetric threshold, and for
  that history variable) and documenting the field as total-at-daily/liquid-at-sub-daily, which
  is hard to defend for a field named `liqvol`. Noticed because Task 8's moss wetness proxy
  reads this field in the daily path: total water is the behaviour that task wants — a frozen
  top layer means frozen moss, which damps fire — but that is a coincidence of where the proxy
  is computed, not a contract the field offers. **Resolved on the CTSM side by
  ESCOMP/CTSM#4198** (issue #4197), which makes the daily fill liquid-only too. It is brought
  onto this branch by Task A of `docs/superpowers/plans/2026-10-02-moss-fwet-subdaily.md`,
  where the moss proxy gets its total water from a separate total-water field instead.
  That task also fixes a defect in the PR: its daily fill reads `h2osoi_liqvol_col`, which
  is NaN or stale on columns with no snow-free vegetated patch.

- **`fnrt_prof_mode = 2` ignores soil layer thickness, unlike modes 1 and 3.**
  `exponential_1p_root_profile` (`FatesAllometryMod.F90`) weights each layer by
  `exp(-a * midpoint)` with no `dz` factor, where the Jackson-beta and two-parameter
  exponential profiles both integrate across the layer. One consequence is structural: on an
  N-layer column, layer 1's share under mode 2 cannot fall below 1/N for any `a`, so the mode
  cannot express a deep profile on a coarse column and its shape depends on the vertical
  discretization in a way the other two modes' does not. Noticed while writing unit tests for
  the profile modes, where a lower bound on layer 1 that looked meaningful turned out to sit
  exactly on that floor and could not be reddened.

- **A zero-deep active soil column silently becomes a top-layer-only root profile, for every
  PFT.** `set_root_fraction` (`FatesAllometryMod.F90`) clamps `nlevroot = min(max_nlevroot,
  nlevroot)` with no floor, so `max_rooting_depth_index_col = 0` gives a zero-size profile
  slice: the mode routines' loops run zero times, their normalization is a zero-size array
  assignment that performs no division, and the closing residual correction then adds the
  whole 1.0 to `maxloc` of an all-zero array — layer 1. Nothing errors and nothing is
  documented. The input is not exotic: CTSM supplies
  `min(nlevsoil, altmax_lastyear_indx_col(c))` with no `max(...,1)`
  (`clmfates_interfaceMod.F90:1270`, where CTSM's own other consumer of the same field does
  clamp, `SoilBiogeochemVerticalProfileMod.F90:145`), and `altmax_lastyear_indx_col` is 0
  from `InitCold` and updated once a year from a value just reset to 0 — so **every
  cold-start run has all PFTs drawing water from soil layer 1 alone for its entire first
  model year**, and so does any column whose prior-year thaw index is 0. FATES clamps this
  same field with `max(...,1)` at two other consumers, which suggests 0 is understood to be
  expected input and the profile call sites were simply missed. Noticed because a new
  top-layer profile mode guarded the zero-size case with an `endrun` and turned the silent
  behaviour into an abort. Flooring `nlevroot` at 1 is bit-for-bit identical for the three
  existing modes, verified against the built library.

- **CTSM-side: a fully-frozen soil layer hands FATES zero liquid water even when it holds
  liquid, so "no extractable water" and "no water at all" are indistinguishable across the
  interface.** `calc_effective_soilporosity` forms
  `eff_por = watsat - min(watsat, h2osoi_ice/(denice*dz))` with no floor, and
  `calc_volumetric_h2oliq` then caps `vol_liq = min(eff_porosity, h2osoi_liq/(dz*denh2o))`
  (`SoilMoistStressMod.F90:108-111, 212`), so once a layer's ice reaches `watsat*denice*dz`
  the volume crossing `bc_in%h2o_liqvol_sl` is exactly zero however much liquid the layer
  actually holds — while `h2osoi_liq` itself never falls below `watmin` = 0.01 kg/m²
  (`clm_varcon.F90:81`). Measured at ALP2 over 730 days: on 19 days the top layer held
  0.79-1.24 kg/m² of liquid, was handed across as zero, and FATES's non-hydro
  hydraulic-failure mortality fired at its full per-PFT rate on a layer at essentially full
  saturation. Whether this is a defect or correct bookkeeping is a judgement — ice is less
  dense than water, so a layer can hold more ice volume than its unfrozen porosity, and
  clamping is one defensible response — but the consequence for a PFT rooted in the top layer
  alone is a mortality mechanism firing on frozen-saturated soil. Noticed because moss's
  profile was moved into layer 1, which made the top layer the only layer its btran sees.

- **Every area index FATES reports is floored at 0.1, so no FATES vegetated patch is ever snow-buried in the host's eyes.** `calc_areaindex` (`biogeochem/EDCanopyStructureMod.F90`) ends with `ai = max(ai_min, ai)`, `ai_min = 0.1`, under a TODO calling it a testing artifact kept for bit-for-bit results. It feeds `bc_out` `elai_pa`, `esai_pa`, `tlai_pa` and `tsai_pa`, so exposed leaf plus stem area is at least 0.2 on every non-bareground patch. FATES sets `frac_veg_nosno_alb` whenever that sum is positive, so a fully snow-covered patch stays in the photosynthesis filter and keeps intercepting rain and snow onto a canopy that isn't there. A patch with no cohorts reports area too. NGEET/fates#261 ("LAI sent to host has a forced minimum", open since 2017) tracks removal. FATES PR 733 removed the floor in 2021, and PR 739 restored it after six-month CTSM debug tests hit a floating-point exception in photosynthesis (ESCOMP/CTSM#1324); the mechanism was never identified. A 2023 retry, reported on #261, hit a floating-point exception in `ed_sunshadefracs` and a NaN mass-balance abort. NGEET/fates#749 ("ELAI is above 0 even if the plant is totally covered by snow") reports the snow symptom. Noticed because the moss wetness proxies need to know when moss is buried: `docs/superpowers/plans/2026-10-23-moss-canopy-storage-fraction.md` works around the floor with an unfloored integral rather than removing it (Sam, 2026-10-23).
