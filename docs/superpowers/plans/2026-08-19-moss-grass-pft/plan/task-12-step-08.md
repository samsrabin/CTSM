#### Step 8: check that moss actually visits its productive wetness window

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

  **Ordering is load-bearing: this runs after Steps 4–7 (Sam, 2026-10-28).** Everything that can be settled from the literature is settled before anything is tuned against model output. Step 4 moves the moss GPP this step plots: height decides how deep snow buries moss, and leaf allometry sets its LAI. Tune the window first and it is tuned against a canopy that step then changes. Step 4 is now the overlay plan (`docs/superpowers/plans/2026-12-14-moss-dbh-as-height-overlay/`), and this step waits for all of it, its parameterization task included (2026-12-14): besides height and LAI, that plan lowers moss GPP per gram of leaf by about 3.2 times through Druel's SLA, raises moss leaf respiration, and gives moss real transpiration through Druel's conductance, and its parameterization task then revisits the respiration and conductance parameters. Steps 6 and 7 are fire-only, so their place ahead of this step follows from the principle rather than from a dependency.
