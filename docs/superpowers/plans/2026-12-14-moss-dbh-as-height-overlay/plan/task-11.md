### Task 11: Does Eq. 4 ever act?

A science check that the spec asks for after implementation (spec §5.8; Sam, 2026-12-04). Whether self-shading turnover removes any leaf depends on the leaf longevity and on the model's own NPP, so it is measured in the implemented model, not calculated beforehand. At the 550-day longevity, Eq. 4 needs an annual-mean NPP of about 170 gC m⁻² yr⁻¹ to act on the mean (spec §5.3). The answer feeds Task 14's choice of longevity.

**Files:** Create `diagnostics/YYYY-MM-DD-moss-eq4-check/` (dated when written) with a script and README.

**Interfaces:**
- Consumes: Tasks 6 and 7's history variables, including Task 6's `FATES_MOSS_LONGEVITY_TURNOVER_PF`; `FATES_NPP_PF`, `FATES_LEAFC_PF`, `FATES_CROWNAREA_PF`, `FATES_MOSS_HEIGHT`.
- Produces: for Task 14, whether and when Eq. 4 removed leaf, its share of total leaf loss, and moss LAI against `LAI_lim`.
