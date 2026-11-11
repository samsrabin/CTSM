# A separate growth system for FATES moss, after Druel et al. (2017)

Brainstorm, 2026-11-10. Decisions are Sam's, made on that date, unless noted. Code citations are to `src/fates` as of CTSM `dbdd68bcb`. ORCHIDEE citations are to ORC-HL-VEG commit `b74ae16`. The reference paper is Druel et al. (2017), GMD 10, 4693–4722 (ORC-HL-VEGv1.0), which added non-vascular plants (NVP: mosses and lichens) to ORCHIDEE.

## The problem

- **FATES plant size is built around a tree.** A cohort's only size state is its stem diameter (dbh). Height, target leaf carbon, crown area, sapwood, structure, fine roots and target storage are all allometric functions of dbh, and daily allocation (PARTEH) fills tissues towards those targets.
- **That is already strange for non-woody plants.** A grass has no stem diameter, so for grass dbh is a fictitious size index whose only job is to index the allometric curves. Grass "sapwood" is the whole above- and below-ground stem (`bsap = bagw + bbgw`, `biogeochem/FatesAllometryMod.F90:1102`), and structure works out to exactly 0 (`:1309`).
- **For moss it is stranger still.** Moss has no stem, no wood and no roots, yet the current moss PFT borrows the grass machinery:
  - a pseudo-stem held as sapwood;
  - a storage pool;
  - grass height coefficients (`d2h1` = 0.1812, `d2h2` = 0.6384) with no moss meaning and no moss measurements behind them;
  - leaf carbon pinned to its dbh target, because for non-woody PFTs dbh is pushed up whenever leaf exceeds target (`biogeochem/EDCohortDynamicsMod.F90:1318-1331`).
- **The parameters are hard to constrain.** Height, leaf and crown allometries are tightly coupled, so making moss height and leaf area realistic means fitting several grass-shaped power laws jointly. The literature measures moss in different terms: mat depth, bulk density, biomass per area and LAI.
- **The goal is to simplify:** give moss a growth scheme whose state and parameters are things moss actually has and that the literature reports.

## The proposal: follow Druel et al.

- **Pools:** NVP keep only a leaf pool and a fruit (reproductive) pool. Root, reserve and sapwood pools are dropped. NPP is split 95/5 between leaf and fruit every day, with no allometric targets (Table 2, p. 4697). NVP are evergreen.
- **Stress turnover, Eq. 3 (p. 4696):** NVP have no reserves. Carbon deficits are represented by extra leaf turnover `k_l·b`, where `b` is NVP biomass and `k_l` depends on `d_cum`, a count of stress days (NPP ≤ 0). `k_l` is 0 until `d0` = 20 d, rises linearly to `k_l_max` at `dm` = 60 d, and falls back to 0 at `df` = 130 d. The fall represents acquired resistance.
- **Self-shading turnover, Eq. 4:** buried biomass is turned over to litter at a rate of `b·(exp(l_coef·(LAI − LAI_lim)) − 1)`, with `LAI_lim` = 2.4 and `l_coef` = 0.014. This is what limits standing biomass. The paper states it applies only if LAI > `LAI_lim`; below that the term is zero, not negative.
- **Height from bulk density, Eq. 7 (p. 4699):** `h = b/ρ` with ρ = 0.5×10⁴ gC m⁻³ (the paper calls the result thickness). Druel et al. use it only to set the depth of a soil layer with moss thermal properties. Roughness and snow interaction use the grass formulation.
- **Other values:** SLA = 0.84×10⁻² m² gC⁻¹. Moss litter goes straight below ground. There is no dead-moss pool or density.
- **No background mortality:** ORCHIDEE's gap mortality is zero for every non-tree, non-shrub PFT, C3 grass included (`src_stomate/lpj_gap.f90:184-190`). With dynamic vegetation off, cover and plant density are re-prescribed at every call.
- **What the code adds to the paper:**
  - **`d_cum` counts consecutive stress days.** It goes up by one on each day with NPP below `min_stomate`, a tiny positive number, so days with NPP exactly 0 count. It resets to 0 on any other day (`src_stomate/stomate_season.f90:1223-1229`).
  - **The extra turnover applies to fruit carbon as well as leaf,** at the same rate (`stomate_turnover.f90:733-756`).
  - **`k_l_max` disagrees between paper and code.** Table 2 gives 0.05 d⁻¹ (optimised). The code default is 0.005 (`src_parameters/constantes_var.f90:1137`), which can be overridden at run time via `NPP0_CUMUL_PARAM` (`constantes.f90:2309`). The repository has no run configuration, so the value their runs used can't be confirmed.

## What it means for FATES

### Allocation and pools

- **No dbh and no allometric targets for moss.** 95% of daily NPP goes to leaf and 5% to reproduction. There is no storage and no sapwood, structure or fine-root pool.
- **The reproductive 5% goes to the seed bank,** as all reproductive carbon in FATES does, at 100% per day (`biogeochem/EDPhysiologyMod.F90:2131-2138`).
- **A day with negative NPP takes its carbon from leaf.** What bore on that:
  - **FATES maintenance respiration for moss is leaf dark respiration only.** Moss has no sapwood or fine roots, and FATES computes no maintenance respiration for reproductive tissue. ORCHIDEE charges overdrafts in proportion to each tissue's share of maintenance respiration (`src_stomate/stomate_npp.f90:292-345`), which here would put the whole deficit on leaf anyway.
  - **The reproductive pool is empty by then,** because it moves to the seed bank daily, and the seed bank is shared by every cohort of the PFT.
  - **When it arises:** only when leaf dark respiration exceeds GPP on exposed moss. Under snow, both are exactly 0, so NPP is 0.
- **Removing storage removes things FATES relies on storage for,** and each needs a moss path:
  - every daily carbon deficit is drawn from storage (`parteh/PRTAllometricCarbonMod.F90:591-596`);
  - the storage target fraction divides by `target_store_c` (`:604`), which would be a division by zero;
  - a cohort is terminated when `store_c` < 1e-10 (`biogeochem/EDCohortDynamicsMod.F90:367-368`), so every moss cohort would die the day after it recruits. The other termination test, `sapw + leaf + fnrt < 1e-10`, reduces to a leaf test and suffices;
  - storage relative to the leaf target drives C-starvation mortality and the maintenance-respiration throttle. With storage at zero, mortality would run at its maximum and respiration would drop to zero, so both are switched off for moss (scalar and intercept set to 0).

### Decline: Eq. 3 and Eq. 4

- **Both turnover terms are adopted as Druel et al. wrote them.** Eq. 3 handles stress and Eq. 4 self-shading.
- **`d_cum` lives on the cohort,** not the patch. That makes it cohort state, with:
  - restart support;
  - a copy wherever FATES duplicates a cohort, e.g., when disturbance splits a patch;
  - a value of 0 for recruits;
  - on fusion, the value of whichever parent has the larger total biomass (plants × biomass per plant). A recruit that fuses into an established cohort therefore usually takes that cohort's value.
- **`d_cum` follows the code's consecutive-day reset,** which the paper doesn't specify.
- **`k_l_max` starts at the paper's 0.05 d⁻¹,** with the disagreement with the code's 0.005 noted.
- **This is a large effect in a snowy climate.** A stress run of 130 days or more integrates `k_l` to 0.5 × 110 d × `k_l_max`:
  - at 0.05 d⁻¹ that is 2.75, so moss keeps e⁻²·⁷⁵ ≈ 6% of its biomass, a loss of about 94%;
  - at the code's 0.005 d⁻¹, the loss is about 24%.
- **Snow-covered days count toward `d_cum`,** because NPP is exactly 0 under snow. In the Task 12 Step 3e test run, moss NPP was exactly 0 on 402 of 730 days, which is two winters each well past 130 days.

### Geometry: footprint, LAI and height

- **Each moss plant has a fixed footprint:** a new crown-area-per-plant parameter, 50 cm² to start and tuned later.
- **Moss cover changes only through plant numbers:** down through mortality, up through recruitment.
- **LAI per crown area** = leaf carbon per plant × SLA ÷ footprint.
  - **FATES's SLA depth profile is switched off for moss** by setting `fates_leaf_slatop` equal to `fates_leaf_slamax`, both at the chosen SLA. `tree_lai` then computes exactly this formula in every canopy layer, and there is one LAI to feed Eq. 4. The profile is a shade-acclimation model for vascular canopies, which a moss mat has no reason to inherit.
- **Height** = leaf carbon per area ÷ ρ = LAI ÷ (SLA × ρ). So Eq. 4 limits height through LAI. With Druel's SLA and ρ, an LAI of 3 is a 7 cm mat.
- **Under FATES-SP, height and LAI are taken as given.** Plant number = patch area ÷ footprint, leaf carbon from the prescribed LAI, height as prescribed; ρ is unused. SP exercises none of the growth system, since it skips allocation, turnover and recruitment, so the nocomp tests are its only coverage.
- **Height responds to actual leaf mass, which a dbh scheme can't do.** Under the dbh scheme, leaf is pinned at its target, so any bulk-density height would collapse to another power law in dbh. Here, height drops after turnover or during starvation; after a burn it is cover that drops, because fire kills plants rather than thinning them (see mortality below).
- **Every parameter in the geometry is measured or comes from Druel et al.:** SLA, ρ, `LAI_lim`, `l_coef` and the footprint. There is no leaf or crown allometry left to fit.
- **ρ is the live-moss entry of `fates_fire_FBD`,** SPITFIRE's fuel-bed density for live moss. It is the same physical quantity: mass of living mat per unit volume, pore space included. Druel's `b` is living biomass, so their single ρ is this one. Consequences:
  - `fates_fire_FBD` is indexed by fuel class, not PFT, so every moss PFT shares one density;
  - the moss plan's fire-fuel step (Task 12 Step 6) also sets moss height, and through height, snow burial and GPP. The value chosen there has to work as a height parameter too;
  - FBD is dry biomass and Druel's ρ is carbon, so the height code needs a conversion.
- **Fire being off doesn't change any of this.** FATES transfers every fire parameter unconditionally (`main/FatesInterfaceMod.F90:2802`, `TransferParamsSpitFire`).
- **Dead moss keeps its own `fates_fire_FBD` entry,** used only by fire. Dead moss is the `moss_fines` litter pool, which nothing else gives a depth. It is plausibly denser than live moss, being compressed and partly decomposed; Step 6's literature search should check this. So: two densities, no new parameter.

### Recruitment, mortality and fusion

- **Recruitment is the only way moss cover grows,** fed by the seed bank.
- **Cold start and tests (Sam, 2026-11-11).** FATES's cold start gives moss a token cover, initial density × footprint, under 1% of the patch, and closing it by recruitment takes about 5.8 ÷ r years with r the cover growth rate of open question 1: a spin-up cost in production, and out of reach in a 2-year test. A moss analogue of the nocomp negative-initial-density option starts a closed mat at a given height instead. At least one 2-year test starts closed, so that state is tested; the others start cold, so establishment is tested too.
- **Recruitment is capped at the open area of the layer recruits enter.** FATES creates recruits in the patch's lowest existing canopy layer. The number of moss recruits created in a day is limited to the area of that layer not covered by any cohort, divided by the footprint. So moss recruits are never demoted beneath existing moss, and are never created only to be pushed out of the bottom layer by cohorts already there.
  - Under full competition, moss can still recruit beneath a closed grass canopy, in a lower canopy layer, up to the area that layer has open.
  - Once the layer is full, reproductive carbon stays in the seed bank and decays as usual.
- **Background mortality starts at 0,** as in Druel's code. In FATES this is the per-PFT `fates_mort_bmort` (`biogeochem/EDMortalityFunctionsMod.F90:162`; moss currently carries the grass value, 0.014 yr⁻¹), so it can be raised later without code changes.
- **Fire kills moss plants in proportion to the live moss it consumes (Sam, 2026-11-11).** In the burned patch, fire mortality for moss equals the fraction of the live-moss fuel class SPITFIRE consumes; the survivors keep their leaf, and the dead plants' leaf goes to the combustion flux to the atmosphere, not to litter. So fire reduces cover, through plant number, and the opened area is refilled by recruitment under the cap above. This replaces FATES's non-woody rule, which burns that fraction off every plant and kills none. Both readings send the same carbon to the atmosphere; this one is chosen so that fire resets cover, as it does for trees, at the cost that post-fire recovery runs through recruitment and so depends on recruit size. Non-fire stress (Eq. 3) still thins the mat without killing plants.
- **Moss cohorts fuse on height.** The relative height difference replaces the relative dbh difference in FATES's fusion test, with the same self-loosening tolerance (`biogeochem/EDCohortDynamicsMod.F90:745-749`).
  - With a fixed footprint, height, LAI per crown and leaf carbon per plant are proportional, so this is the same as fusing on any of them.
  - The other fusion gates are unchanged: age, PFT, damage class, canopy layer and new versus established.
  - On fusion, plant numbers add and leaf carbon per plant becomes the plant-weighted mean, from which height is recomputed. Crown area is conserved automatically, so moss skips the crown-area inverse that default fusion uses to reset dbh.
  - Fusion ignores `d_cum`.

### Where it goes in the code

- **PARTEH already gives each cohort its own polymorphic allocation object** (`InitPRTObject`, `biogeochem/EDCohortDynamicsMod.F90:230-279`). The object is chosen today by the global `hlm_parteh_mode`.
- **One PARTEH class for every PFT; moss is a branch on PFT inside its daily routine (Sam, 2026-11-11).** Every cohort keeps the carbon-only object it has today. The 95/5 split and the two turnover terms live in a moss routine that the daily routine dispatches to on entry, where the PFT is already a registered boundary condition (`biogeochem/FatesCohortMod.F90:878`, `parteh/PRTAllometricCarbonMod.F90:429`). No per-PFT class means no change to the restart read, which allocates the object and fills its pools before it reads the PFT (`main/FatesRestartInterfaceMod.F90:3218`, `:3725`, `:3800`).
  - **Moss shares the global organ list, with zero pools.** It uses leaf and repro; fine root, sapwood, storage and structure stay at zero. Restart, history, litter, fusion and mass conservation loop over the global list and need no change.
  - **Eq. 3 and Eq. 4 losses go into the leaf pool's turnover slot,** which the litter code already reads.
  - **Phases 2 and 3 are no-ops for moss.** The three daily calls still arrive.
  - **`d_cum` stays cohort state and reaches the routine as a registered boundary condition,** like PFT and dbh. If the moss routine is to update it, register it in-out, as dbh is.
  - **Moss is rejected under CNP mode** (`hlm_parteh_mode` = 2) at startup. The CNP class has its own daily routine and gets no moss branch.
  - **The moss routine takes the base PARTEH type, not the carbon class,** and finds the leaf and repro indices through the global organ map. Taking the carbon class would make its module and the carbon module use each other.
- **Most of the work is outside PARTEH.** On the order of 15–25 places read moss size from dbh or a leaf target, and each needs a moss branch: crown area and its inverse, SAI, C-starvation mortality, the maintenance-respiration throttle, trimming, dbh correction, fusion, recruitment, cold start, FATES-SP and history size bins.

### Effects of centimetre-scale moss

- **Snow:** moss a few centimetres tall is buried by most snow.
- **Canopy layering:** under full competition, the shortest cohort is demoted first. With centimetre heights that will usually be moss, but not always. In nocomp, moss cohorts tie within FATES's 1 mm height tolerance.
- **CTSM:** the moss patch's canopy height, roughness length and displacement height become centimetre-scale. They may need a floor.
- **Beyond Druel et al.:** they used their height only for soil thermal properties. Using it for snow burial, roughness and light competition is this design's extension.

## Prior art: the NVP reference branch

- Branch `ctsm5.4.028_nvp`, on the `huitang-earth` remote.
- It carried two moss heights:
  - the dbh-based `cohort%height`, used by snow occlusion and canopy layering;
  - a leaf-mass ÷ bulk-density height in a separate `nvp_dz` field (the branch calls it mat thickness), passed to CTSM as a moss-layer depth for soil temperature and snow hydrology.
- An investigating agent reported that `nvp_dz` is fed per-plant leaf carbon, though `NVP_allom` documents it per m² of crown. This hasn't been checked.

## Smaller alternatives considered first

- **Drop only the sapwood:** `fates_allom_agb1 = 0` zeroes the grass stem, because `bagw` ∝ `agb1` (`biogeochem/FatesAllometryMod.F90:2256`). FATES rejects `agb1 ≈ 0` only for woody PFTs (`parteh/PRTParamsFATESMod.F90:751`). This was never run. Expected effects:
  - faster dbh growth per unit carbon;
  - no moss coarse woody debris;
  - leaf-only live-moss fuel;
  - no stem maintenance respiration.
- **Overlay a bulk-density height on the dbh scheme:** keep dbh as an internal index and set height = leaf dry mass ÷ crown area ÷ ρ. Nothing recomputes dbh from height, so this is a modest change.
  - But leaf is pinned to target, so the overlay equals a refit of `d2h1`/`d2h2` except when leaf is below target.
  - It also inherits the grass leaf allometry, under which a recruit has about 0.5 g dry leaf per m² of crown (`treelai` ≈ 0.0065). That gives a height of about 0.1 mm at ρ = 4 kg m⁻³.
- **Both alternatives still leave the joint height, leaf and crown fit.** The separate system replaces it.

## Open questions

1. **What leaf mass does a recruit start with:** from a recruit height via ρ, or from a recruit LAI? Left open until we know which the literature supports better. Whatever it is, recruit mass sets the one rate at which moss cover grows, r = 0.05 × NPP ÷ (recruit leaf mass per unit footprint), and that rate governs both recovery after fire and the climb from a cold start (Sam, 2026-11-11). Recovery sets its value, against observed post-fire moss recovery of years for colonizers to decades for feather moss and Sphagnum (Turetsky et al., 2010, Can. J. For. Res., 40, 1237–1264); the cold start is handled by initialization and spin-up, not by the recruit.
2. **Not yet checked:** that generic FATES code asking a moss cohort for sapwood, structure, fine-root or storage carbon gets a clean zero.

Possibly to revisit later:

- **Make fusion also require similar `d_cum`,** so moss cohorts with very different stress histories stay apart. Without it, the larger-biomass rule sets the merged value. With it, that rule rarely matters, at the cost of more cohorts. Not for now.
