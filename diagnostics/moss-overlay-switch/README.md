# Moss overlay switch checks

Under the moss overlay, a moss plant's dbh is its mat height in cm, its leaf carbon is linear in that height, it keeps no storage, and its crown area is one footprint A at any height. `check_overlay_switch.py` judges, record by record on one moss run's daily history tape, the consequences of that which can be read from the tape. It takes its mode from `use_fates_sp` in `lnd_in`: a FATES-SP run gets the SP checks, any other run the nocomp checks. The module docstring gives the reasoning from the FATES code behind every rule below.

## check_overlay_switch.py

### Running it

Use the `ctsm_pylib` conda environment (the script needs numpy, xarray, netCDF4, and cftime):

```
conda run -n ctsm_pylib python check_overlay_switch.py LND_IN HISTORY_FILE [HISTORY_FILE ...] [--paramfile FILE] [--tolerance TOL]
```

- `LND_IN` is the run's `lnd_in`. The script reads `use_fates_sp` from it; in nocomp mode also the start and configuration settings listed under "What it refuses"; and, unless `--paramfile` is given, the FATES parameter file from `fates_paramfile`.
- The history files are the run's daily `*.clm2.h0a.*.nc` files (with the `FatesNvp` testmod). In nocomp mode give all of them: the checks need the run from its start.
- `--tolerance` sets the relative tolerance of every comparison. The default is 1e-9 on a double-precision tape and 1e-5 if any field read is single precision, which only the SP mode accepts.

For example, from a test's run directory:

```
conda run -n ctsm_pylib python /path/to/diagnostics/moss-overlay-switch/check_overlay_switch.py lnd_in *.clm2.h0a.*.nc
```

### What it checks

From the parameter file the script takes the moss PFT (the one PFT with `fates_vascular` = 0) and its footprint A (`fates_allom_d2ca_coefficient_max`, which must equal `_min`). Both modes need every moss plant's crown area to be A at any height, which holds when the moss crown-area exponent `fates_allom_d2bl2` + `fates_allom_blca_expnt_diff` is 0, so the script requires the moss column to have `fates_allom_lmode` 2, `fates_allom_d2bl2` 1, and `fates_allom_blca_expnt_diff` −1. FATES's startup check requires the first two for moss but not the exponent, so this refusal is the only guard on it.

All fields are per m² of land. "Per plant" means a moss total ÷ moss `FATES_NPLANT_PF` on the same record. FATES dynamics run once a day and the history is updated right after them, so each daily record holds that day's post-dynamics values.

#### Nocomp mode

Leaf per plant on the overlay at height H (m) is k × H, with k = `fates_allom_d2bl1` ÷ (`fates_c2b` × `fates_allom_d2h1`), and a recruit is `fates_recruit_height_min` (h_min) tall, so its leaf is k × h_min. With the moss parameter file k is 0.025 kgC m⁻¹ and a 2 cm recruit carries 5e-4 kgC. Every moss cohort has canopy trim 1: cold-start cohorts and recruits start at 1, and with `fates_trim_limit` 1 trimming cannot lower it.

Judged on every record:

- **(S) Storage.** Moss `FATES_STOREC_PF` is exactly 0. With no storage cushion every source of moss storage is 0. A cohort whose deficit outruns its leaf can end its last day with negative storage, but it is culled for running out of leaf before history is written. The report gives the largest |value|.
- **(C) Carbon starvation.** Moss `FATES_MORT_CSTARV_CONT_CFLUX_PF` is exactly 0 on every record, and no moss carbon-starvation cull is a storage cull. FATES culls a cohort as carbon-starved when its leaf + sapwood + fine root falls below 1e-10 kgC, when its storage falls below 1e-10 kgC (moss with no storage cushion is exempt), or when its total biomass is negative, and moss `FATES_MORTALITY_CSTARV_PF` counts all three. The script tells them apart by the carbon each culled plant carried: under 1e-10 kgC for a leaf cull, the whole leaf for a storage cull. That carbon is not on the tape per PFT, but D = `FATES_MORTALITY_CFLUX_CANOPY` + `FATES_MORTALITY_CFLUX_USTORY` − Σ over PFTs of `FATES_MORTALITY_CFLUX_PF` is the day's termination carbon over every PFT and termination type, since the site-level fluxes include it and the per-PFT ones do not. The judged quantity is c = max(0, D − 1e-12 × S) × 86400 ÷ (moss `FATES_MORTALITY_CSTARV_PF` ÷ 365), kgC per culled moss plant, with S the sum of the absolute values of the terms of D (the allowance for rounding). On every record with moss `FATES_MORTALITY_CSTARV_PF` > 0:
  - if moss `FATES_MORTALITY_TERMINATION_PF` is not 0, moss terminations of other types add to D, so the record is skipped and counted;
  - otherwise c below 1e-6 kgC passes, 1e4 times the most a leaf cull carries;
  - c at or above 1e-6 kgC is undecidable if some non-moss PFT has `FATES_MORTALITY_CSTARV_PF` or `FATES_MORTALITY_TERMINATION_PF` above 0 that day, since its terminations may be in D, and a violation otherwise.

  Without moss's storage exemption every moss cohort would be culled on its first day, carrying its whole leaf, so a storage cull is caught at its first occurrence. A storage cull of plants with between 1e-10 and 1e-6 kgC of leaf would pass, but such a cohort escaped the cull on every earlier day, so its storage was positive at those days' history writes, which (S) reports. D bounds the moss cull carbon from above unless a cohort is culled for negative total biomass the same day, so a storage cull offset by an equal or larger overdraft that day would be missed. The report lists every record with moss carbon-starvation mortality, with its date, the moss plants culled per m², D, c, and the outcome.
- **(R) Recruit size.** On every record with moss `FATES_RECRUITMENT_PF` > 0, `FATES_RECRUITMENT_CFLUX_PF` ÷ `FATES_RECRUITMENT_PF`, the carbon per recruit, equals k × h_min to the relative tolerance. A recruit at trim 0.8 would give 0.8 of the value, and any non-leaf pool would raise it. The day's recruits can leave the count before history only when fire burns their leaf or a demotion or promotion splits their cohort, so records with `FATES_BURNFRAC` > 0, and records with moss `FATES_MORTALITY_TERMINATION_PF` > 0 together with `FATES_DEMOTION_CARBONFLUX` > 0 or `FATES_PROMOTION_CARBONFLUX` > 0, are skipped and counted. On a judged record whose previous calendar day has a record with no moss plants, every moss plant is that day's recruit, so `FATES_MOSS_HEIGHT` must also equal h_min; the report counts these records, and there may be none.

**The single-cohort window.** `FATES_MOSS_HEIGHT` is the crown-area-weighted mean height of the moss cohorts, counting a recruit on the day it is made, and moss NPP and seed are totals over moss cohorts, so deficit days and falls in height can be read off the tape only while there is one moss cohort. A nocomp cold start has one, and a second comes from recruitment, from a fire splitting the moss patch, or from a demotion splitting the cohort. The window runs from the first record and ends before the first record that has:

- moss `FATES_RECRUITMENT_PF` > 0;
- `FATES_BURNFRAC` > 0 (site-wide, so a fire that burns only grass also ends it);
- moss `FATES_CROWNAREA_PF` not below moss `FATES_NOCOMP_PATCHAREA_PF` (a full layer, where demotion can split the cohort);
- `FATES_MOSS_HEIGHT` at or above `fates_allom_d2h1` × `fates_allom_dbh_maxheight`, above which height stops following dbh; or
- no record for its previous calendar day, since a day missing from the files could hold any of these.

Each of these errs toward judging fewer days. The report gives the window's last date, what ended it, and how many records lie outside it. In the window the checks use only records with moss plants, and a check comparing a record with the previous day uses only pairs of consecutive calendar days that are both in the window and both have moss.

**The extension day.** If the window ends at a record u with moss `FATES_RECRUITMENT_PF` > 0, u is judged too, by (H1), (H2), and (G), with the height and leaf of the window's cohort (the mat) backed out of the moss totals. On u the moss cohorts are the mat and the day's recruits, which were made after the day's turnover, growth, and seed release and are never fused with the mat on the day they are made. Every moss plant's crown area is A, so `FATES_MOSS_HEIGHT` on u is the plant-weighted mean of the mat's height and h_min. With N the moss `FATES_NPLANT_PF` on u and n_rec = moss `FATES_RECRUITMENT_PF` ÷ 365 the day's recruits:

- the mat's height is H_mat = (N × `FATES_MOSS_HEIGHT` − n_rec × h_min) ÷ (N − n_rec);
- the mat's leaf per plant is (moss `FATES_LEAFC_PF` − n_rec × k × h_min) ÷ (N − n_rec);
- moss `FATES_NPP_PF` leaves out new cohorts, so its sign is the mat's.

u is judged only when its previous calendar day is a window record with moss; u has `FATES_BURNFRAC` 0, moss `FATES_CROWNAREA_PF` below moss `FATES_NOCOMP_PATCHAREA_PF`, and `FATES_MOSS_HEIGHT` and H_mat under the height cap; (R) judged u and it passed (which confirms the recruits' leaf); N − n_rec is at least half the previous day's moss `FATES_NPLANT_PF` (a mat culled that day would leave N − n_rec at the rounding level); and H_mat and the mat's leaf per plant are positive. Otherwise the report says which conditions failed. The subtraction amplifies rounding by F_H = N × `FATES_MOSS_HEIGHT` ÷ ((N − n_rec) × H_mat) in height and F_L = moss `FATES_LEAFC_PF` ÷ ((N − n_rec) × the mat's leaf per plant) in leaf; on u the relative tolerance of the fall and rise tests and the absolute term of (G) are multiplied by F_H, and the relative tolerance of the leaf identity by max(F_H, F_L). No later record can be judged this way: from the next day the recruits' own NPP, turnover, and seed are in the moss totals.

**Deficit days and falls.** A deficit day is a record whose moss `FATES_NPP_PF` is below 0; NPP of exactly 0, as under snow, is not a deficit. With one cohort its sign is the sign of the carbon balance that decides whether the day's deficit is drawn from leaf, unless NPP is at the rounding level of GPP and respiration, so every (H1) or (H2) violation also prints moss `FATES_NPP_PF` and `FATES_GPP_PF`. A fall is a height below the previous day's × (1 − tolerance), and a rise one above it × (1 + tolerance). Judged in the window and on the extension day (where the height is H_mat and leaf per plant is the mat's):

- **(H1) Height falls only on deficit days.** Every fall is on a deficit day. Outside the deficit draw nothing in the window lowers the cohort's dbh.
- **(H2) The draw resets dbh to the remaining leaf.** On every deficit day, leaf per plant is on the identity, |leaf per plant − k × H| ≤ tolerance × k × H; and on every deficit day whose previous calendar day is in the window with moss, height falls, by at least the day's turnover share of the leaf. A deficit day without such a previous day (often the run's first record) has its identity judged but not its fall; the report counts these days.
- **(G) Growth only after refill, and r of growth to seed.** On every pair of consecutive window days, and on the extension day, seeds per plant (`FATES_SEEDS_IN_PF` on day t × 86400 ÷ moss `FATES_NPLANT_PF` on day t−1) equal r ÷ (1 − r) × k × max(0, H_t − H_t−1), where r is `fates_recruit_seed_alloc` + `fates_recruit_seed_alloc_mature` if the previous day's dbh, H_t−1 ÷ `fates_allom_d2h1`, is above `fates_recruit_seed_dbh_repro_threshold`, and `fates_recruit_seed_alloc` otherwise. On a day that is not a deficit day, leaf is first refilled to its target at the unchanged dbh, and only what is left grows leaf and height together, with r of it going to seed that is released the same day; on a deficit day seeds must be 0. The allowed difference is the tolerance × the larger of the two + r ÷ (1 − r) × k × 1e-13 × H_t−1, the second term covering rounding in the difference of two daily-mean heights. Also, on every window record and the extension day with seeds above 0, leaf per plant is on the identity as in (H2): a day with growth ends with leaf at its target, which shows the day's turnover loss was refilled before growth.

**Expected coverage of growth.** The first growth day ends the window at the next record: its seed germinates the next day, and any germinated seed makes a recruit cohort. So growth itself is judged on at most two days per run, the first growth day and the extension day if its conditions hold; on every other window pair (G) judges refill-only and deficit days, whose predicted seed is 0. The report lists the dates on which (G) judged growth (a rise) and says so when there were none.

For information the report also gives the smallest and largest leaf per plant ÷ (k × H) in the window. Values below 1 are expected on days whose carbon balance did not cover the day's turnover, including every snow-covered day: leaf falls below the height's leaf, and height waits for the next deficit or growth day, since moss height has no downward step on other days.

#### SP mode

On every record with moss patch area (moss `FATES_NOCOMP_PATCHAREA_PF` > 0); the rest are skipped and counted:

- **(P1) Plant number.** Moss `FATES_NPLANT_PF` × A equals moss `FATES_NOCOMP_PATCHAREA_PF` to the relative tolerance: SP sets the plant number to the patch area ÷ one plant's crown area, which is A at any dbh.
- **(P2) Flat SLA.** Moss `FATES_LAI_PF` equals 1000 × `fates_leaf_slatop` × moss `FATES_LEAFC_PF` to the relative tolerance of the larger (both 0 passes). With `fates_leaf_slatop` equal to `fates_leaf_slamax` the SLA profile is flat, so LAI is leaf per crown area × SLA and SP's leaf from LAI is its exact inverse.

The SP mode reads only `FATES_NPLANT_PF`, `FATES_NOCOMP_PATCHAREA_PF`, `FATES_LAI_PF`, and `FATES_LEAFC_PF`, so it does not need the nocomp mode's fields, several of which are not on the SP tapes. Moss dbh is not on the tape, so whether it equals the prescribed height in cm is not judged.

### What it refuses

The script refuses (exit 2) with the reason when:

- there is not exactly one non-vascular PFT, the moss footprint is not a single value, or the moss crown-area exponent is not 0 (`fates_allom_lmode` 2, `fates_allom_d2bl2` 1, `fates_allom_blca_expnt_diff` −1);
- two records fall on one date, or a record is not one day's values;
- the tape has more than one grid cell, or a PFT count different from the parameter file's;
- a field is missing, or a field read has a non-finite or fill value on some record;
- no record has moss plants (moss `FATES_NPLANT_PF` > 0), so that a tape without moss cannot pass. In nocomp mode, if some record has moss `FATES_MORTALITY_CSTARV_PF` > 0, the script first judges and reports (S) and (C), and a violation there gives exit 1 instead: the most likely defect (C) looks for, a storage cull of the cold-start cohort on its first day, would leave no record with moss at all. Then the last line names the violations and says that no record has moss plants; without a violation the refusal stands, and its line also names any undecidable (C) records with their dates and c;
- the `lnd_in`, the parameter file, or a history file cannot be read or parsed.

In nocomp mode it also refuses when:

- the run does not start from one cold-start moss cohort: `finidat` or `nrevsn` is not blank, `use_fates_inventory_init` is true, or the earliest record does not start at 0 days (the tape's time counts days from the run's start, so files from the start of a run are missing). A missing `finidat` or `nrevsn` counts as blank, and a missing `use_fates_inventory_init` as false. The run's start type is not checked, since the second leg of an ERS test is a continue run whose files follow the startup leg's;
- patches can be split by land-use change or harvest (`use_fates_luh` true, `fates_harvest_mode` other than `'no_harvest'`), which can make a second moss cohort the window does not see;
- `use_fates_nocomp` is false, `use_fates_ed_st3` or `use_fates_tree_damage` is true, `fates_parteh_mode` is not 1, or `fates_regeneration_model` is not `'default'` (under the TRS a PFT whose `fates_allom_dbh_maxheight` is above 15 cm, moss included, follows the tree reproduction rule);
- `fates_seeddisp_cadence` is not 0 or the moss `fates_recruit_seed_supplement` is not 0, since then `FATES_SEEDS_IN_PF` is not moss's own production;
- the moss column lacks `fates_allom_hmode` 3 with `fates_allom_d2h2` 1, `fates_phen_leaf_habit` 1, `fates_trim_limit` 1, or `fates_alloc_store_priority_frac` 0, or r is 1 or more;
- a field read is single precision, since (G) differences consecutive heights.

In SP mode it also refuses a moss `fates_leaf_slatop` different from `fates_leaf_slamax`.

### What it reports

Every violation is listed with its date and the values involved. The nocomp report also gives the window and the extension day as described above, the numbers of deficit days, falls, and growth days in the window, the number of deficit days whose fall could not be judged, and the dates on which (G) judged growth. The SP report gives, for information, the number of records judged and skipped and the largest relative deviation of each check, with its date.

Exit status:

- 0: no violation. In nocomp mode the last line says when a check judged nothing (no judged recruitment, an empty window, no deficit day, or no growth day) and when the extension day was not judged, with the failed condition; in SP mode it gives the number of records each check judged.
- 1: at least one violation; the last line names the checks and dates. A violation takes precedence over an undecidable record.
- 2: the inputs were refused; the reason is printed.
- 3: the script failed unexpectedly; the traceback is printed. This says nothing about the model either way.
- 4: no violation, but at least one (C) record was undecidable; the last line names those records' dates. This keeps such a record from reading as a pass.

### Choosing the tolerance

The default, 1e-9 relative on a double-precision tape, is far above the rounding of the few operations behind each value. Single-precision storage adds up to 6e-8 per value, so the default on such a tape is 1e-5; only the SP mode accepts one.
