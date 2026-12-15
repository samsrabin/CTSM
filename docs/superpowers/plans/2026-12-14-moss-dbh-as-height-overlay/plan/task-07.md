### Task 7: Self-shading turnover (Eq. 4)

A second loss, the one that limits standing biomass: when a moss cohort's LAI per crown area exceeds `LAI_lim`, it loses `exp(l_coef × (LAI − LAI_lim)) − 1` of its leaf per day; at or below `LAI_lim` the loss is 0, not negative (companion design, "Self-shading turnover"). `LAI_lim` is 2.4 and `l_coef` 0.014. The LAI is the cohort's `treelai`, which at turnover time holds the previous day's end-of-day value (`clmfates_interfaceMod.F90:1706`, `EDCanopyStructureMod.F90:1735-1737`); a one-day lag in a loss that acts on a slowly growing mat is accepted.

**Files:** as Task 6's, for two more reals and two more history variables; `FatesMossGrowthMod.F90`; `test_MossSelfShading.pf`. Main spec §8 and §9 (orchestrator).

**Interfaces:**
- Consumes: Task 6's `extra_leaf_turnover` argument and module.
- Produces: `pure function MossSelfShadingTurnoverRate(lai, lai_lim, l_coef) result(rate)` (`real(r8)`, d⁻¹). Namelist reals `fates_moss_selfshade_lai_lim` and `fates_moss_selfshade_coef`. History `FATES_MOSS_SELFSHADE_TURNOVER_PF` (kg m⁻² s⁻¹), kept separate from the longevity and Eq. 3 losses because Task 11 asks whether it ever acts (spec, "Outputs to save"), and `FATES_MOSS_TREELAI_PF` (m² m⁻², crown-area-weighted mean `treelai` of moss cohorts, the LAI Eq. 4 reads).
