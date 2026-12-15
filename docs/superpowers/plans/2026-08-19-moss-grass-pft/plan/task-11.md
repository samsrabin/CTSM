### Task 11: Mat-thickness height allometry — abandoned

**Dropped (Sam, 2026-09-02).** The mat-thickness allometry was implemented in full —
a `mat_thickness` `h_allom` mode with its exact closed-form `h2d_allom` inverse, the
`fates_moss_height_allom` and `fates_moss_bulk_density` namelist settings with their
`hlm_*` counterparts, and a new pFUnit suite — and then removed from both repositories.
The section is kept because the decision, not the code, is what a later reader needs.

**Why (Sam, 2026-09-02).** The NVP branch's moss mat thickness exists only to support
treating the moss mat as a distinct CTSM layer between snow and soil. This branch
deliberately does not do that, and that simplification is the entire point of the branch
(spec §2 non-goals). So a concept of mat thickness is not needed at all. **Moss keeps the
grass height allometry it already has** — `fates_allom_hmode = 3`, `d2h1 = 0.1812`,
`d2h2 = 0.6384`, inherited from `arctic_c3_grass`.

Four findings, all checked against source. The first three support the decision; the
fourth is what implementing the mode actually taught, and is where anyone revisiting mat
thickness should start.

- **The NVP branch does not give moss a special height either.** Its moss PFT also uses
  `fates_allom_hmode = 3` with `d2h1 = 0.1812`, `d2h2 = 0.6384` — the plain grass power
  law, identical to what this branch's moss column already carries. NVP holds thickness in
  a **separate** cohort field, `nvp_dz`, computed one-way in `NVP_allom`
  (`biogeochem/FatesAllometryMod.F90` on branch `sci.1.91.1_api.43.1.0_nvp` in
  `src/fates`) from the cohort's *actual* leaf carbon rather than from a diameter
  allometry, and consumed in moss photosynthesis, in `bc_out%nvp_dz_pa` for the host, and
  as a history variable. Nothing in NVP inverts thickness back to a diameter, so NVP has
  no circularity to solve by construction — and neither did we, once thickness stopped
  being a height.
- **Specific leaf area does not enter a mat-thickness relation.** It cancels out of
  `leaf dry mass / crown area / bulk density`; in `NVP_allom` the leaf-carbon → LAI step
  multiplies by SLA and the LAI → thickness step divides by it. Spec §4 said SLA entered
  the relation; it has been corrected. The planned mode would also have taken its mass
  from the allometric *target* `blmax(d)` rather than from actual leaf carbon, which is
  not what NVP does.
- **`ForceDBH` never calls `h2d_allom`,** so "the new mode must be invertible so
  `ForceDBH` works" — spec §4's stated constraint on the mode — was not a real constraint.
  `h2d_allom`'s callers are `PRTParamsFATESMod` (init from `hgt_min`), `EDPhysiologyMod`
  (recruitment, cold start, FATES-SP prescribed `htop`), `FatesInventoryInitMod` and
  `EDInitMod` (cold start). `ForceDBH` pushes diameter toward actual leaf carbon one-way,
  converging on the trimmed target `bleaf = blmax*canopy_trim*elongf_leaf`.
- **Mat thickness has a closed form. It needs no iteration, and the implementation
  approach this task originally specified was wrong twice over.** That approach was an
  `h2d_allom` inverse by bisection with a monotonicity check, over a forward expression
  `h = blmax(d)*c2b / (c_area_nom(d)*rho)`. The forward half was not even evaluable as
  written: under moss's `allom_lmode = 5` the routine `blmax_allom` calls `h_allom`
  itself, so `h_allom → blmax_allom → h_allom` recurses — and only the inverse had been
  flagged as needing iteration. Substituting the `lmode = 5` leaf allometry
  `blmax = p1*duse**p2 * h**p3 / c2b` (`dh2blmax_3pwr_grass`) and the `carea_2pwr` crown
  area `c_area = d2ca_max*duse**(p2+ediff)` dissolves both at once: `c2b` and `duse**p2`
  cancel, and height separates into a plain power law
  `h = mat_a * min(d,dbh_maxh)**mat_b`, with
  `mat_a = (p1/(d2ca_max*rho))**(1/(1-p3))` and `mat_b = -ediff/(1-p3)`. That inverts
  exactly and differentiates analytically in both directions — no bisection, no convergence
  guard, and monotonicity is settled by inspection rather than checked: at moss's
  `ediff = -0.487` and `p3 = 0.3417`, `mat_b = 0.740 > 0`, so `h` rises with `d` over the
  whole range. Note what the closed form also shows: mat thickness in this construction is
  just another power law in diameter, differing from the grass height allometry only in its
  coefficients.

**What survives.**
- [x] **`fates_recruit_seed_dbh_repro_threshold` restored** — the last deferred moss
  parameter (see Task 5 Step 4(C)). The key is deleted from `DEFERRED_PFT_OVERRIDES` in
  `tools/make_moss_params.py`, which is now empty, and `fates_params_moss.json` is
  regenerated. Sam confirms `0.001` is intentional; the reasoning is in Task 2 Step 1 and
  spec §3. This was assigned to Task 11 on the argument that a moss-scale dbh threshold
  only means something once moss dimensions are settled; those dimensions are now Task 12
  Step 4, so revisit `0.001` there if they move.
- [x] **`FATES_MOSS_HEIGHT`** — a new history variable, the crown-area weighted mean
  height over moss cohorts, registered per the Task 6 pattern, plus its
  `hist_fincl1 += 'FATES_MOSS_HEIGHT'` line in
  `cime_config/testdefs/testmods_dirs/clm/FatesNvp/user_nl_clm`. It is the instrument for
  Task 12 Step 4.

**What was removed** from both repositories: the `mat_thickness` `h_allom` mode and its
closed-form `h2d_allom` inverse; the `fates_moss_height_allom` and `fates_moss_bulk_density`
namelist settings and their `hlm_moss_height_allom` / `hlm_moss_bulk_density` counterparts;
and the pFUnit suite written for the new mode. Task 1's Interfaces list still names all
four namelist/`hlm_` symbols as products of that task — see the note at its Status.

**Deferred to Task 12.** Two things this task would plausibly have addressed are now
science questions rather than allometry code: moss height parametrization (Step 4) and
the inherited `fates_allom_d2bl1` under-leafing (also Step 4).
