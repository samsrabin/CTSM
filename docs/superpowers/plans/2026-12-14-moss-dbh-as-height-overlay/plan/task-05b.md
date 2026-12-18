### Task 5b: Refuse moss parameter files that break the height and crown geometry

Mostly mechanical work that extends Task 3's startup check in `FatesCheckParams` (`main/EDPftvarcon.F90`, the loop over non-vascular PFTs that refuses any leaf mode but 2): for each non-vascular PFT the run also stops unless `fates_allom_hmode` is 3 with `fates_allom_d2h1` 0.01 and `fates_allom_d2h2` 1, so that height in metres is dbh ÷ 100; unless `fates_allom_d2bl2 + fates_allom_blca_expnt_diff` is 0, the crown-area exponent; and unless `fates_allom_d2ca_coefficient_min` equals `_max`, so that crown area is a fixed footprint per plant whatever the site's spread (Sam, 2026-12-17). These are the settings that make a moss cohort's height and crown area the mat height and footprint its leaf carbon implies, and today nothing names a file that breaks them: the generator checks only `d2bl1 ÷ c2b`, the unit suites pin only the committed file's height settings, as test preconditions, and write their own crown-area values in memory, and the identity script, which would show only an unexplained mismatch, is deleted before merge. The moss file as committed passes, so no answer changes.

1. **`fates_allom_hmode` is inherited, not set.** `make_moss_params.py` writes the other four values as fixed inputs but takes `hmode` from the `arctic_c3_grass` column it copies, so an upstream change to that column in `fates_params_default.json` would reach the moss file at regeneration; this check is what would stop it.

**Files:**
- Modify (FATES): `main/EDPftvarcon.F90` (`FatesCheckParams`, the non-vascular loop and the comment above it)
- Test (FATES): `testing/tests/unit/moss_overlay_test/test_MossStartupCheck.pf`

**Interfaces:**
- Consumes: Task 3's startup check.
- Produces: no interface a later task calls. Task 14's regenerated moss file must pass it.
