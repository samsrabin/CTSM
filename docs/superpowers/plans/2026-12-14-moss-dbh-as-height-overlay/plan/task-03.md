### Task 3: Switch moss to the overlay

The answer-changing task. Moss's parameters become the overlay's, so dbh is mat height in centimetres and leaf, height, and crown area are one quantity; the pools other than leaf and reproduction become zero; moss recruits start at full trim; and a deficit day takes its carbon from leaf instead of from the storage moss no longer has. A startup check pins the parameter settings the moss code relies on.

1. **The deficit draw cannot land later than the parameters.** With zero storage and no draw from leaf, phase 1 sends each deficit to storage (`PRTAllometricCarbonMod.F90:591-596`) and drives it negative.
2. **The recruit trim is read in two routines, not one.** In `recruitment`, the `bleaf`, `bfineroot`, `bsap_allom`, and `bstore_allom` calls at `EDPhysiologyMod.F90:2609-2617` and the `create_cohort` call at `:2796` read `init_recruit_trim`; so do the same four allometry calls in `NewRecruitTotalStoichiometry` at `parteh/PRTParamsFATESMod.F90:1359-1365`, which `UpdateRecruitStoich` (`EDPhysiologyMod.F90:3412`) calls.

**Files (FATES):**
- Modify: `tools/make_moss_params.py`; regenerate `parameter_files/fates_params_moss.json`
- Modify: `biogeochem/FatesAllometryMod.F90` (new public `dbh_from_bleaf`)
- Modify: `parteh/PRTAllometricCarbonMod.F90` (moss deficit draw in phase 1)
- Modify: `biogeochem/EDPhysiologyMod.F90`, `parteh/PRTParamsFATESMod.F90` (recruit trim)
- Modify: `main/EDPftvarcon.F90` (moss configuration check)
- Test: `testing/tests/unit/moss_overlay_test/test_MossDbhFromLeaf.pf`, `test_MossDeficitDraw.pf`

**Files (CTSM, orchestrator):** `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md` §3, §4, §12.

**Interfaces:**
- Consumes: Task 2's guards.
- Produces: `subroutine dbh_from_bleaf(bl, ipft, crowndamage, canopy_trim, elongf_leaf, d)` in `FatesAllometryMod` (`real(r8), intent(in) :: bl, canopy_trim, elongf_leaf`; `integer(i4), intent(in) :: ipft, crowndamage`; `real(r8), intent(out) :: d`), the exact inverse of `bleaf` under leaf mode 2, which Task 5 reuses. A function `recruit_canopy_trim(ipft)` returning 1 for a non-vascular PFT and `init_recruit_trim` otherwise. The overlay's moss parameter column.
