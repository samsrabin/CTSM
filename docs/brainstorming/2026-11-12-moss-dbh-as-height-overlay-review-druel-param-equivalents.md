**Group A: turnover, allocation, geometry**
- ✅ A1. **Phenology (evergreen).** Druel's Table 2 labels this row "Phenotype". This says whether the plant drops all its leaves seasonally. It's the same quantity as `fates_phen_leaf_habit` = 1. In ORCHIDEE it means no leaf-onset model, no climatic senescence, and no reserve pool. It was a modelling choice stated in the paper, not fitted. **Decision: Use.** Evergreen matches Druel's choice, and nothing else needs setting.
- A2. **Organs (95% leaf, 5% fruit).** This is how new carbon is split between leaf and fruit. It's partly the same in FATES. ORCHIDEE's code gives leaf 0.975 and fruit 0.05, which sum to 1.025 and are never renormalised, so 2.5% more carbon is allocated than is available. The realised split is about 95.1/4.9. FATES takes its reproductive share from what's left after turnover replacement and storage refill. The 5% has no stated source, and a code comment says "to be checked". **Decision: Undecided.** Lean: leave FATES's own reproductive allocation, because the 5% is unsourced, ORCHIDEE's fractions sum to 1.025, and FATES computes its reproductive share differently.
- ✅ A3. **d₀ = 20, d_m = 60, d_f = 130.** These are day counts for the stress leaf loss in Eq. 3. The counter `d_cum` counts consecutive days of non-positive NPP. Loss starts at d₀, peaks at d_m, and ends at d_f. FATES has no counterpart, since it counts no such days, so the overlay implements them as new code. The loss ramps up from d₀ to d_m, ramps down to d_f, and is zero after. The counter keeps rising, so one long winter gives one episode. None has a stated source. **Decision: Use.** Druel's values go in the new Eq. 3 code. FATES has no counterpart, and the values are unsourced, so they are a starting point.
- ✅ A4. **k_l max.** This is the peak daily loss rate during a stress episode in Eq. 3. Table 2 prints 0.05, but the supplement and the code default say 0.005. Sam decided on 0.005. **Decision: Use 0.005.** The supplement and the code default say 0.005, and Table 2's 0.05 conflicts with both.
- ✅ A5. **LAI_lim = 2.4 and l_coef = 0.014.** These drive the self-shading loss in Eq. 4. LAI_lim is the leaf area index above which extra leaf is shed, and l_coef is how fast. FATES has no counterpart. The nearest thing is canopy trimming, which is triggered differently. Both were fitted, but they barely moved from their priors (LAI_lim prior 2.5, posterior 2.4). LAI_lim means 286 gC m⁻² of leaf at Druel's SLA. A dimensional inconsistency in ORCHIDEE's fruit-loss update (`stomate_turnover.f90:623`) does not affect our use. **Decision: Use.** Druel's values go in the new Eq. 4 code. Outputs are saved so we can check after implementation whether Eq. 4 ever applies.
- 🆗 A6. **ρ = 5 kgC m⁻³.**
    - **Meaning.** The carbon density of the moss mat, which converts biomass to height (h = b/ρ).
    - **FATES counterpart.** There is no standalone FATES parameter. However, in the overlay implementation, it'll be folded into the allometry coefficient `d2bl1` (leaf = (dbh/100) × A × ρ). So it's load-bearing: it sets leaf per cm of mat, and through SLA it sets LAI, whether Eq. 4's `LAI_lim` is ever reached, and mat depth for a given NPP.
    - **Where the value came from.** Druel didn't fit it. They estimated it from two papers with no derivation shown. In ORCHIDEE it's low-stakes, because it only sets a soil layer's thermal depth. In our overlay the same unsourced number does far more work. Observed moss mat depth data and the literature range of mat bulk density are the main support it could get; neither has been gathered yet. Which density to use is open question 2 in `2026-11-12-moss-dbh-as-height-overlay-review.md`.
    - **Relationship to fuel bulk density (FBD)**
        - The nearest FATES value is `fates_fire_FBD` = 4.0 kg dry mass m⁻³, which was copied from the dead-leaves entry and not chosen for moss.
        - It isn't used for moss height now. It could eventually make sense to derive FBD from ρ, but they differ in two ways:
            - ρ is carbon and FBD is dry mass, so the equivalent is `c2b` × ρ. That's about 10 kg m⁻³ if `c2b` is 2, which I haven't checked.
            - FBD may describe loosely packed fuel, not a living mat. How FATES fire uses it for moss hasn't been checked.
    - **Decision: Use, value open.** The overlay needs ρ, because it sets leaf per cm of mat through `d2bl1`. The value stays open (open question 2 in `2026-11-12-moss-dbh-as-height-overlay-review.md`), pending observed mat depth data and the literature range of mat bulk density. Whether to derive FBD from ρ is also left open.
- A7. ✅ **SLA = 0.0084.** This is specific leaf area, the m² of leaf per gC. It's partly the same. ORCHIDEE uses one constant for the whole mat, while FATES's `fates_leaf_slatop` is the top of a depth profile and also sets leaf N per area. It was fitted jointly with several other parameters, so it acts as an effective mass-to-LAI factor, not a measured trait. **Decision: Use.** The plan is to adopt Druel's value. It lowers GPP per gram of leaf at fixed Vcmax per area (finding 4 in `2026-11-12-moss-dbh-as-height-overlay-review.md`), and leaving leaf N:C alone is still open (that file's open question 4).
- A8. ❌ **LAI_max = 3.06.** This is a ceiling on leaf area index. FATES has no counterpart, and ORCHIDEE doesn't enforce it for the non-vascular plant at all in the checkout (traced in the appendix). It caps neither LAI nor biomass, so 3.06 carries no information beyond its prior. **Decision: Don't use.** ORCHIDEE doesn't enforce it for this plant, so it carries no information, and Eq. 4 is what limits LAI.

**Group B: stomata, photosynthesis, respiration**
- B1. **g₀ = 0.052.** This is the minimum stomatal conductance when photosynthesis is near zero. It's partly the same. ORCHIDEE's value sets both CO₂ supply and transpiration. FATES moss skips the stomatal solve entirely, using boundary-layer conductance times a water-film factor. A nonzero `fates_leaf_stomatal_intercept` would change only the conductance FATES reports to the host. In FATES's units, 0.052 is about 83,000 µmol H₂O m⁻² s⁻¹. **Decision: Undecided.** Lean: don't use. FATES moss skips the stomatal solve, so a nonzero `fates_leaf_stomatal_intercept` would only change the conductance reported to the host.
- B2. **a₁ = 0.85 and b₁ = 0.41.** These are the slope parameters of ORCHIDEE's stomatal conductance model, including its response to humidity. FATES has no counterpart, since its stomatal slope parameters use a different humidity function and are bypassed for moss anyway. b₁ looks inconsistent. The paper's text says the VPD dependence was made nearly flat, but 0.41 is three times the grass 0.14, which is a steeper response. By the agent's arithmetic the humidity factor goes negative above about 2.07 kPa, with no guard in the code. **Decision: Undecided.** Lean: don't use. FATES has no counterpart, the moss path bypasses its stomatal slope parameters, and b₁ looks inconsistent with the paper's text.
- B3. **Vc_max(25) = 28.** This is the maximum carboxylation rate at 25 °C, which sets the photosynthetic capacity per leaf area. It's the same quantity as FATES moss's 30. It was fitted to biomass and NPP, not gas exchange. What multiplies it differs between the two models:
    - ORCHIDEE has a leaf-age efficiency factor.
    - FATES has a daylength factor.
    - The Jmax:Vcmax ratio is about 2.2 versus 1.67.
    - The canopy decline and water limitation differ.
    - ORCHIDEE's day respiration is tied to Vcmax.
    - **Decision: Undecided.** Lean: keep FATES moss's 30. Druel's 28 was fitted to biomass and NPP together with ORCHIDEE's own multipliers, so it doesn't transfer directly.
- B4. **fm_resp = 2.57 × 10⁻³.** This is the maintenance respiration coefficient. It's partly the same. ORCHIDEE's is per gram of carbon per day at 0 °C with a linear temperature response, while FATES's is per gram of nitrogen per second at 20 °C with an Arrhenius response. The magnitudes are close at the canopy top: about 0.0107 against 0.0129 at 25 °C, and about 0.0022 against 0.0026 at 0 °C. The fitted value sits at the upper bound of its allowed range. There were no respiration data in the fit. **Decision: Undecided.** Lean: don't use. The units, reference temperature, and temperature response all differ, the magnitudes are already close, and Druel's value sits at its fitting bound.
- B5. **Open item.** The agent could not tell whether the design doc's "throttle intercept 0" describes the moss file's current 1.0. The proposal's parameter list shows it changing from 1.0 to 0, so I read the doc as describing the intended state.

**Group C: root profile, desiccation, thermal**
- C1. **r_p = 18.** This is the parameter that shapes how roots are distributed with depth. It's partly the same. FATES moss uses `fates_allom_fnrt_prof_mode` = 5, which puts all roots in the top soil layer, and the other profile parameters aren't used. **Decision: Undecided.** Lean: don't use. FATES moss uses `fates_allom_fnrt_prof_mode` = 5 (all roots in the top layer), so the profile parameters are not used.
- C2. **w_s min = 0.8.** As I read it, this is a lower threshold on the moss water-content scaler. The nearest equivalent is `fates_moss_vcmax_fwet_thresh` (0.6), which thresholds a different, instantaneous wetness measure. **Decision: Undecided.** Lean: don't use. The nearest FATES quantity, `fates_moss_vcmax_fwet_thresh` (0.6), thresholds a different, instantaneous wetness measure.
- C3. **d_off = 0.55.** As I read it, this is an offset or floor in the desiccation response. There's no counterpart. FATES's moss wetness scaler has no floor and goes to zero. **Decision: Undecided.** Lean: don't use. There is no FATES counterpart, and the moss wetness scaler has no floor.
- C4. **Thermal values and m_c(0–3).** The thermal values are the moss layer's heat capacity and conductivity. m_c(0–3) are the constants of a decomposition moisture response. There's no counterpart for either. CTSM has no moss soil layer, and the m_c constants apply to all plant types (Moyano et al. 2012), not moss specifically. **Decision: Undecided.** Lean: don't use. CTSM has no moss soil layer, and m_c is a decomposition moisture response for all plant types.
- C5. **Not determined.** The agent couldn't tell:
    - Which r_p ORCHIDEE actually ran with, since its code default is 50 under the 11-layer hydrology.
    - How C_ice (ice heat capacity) and λ_sat_ice (saturated-ice conductivity) were derived.
    - CTSM's organic-soil thermal values, which it didn't read.
    - The match against the cited sources, which needs web access.

**Across groups.** Twelve of the 30 rows are marked as fitted jointly against only summertime biomass and annual NPP, with no flux or respiration data. Even where a counterpart exists, the fitted values compensate for ORCHIDEE's own structure. The agents couldn't tell whether the ORCHIDEE checkout matches the code the paper used, or whether run-time overrides were used, because the checkout has no run configuration.

**Summary: are we using each parameter in FATES?** "Use" means a decision has been made or the overlay design requires it. "Undecided" means no decision has been recorded, and the last column gives the current lean and why.

| Parameter | Status | How and why |
|---|---|---|
| Phenology (A1) | Use | Evergreen, the same as `fates_phen_leaf_habit` = 1. It matches Druel's modelling choice, and nothing else needs setting. |
| Organs 95/5 (A2) | Undecided | Lean: leave FATES's own reproductive allocation. The 5% is unsourced, ORCHIDEE's fractions sum to 1.025, and FATES computes its reproductive share differently. |
| d₀, d_m, d_f (A3) | Use | Druel's values in the new Eq. 3 code. FATES has no counterpart, and the values are unsourced, so they are a starting point. |
| k_l max (A4) | Use, 0.005 | Decided. The supplement and the code default say 0.005, and Table 2's 0.05 conflicts with both. |
| LAI_lim, l_coef (A5) | Use | Druel's values in the new Eq. 4 code. FATES has no counterpart. Outputs are saved so we can check after implementation whether Eq. 4 ever applies. |
| ρ (A6) | Use, value open | Enters through `d2bl1` and sets leaf per cm of mat, so it is needed. The value stays open (open question 2 in `2026-11-12-moss-dbh-as-height-overlay-review.md`), pending observed mat depth data and the literature range of mat bulk density. |
| SLA (A7) | Use | Plan is to adopt Druel's value. It lowers GPP per gram of leaf at fixed Vcmax per area (finding 4 in `2026-11-12-moss-dbh-as-height-overlay-review.md`), and leaving leaf N:C alone is still open (that file's open question 4). |
| LAI_max (A8) | Don't use | ORCHIDEE doesn't enforce it for this plant, so it carries no information. Eq. 4 is what limits LAI. |
| g₀ (B1) | Undecided | Lean: don't use. FATES moss skips the stomatal solve, so a nonzero `fates_leaf_stomatal_intercept` would only change the conductance reported to the host. |
| a₁, b₁ (B2) | Undecided | Lean: don't use. FATES has no counterpart, the moss path bypasses its stomatal slope parameters, and b₁ looks inconsistent with the paper's text. |
| Vc_max(25) (B3) | Undecided | Lean: keep FATES moss's 30. Druel's 28 was fitted to biomass and NPP together with ORCHIDEE's own multipliers, so it doesn't transfer directly. |
| fm_resp (B4) | Undecided | Lean: don't use. The units, reference temperature, and temperature response all differ, the magnitudes are already close, and Druel's value sits at its fitting bound. |
| r_p (C1) | Undecided | Lean: don't use. FATES moss uses `fates_allom_fnrt_prof_mode` = 5 (all roots in the top layer), so the profile parameters are not used. |
| w_s min (C2) | Undecided | Lean: don't use. The nearest FATES quantity, `fates_moss_vcmax_fwet_thresh` (0.6), thresholds a different, instantaneous wetness measure. |
| d_off (C3) | Undecided | Lean: don't use. There is no FATES counterpart, and the moss wetness scaler has no floor. |
| Thermal values, m_c(0–3) (C4) | Undecided | Lean: don't use. CTSM has no moss soil layer, and m_c is a decomposition moisture response for all plant types. |

**Appendix: how ORCHIDEE's `lai_max` was traced for the non-vascular plant (A8)**

The Group A agent searched the local ORCHIDEE checkout for every use of `lai_max`. The parameter is `lai_max_mtc`(14) = 3.06 (`constantes_mtc.f90:613-616`), read from the run.def key `LAI_MAX` (`pft_parameters.f90:2814-2820`). None of its uses affects the non-vascular plant (NVP):

- `stomate_alloc.f90:437` sets `lai_happy`, which is consumed only for vascular plants (`:465-468`).
- `stomate_alloc.f90:711-716` sets the leaf allocation ratio `LtoLSR` to zero when LAI exceeds `lai_max`. The NVP branch (`:780-786`) sets `f_alloc` directly and never reads `LtoLSR`.
- `stomate_alloc.f90:765` is a reserve threshold in the vascular branch only.
- `stomate_turnover.f90:429` is inside the `'mixed'` senescence branch, and the NVP's senescence type is `'none'`.
- `stomate_season.f90:1437` applies only when STOMATE is off.

So `lai_max` caps neither LAI nor biomass for the NVP, and leaf allocation continues above 3.06. For vascular plants it caps leaf allocation, not LAI itself. What limits NVP LAI is the LAI_lim and l_coef turnover (A5).

FATES has no maximum-LAI parameter. Leaf amount is bounded by the allometric target leaf biomass (`fates_allom_d2bl1` to `fates_allom_d2bl3`) times `canopy_trim`, per crown area, plus a numerical cap on LAI + SAI at `sum(dinc_vai)` (`FatesAllometryMod.F90:893-896`, with `nlevleaf` = 30).
