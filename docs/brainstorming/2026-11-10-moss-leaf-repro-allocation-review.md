# Review: a separate growth system for FATES moss

Skeptical review of `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`, 2026-11-10, asked for by Sam with the brief "is there anything not yet considered that will make a FATES implementation of this harder than it seems". Findings are Claude's and nothing here is decided. Code citations are to `src/fates` as checked out at CTSM `7a9472f03` (FATES `aad460bd8`), which contains the `dbdd68bcb` the design cites. ORCHIDEE claims could not be checked: no ORC-HL-VEG checkout exists under Sam's work, scratch or home directories.

## Verdict

- **The science is coherent and the FATES citations check out** where they could be verified (see the last section).
- **The implementation risk sits mostly in places the design does not list:** SP mode, cold-start cover growth, extinction, restart ordering, and the size of the allometry audit.
- **The overlay alternative the design rejected avoids most of that risk** (finding 10).

## Findings, in order of how much they change the design

### 1. ~~SP mode has no place for a bulk-density height, and SP is where most moss tests run~~

**Resolved (Sam, 2026-11-10): under SP, moss takes height and LAI as given. Plant number = patch area ÷ footprint, leaf carbon from the prescribed LAI, ρ unused. SP then exercises none of the growth system, so the two nocomp tests are its only coverage.**

- **Ten of the twelve moss tests in `cime_config/testdefs/testlist_clm.xml` use `FatesColdSatPhen`;** only two are nocomp.
- **SP prescribes both height and LAI.** `calculate_SP_properties` sizes a cohort by height → dbh (`h2d_allom`) → crown area → plant number = patch area ÷ crown area → leaf carbon from LAI (`biogeochem/EDPhysiologyMod.F90:1904-1982`). Cold start in SP goes through the same routine (`main/EDInitMod.F90:1366`).
- **Under the design, height = leaf ÷ (footprint × ρ) contradicts the prescribed height,** and the dbh → crown area chain no longer exists.
- **The design needs an SP rule.** Probably: take height and LAI as given, plant number = patch area ÷ footprint, leaf carbon from LAI, ρ unused.

### 2. ~~Cover cannot grow from a cold start at a useful rate, and open question 1 is the control~~

**Resolved (Sam, 2026-11-11): recruit size sets one rate that governs both recovery after a disturbance and the climb from a cold start. Recovery sets its value, against observed post-fire moss recovery of years to decades, not the spin-up or the test window. The cold start is an initialization question: production runs either spin up for about 5.8 ÷ r years or start moss patches closed through a moss analogue of the nocomp negative-initial-density option. At least one 2-year test starts closed, so that state is tested; the others keep the cold start, so establishment is tested too.**

- **In nocomp the cold start gives moss cover of initial density × footprint,** well under 1% of the patch: `fates_recruit_init_density` is 0.2 m⁻², multiplied by the number of PFTs in use, times a 50 cm² footprint (`main/EDInitMod.F90:1321-1333`). With three PFTs in use that is 0.3% cover.
- **Cover then grows only by recruits.** Each mature plant with footprint A sends 5% of its NPP to seed, 0.05 × NPP × A per year with NPP per m² of mat; each recruit costs h_recruit × ρ × A; and each recruit adds one footprint. So the relative growth rate of cover is `r = 0.05 × NPP ÷ (h_recruit × ρ)` per year, before germination (`fates_recruit_seed_germination_rate` = 0.29) and seed decay, which slow it further. Closure from 0.3% needs ln(1 ÷ 0.003) ≈ 5.8 e-foldings, so time to closure ≈ 5.8 ÷ r.
- **With the current 2 cm `fates_recruit_height_min` and ρ = 5000 gC m⁻³ the denominator is 100 gC m⁻²,** so r is 0.05 yr⁻¹ for every 100 gC m⁻² yr⁻¹ of NPP.
- **Measured moss NPP,** per m² of ground in moss-bearing stands (see the note on that below):
  - **Druel et al. (2017, p. 4707)** calibrate against the western Siberian field data of Peregon et al. (2008): observed NVP NPP 117 ± 61 gC m⁻² yr⁻¹ and summer living biomass 217 ± 105 gC m⁻². The observation mean in their Fig. 7 is 103.8 gC m⁻² yr⁻¹ against a model mean of 98.1. Their simulated NVP NPP along the Siberian transect is about 0.2 gC m⁻² d⁻¹ (Fig. 11b), roughly 70 gC m⁻² yr⁻¹. They also quote NVP living biomass of "around 200 g m⁻²" from Bond-Lamberty and Gower (2007) and Gornall et al. (2007) (p. 4695).
  - **Turetsky et al. (2010)** compile Alaskan moss aboveground NPP: about 45 g dry mass m⁻² yr⁻¹ in uplands and 100–145 in wetlands (Fig. 3, p. 1242); upland feather moss "approximately 49 g m⁻² yr⁻¹" (p. 1244); Sphagnum "almost threefold" feather moss (p. 1245); single sites from about 10 to 380 g m⁻² yr⁻¹ (Figs. 4–5).
  - **Busby et al. (1978):** Hylocomium splendens 79 g m⁻² yr⁻¹ and Tomenthypnum nitens 190, boreal forest, from the abstract.
  - **Benscoter and Vitt (2007):** harvest methods miss about 25% of Pleurozium schreberi production, about 73 g m⁻² yr⁻¹, from the abstract. That implies a corrected rate near 290 g m⁻² yr⁻¹, an inference from those two numbers rather than a figure the abstract gives.
  - **Gunnarsson (2005),** 55 studies and 31 Sphagnum species, as reported by Gaudig et al. (2018): global mean 260 g dry mass m⁻² yr⁻¹, maximum 1450.
  - **Dry mass is converted at 0.45 gC g⁻¹.** That fraction is assumed, not sourced; anywhere in 0.40–0.50 moves the result by 10%, far less than the spread across sites. It gives about 20 gC m⁻² yr⁻¹ for upland feather moss, 45–85 for wetland moss and the two Busby et al. species, and 115–130 for Sphagnum and productive Pleurozium. The Siberian NVP mean is already in carbon, 100–120.
- **Time to closure at those rates,** from 0.3% cover with 2 cm recruits:

| NPP (gC m⁻² yr⁻¹) | which moss | r (yr⁻¹) | years to closure |
|---|---|---|---|
| 20 | upland feather moss (Turetsky et al.) | 0.01 | ~580 |
| 50 | wetland moss, Hylocomium (Turetsky et al.; Busby et al.) | 0.025 | ~230 |
| 100 | Siberian NVP mean (Druel et al.) | 0.05 | ~120 |
| 150 | Sphagnum sites, upper range | 0.075 | ~80 |

- **The year count is an order of magnitude, not a prediction.** These NPP values are per m² of ground in stands where moss cover is partial (Peregon et al. accepted sites with at least 10% NVP cover, p. 4704; Turetsky et al. report site means), so NPP per m² of mat is higher by the inverse of cover, and the model's own NPP under the new scheme will differ again. None of that reaches the factor of fifty that a 2-year closure would need.
- **Those times are not unrealistic for moss; the 2-year window is.** Turetsky et al. (2010, pp. 1243–1244 and abstract) give post-fire timescales for Alaskan boreal forest: colonizer mosses peak within the first decade on permafrost-free sites and around 35 years on permafrost sites; feather mosses drive the succession only after about 20 years; total moss abundance peaks 30–70 years after fire. For western Canadian bogs they relay Benscoter (2006) and Benscoter and Vitt (2008): Sphagnum displaces the colonizers within 5–10 years and then dominates for 80 years or more. Those recoveries start from survivors and spore rain rather than from 0.3% cover, so the comparison with the table is loose; still, the table's rows sit a factor of two to twenty above them, not the fifty that a 2-year closure needs. No source on lateral spread rates over open ground was found.
- **Recruit size sets both rates at once.** The same r governs recovery after a fire (finding 8), from the survivors, and the climb from a cold start. Closing in 2 years from 0.3% needs r ≈ 3 yr⁻¹, a recruit of about 0.3 mm at 100 gC m⁻² yr⁻¹ and 0.07 mm at 20, which would make post-fire recovery faster than anything observed. So recovery sets the recruit, and the cold start is handled separately.
- **The spin-up cost in production.** A cold-started nocomp run needs about 5.8 ÷ r years before a moss patch is closed: near 120 years at the Siberian NPP, which fits inside an ordinary FATES spin-up, and several hundred at upland feather-moss NPP, which does not. Germination and seed decay push both up. Where it does not fit, the start-closed initialization below is the alternative.
- **Druel never faced this because cover is prescribed:** "we use ORCHIDEE without the dynamic vegetation module, but with a prescribed vegetation cover" (p. 4703), and even so their biomass spin-up was 10 years before the observation period (p. 4706).
- **Initialization.** The nocomp negative-initial-density option (`main/EDInitMod.F90:1335-1343`) starts a closed canopy at a given dbh; moss needs an analogue that starts a closed mat at a given height. At least one 2-year test uses it and the others start cold.

### 3. ~~ORCHIDEE re-prescribes biomass when a PFT hits zero; FATES terminates and does not come back~~

**Resolved (Sam, 2026-11-11): termination with no return is standard FATES for every PFT, and the goal is not to prevent moss extinction but to parameterize moss so that it survives where it should. What remains is a caution about which parameters need that tuning.**

- **Druel's stress parameters may carry no survival information.** Unverified, as Claude remembers `stomate_prescribe.f90`: with DGVM off, ORCHIDEE re-seeds a PFT that has cover but no biomass with sapling biomass daily. If so, `k_l_max` and the day thresholds `d0`, `dm` and `df` were run in a model where a lethal winter loss could not show up as extinction, and a 94% loss per snowy winter at the paper's `k_l_max` is the kind of number that would have been caught if it could have been.
- **So the stress term is tuned in FATES against moss persistence,** not taken from the paper as settled. That is Task 12's job; this only names the parameters that need it.
- **For scale:** a plant of the design's geometry (about 1.75 gC at 7 cm) reaches FATES's absolute 1e-10 kgC termination threshold (`biogeochem/EDCohortDynamicsMod.F90:370-372`) after about six winters of 94% loss without regrowth. Once every cohort is gone the seed bank decays, and the only external sources are `fates_recruit_seed_supplement` (0 for moss) and dispersal from neighbouring grid cells (none in a single-point run), the same as for any PFT.

### 4. ~~A PARTEH class chosen per PFT collides with restart ordering~~

**Resolved (Sam, 2026-11-11): one class for every PFT, so no per-PFT allocation and no change to the restart read. The moss behaviour is a branch on PFT at the top of the carbon class's daily routine, where the PFT is already a registered boundary condition. Moss uses the leaf and repro pools of the global organ list and leaves the rest at zero, puts the Eq. 3 and Eq. 4 losses in the leaf turnover slot, and treats phases 2 and 3 as no-ops. `d_cum` stays on the cohort and enters as a boundary condition. Moss under CNP mode (`hlm_parteh_mode` = 2) is rejected at startup.**

- **The object constructor takes no PFT** (`InitPRTObject`, `biogeochem/EDCohortDynamicsMod.F90:230-279`).
- **On restart, objects are allocated and their state read before the cohort's PFT is read:** allocation in `create_patchcohort_structure` (`main/FatesRestartInterfaceMod.F90:3218`), PARTEH state read at `:3725`, PFT read at `:3800`.
- **Two ways out:** reorder the restart read, or keep one class and branch on PFT inside the daily call, where PFT is already a registered boundary condition (`biogeochem/FatesCohortMod.F90:875-889`).
- **Either way, state explicitly that moss shares the global organ list with zero pools.** That is what keeps restart, history and litter code unchanged.
- **The class must honour the three-phase daily protocol** (`main/EDMainMod.F90:616-635`), and CNP mode (`hlm_parteh_mode` = 2) must be rejected for moss.

### 5. dbh cannot be zero, so missed call sites fail silently

- **Canopy summarization aborts on dbh ≤ 0** (`biogeochem/EDCanopyStructureMod.F90:887`), so moss must carry a positive placeholder dbh.
- **With a placeholder and moss's power-law height mode** (`fates_allom_hmode` = 3), every generic allometry call that is missed returns a plausible wrong number rather than a NaN.
- **Suggestion:** an abort guard for moss PFTs inside the allometry routines during development, so misses surface in the first test.
- **The audit is larger than "15–25 places".** Allometry calls outside `FatesAllometryMod` land in about 40 routines. Excluding CNP, hydraulics, logging, damage, grazing and inventory still leaves about 25. Routines the design's list omits: `phenology_leafonoff`, `PromoteOrDemote`, `canopy_spread`, `CanopyLayerArea`, `UpdateCohortLAI`, `leaf_area_profile`, `NewRecruitTotalStoichiometry`, the storage-target `bleaf` calls in `mortality_rates` and `FatesPlantRespPhotosynthDrive`, `disturbance_rates`, the post-growth height update (`main/EDMainMod.F90:693`), and the post-fusion height updates (`biogeochem/EDCohortDynamicsMod.F90:909,921`).
- **There are also 59 `woody(` branches** that need a third way.

### 6. ~~The closure rule is wrong under competition and leaky in nocomp~~

**Resolved (Sam, 2026-11-10): recruits are capped at the open area of the layer they enter, divided by the footprint, instead of a binary stop on moss's own cover.**

- **Recruits are created in the patch's lowest existing layer** (`currentPatch%NCL_p`, `biogeochem/EDPhysiologyMod.F90:2797`); `nclmax` is 3 (`main/EDParamsMod.F90:76`); demotion out of the bottom layer terminates the cohort.
- **Under competition, "moss's own cover reaches the patch area" ignores grass already in that layer,** so recruits would be created and killed daily, seed straight to litter.
- **In nocomp, a binary stop lets one day's recruit batch overshoot,** and the overshoot is demoted beneath existing moss, contrary to the design's claim that recruits are never demoted beneath moss.
- **Fix:** cap recruits at the open area of the target layer instead of stopping.

### 7. ~~Eq. 4 as written is negative below LAI_lim~~

**Resolved (Sam, 2026-11-10): Druel et al. state Eq. 4 applies only if LAI > LAI_lim. The design now says so; the term is zero below the limit.**

- **For LAI under 2.4 the exponential term minus one is negative,** which is mass creation and would trip PARTEH's conservation check. ORCHIDEE presumably clamps; the design should say so (unverified, see finding 3).

### 8. ~~Fire thins the mat but never reduces moss cover, and under the design nothing else does either~~

**Resolved (Sam, 2026-11-11): fire mortality for moss equals the live-moss burn fraction, with survivors unburned and the dead plants' leaf going to the combustion flux, so fire reduces cover and recruitment refills it. Non-fire stress still thins without killing, which is the right response for a stressed mat.**

- **Fire never reads moss dbh or height.** Scorch height, crown fraction burned, cambial mortality (bark thickness = scaler × dbh) and crown-fire mortality are computed for woody PFTs only; every non-woody cohort gets `fire_mort` = 0 and `fraction_crown_burned` = 0 (`fire/SFMainMod.F90:593-631`). The placeholder dbh of finding 5 and the ρ-based height are therefore invisible to fire.
- **What fire does to a moss cohort today.** In the burned fraction of a patch, plant number is cut by `fire_mort`, which is zero for moss, so no moss plants die (`biogeochem/EDPatchDynamicsMod.F90:1080`). The cohort then loses a fraction of its leaf, sapwood and structure equal to the fraction of the live-moss fuel class the fire consumed (`EDPatchDynamicsMod.F90:1098-1108`, `:1162-1168`), the branch's own moss rule, with its cap at `fire/FatesFuelMod.F90:500-508`. The live-moss fuel load is the sum of those same three pools per m² of patch (`biogeochem/FatesPatchMod.F90:866-877`).
- **Grass gets exactly the same treatment, and its cover still erodes after a burn** because grass has plant-removal paths the design takes away from moss: background mortality, and storage-based C-starvation mortality, which a burn feeds because the grass regrows its leaf out of storage. Hydraulic-failure mortality is already zero for moss in the parameter file, and cold-stress mortality cannot fire for moss or arctic grass with a `fates_mort_freezetol` of −89 °C and a 5 °C buffer (`biogeochem/EDMortalityFunctionsMod.F90:107`, `:254-258`). So fire's direct effect was identical for the two PFTs, and the difference lay entirely in what happens afterwards.
- **Either reading of the burn fraction is consistent with SPITFIRE's carbon flux.** The fraction is the share of live-moss fuel mass consumed within the burned area. Thinning every plant by it, today's non-woody rule, and removing that share of plants, the resolution, send the same carbon to the atmosphere, and the fuel-bed depth SPITFIRE forms as loading ÷ `fates_fire_FBD` matches the mat height either way. They differ in what is left and how it recovers: thinning recovers by regrowth from NPP, cover loss by recruitment, which finding 2 says is slow and set by recruit size. A real mat does both; a split between them would be a knob with no measurement behind it.
- **What the resolution fixes.** Cover changes only through plant numbers (design line 64), and before this the design left no path that removes plants: background mortality 0, C-starvation off, fire mortality 0 for non-woody PFTs, hydraulic failure and cold stress off by parameter, and the Eq. 3 stress turnover removing leaf, not plants. Cover was permanent once closed, short of the termination threshold (finding 3) or being pushed out of the bottom canopy layer (finding 6). Now fire resets cover and recruitment refills it, as for trees.
- **Implementation note.** The moss branch sits beside the existing non-woody one in `spawn_patches`: cut plant number by the burn fraction at `EDPatchDynamicsMod.F90:1080`, skip `PRTBurnLosses` for moss at `:1162-1168`, and route the dead plants' leaf to the burned flux rather than the mortality litter flux, so the consumed fuel is neither double counted nor sent to litter. The seed bank is not burned and is carried into the burned patch in proportion to area (`:2016-2020`), so recovery has a source. Post-fire recovery time is then a recruitment-parameter question (finding 2).

### 9. ~~The design's LAI is not FATES's LAI, so Eq. 4, radiation and height would describe different mats~~

**Resolved (Sam, 2026-11-10): moss sets `fates_leaf_slatop` equal to `fates_leaf_slamax`, discarding FATES's SLA depth profile for moss. `tree_lai` then equals the design's linear formula in every canopy layer, and there is one LAI to feed Eq. 4.**

- **The design converts leaf carbon to LAI with one SLA:** LAI per crown area = leaf carbon per plant × SLA ÷ footprint (design line 65). FATES does not.
- **What FATES does instead.** `tree_lai` (`biogeochem/FatesAllometryMod.F90:683-800`) assumes shaded leaves are thinner, so SLA rises with depth. SLA at the top of the plant is `fates_leaf_slatop`. It then grows exponentially with the amount of leaf area above a given leaf, counting both the LAI of canopy layers overhead and the plant's own leaves higher up, until it reaches `fates_leaf_slamax`, where it stops rising. How fast it rises is set by `vcmax25top` through the same nitrogen-decay coefficient that thins vcmax with depth. The plant's LAI is what you get by integrating that profile over its leaf carbon.
- **Consequence 1: each extra gram of leaf adds more LAI than the gram before it,** until the cap. LAI grows faster than linearly in leaf carbon.
- **Consequence 2: the same leaf carbon gives more LAI in the understory than in the canopy,** because SLA starts higher under an overlying canopy.
- **Why this matters for the design.** The moss parameter file has `fates_leaf_slatop` 0.027 and `fates_leaf_slamax` 0.05 m² gC⁻¹, so FATES's LAI for a given leaf carbon is larger than the design's formula gives and not proportional to it. Three quantities the design treats as one would then disagree for the same mat: the LAI that radiation and photosynthesis see, the LAI in Eq. 4, and the height from leaf carbon ÷ ρ. For example, Eq. 4's `LAI_lim` of 2.4 would be reached at a different leaf mass, and so a different height, depending on which LAI is meant.
- **Druel's SLA is a third number.** The design's 0.84×10⁻² m² gC⁻¹ is about three times below the parameter file's `fates_leaf_slatop` for moss, and six times below its `fates_leaf_slamax`. Adopting it means changing both.
- **The simple fix: set `fates_leaf_slatop` equal to `fates_leaf_slamax` for moss,** at whichever SLA is chosen. The cap then applies from the top leaf down, the profile is flat, and `tree_lai` reduces exactly to leaf carbon × SLA ÷ crown area per plant, in every canopy layer. That makes the design's formula what FATES computes. Otherwise the design has to say which LAI feeds Eq. 4.
- **Height is unaffected either way.** It stays defined from leaf carbon ÷ ρ, as the design already does, and never passes through SLA.

### 10. The rejected overlay alternative is the better design: the same geometry from existing allometry modes, with a fraction of the code

- **What the overlay is.** Keep dbh as moss's size state, but define it as mat height in centimetres and let it follow leaf carbon in both directions. The design's geometry then *is* the moss allometry, expressed through FATES's existing per-PFT allometry modes with moss coefficients: height = dbh ÷ 100; leaf per plant = height × footprint × ρ; crown area = footprint. Nothing is then computed from dbh that the design would not compute from leaf carbon, because the two are tied by a fixed proportionality, leaf carbon = (dbh ÷ 100) × footprint × ρ, so either one determines the other.
- **Why the design rejected it (lines 127-130), and why those reasons do not hold.**
  - **"Leaf is pinned to target" (lines 13 and 128).** This is the design's main reason, so first what the phrase means:
    - **Every tissue has a target biomass that is a function of dbh:** target leaf = `bleaf`(dbh), target storage = cushion × `bleaf`(dbh), and so on. Daily allocation in the carbon-only PARTEH runs in stages: replace what turnover removed, up to the targets; refill any pool still below its target; and only then, with whatever carbon is left, grow stature, which means integrating dbh upward with every tissue growing along its allometric curve (`parteh/PRTAllometricCarbonMod.F90:560-640`). In ordinary operation leaf sits at its target, and growth means dbh rises with leaf following the rising target.
    - **Leaf can fall below target,** after turnover, a burn, leaf drop or a deficit day, but nothing moves dbh down in response. The target stays where dbh puts it, and the next carbon the plant gets refills leaf toward that target before anything else.
    - **Leaf cannot stay above target.** Once a day `EvaluateAndCorrectDBH` checks each non-woody cohort and, if leaf exceeds `bleaf`(dbh) by more than a tolerance, raises dbh until the target matches the leaf (`biogeochem/EDCohortDynamicsMod.F90:1318-1331`). That is the push the design cites on line 13.
    - **Together these pin leaf to `bleaf`(dbh):** leaf is always at or below it and returns to it as soon as carbon allows, so over anything longer than a bad stretch leaf carbon carries no information that dbh does not already carry. A height defined as leaf ÷ (footprint × ρ) is then nearly always `bleaf`(dbh) ÷ (footprint × ρ), just another function of dbh, which is the objection on line 128. After a stress turnover, dbh and therefore the target are unchanged, so the mat regrows to exactly its pre-stress height before growing further, and the drop the design wants on line 69 is temporary.
    - **Why this does not hold against the overlay:** the pinning is one-directional by code, not by design. dbh follows leaf upward but never downward; the non-woody loop in `ForceDBH` runs only while leaf exceeds its target (`biogeochem/FatesAllometryMod.F90:3201`). If moss dbh also stepped down to match leaf after a loss, which for a leaf allometry linear in dbh is dbh = leaf ÷ coefficient, one line, the target would track the leaf instead of the leaf tracking the target. There would be nothing to refill, so new carbon would go to stature growth, dbh and leaf rising together from wherever the loss left them. Leaf would still equal its target at all times, but height would be a true function of leaf mass, falling after turnover and during starvation, which is what line 69 asks for. The daily order already supports this: turnover, then the dbh correction, then allocation (`main/EDMainMod.F90:569-635`).
  - **"It inherits the grass leaf allometry, so a recruit is 0.1 mm tall."** That is a parameter choice, not a property of the overlay. Leaf mode 2 is leaf = p1 × dbh^p2 ÷ c2b (`FatesAllometryMod.F90:1588`); with p2 = 1 and p1 = c2b × footprint × ρ ÷ 100 it is the bulk-density identity, and a recruit of `fates_recruit_height_min` gets leaf = height × footprint × ρ.
  - **"Both alternatives still leave the joint height, leaf and crown fit."** Not once the leaf allometry is the bulk-density identity: the coefficients are the design's own measured numbers, footprint and ρ, and height is dbh by definition. There is nothing to fit.
- **Each piece of the design's geometry maps onto an existing mode with parameters alone** (checked in code):
  - **Height:** `fates_allom_hmode` 3 is h = a × d^b (`FatesAllometryMod.F90:1951-1952`); a = 0.01, b = 1 gives h = dbh ÷ 100. `fates_allom_dbh_maxheight` must exceed the tallest mat in centimetres, since the mode caps there.
  - **Crown area:** mode 1 is `spreadterm × dbh^(d2bl2 + blca_expnt_diff)`, with `spreadterm` between `fates_allom_d2ca_coefficient_min` and `_max` by site spread (`:2647-2664`). Exponent 0 (`blca_expnt_diff` = −1) with min = max = footprint gives a fixed footprint that ignores spread, which is what the design specifies on line 62.
  - **Sapwood, structure, fine roots:** zero via `fates_allom_agb1` = 0, which FATES rejects only for woody PFTs (`parteh/PRTParamsFATESMod.F90:751`), with `fates_allom_agb_frac` = 1 and `fates_allom_l2fr` = 0 as moss already has. This is the design's own "drop only the sapwood" alternative (line 122).
  - **SAI:** `fates_allom_sai_scaler` = 0 (`FatesAllometryMod.F90:848`).
  - **LAI:** `fates_leaf_slatop` = `fates_leaf_slamax` = SLA, per finding 9.
  - **Reproduction:** `fates_recruit_seed_alloc_mature` = 0.05; the repro threshold is already 0.001 cm for moss, so the mature fraction always applies (`parteh/PRTAllometricCarbonMod.F90:1074-1077`).
  - **Parameter checks:** nothing in `PRTCheckParams` rejects these values; the only height-coefficient check is for mode 2.
- **What still needs code.**
  - **The downward dbh step for moss** in `EvaluateAndCorrectDBH`.
  - **The crown-area inverse.** Fusion conserves crown area and resets dbh from it (`biogeochem/EDCohortDynamicsMod.F90:884-885`); the inverse raises to 1 ÷ exponent (`FatesAllometryMod.F90:2676`), so exponent 0 must return `fates_unset_r8`. The caller already falls back to the number-weighted dbh mean when it does (`EDCohortDynamicsMod.F90:887-889`), which for moss is the height mean the design wants on line 90.
  - **Eq. 3 and Eq. 4 turnover and the stress-day state,** if adopted, as the design now places them (finding 4): a moss branch in the carbon class's daily routine that puts the losses in the leaf pool's turnover slot, with `d_cum` on the cohort and passed in as a boundary condition. Under the overlay the branch does only that and falls through to the existing allocation, instead of replacing it.
  - **This configuration has never been run.** The design says so of `agb1` = 0 (line 122), and it holds for the rest.
- **Why it is better than a separate growth system.**
  - **Finding 5 disappears, and with it the audit.** dbh is real, so there is no placeholder and no audit of ~25 routines for silent garbage. Recruitment, cold start, trimming, canopy layering, history size bins, restart and fusion keep working because dbh keeps meaning "size".
  - **Two of the design's moss branches come free.** SP sizing already runs height → dbh → crown area → plant number → leaf from LAI (`biogeochem/EDPhysiologyMod.F90:1934-1947`), with ρ unused, which is what finding 1's resolution specifies, so it needs no moss branch. And the nocomp negative-initial-density option already starts a closed mat: `initd` = −(height in cm) gives dbh = height, crown area = footprint, plant number = area ÷ footprint and leaf from the identity (`main/EDInitMod.F90:1335-1343`), so the start-closed initialization in finding 2's resolution needs no moss analogue.
  - **Height responds to actual leaf mass,** the design's central property, because dbh follows leaf both ways.
  - **Storage stays, and here that is a feature.** The design's four moss-specific storage workarounds (lines 40-44) go away. Deficit days and the respiration throttle keep their FATES meaning. C-starvation mortality stays at the design's 0 for moss, so non-fire stress thins without killing, as finding 8's resolution wants. The size of the pool is a parameter, `fates_alloc_storage_cushion`, 1.2 for moss today, meaning a storage target of 120% of leaf, which can be made small.
  - **The cost is fidelity to Druel.** Storage exists; the 5% reproduction is taken from growth carbon after turnover replacement and storage refill, not from gross NPP (`parteh/PRTAllometricCarbonMod.F90:1119-1146`); and a deficit day draws on storage before leaf. Eq. 3 can still be added on top if the stress-day response is wanted, or dropped in favour of storage-based starvation.
  - **What no longer separates the two, after findings 1, 2, 4, 6 and 8 were resolved.** The fire rule, the recruitment cap and the turnover terms are new code under either. The PARTEH difference has shrunk from a new class to the contents of one branch: the design's replaces the allocation with the 95/5 split, the overlay's adds the turnover terms and keeps the allocation.
- **Net.** The same mat geometry from the same measured parameters, for two small code branches plus the turnover terms, against a moss allocation branch, a moss branch in SP sizing, a moss start-closed initialization and an audit of about 25 routines. The science difference is a storage pool and where the 5% is taken.

## Claims checked that hold

- **NPP is exactly zero under snow.** Dark respiration is summed over exposed leaf area only (`biogeophys/FatesPlantRespPhotosynthMod.F90:1388`), and stem maintenance respiration is zero for non-woody PFTs (`:1083`).
- **The respiration throttle is disabled by an intercept of 0.** The factor is `(1 − intercept) + intercept × g(frac)` (`biogeophys/LeafBiophysicsMod.F90:2331-2337`), so intercept 0 gives 1. The parameter file currently has 1.0 for every PFT.
- **Height and crown area are restarted directly,** not recomputed from dbh (`main/FatesRestartInterfaceMod.F90:3772`, `:3830`).
- **The post-fusion dbh push for non-woody PFTs** is at `biogeochem/EDCohortDynamicsMod.F90:1318-1331` as cited.
- **`fates_mort_bmort` for moss is 0.014,** the grass value, as cited.
- **The design's reading of Druel et al. (2017) holds** against the paper itself (read 2026-11-11, pp. 4693–4712 and the reference list): Table 2 (p. 4697) gives the 95/5 split, d0 = 20, dm = 60, df = 130, k_l_max = 0.05 (marked optimised), LAI_lim = 2.4, l_coef = 0.014, SLA = 0.84 × 10⁻² m² gC⁻¹ and ρ = 0.5 × 10⁴ gC m⁻³; Eq. 4 carries the condition "if LAI > LAI_lim" (p. 4698); Eq. 7 is h = b ÷ ρ, used for the NVP layer thickness in the soil thermal scheme (p. 4699); and vegetation cover is prescribed, not dynamic (p. 4703). Whether ORCHIDEE re-prescribes biomass at zero is a code question the paper does not answer (finding 3).

## References

Read in full or in the cited pages unless marked otherwise.

- Benscoter, B. W.: Post-fire bryophyte establishment in a continental bog, J. Veg. Sci., 17, 647–652, https://doi.org/10.1111/j.1654-1103.2006.tb02488.x, 2006. Not read; relayed by Turetsky et al. (2010).
- Benscoter, B. W. and Vitt, D. H.: Evaluating feathermoss growth: a challenge to traditional methods and implications for the boreal carbon budget, J. Ecol., 95, 151–158, https://doi.org/10.1111/j.1365-2745.2006.01180.x, 2007. Abstract only.
- Benscoter, B. W. and Vitt, D. H.: Spatial patterns and temporal trajectories of the bog ground layer along a post-fire chronosequence, Ecosystems, 11, 1054–1064, https://doi.org/10.1007/s10021-008-9178-4, 2008. Not read; relayed by Turetsky et al. (2010).
- Busby, J. R., Bliss, L. C., and Hamilton, C. D.: Microclimate control of growth rates and habitats of the boreal forest mosses, Tomenthypnum nitens and Hylocomium splendens, Ecol. Monogr., 48, 95–110, https://doi.org/10.2307/2937294, 1978. Abstract only.
- Druel, A., Peylin, P., Krinner, G., Ciais, P., Viovy, N., Peregon, A., Bastrikov, V., Kosykh, N., and Mironycheva-Tokareva, N.: Towards a more detailed representation of high-latitude vegetation in the global land surface model ORCHIDEE (ORC-HL-VEGv1.0), Geosci. Model Dev., 10, 4693–4722, https://doi.org/10.5194/gmd-10-4693-2017, 2017.
- Gaudig, G., Krebs, M., Prager, A., Wichmann, S., and others: Sphagnum farming from species selection to the production of growing media: a review, Mires and Peat, 20, article 13, 1–30, https://doi.org/10.19189/MaP.2018.OMB.340, 2018. Search excerpt only; cited for its report of Gunnarsson (2005).
- Gunnarsson, U.: Global patterns of Sphagnum productivity, J. Bryol., 27, 269–279, https://doi.org/10.1179/174328205X70029, 2005. Not read; values taken from Gaudig et al. (2018).
- Peregon, A., Maksyutov, S., Kosykh, N. P., and Mironycheva-Tokareva, N. P.: Map-based inventory of wetland biomass and net primary production in western Siberia, J. Geophys. Res.-Biogeo., 113, G01007, https://doi.org/10.1029/2007JG000441, 2008. Not read; values taken from Druel et al. (2017).
- Turetsky, M. R., Mack, M. C., Hollingsworth, T. N., and Harden, J. W.: The role of mosses in ecosystem succession and function in Alaska's boreal forest, Can. J. For. Res., 40, 1237–1264, https://doi.org/10.1139/X10-072, 2010. Pages 1242–1251 read.
