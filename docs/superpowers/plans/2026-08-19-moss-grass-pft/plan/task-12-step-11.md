#### Step 11: make moss moisture visible in the fuel functional test

- [ ] **Step 11 (formerly 6): make moss moisture visible in the fuel functional test (carried forward
  from Task 9, 2026-09-01).** The test cannot currently show it. `FatesTestFuel.F90` passes
  `fuel_moisture(time, fuel_model)` to `WriteFireData`, and that is
  `average_moisture_notrunks` — the loading-weighted mean over every non-trunk class — so
  the two moss classes appear only as a constant buried inside an average, and a moss
  moisture regression would have to shift that average enough to be noticed in a plot.
  Three small pieces:
  (a) add a `(time, litter_class, fuel_model)` per-class moisture array in `FatesTestFuel.F90`
  and register it in `WriteFireData` (`testing/tests/functional/fire/shr/FatesTestFireMod.F90`)
  — all three dimensions already exist in the output file and are used by `fuel_loading`
  and `frac_loading`, so no new dimension is needed;
  (b) add a per-class moisture plot to `testing/tests/functional/fire/fuel/fuel_test.py`,
  reusing the 8-class litter-class names and colors already in `plot_barchart`;
  (c) replace the driver's fixed `test_fwet_moss = 0.5_r8` with a value that varies over the
  365-day run, or the moss lines are flat by construction and show nothing.
  Worth doing because it is the only way the functional suite displays what Task 9 added:
  one figure showing flat moss lines against the classes tracking the Nesterov index.
