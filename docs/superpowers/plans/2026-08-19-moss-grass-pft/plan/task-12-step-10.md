#### Step 10: finish range validation of the moss namelist scalars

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

  **The overlay plan's reals are out of scope here (2026-12-14).** Step 4's plan, the overlay plan (`docs/superpowers/plans/2026-12-14-moss-dbh-as-height-overlay/`), adds more moss namelist reals: Druel's Eq. 3 and Eq. 4 parameters and the conductance term's a₁ and b₁. Each is range-checked in the task that adds it, so this step covers only the seven above.
