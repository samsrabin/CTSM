### Task 3: Switch moss to the overlay

The answer-changing task. Moss's parameters become the overlay's, so dbh is mat height in centimetres and leaf, height, and crown area are one quantity; the pools other than leaf and reproduction become zero; moss recruits start at full trim; and a deficit day takes its carbon from leaf instead of from the storage moss no longer has. A startup check pins the parameter settings the moss code relies on.

1. **The deficit draw cannot land later than the parameters.** With zero storage and no draw from leaf, phase 1 sends each deficit to storage (in block IV of phase 1 of `DailyPRTAllometricCarbon`, `if( carbon_balance < 0.0_r8 ) then` ... `store_c_flux           = carbon_balance`) and drives it negative.
2. **The recruit trim is read in two routines, not one.** In `EDPhysiologyMod`'s `recruitment`, the `bleaf`, `bfineroot`, `bsap_allom`, and `bstore_allom` calls under `! calculate live pools` and the `call create_cohort(...)`, in its arguments `init_recruit_trim, 0.0_r8,`, read `init_recruit_trim`; so do the same four allometry calls in `NewRecruitTotalStoichiometry` (file `parteh/PRTParamsFATESMod.F90`), starting at `call bleaf(dbh,ft,not_damaged,init_recruit_trim, 1.0_r8, c_leaf)`, which `subroutine UpdateRecruitStoich(csite)` in `EDPhysiologyMod.F90` calls.

**Files (FATES):**
- Modify: `tools/make_moss_params.py`; regenerate `parameter_files/fates_params_moss.json`
- Modify: `biogeochem/FatesAllometryMod.F90` (new public `dbh_from_bleaf`)
- Modify: `parteh/PRTAllometricCarbonMod.F90` (moss deficit draw in phase 1)
- Modify: `biogeochem/EDPhysiologyMod.F90`, `parteh/PRTParamsFATESMod.F90` (recruit trim)
- Modify: `main/EDPftvarcon.F90` (moss configuration check)
- Modify: `main/FatesConstantsMod.F90` (new public `moss_leaf_floor`)
- Test: `testing/tests/unit/moss_overlay_test/test_MossDbhFromLeaf.pf`, `test_MossDeficitDraw.pf`, `test_MossRecruitTrim.pf`

**Files (CTSM, orchestrator):** `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md` §3 (including the `store_c` termination-floor clause, which stops applying to moss once its storage cushion is 0), §4, §12.

**Interfaces:**
- Consumes: Task 2's guards.
- Produces: `subroutine dbh_from_bleaf(bl, ipft, crowndamage, canopy_trim, elongf_leaf, d)` in `FatesAllometryMod` (`real(r8), intent(in) :: bl, canopy_trim, elongf_leaf`; `integer(i4), intent(in) :: ipft, crowndamage`; `real(r8), intent(out) :: d`), the exact inverse of `bleaf` under leaf mode 2, which Task 5 reuses. A function `recruit_canopy_trim(ipft)` returning 1 for a non-vascular PFT and `init_recruit_trim` otherwise. A public constant `moss_leaf_floor` of 1e-11 kgC (spec §5.2) in `FatesConstantsMod`, which Task 6 reuses. The overlay's moss parameter column.
