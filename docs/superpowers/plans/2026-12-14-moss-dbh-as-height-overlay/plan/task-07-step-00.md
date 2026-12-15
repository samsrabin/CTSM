#### Step 0: check the LAI

- [ ] **Step 0 (orchestrator).** Confirm that `treelai` is restarted and set at cohort creation (`Create`'s `call tree_lai_sai(leaf_c, this%pft, this%c_area, this%n,` in `FatesCohortMod.F90`, and `ccohort%treelai = this%rvars(ir_treelai_co)%r81d(io_idx_co)` in `FatesRestartInterfaceMod`), so the rate never reads an unset value on a recruit's first day or after restart.
