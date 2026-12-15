### Task 13: Final integration, science sanity, and test-suite consolidation

Steps 0–3 were Task 12 Steps 0–3, and Step 4 was Task 12 Step 12 (Sam, 2026-11-10).

**Files:**
- Modify: `cime_config/testdefs/testlist_clm.xml` (fill any gaps; the full `fates_nvp`
  category)
- Modify: `cime_config/testdefs/ExpectedTestFails.xml` (only if genuinely needed)
- **Delete: `cime_config/testdefs/testmods_dirs/clm/FatesMossParams/`** (Sam, 2026-08-24).
  It is identical to `FatesNvp` apart from comments and exists only as the transitional
  Task 4 case; repoint its two testlist entries at `FatesNvp` or drop them if `FatesNvp`
  coverage subsumes them.
- **Delete: `make_moss_pft4_fsurdat.py`** at the CTSM repo root (Sam, 2026-08-24) — a
  project-local helper that must not go upstream. The fsurdats it generated live in
  `$INPUTDATA` and are unaffected.
- **Delete: `verify_moss_history.py`** at the CTSM repo root (Sam, 2026-09-07) — same
  reason. It checks a moss run's history against the verify steps of Tasks 6–10b and 12
  and of Step 3 below, so it is useful for as long as this branch is being developed and
  has no place upstream. Anything it establishes that should outlive the branch has to
  be written down before it goes.
- **Delete: `diagnostics/moss-overlay-identity/`** (Sam, 2026-12-14) — the standalone script that checks the overlay's leaf–height–crown-area identity on a moss run's history, written by Task 12 Step 4's plan (`docs/superpowers/plans/2026-12-14-moss-dbh-as-height-overlay/`). Same reason as `verify_moss_history.py`.

**Interfaces:**
- Consumes: everything.
- Produces: the complete spec §10 test matrix, green.

- [ ] **Step 0 (orchestrator):** Review accumulated test coverage from Tasks 0, 5–12, the overlay plan of Task 12 Step 4 included,
  against spec §10; list gaps. Ask Sam: any additional history variables or tests
  wanted before calling the implementation complete?
- [ ] **Step 1: consolidate the suite.** Ensure the `fates_nvp` category contains the
  ALP2 baselines (Task 0), the moss SMS + ERS tests (Task 5), and the closed-mat start test added by Task 12 Step 4's overlay plan; run the full category on
  the target machine — all PASS with fatal conservation checks.
- [ ] **Step 2: b4b-off final sweep.** Re-run the Task 0 baseline compare and (if the
  machine has an aux_clm baseline) a broader no-moss FATES test against baseline —
  bit-for-bit. Against baselines generated after the ESCOMP/CTSM#4198 cherry-pick
  (`2026-10-02-moss-fwet-subdaily.md` Task A): the Task 0 baselines predate a deliberate
  answer change and will not match.
- [ ] **Step 3: science sanity.** In the moss run's history: moss GPP > 0 and responds
  to `FATES_MOSS_FWET` (after `2026-10-02-moss-fwet-subdaily.md`: to
  `FATES_MOSS_FWET_LIQ` through capacity and `FATES_MOSS_FWET_TOT` through the CO₂ film)
  — but see Task 12 Step 8 before judging that response, because it is
  **humped, not monotonic**, and a negative correlation above `fwet ~ 0.35` is the
  expected result rather than a failure; `FATES_LIVEMOSS_FUEL` and `FATES_MOSS_FINES` nonzero and
  seasonal; fire behavior responds to moss moisture (compare two short runs with
  perturbed `fates_moss_fuel_moisture_*` coefficients); `FATES_NOCOMP_PATCHAREA_PF` reports
  the prescribed moss cover. Also check moss mortality: Task 10 Step 0 found that moss's
  surface-concentrated rooting profile makes its `btran_ft` a top-soil index, so moss
  crosses `hf_sm_threshold` and takes hydraulic-failure mortality
  (`EDMortalityFunctionsMod.F90:193`) whenever the top layer dries. Watch
  `FATES_MORTALITY_HYDRAULIC_PF` for the moss PFT and judge whether the rate is credible.

  Two checks handed here from Tasks 8 and 9, whose verify steps were skipped in the 2026-09-01 outage and never recorded once a machine was back (Sam, 2026-12-14): (a) **the moss wetness proxies track rain** (from Task 8 Step 4). `FATES_MOSS_FWET_CANOPY_LIQ` and `FATES_MOSS_FWET_CANOPY_TOT` spike with precipitation and decay; `FATES_MOSS_FWET_SOIL_LIQ` and `FATES_MOSS_FWET_SOIL_TOT` vary smoothly; and `FATES_MOSS_FWET_LIQ` and `FATES_MOSS_FWET_TOT` are each at least both of their own ingredients. Runs before Task 12 Step 3g could not show this, because the capped wetted fraction then used as the canopy ingredient never set the proxy (`verify_moss_history.py` warns of this); check whether the canopy ingredient now sets it on some days, and if it never does, report that rather than passing the check. (b) **moss fuel moisture follows the total proxy** (from Task 9 Step 4). `FATES_FUEL_MOISTURE_FC` for classes 7–8 tracks `FATES_MOSS_FWET_TOT` linearly, scaled by 1/MEF, since that variable reports effective moisture rather than the raw map, while classes 1–6 keep tracking the Nesterov index.

  **Established 2026-09-07, from the first suite run to carry the moss diagnostics**
  (`fates_nvp` at CTSM `e3f12fa18`; checked with `verify_moss_history.py`). Read this
  before spending time on the questions above, because it changes several of them:

  - **Moss goes extinct, and it is removed rather than starved out.** In the 2-year
    nocomp run, moss `FATES_LEAFC_PF` peaks on day 1 and falls on all 400 day-to-day
    steps it exists for — zero rises — at a median of 3.9e-11 kg m-2 per day. But it
    does not decay to zero: on day 401 it still holds **44.2% of its peak biomass**,
    and on day 402 (2001-02-07) it is exactly 0, a single step 324x the median, with
    `FATES_NCOHORTS` stepping 2 to 1 the same day. That is a discontinuous cohort
    removal at a substantial standing biomass, not the arrival of a decay tail, and it
    is the sharpest clue in this finding. **Nothing recruits it back**: the moss patch
    keeps its prescribed 0.5 area with no plants in it for the remaining year.
    Identical under intel and gnu, so there is no compiler dependence to chase.
  - **It never grew at all.** `FATES_MOSS_HEIGHT` is exactly 0.02 m — the recruit
    height — on every day moss exists, and `FATES_LAI_PF/FATES_CROWNAREA_PF` never
    exceeds 0.0065, which Task 12 Step 4 derives as the value at *recruit* size. Moss crown
    area peaks at 1.2e-4 m2 m-2, 0.024% of the patch it owns. Grass in the same run
    grows 6.8x over the same period, so this is moss-specific rather than the site or
    the forcing.
  - **Nothing on the tape records the death.** `FATES_MORTALITY_TERMINATION_PF` is
    identically zero for every PFT on every day, day 402 included, and the hydraulic
    mortality that does fire (19 days) is nowhere near it. Whatever removes the cohort
    is not reaching a mortality diagnostic.
  - **No fire occurred.** `FATES_BURNFRAC` is zero on every day, so every burn-side
    diagnostic in this run is structurally zero and says nothing about the moss burn
    path. The perturbed-coefficient comparison this step asks for has nothing to
    measure until moss fuel can carry fire; patch-level live-moss effective moisture
    is at or above extinction on 100% of days.
  - **The GPP-versus-`FATES_MOSS_FWET` shape is seasonal, not the wetness hump Task 12 Step 8
    describes.** Moss GPP is nonzero only on days 190-360, which is when the soil is
    driest, so the apparent peak in the lowest `fwet` decile is confounded by season.
    The productive window *is* visited (46.7% of days) and yields nothing, because
    there is almost no moss present to photosynthesize.

  Diagnosing the extinction is **Task 12 Step 3e**, and it gates Task 12 Steps 4 and 8.
- [ ] **Step 4: sweep for plan-document references, then reviews, then commit** (including any ExpectedTestFails hygiene, with
  each entry justified). Plan and design documents are not merged (`AGENTS.md`, "General rules"; Sam, 2026-12-15), so first find every code comment, docstring, test description, namelist description, README, and other file outside `docs/` that cites a plan task, a spec section, a design line, or a file under `docs/superpowers/` or `docs/brainstorming/`, in CTSM and in `src/fates`, and rewrite each to stand on its own. Known case: `src/fates/tools/make_moss_params.py:336-337` cites "Task 10", "Task 10b", and "Task 11".
