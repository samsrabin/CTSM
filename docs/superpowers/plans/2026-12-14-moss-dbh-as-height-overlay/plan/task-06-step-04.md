#### Step 4: CTSM namelist and testmod

- [ ] **Step 4 (implementer).** Plumb the four reals through CTSM as `fates_moss_vcmax_fwet_thresh` is, with defaults 0.005, 20, 60, and 130. Range checks in `controlMod`: `0 ≤ k_l_max ≤ 1`, and `0 ≤ d0 < dm < df`. Each definition entry's description states its range and units, and that the default `k_l_max` follows Druel's supplement and code rather than Table 2's 0.05 (spec, "Decline"). Append both history variables to `FatesNvp` with `hist_fincl1 +=`. Build, review, and commit CTSM (pointer, `fxtag`, ticks).
