#### Step 3f: put moss's rooting profile in the top soil layer, and switch off moss's hydraulic-failure mortality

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

