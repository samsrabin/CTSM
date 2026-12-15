#### Step 0: check the assumptions

- [ ] **Step 0 (orchestrator).**
  - Confirm the phase-1 order: the `leaf_c0` snapshot at `:470` is taken before the turnover replacement (`:556-584`) and the storage draw (`:591-596`), and `net_alloc` is updated from `leaf_c(1) − leaf_c0(1)` only (`:954-955`). The draw therefore takes from `leaf_c(1)`, which holds all moss leaf only while moss has one leaf age class; the startup check below requires it.
  - Derive the respiration baserate. Spec §5.6 (B4) converts Druel's `fm_resp`, 2.57 × 10⁻³ gC gC⁻¹ d⁻¹ at 0 °C, by dividing by 86,400 s d⁻¹, by leaf N:C, and by FATES's leaf maintenance-respiration temperature factor at 0 °C under `ryan1991`, CTSM's default (`namelist_defaults_ctsm.xml:2706`). That factor includes the Q10 term `1.5^((25 − 20)/10)` and the Arrhenius factor normalized to 25 °C (`LeafBiophysicsMod.F90:1939`, `:1948-1950`); the spec gives 2.905e-6 gC gN⁻¹ s⁻¹ at N:C 0.04. Recompute it from the code. If the result differs from 2.905e-6 by more than 1%, stop and report to Sam: the spec's number is then wrong and the choice of reference is his.
  - Choose the module for `recruit_canopy_trim` so that `EDPhysiologyMod` and `PRTParamsFATESMod` can both use it without a dependency cycle, and tell the implementer.
  - Confirm that the moss column has one leaf age class and `fates_phen_leaf_habit` evergreen.
