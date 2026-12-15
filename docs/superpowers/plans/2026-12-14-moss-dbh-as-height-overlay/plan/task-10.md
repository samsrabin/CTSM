### Task 10: Druel's conductance for moss water loss

Moss gets real stomatal-equivalent conductance, so it transpires (spec, "Stomatal conductance and water loss", B1 and B2). Two parts. The intercept, `fates_leaf_stomatal_intercept` = 83,000 µmol H₂O m⁻² s⁻¹ (Druel's g₀), is a parameter-file change, multiplied by btran as today (`LeafBiophysicsMod.F90:2226`). The second is a diagnostic term evaluated after the moss carbon solve, so it sets water loss and does not feed back on carbon (Sam, 2026-12-09): `g = 1.6 × agross × can_press ÷ (ci − co2_cpoint) × fvpd`, with `fvpd = max(0, x ÷ (1 − x))`, `x = a₁ − b₁ × VPD`, VPD in kPa, a₁ = 0.85 and b₁ = 0.41 kPa⁻¹. It is not scaled by btran, because `agross` already carries the moss wetness scaler.

1. **Units.** `agross` is in µmol CO₂ m⁻² s⁻¹ and `ci` and `co2_cpoint` in Pa, so multiplying by `can_press` turns the quotient into a conductance to CO₂ in µmol m⁻² s⁻¹, and 1.6 (`h2o_co2_stoma_diffuse_ratio`) converts it to H₂O, the units of `gs0`. This matches the intercept's conversion from Druel's g₀ of 0.052 mol CO₂ m⁻² s⁻¹ bar⁻¹. VPD is `max(0, veg_esat − can_vpress)` in kPa; no VPD variable exists on the moss path today.
2. **Guards.** `ci` is not set on `LeafLayerPhotosynthesis`'s early return when there is no light (`:1534-1541`), and `ci − co2_cpoint` can be 0 or negative. In both cases the term is 0.
3. **Caveats the code carries.** At the `fvpd` clamp, a comment saying, in these words, "Druel's ORCHIDEE apparently didn't have this even though it was apparently a risk", since ORCHIDEE has no guard and `x` reaches 0 at 2.07 kPa. At a₁ and b₁, a comment that b₁ = 0.41 contradicts Druel et al.'s text, which says the VPD dependence was meant to be almost flat, and that Task 1 asked them about it (spec).

**Files (FATES):** `biogeophys/LeafBiophysicsMod.F90` (`MossDruelConductance`; the moss branch of `LeafLayerPhotosynthesis` after the solve, about `:1595`; `lb_params` members for a₁ and b₁); `main/FatesInterfaceMod.F90`, `main/FatesInterfaceTypesMod.F90` (two `hlm_moss_*` reals, copied to `lb_params` as `moss_co2_film_min` is); `tools/make_moss_params.py` and the regenerated moss file (the intercept); `test_MossConductance.pf`.

**Files (CTSM):** two namelist reals as in Task 6; main spec §5 and §8 (orchestrator).

**Interfaces:**
- Produces: `pure function MossDruelConductance(agross, ci, co2_cpoint, can_press, vpd_kpa, a1, b1) result(g)` (`real(r8)`, µmol H₂O m⁻² s⁻¹). Namelist reals `fates_moss_cond_vpd_a1` and `fates_moss_cond_vpd_b1`.
