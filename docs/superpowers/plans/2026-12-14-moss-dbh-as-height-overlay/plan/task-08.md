### Task 8: Cap moss recruitment at the open area of the layer recruits enter

Recruitment is the only way moss cover grows, and without a cap a closed mat keeps recruiting into a full layer (spec §5.4; companion design, design line 82). For a non-vascular PFT, the recruit count is limited to the open area of the canopy layer recruits enter, `currentPatch%NCL_p`, divided by the footprint; the open area is the layer's capacity less the crown area of every cohort already in it, clamped at 0. Under full competition the cohorts counted include recruits created earlier in the same call; under nocomp there is one PFT per patch.

1. **What the cap leaves is not returned to the seed bank.** Recruitment draws only the mass it uses from `seed_germ`, the germinated pool (`EDPhysiologyMod.F90:2784-2786`), and the rest stays there and decays to litter at `fates_frag_seed_decay_rate` (`FatesSoilBGCFluxMod.F90:806-819`). The companion design's "stays in the seed bank and decays as usual" is true only in that sense; the plan keeps FATES's behaviour and corrects the wording.

**Files (FATES):** `biogeochem/EDPhysiologyMod.F90` (`recruitment`, at the count `:2693`); `biogeochem/EDCanopyStructureMod.F90` (make `CanopyLayerArea` public, or add a public routine beside it that sums layer crown area without recomputing `c_area`); `biogeochem/FatesMossGrowthMod.F90` (`MossRecruitCap`); `test_MossRecruitCap.pf`. Main spec §3, where recruitment is described (orchestrator).

**Interfaces:**
- Produces: `pure function MossRecruitCap(open_area, carea_per_plant) result(n_max)` (`real(r8)`; 0 when `open_area <= 0`).
