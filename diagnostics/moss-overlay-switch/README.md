# Moss overlay switch checks

Under the moss overlay, a moss plant's dbh is its mat height in cm, its leaf carbon is linear in that height, it keeps no storage, and its crown area is one footprint A at any height. `check_overlay_switch.py` judges, record by record on one moss run's daily history tape, the consequences of that which can be read from the tape. It takes its mode from `use_fates_sp` in `lnd_in`: a FATES-SP run gets the SP checks, any other run the nocomp checks. The module docstring gives the reasoning from the FATES code behind every rule below.

`compare_to_pre_overlay.py` compares every record of a moss run's history with the run of the same test from before the overlay, and judges whether the test changed, whether every moss variable changed, whether every non-moss PFT in the run changed, and, in nocomp tests, whether the soil column changed. Its module docstring gives its reasoning in the same way.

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
- **(R) Recruit size.** On every record with moss `FATES_RECRUITMENT_PF` > 0, `FATES_RECRUITMENT_CFLUX_PF` ÷ `FATES_RECRUITMENT_PF`, the carbon per recruit, equals k × h_min to the relative tolerance. A recruit at trim 0.8 would give 0.8 of the value, and any non-leaf pool would raise it. Two things can change the ratio before the history write. Fire kills no moss plants (fire mortality is 0 for a non-woody PFT), but after recruitment it burns leaf from the surviving non-woody cohorts, the day's recruits included, which lowers the carbon per recruit. And the day's recruits can leave the count only when a demotion or promotion splits their cohort or demotes it below the lowest canopy layer. So records with `FATES_BURNFRAC` > 0, and records with moss `FATES_MORTALITY_TERMINATION_PF` > 0 together with `FATES_DEMOTION_CARBONFLUX` > 0 or `FATES_PROMOTION_CARBONFLUX` > 0, are skipped and counted. On a judged record whose previous calendar day has a record with no moss plants, every moss plant is that day's recruit, so `FATES_MOSS_HEIGHT` must also equal h_min; the report counts these records, and there may be none.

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
- **(H2) The draw resets dbh to the remaining leaf.** On every deficit day, leaf per plant is on the identity, |leaf per plant − k × H| ≤ tolerance × k × H; and on every deficit day whose previous calendar day is in the window with moss, height falls (by at least the day's turnover share of its height, which is far above the tolerance). A deficit day without such a previous day (often the run's first record) has its identity judged but not its fall; the report counts these days.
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
- the history files given have no records;
- two records fall on one date, or a record is not one day's values;
- the tape has more than one grid cell, or a PFT count different from the parameter file's;
- a field is missing, or a field read has a non-finite or fill value on some record;
- no record has moss plants (moss `FATES_NPLANT_PF` > 0), so that a tape without moss cannot pass. In nocomp mode, if some record has moss `FATES_MORTALITY_CSTARV_PF` > 0, the script first judges and reports (S) and (C), and a violation there gives exit 1 instead: the most likely defect (C) looks for, a storage cull of the cold-start cohort on its first day, would leave no record with moss at all. Then the last line names the violations and says that no record has moss plants; without a violation the refusal stands, and its line also names any undecidable (C) records with their dates and c;
- the `lnd_in`, the parameter file, or a history file cannot be read or parsed.

In nocomp mode it also refuses when:

- the run does not start from one cold-start moss cohort: `finidat` or `nrevsn` is not blank, `use_fates_inventory_init` is true, or the earliest record does not start at 0 days (the tape's time counts days from the run's start, so a later start means files from the run's start were not given). A missing `finidat` or `nrevsn` counts as blank, and a missing `use_fates_inventory_init` as false. The run's start type is not checked, since the second leg of an ERS test is a continue run whose files follow the startup leg's;
- patches can be split by land-use change or harvest (`use_fates_luh` true, `fates_harvest_mode` other than `'no_harvest'`), which can make a second moss cohort the window does not see;
- `use_fates_nocomp` is false, `use_fates_ed_st3` or `use_fates_tree_damage` is true, `fates_parteh_mode` is not 1, or `fates_regeneration_model` is not `'default'` (under the TRS a PFT whose `fates_allom_dbh_maxheight` is above 15 cm, moss included, follows the tree reproduction rule);
- `fates_seeddisp_cadence` is not 0 or the moss `fates_recruit_seed_supplement` is not 0, since then `FATES_SEEDS_IN_PF` is not moss's own production;
- the moss column lacks `fates_allom_hmode` 3 with `fates_allom_d2h2` 1, `fates_phen_leaf_habit` 1, `fates_trim_limit` 1, or `fates_alloc_store_priority_frac` 0, or r is 1 or more;
- k = `fates_allom_d2bl1` ÷ (`fates_c2b` × `fates_allom_d2h1`) is not finite and positive;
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

## compare_to_pre_overlay.py

Switching moss onto the overlay should change every test whose surface dataset has moss: every moss variable, other PFTs' values through the shared soil column and canopy, and, in the nocomp tests, the soil column itself through moss LAI and height. A test's BASELINE comparison sees only the last file of each history tape, so a field that changes during the run but matches on that record (for example, one that is 0 in both runs on a snow-covered day) is listed there as unchanged. `compare_to_pre_overlay.py` instead compares every record of the daily `h0a` and 12-hourly `h1a` tapes of one run (the new run) with the run of the same test from before the overlay (the reference).

The two runs share test, machine, compiler, namelist, and every source file but the FATES code and the moss parameter file, so any difference comes from FATES. Values are therefore compared exactly: a tolerance would only hide small real changes, and "unchanged" has to mean bit-for-bit identical for a claim that something changes to be judged false.

### Running it

Use the `ctsm_pylib` conda environment (the script needs numpy, netCDF4, and cftime). From the new test's run directory:

```
conda run -n ctsm_pylib python /path/to/diagnostics/moss-overlay-switch/compare_to_pre_overlay.py . --reference REFDIR
```

where `REFDIR` is the run directory (`.../run`) of the same test from before the overlay, with every history file the run wrote.

In each run directory the script reads `lnd_in`, every `lnd.log.*` (gzipped or not; an ERS run has one per leg), and the history files named exactly `*.clm2.h0a.YYYY-MM-DD-SSSSS.nc` and `*.clm2.h1a.YYYY-MM-DD-SSSSS.nc`, which leaves out restart-history files and the `.base` and `.cprnc.out` files CIME leaves beside a tape's last file. Files are paired by the part of their name after `.clm2.`, and one pair is open at a time. Every history field (every variable with a time dimension, apart from `time`, `time_bounds`, and the record bookkeeping variables `mcdate`, `mcsec`, `mdcur`, `mscur`, `nstep`, `date_written`, and `time_written`) is compared whole, record by record. A record is dated by the middle of its averaging interval.

### What it compares

- A field *changes* if any value differs between the runs on any record of any paired file, compared exactly, with NaN equal to NaN and the history fill value equal only to itself.
- A field is *zero in both runs* if every value on every record of both runs is exactly 0.
- *Moss variables* are the moss column (the PFT with `fates_vascular` 0) of every field with a `fates_levpft` dimension, on both tapes, and every field whose name begins `FATES_MOSS_`.
- *Other PFTs' values* are the other columns of the `fates_levpft` fields. A non-moss PFT is *present* if its `FATES_NOCOMP_PATCHAREA_PF` is above 0 on any record of either run. Patch area is used, not plant number, because plants can die out while patch area stays fixed by the configuration; and not "any nonzero column", because some per-PFT fields are written for every PFT whether or not it is in the run (`FATES_ELONG_FACTOR_PF` and `FATES_DROUGHT_STATUS_PF` are site-level states copied to every PFT, and `FATES_BTRAN_PF` is accumulated for every PFT on every vegetated patch).
- Fields on combined per-PFT dimensions (`fates_levscpf`, `fates_levlupft`, and the like) are not decoded; they count only toward (E1).

### What it checks

Each claim is a violation (exit 1) when it fails:

- **(E1) The test changes:** at least one field on either tape changes.
- **(E2) Every moss variable changes:** every moss variable changes, is zero in both runs, or is on the script's list of moss variables identical in both runs by construction. A moss variable that is unchanged, not zero in both runs, and not on the list is a violation, listed with its tape and whether it is constant in each run; whether it is another by-construction case is a judgment for a person, and if it is, it belongs on the list with its reason.
  - Zero in both runs by construction: on the SP tapes, the moss mortality, recruitment, seed-production (e.g. `FATES_SEEDS_IN_PF`; not the seed pools, which are on the list as below), and fire fields, since SP runs neither the demographic dynamics nor fire; in the nocomp tests, moss `FATES_MORTALITY_HYDRAULIC_PF`, since moss hydraulic-failure mortality is off in both moss parameter files.
  - On the list, on the `h0a` tape of every test: moss `FATES_NOCOMP_PATCHAREA_PF`, the area of the patches labeled moss, fixed by the surface dataset's PFT fractions under fixed biogeography (nocomp hands disturbed area back to PFTs in those fractions, and SP has no disturbance); and moss `FATES_ELONG_FACTOR_PF`, which is 1 on every record for an evergreen PFT, as moss is in both parameter files.
  - Also on the list, on the SP `h0a` tapes, where they are fixed by the prescribed SP inputs and the moss patch area: moss `FATES_NOCOMP_NPATCHES_PF` (an SP run keeps one moss patch); `FATES_DROUGHT_STATUS_PF` and `FATES_MEANLIQVOL_DROUGHTPHEN_PF`, which keep their cold-start values because SP never runs phenology; `FATES_CROWNAREA_PF` and `FATES_CANOPYCROWNAREA_PF`, since SP sets the moss cohort's crown area to the patch area and nothing recomputes it; and `FATES_SAI_PF` and `FATES_MOSS_HEIGHT`, which SP sets from the prescribed inputs.
  - Also on the list, on the SP `h0a` tapes: `FATES_MOSS_FINES` and the moss column of `FATES_SEED_BANK_PF`, `FATES_SEEDLING_POOL_PF`, and `FATES_UNGERM_SEED_BANK_PF`. Under SP a cold start (`init_patches`) sets every litter and seed pool to the unset sentinel `fates_unset_r8` (−1e36, not the history fill value), and nothing integrates them, since `ed_integrate_state_variables`, recruitment, and patch dynamics are all skipped under SP. `terminate_cohorts` can still add a culled moss cohort's leaf and reproductive tissue to the moss fines (`SendCohortToLitter`), but any such addend is lost to rounding against −1e36. So these fields carry a sum of sentinels in both runs, not physical values.
  - Moss `FATES_LAI_PF` on the SP tapes is deliberately not on the list: it is recomputed each step from leaf carbon that the overlay builds through a different SLA and crown area, so its last bits may differ.
- **(E3) Other PFTs' values change:** in a test with a present non-moss PFT, each such PFT has at least one `fates_levpft` field whose column changes. In a test with no present non-moss PFT (a surface dataset with only bare ground and moss) the claim does not apply, and the report says so.
- **(E4) Soil column fields change, nocomp only:** when `use_fates_sp` is false, each of `TSOI`, `SOILLIQ`, `SOILICE`, and `SOILPSI` changes. On SP tapes their status is reported for information only.

### What it refuses

The script refuses (exit 2) with the reason when:

- either directory lacks `lnd_in`, an `lnd.log.*`, or any `h0a` file, or has two history files whose names share the part after `.clm2.`;
- the two runs are not the same test: the test name, the first five dot-separated fields of the tapes' `case_id` attribute (test type and options, grid, compset, machine and compiler, testmods), differs, or a `case_id` has fewer than six fields or differs between files of one run. The compiler is part of the name, which matters because a gnu run compared with an intel run would differ everywhere;
- the two `lnd_in` files differ in any namelist entry other than `fates_paramfile` (comments are ignored);
- the two runs' sets of paired file names differ, or a pair differs in its variable names, types, dimensions and their sizes, `time` units or calendar, or `time` and `time_bounds` values. A field added or removed between the two runs is refused, naming it;
- the moss parameters the runs read cannot be established, or do not show a new run on the overlay and a reference from before it. `fates_paramfile` may point into a checkout that has moved since the run, so the script reads what each run logged instead: the `Parameter: <name>` blocks of `fates_vascular`, `fates_allom_lmode`, `fates_allom_d2bl2`, and `fates_allom_blca_expnt_diff` in every `lnd.log.*`, with one `data:` line per PFT. It refuses if a block is missing, has a data-line count different from the tapes' `fates_levpft` size, or differs between the logs of one run; unless exactly one PFT has `fates_vascular` 0, at the same index in both runs; unless the new run's moss values are `fates_allom_lmode` 2, `fates_allom_d2bl2` 1, and `fates_allom_blca_expnt_diff` −1 (to the logs' six decimals); and unless the reference's moss values are not all three;
- neither run has a record with moss plants (moss `FATES_NPLANT_PF` > 0 on the `h0a` tape), or only one does, since then the comparison says nothing about the overlay;
- the `h0a` tape lacks a field the claims need: `FATES_NPLANT_PF` and `FATES_NOCOMP_PATCHAREA_PF`, and in nocomp mode the four soil fields;
- a history file has no records;
- an input cannot be read or parsed.

### What it reports

For each claim, its outcome. For every moss variable and every soil field, whether it changed and, if it did, the date and time of the first differing record and the largest absolute difference with its date (differences involving NaN or the fill value are counted separately). The moss variables zero in both runs, and those on the constant-by-construction list, each marked if it nevertheless changed (information, not a violation). For each present non-moss PFT, the fields whose column changed. For information, the numbers of other fields (neither per-PFT nor moss) that changed and that did not.

Exit status:

- 0: every applicable claim holds. The last line gives the numbers of moss variables changed, zero in both runs, and constant by construction, and says when (E3) did not apply.
- 1: at least one claim fails; the last line names the failed claims and fields.
- 2: the inputs were refused; the reason is printed.
- 3: the script failed unexpectedly; the traceback is printed. This says nothing about the model either way.
