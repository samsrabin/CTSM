#### Step 3a: give moss photosynthesis a sub-daily wetness signal

- [x] **Step 3a: give moss photosynthesis a sub-daily wetness signal (carried forward from
  Task 10, 2026-09-01) — SUPERSEDED (Sam, 2026-10-02)** by
  `docs/superpowers/specs/2026-10-02-moss-fwet-subdaily-design.md` and its plan
  `docs/superpowers/plans/2026-10-02-moss-fwet-subdaily.md`. That design splits the
  proxy into liquid (capacity, respiration) and total (CO₂ film, fuel moisture), refreshes
  both sub-daily, and brings in ESCOMP/CTSM#4198. It answers the consumer question
  below: fuel moisture stays a daily read. Done (2026-12-14): that plan is complete, and its Task D refreshes both proxies every timestep (CTSM `6c279f475`). The original text follows for the record.

  > As shipped by Task 10, moss GPP is **constant across the diurnal
  > cycle**, which is a science defect to fix, not a limitation to accept. The cause is that
  > `currentPatch%fwet_moss` is diagnosed once a day: Task 8 confined `UpdateMossFwet` to the
  > daily dynamics sequence because `wrap_btran` overwrites `bc_in%h2o_liqvol_sl(1)` with
  > liquid-only water during the sub-daily canopy flux steps, so calling it from there would
  > silently change the proxy's meaning (`FatesPatchMod.F90:890-897`). Photosynthesis runs
  > sub-daily and reads the stale daily value, so an afternoon rain event does not reach moss
  > until the next day, and both the vcmax scaler and the respiration scaler inherit the same
  > flatness. The fix has to make the top-soil water available sub-daily *without* changing
  > what the proxy means — most likely a separate `bc_in` field carrying total (liquid+ice)
  > top-layer water at canopy-flux frequency, so `UpdateMossFwet` can be called sub-daily and
  > the fire path can keep using the daily value it was designed around. Confirm with Sam
  > which of the two consumers (photosynthesis, fire) should move to sub-daily before
  > implementing — fuel moisture may well want to stay daily.
