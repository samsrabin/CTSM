# Moss with leaf and reproductive pools only, and a bulk-density height

Brainstorm, 2026-11-10. Started from Druel et al. (2017), GMD 10, 4693–4722 (ORC-HL-VEGv1.0). The question was how hard it would be to give the FATES moss PFT only leaf and reproductive carbon pools, and to replace the dbh-based height with one from a constant bulk density, possibly with separate live and dead densities. Code citations are to `src/fates` as of CTSM `dbdd68bcb`.

Short version: dropping moss's sapwood takes one parameter, deriving height from a bulk density is a modest code change, and dropping storage is a real design job. Druel et al. did compute a bulk-density moss height, but used it only for soil thermal properties, not for snow burial, roughness or light competition.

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
- **Size of the job:** most of those failures can be fixed with parameters or a guard. The real work is deciding where a negative-carbon day goes, and what kills moss, once storage is gone. Druel's Eq. 3 is one candidate.

## 2. Height from bulk density is feasible, and smaller than it sounds

- Nothing recomputes dbh from a cohort's height. The only height-to-dbh conversions start from the recruit height, the prescribed height in FATES-SP mode, or inventory files. So dbh can stay as an internal size index while moss's height is overwritten with leaf dry mass ÷ crown area ÷ ρ.
- **The code change:**
  - one height helper with a moss branch, called at the five places height is set: the daily update, fusion, dbh correction and cohort creation;
  - the trimming gate, which compares height to the recruit height (`EDPhysiologyMod.F90:832`);
  - recruit height turns into the parameter that sets recruit dbh;
  - possibly a floor on the canopy height, roughness length and displacement height sent to CTSM.
- `h_allom` itself has to stay a function of dbh, because the leaf and stem allometries call it and use its derivative.
- **The catch:** for a non-woody PFT, dbh is pushed up whenever leaf carbon exceeds its target (`EDCohortDynamicsMod.F90:1318-1331`). So leaf never exceeds target, and at target a bulk-density height is just another power law in dbh: the closed form Task 11 derived. Picking `d2h1`/`d2h2` to match ρ gets you the same height with no code. The code version differs only when leaf is below target: after turnover, after a burn, or while moss is starving, as it currently is.

## 3. Neither route removes the allometry fit

- At the current allometry a moss recruit carries about 0.5 g of dry leaf per m² of crown (that is what `treelai` 0.0065 means).
- Any bulk-density height is therefore tiny: about 0.1 mm at ρ = 4 kg m⁻³ for a recruit, and only about 9 mm at the size whose grass-curve height is 1 m.
- With Druel's ρ (about 10 kg dry m⁻³) and a realistic mat of about 200 gC m⁻² (their p. 4695), you get roughly 4 cm.
- So realistic mat heights still depend on realistic leaf mass per crown area, which is Task 12 Step 4's leaf and crown fit. Bulk density replaces `d2h1`/`d2h2` as the height parameter; it doesn't make the fit unnecessary.

## 4. Live versus dead density

- Dead moss is the `moss_fines` litter pool, and nothing in FATES gives it a depth. The only geometric quantities for either moss class are the SPITFIRE fuel-bed densities `fates_fire_FBD` (classes 7 and 8, both 4.0 kg m⁻³ now, Task 12 Step 6's parameter).
- A live-moss ρ is physically the same quantity as the live-moss FBD and could be one parameter. A dead-moss ρ would have no consumer other than its FBD.

## 5. Effects of short moss

- **Snow:** a millimetre-to-centimetre moss is buried by almost any snow, which is presumably what we want.
- **Canopy layering:** under full competition moss is always the shortest cohort and is demoted first. In nocomp, moss cohorts tie within FATES's 1 mm height tolerance.
- **CTSM:** the moss patch's canopy height, roughness and displacement height become millimetre-scale.

## 6. The NVP reference branch

- It carried two moss heights: the dbh-based `cohort%height`, which snow occlusion and canopy layering use, and a leaf-mass ÷ bulk-density height in a separate `nvp_dz` field (NVP calls it mat thickness), which goes to CTSM as a moss-layer depth for soil temperature and snow hydrology.
- An investigating agent reports that `nvp_dz` is fed per-plant leaf carbon, though `NVP_allom` documents per-m²-of-crown. Not checked.

## Open questions

1. Does moss height need to respond to actual leaf mass (shrinking after fire or starvation)? If not, choosing `d2h1`/`d2h2` from ρ gives a bulk-density height with no code.
2. Keep storage, i.e. leaf + storage + reproduction? That's parameter-only. Or go with Druel's leaf + reproduction, which means designing a carbon-deficit sink and a death rule?
