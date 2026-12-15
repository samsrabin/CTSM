#### Step 0: check the solve

- [ ] **Step 0 (orchestrator).** Confirm that for moss the Ci residual uses only the film conductance (`LeafBiophysicsMod.F90:1192-1211`), so `gs` set after the solve cannot feed back on carbon; that `gs` for moss reaches `rs_z` through `gstoma` (`FatesPlantRespPhotosynthMod.F90:878`, `:896`); and that `lb_params` is the route by which `LeafBiophysicsMod` receives `moss_co2_film_min` (`FatesInterfaceMod.F90:1594-1596`, `:2326`).
