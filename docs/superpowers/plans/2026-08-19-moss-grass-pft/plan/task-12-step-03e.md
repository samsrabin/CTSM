#### Step 3e: diagnose why moss goes extinct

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

