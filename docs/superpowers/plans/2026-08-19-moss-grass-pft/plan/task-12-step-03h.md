#### Step 3h: decide what wets `moss_fines` litter on a patch with no moss foliage

- [x] **Step 3h: decide what wets `moss_fines` litter on a patch with no moss foliage (Sam, 2026-10-23).** Runs immediately after Step 3g. On a patch with no foliage at all, such as the moss patch after the extinction Step 3e diagnosed, the moss total proxy's canopy ingredient has nothing real to read. The host's interception store there sits on the phantom canopy that FATES's 0.1 area-index floor creates (see the upstream-observations entry on `ai_min`). Decision (Sam, 2026-10-26): keep the canopy ingredient at 0 there, so both proxies, and the litter's fuel moisture, follow top-soil saturation and the litter is wetted only through the soil. Explicit dead-moss water content is out of scope. Answers do not change: the step pins the existing branch with unit tests, shown to bite by committed-and-reverted mutations, and documents it in code comments and spec §5 and §6. Because nothing moves, its position relative to Step 8 is conventional, not load-bearing.

  This step has its own implementation plan at `docs/superpowers/plans/2026-10-26-moss-litter-only-wetness.md`.

