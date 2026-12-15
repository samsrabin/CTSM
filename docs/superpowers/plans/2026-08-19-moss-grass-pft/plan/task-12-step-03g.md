#### Step 3g: make the moss proxies' canopy ingredient the filled fraction of canopy storage

- [x] **Step 3g: make the moss proxies' canopy ingredient the filled fraction of canopy storage (Sam, 2026-10-23).** The canopy ingredient is CTSM's wetted fraction, `(liqcan/liqcanmx)^(2/3)`, capped at `maximum_leaf_wetted_fraction` = 0.05. The cap binds once the store is about 1% full, so interception never moves the proxies. Raising the cap would change canopy evaporation for every PFT. Instead, CTSM passes FATES canopy liquid and snow and their storage capacities, and FATES forms `liqcan/liqcanmx` for the liquid proxy and `max(liqcan/liqcanmx, snocan/snocanmx)` for the total, with a snow-buried patch reading 0 and 1 respectively. `fwet` is left alone.

  **Ordering is load-bearing: this runs before Step 8**, for the reason Step 3f did. Step 8 tunes the wetness window against the proxies' distribution, and this step lets the canopy ingredient win `max(soil, canopy)` for the first time. Run Step 8 first and its tuning is against a distribution this step then moves. Step 8's note that the clean area-fraction rescaling holds "throughout this run, CTSM capping the canopy wetted fraction at 0.05" stops holding once this lands.

  This step has its own implementation plan, three tasks with a review gate between each, at `docs/superpowers/plans/2026-10-23-moss-canopy-storage-fraction.md`.

