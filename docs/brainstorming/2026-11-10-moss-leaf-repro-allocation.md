# Moss with leaf and reproductive pools only, and a bulk-density height

Brainstorm, 2026-11-10. Started from Druel et al. (2017), GMD 10, 4693–4722 (ORC-HL-VEGv1.0). The question was how hard it would be to give the FATES moss PFT only leaf and reproductive carbon pools, and to replace the dbh-based height with one from a constant bulk density, possibly with separate live and dead densities. Code citations are to `src/fates` as of CTSM `dbdd68bcb`.

## Current direction (Sam, 2026-11-10)

Give moss its own growth system rather than adapting the dbh-based one. Sections 1–3 below describe the smaller changes considered first and are kept for the record.

- **No dbh and no allometric targets for moss.** Every day, 95% of NPP goes to leaf and 5% to reproduction. There is no storage and no sapwood, structure or fine-root pool.
- **Decline and limits come from Druel's turnover terms:** Eq. 3 (stress turnover, rising and falling with `d_cum`) and Eq. 4 (self-shading turnover once LAI exceeds `LAI_lim`). A day with negative NPP takes its carbon from leaf (Sam, 2026-11-10).
- **Each moss plant has a fixed footprint** (crown area per plant, a new parameter; 50 cm² to start, to be tuned later). Moss cover changes only through plant numbers, falling with mortality and rising with recruitment. Leaf area per crown area is leaf carbon × SLA ÷ footprint, and height is that LAI ÷ (SLA × ρ). Eq. 4 therefore limits height through LAI: with Druel's SLA and ρ, LAI 3 is a 7 cm mat.
- **The reproductive 5% feeds the seed bank and recruitment,** which is the only way moss cover grows. **Recruitment stops at closure,** meaning when moss's own cover reaches the patch area, so moss recruits are never demoted beneath existing moss. Under full competition moss can still recruit beneath a closed grass canopy, in a lower canopy layer. Once moss is closed, reproductive carbon stays in the seed bank, where it decays as usual.
- **Moss background mortality starts at 0** (Sam, 2026-11-10), as in Druel's code: ORCHIDEE's gap mortality is zero for every non-tree, non-shrub PFT, C3 grass included (`src_stomate/lpj_gap.f90:184-190` at ORC-HL-VEG `b74ae16`), and with dynamic vegetation off, cover and plant density are re-prescribed every call. In FATES this is the per-PFT parameter `fates_mort_bmort` (moss currently carries the grass value, 0.014 yr⁻¹), so it can be raised later without code.
- **Moss cohorts fuse on height** (Sam, 2026-11-10): the relative height difference replaces the relative dbh difference in FATES's fusion test, with the same self-loosening tolerance (`biogeochem/EDCohortDynamicsMod.F90:745-749`). With a fixed footprint, height, LAI per crown and leaf carbon per plant are proportional, so this is the same as fusing on any of them. FATES's other fusion gates (age, PFT, damage class, canopy layer, new-versus-established) are unchanged. On fusion, plant numbers add and leaf carbon per plant becomes the plant-weighted mean, from which height is recomputed. Crown area is conserved automatically, so the crown-area inverse that FATES's default fusion uses to reset dbh is skipped for moss. Fusion does not look at `d_cum`.
- **Where it lives in the code:** PARTEH gives each cohort its own polymorphic allocation object (`biogeochem/EDCohortDynamicsMod.F90:230-279`), chosen today by the global `hlm_parteh_mode`. A moss allocation class, chosen per PFT, would hold the split and the turnover terms. The bulk of the work is outside PARTEH: on the order of 15–25 places that read moss size from dbh or a leaf target (crown area and its inverse, SAI, C-starvation mortality, the maintenance-respiration throttle, trimming, dbh correction, fusion, recruitment, cold start, FATES-SP, history size bins), each needing a moss branch.
- **Not yet checked:** that generic code asking such a cohort for sapwood, structure, fine-root or storage carbon gets a clean zero.

Short version of the smaller changes: dropping moss's sapwood takes one parameter, deriving height from a bulk density is a modest code change, and dropping storage is a real design job. Druel et al. did compute a bulk-density moss height, but used it only for soil thermal properties, not for snow burial, roughness or light competition.

## What Druel et al. actually did

- **Pools:** moss keeps only a leaf pool and a fruit pool. Root, reserve and sapwood pools are dropped, and NPP is split 95/5 between leaf and fruit (Table 2, p. 4697).
- **Height used only for heat transfer:** they compute moss height (the paper calls it thickness) as `h = b/ρ`, with one density of ρ = 0.5×10⁴ gC m⁻³ (Eq. 7, p. 4699). That height is used only to set the depth of the soil layer given moss thermal properties. Roughness and snow interaction ignore it and use the grass formulation. So using a bulk-density height for snow burial, roughness or competition goes beyond their scheme.
- **No dead-moss pool or density:** buried biomass is turned over to litter by a self-shading term (Eq. 4), and moss litter goes straight below ground.
- **No reserves:** their stand-in for carbon deficits is extra leaf turnover that scales with the cumulative number of days with NPP ≤ 0 (Eq. 3).

## 1. Pools: dropping sapwood is one parameter; dropping storage is a design job

- Moss already has no structural carbon and no fine roots. Under the grass sapwood mode, sapwood is the whole stem (`bsap = bagw + bbgw`, `biogeochem/FatesAllometryMod.F90:1102`), so structure works out to exactly zero (`:1309`).
- That leaves sapwood (the grass stem) and storage as moss's only pools besides leaf and reproduction.
- **Sapwood:** setting `fates_allom_agb1 = 0` zeroes the stem, because `bagw` is proportional to `agb1` (`:2256`). FATES rejects `agb1 ≈ 0` only for woody PFTs (`parteh/PRTParamsFATESMod.F90:751`). This hasn't been run. Expected side effects:
  - dbh grows faster per unit of carbon;
  - no moss carbon goes to coarse woody debris;
  - live-moss fuel becomes leaf only;
  - moss stem maintenance respiration goes away.
- **Storage carries more than allocation in FATES.**
  - Every daily carbon deficit is taken out of storage (`parteh/PRTAllometricCarbonMod.F90:591-596`).
  - Storage is the carbon-starvation termination test, `store_c < 1e-10` (`biogeochem/EDCohortDynamicsMod.F90:367-368`).
  - Storage relative to the leaf target drives both C-starvation mortality and the maintenance-respiration throttle.
- **Zero storage breaks all of that.**
  - `store_c/target_store_c` divides by zero (`PRTAllometricCarbonMod.F90:604`).
  - Every cohort is terminated the day after it recruits.
  - C-starvation mortality runs at its maximum permanently.
  - Maintenance respiration drops to zero.
- **Druel's Eq. 3 supplies the decline rule** (p. 4696; parameters in Table 2, p. 4697). On top of normal senescence, moss loses `k_l·b` per day to turnover, where `b` is moss biomass and `k_l` depends on `d_cum`, the cumulative number of days with NPP ≤ 0. `k_l` is 0 until `d0` = 20 d, rises linearly to `k_l_max` = 0.05 d⁻¹ at `dm` = 60 d, and falls back to 0 at `df` = 130 d (the fall represents acquired resistance).
- **What's left once Eq. 3 is adopted** is mostly plumbing:
  - the negative carbon balance on a day with NPP < 0 still has to come out of some pool. Decided (Sam, 2026-11-10): from leaf. What bore on it:
    - **ORCHIDEE** (`src_stomate/stomate_npp.f90:292-345` at ORC-HL-VEG `b74ae16`): maintenance respiration is paid first from the day's new carbon, up to a cap (`tax_max`). Any excess comes out of each tissue in proportion to that tissue's share of maintenance respiration (leaf, sapwood, roots, fruit, reserve). On a day with no new carbon at all, the whole deficit comes out of the carbon reserve pool, which Druel's moss never allocates to. Inference, not checked: their moss's reserve would then run negative on such days.
    - **FATES charges moss maintenance respiration to leaf only:** with no sapwood or fine roots, moss's maintenance respiration is leaf dark respiration, and FATES computes none for reproductive tissue. A proportional rule like ORCHIDEE's would therefore put the whole deficit on leaf.
    - **The reproductive pool is empty by then:** FATES moves 100% of reproductive carbon to the seed bank every day (`biogeochem/EDPhysiologyMod.F90:2131-2138`). Drawing a deficit from reproduction would mean keeping reproductive carbon on the plant, or taking it from the patch's seed bank, which every cohort of the PFT shares.
    - **When it arises:** a moss day has negative NPP only when leaf dark respiration exceeds GPP on exposed moss. Under snow, both are exactly 0 (Task 3g of the canopy storage-fraction plan), so NPP is 0, though those days still count toward `d_cum`.
  - `d_cum` becomes a cohort state variable (Sam, 2026-11-10: on the cohort, not the patch): restart, a rule for fusion, a starting value for recruits, and a copy wherever FATES duplicates a cohort, as when disturbance splits a patch. On fusion the merged cohort takes the `d_cum` of the parent with the larger biomass, meaning total cohort biomass (plants × biomass per plant). Recruits start at 0 (Sam, 2026-11-10). A recruit that fuses into an established cohort therefore usually takes that cohort's value, so 0 persists only for recruits that stay separate;
  - termination falls back to the leaf test (`sapw + leaf + fnrt < 1e-10`, which reduces to leaf);
  - set moss's C-starvation mortality scalar and maintenance-respiration reduction intercept to 0, and guard the division at `:604`.
- **When `d_cum` resets** isn't in the paper, but the code settles it: the count goes up by one on each day with NPP below ORCHIDEE's `min_stomate` (a tiny positive number, so days with NPP exactly 0 count) and resets to 0 on any other day. So it counts consecutive stress days (`src_stomate/stomate_season.f90:1223-1229` at ORC-HL-VEG `b74ae16`). The code also applies the extra turnover to fruit carbon at the same rate, not only to leaf (`stomate_turnover.f90:733-756`).
- **`k_l_max` differs between paper and code; we start from the paper's 0.05 d⁻¹** (Sam, 2026-11-10). Table 2 gives 0.05 d⁻¹ (optimised). The code default is 0.005 (`src_parameters/constantes_var.f90:1137`), overridable at run time through `NPP0_CUMUL_PARAM` (`constantes.f90:2309`). The repository has no run configuration, so which value their runs used can't be confirmed from it.
- **Consequence at Druel's values:** a stress season of 130 days or more integrates `k_l` to 0.5 × 110 d × `k_l_max`. At the paper's 0.05 d⁻¹ that is 2.75, so moss keeps e⁻²·⁷⁵ ≈ 6% of its biomass, i.e. loses about 94% each such season. At the code default of 0.005 d⁻¹ it is 0.275, a loss of about 24%. Days with NPP exactly 0 count. In the Task 12 Step 3e run, moss NPP was exactly 0 on 402 of 730 days, which is two winters each well past 130 days.

## 2. Height from bulk density is feasible, and smaller than it sounds

- Nothing recomputes dbh from a cohort's height. The only height-to-dbh conversions start from the recruit height, the prescribed height in FATES-SP mode, or inventory files. So dbh can stay as an internal size index while moss's height is overwritten with leaf dry mass ÷ crown area ÷ ρ.
- **The code change:**
  - one height helper with a moss branch, called at the five places height is set: the daily update, fusion, dbh correction and cohort creation;
  - the trimming gate, which compares height to the recruit height (`EDPhysiologyMod.F90:832`);
  - recruit height turns into the parameter that sets recruit dbh;
  - possibly a floor on the canopy height, roughness length and displacement height sent to CTSM.
- `h_allom` itself has to stay a function of dbh, because the leaf and stem allometries call it and use its derivative.
- **The catch:** for a non-woody PFT, dbh is pushed up whenever leaf carbon exceeds its target (`EDCohortDynamicsMod.F90:1318-1331`). So leaf never exceeds target, and at target a bulk-density height is just another power law in dbh: the closed form Task 11 derived. Picking `d2h1`/`d2h2` to match ρ gets you the same height with no code. The code version differs only when leaf is below target: after turnover, after a burn, or while moss is starving, as it currently is.

## 3. Bulk density is a better height parameter than `d2h1`/`d2h2`

- **ρ is a measured physical quantity with literature values;** Druel et al. take theirs from Yoshikawa et al. (2002) and O'Donnell et al. (2009). `d2h1`/`d2h2` are grass coefficients with no moss meaning and no moss measurements behind them.
- **Height is leaf mass per area ÷ ρ, so it is as realistic as the leaf mass per area behind it.** With Druel's ρ (about 10 kg dry m⁻³) and a realistic mat of about 200 gC m⁻² (their p. 4695), you get roughly 4 cm.
- **On the dbh-based routes, leaf mass per crown area comes from the grass allometry,** which gives a recruit about 0.5 g of dry leaf per m² of crown (that is what `treelai` 0.0065 means). That makes any bulk-density height tiny: about 0.1 mm at ρ = 4 kg m⁻³ for a recruit, and about 9 mm at the size whose grass-curve height is 1 m. Realistic heights on those routes would need Task 12 Step 4's leaf and crown fit as well.
- **Under the current direction there is no leaf allometry to fit.** Leaf mass per area emerges from NPP, the 95/5 split and Druel's turnover terms, and Eq. 4 limits LAI, and so height, near `LAI_lim` (LAI 3 is a 7 cm mat with Druel's SLA and ρ). Every parameter involved (SLA, ρ, `LAI_lim`, `l_coef`, the footprint) is either a measured quantity or one Druel et al. supply.

## 4. Live versus dead density

- Dead moss is the `moss_fines` litter pool, and nothing in FATES gives it a depth. The only geometric quantities for either moss class are the SPITFIRE fuel-bed densities `fates_fire_FBD` (classes 7 and 8, both 4.0 kg m⁻³ now, Task 12 Step 6's parameter).
- A live-moss ρ is physically the same quantity as the live-moss FBD and could be one parameter. A dead-moss ρ would have no consumer other than its FBD.
- **Two densities, no new parameter:** both are existing `fates_fire_FBD` entries, live moss and dead moss (Sam, 2026-11-10).
  - **Live moss:** one bulk density, used both for moss height and as SPITFIRE's live-moss fuel-bed density, so the two can never disagree. It is the same physical quantity, the mass of living mat per unit volume, pore space included. Druel's single ρ is this one: their `b` is living NVP biomass.
  - **Dead moss:** keep it as `fates_fire_FBD` for the dead-moss class only, settled with the other fire fuel parameters in Task 12 Step 6. Nothing else needs a dead-moss depth, so there is no reason to give `moss_fines` a geometry.
  - **Why separate values:** dead moss sits beneath the living mat, compressed and partly decomposed, so it is plausibly denser. That's to be checked in Step 6's literature search rather than assumed.
  - **Source of the live value: the existing live-moss entry of `fates_fire_FBD`,** which the height code reads (Sam, 2026-11-10). Consequences to keep in mind: every moss PFT shares the one value, and Task 12 Step 6's fuel-bed density decision also sets moss height. What was weighed: Options: a new moss PFT parameter that the fire code reads in place of the live-moss `fates_fire_FBD` entry, or the reverse, with height reading the fire parameter. A third option keeps both, with a parameter-file check that they match. Fire being off doesn't separate the options: FATES transfers every fire parameter from the parameter file unconditionally (`main/FatesInterfaceMod.F90:2802`, `TransferParamsSpitFire`), so `fates_fire_FBD` is read and available either way. What does separate them: `fates_fire_FBD` is indexed by fuel class, not PFT, so two moss PFTs would have to share one live-moss density; and with height reading it, tuning a fire fuel parameter would silently change moss height and so snow burial and GPP.

## 5. Effects of short moss

- **Snow:** a millimetre-to-centimetre moss is buried by almost any snow, which is presumably what we want.
- **Canopy layering:** under full competition moss is always the shortest cohort and is demoted first. In nocomp, moss cohorts tie within FATES's 1 mm height tolerance.
- **CTSM:** the moss patch's canopy height, roughness and displacement height become millimetre-scale.

## 6. The NVP reference branch

- It carried two moss heights: the dbh-based `cohort%height`, which snow occlusion and canopy layering use, and a leaf-mass ÷ bulk-density height in a separate `nvp_dz` field (NVP calls it mat thickness), which goes to CTSM as a moss-layer depth for soil temperature and snow hydrology.
- An investigating agent reports that `nvp_dz` is fed per-plant leaf carbon, though `NVP_allom` documents per-m²-of-crown. Not checked.

## Open questions

Possibly to revisit later:
- Make fusion also require similar `d_cum`, so moss cohorts with very different stress histories stay apart. Without it, the larger-biomass rule decides the merged value; with it, that rule rarely matters, at the cost of more cohorts (Sam, 2026-11-10: not for now).

Settled 2026-11-10: moss height responds to actual leaf mass (it is computed from it); no storage, with Eq. 3 for decline and its stress-day counter `d_cum` on the cohort (fusion keeps the larger-biomass parent's value; recruits start at 0); fixed footprint per plant, 50 cm² to start; moss height uses the live-moss `fates_fire_FBD` entry as its bulk density; the reproductive 5% feeds recruitment, which stops when moss cover reaches the patch area; a negative-NPP day takes its carbon from leaf; moss cohorts fuse on height; background mortality starts at 0 (`fates_mort_bmort`); Eq. 3 starts from the paper's `k_l_max` = 0.05 d⁻¹, despite the code default of 0.005.

1. What leaf mass does a recruit start with: from a recruit height via ρ, or from a recruit LAI? Left open until we know which the literature supports better.
