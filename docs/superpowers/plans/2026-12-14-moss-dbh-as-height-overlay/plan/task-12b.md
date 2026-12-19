### Task 12b: Size-senescence mortality and above-ground woody biomass skip non-vascular PFTs

Two small non-vascular skips at sites that read a moss cohort's dbh, its mat height under the overlay, as a stem or basal diameter, and are harmless for moss today only through a parameter value (guard spec `docs/superpowers/specs/2026-12-18-moss-dbh-site-guards-design.md`, §2 rows S1 and S7). Each skip returns exactly today's moss value, so it acts only if a parameter file someday gives moss a value it does not have now. In `mortality_rates` (`biogeochem/EDMortalityFunctionsMod.F90:127-133`), `smort = 0` for a non-vascular PFT, ahead of the test on `fates_mort_ip_size_senescence`, which is unset for every PFT in both parameter files. In `bagw_allom` (`biogeochem/FatesAllometryMod.F90:392-460`), `bagw = 0`, and `dbagwdd = 0` when present, for a non-vascular PFT, ahead of the `allom_amode` select: moss's amode 5 calls `dh2bagw_3pwr_grass`, which reads mat height as a grass basal diameter and gives exactly +0 only because moss's `fates_allom_agb1` is 0, which nothing checks. `bagw_allom` feeds `bbgw_allom`, `bsap_allom`, and `bdead_allom`, so the skip protects those too. Line citations are to FATES `5cfdf3e67`, as in the guard spec.

1. **No system test reaches the vascular side of S1.** `fates_mort_ip_size_senescence` is unset for every PFT in both parameter files, so vascular size-senescence mortality is never computed in any test; Step 1's vascular mirror is the only evidence that it is unchanged.

**Files (FATES):** `biogeochem/EDMortalityFunctionsMod.F90` (`mortality_rates`); `biogeochem/FatesAllometryMod.F90` (`bagw_allom`); `testing/tests/unit/moss_overlay_test/test_MossDbhSkips.pf`, its entry in that directory's `CMakeLists.txt`, and `MossOverlayFixtureMod.F90` (Step 1).

**Files (CTSM):** the `src/fates` pointer and `fxtag`; any spec text Step 0 finds this sub-task makes untrue (orchestrator, Step 4).

**Interfaces:**
- Produces: nothing new; no signature changes.
- Consumes: nothing from Tasks 12a or 12c.
