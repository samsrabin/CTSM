# Moss recruitment cap check

Moss cover grows only through recruitment, so FATES caps a non-vascular PFT's recruits at the number whose crowns fit in the open area of the canopy layer they enter: the layer's capacity, the patch area, less the crown area of every cohort already in it, clamped at 0. `check_recruit_cap.py` checks the consequences of that cap on a nocomp moss run's daily history tape, day by day: moss crown area never exceeds the moss patch area, and the crown area recruited each day never exceeds the open moss area the previous day ended with. With `--expect-full`, meant for a run that starts with a moss mat covering its patch, it also checks that the mat keeps covering its patch until moss first burns. The module docstring gives the reasoning from the code behind every rule below.

## Running it

Use the `ctsm_pylib` conda environment (the script needs numpy, xarray, netCDF4, and cftime):

```
conda run -n ctsm_pylib python check_recruit_cap.py LND_IN HISTORY_FILE [HISTORY_FILE ...] [--expect-full] [--paramfile FILE] [--tolerance TOL]
```

- `LND_IN` is the run's `lnd_in`. The script reads `use_fates_sp`, `use_fates_ed_st3`, and `use_fates_nocomp` from it and, unless `--paramfile` is given, the FATES parameter file from `fates_paramfile`. From the parameter file it takes the moss PFT (the one PFT with `fates_vascular` = 0) and its footprint A, the crown area of one moss plant (`fates_allom_d2ca_coefficient_max`, which must equal `_min`).
- The history files must hold one record per day and carry `FATES_CROWNAREA_PF`, `FATES_NOCOMP_PATCHAREA_PF`, `FATES_RECRUITMENT_PF`, `FATES_NPLANT_PF`, and `FATES_FUEL_BURNT_BURNFRAC_FC`. With the `FatesNvp` testmod these are the daily `*.clm2.h0a.*.nc` files.
- `--tolerance` sets the allowance in every check, relative to the moss patch area. The default is 1e-9 on a double-precision tape and 1e-5 if any field read is single precision.
- `--expect-full` is for a run whose moss starts as a mat covering its patch, such as the closed-mat moss test. With it, a record before the first-burn cutoff (see check 3) whose moss crown area does not fill its patch is a violation.

For example, from a test's run directory, on a run where moss starts as a token cover:

```
conda run -n ctsm_pylib python /path/to/diagnostics/moss-overlay-recruit-cap/check_recruit_cap.py lnd_in *.clm2.h0a.*.nc
```

and on a run where moss starts as a closed mat:

```
conda run -n ctsm_pylib python /path/to/diagnostics/moss-overlay-recruit-cap/check_recruit_cap.py --expect-full lnd_in *.clm2.h0a.*.nc
```

## What it checks

All values are the moss PFT's, per m² of land. The crown area recruited on a day is `FATES_RECRUITMENT_PF` × A ÷ 365: FATES writes the day's recruits per m² multiplied by 365 days per year, and each recruit's crown is A. The open moss area on a day is max(0, `FATES_NOCOMP_PATCHAREA_PF` − `FATES_CROWNAREA_PF`). In nocomp mode a patch holds one PFT, so the moss patches hold only moss. FATES stops at startup unless a non-vascular PFT's crown-area exponent, `fates_allom_d2bl2` + `fates_allom_blca_expnt_diff`, is 0, so each moss plant's crown area is A at any height.

Checks 1 and 2 judge moss site totals, summed over every moss patch; nothing on the tape is per patch. Fire splits the moss patch, making a new patch from the disturbed area even when the live-moss burn fraction is 0, so a run can have several moss patches. Once area opens in one moss patch, an overfill in another can be masked in the totals. And since recruits are capped per patch, the totals could also fail check 2 on a correct model once one moss patch is overfilled while another is open, which already requires the cap to have failed.

1. **Crown area within patch area,** on every record: `FATES_CROWNAREA_PF` does not exceed `FATES_NOCOMP_PATCHAREA_PF` by more than the tolerance × `FATES_NOCOMP_PATCHAREA_PF`. Crown area on a record with no moss patch area fails.
2. **Recruited area within the previous day's open area,** on every record whose previous calendar day also has a record: the crown area recruited on the day does not exceed the previous day's open moss area by more than the tolerance × the previous day's `FATES_NOCOMP_PATCHAREA_PF`. The first record, and any record after a gap in the tape, is skipped; the report counts these, and lists those with moss recruitment. Between one day's history and the next day's recruitment, moss patch area does not change and moss crown area changes only through that day's non-disturbance mortality (every rate in `dndt`), which can only lower it. So this check holds on every day without moss mortality, whether or not the layer is full; on a day moss plants die, recruits may also fill the crown area those plants left, so a run with moss mortality can fail it on such a day without breaking the cap.
3. **Fill,** with `--expect-full` only: `FATES_CROWNAREA_PF` ≥ `FATES_NOCOMP_PATCHAREA_PF` × (1 − tolerance) on every record before the first-burn cutoff. The cutoff is the first record whose live-moss fuel class (the 7th) of `FATES_FUEL_BURNT_BURNFRAC_FC` is nonzero, since a fire that burns moss can kill or defoliate it; that record and every later one are not judged, and the report names the cutoff date. The live-moss class can be nonzero on a day only a non-moss patch burns, so the cutoff can come early, which errs toward judging fewer days. A judged record with no moss patch area is a violation.

The report also gives, for information:

- the number of days with moss recruitment;
- the largest recruited crown area on a day whose previous day's moss crown area filled its patch (to within the tolerance);
- the largest excess of crown area over patch area;
- the smallest ratio of moss crown area to patch area;
- the largest relative change in moss `FATES_NPLANT_PF` from the first record.

## What it refuses

The script refuses (exit 2) with the reason when:

- there is not exactly one non-vascular PFT (`fates_vascular` = 0) in the parameter file, or the moss footprint is not a single value (`fates_allom_d2ca_coefficient_min` not equal to `_max`);
- the run is FATES-SP or FATES ST3, where recruitment never runs, or not in nocomp mode, where `FATES_NOCOMP_PATCHAREA_PF` does not give the area moss can occupy;
- a record is not one day's values, or two records fall on the same day;
- a field is missing, the tape has more than one grid cell, the tape's PFT count differs from the parameter file's, or it has too few fuel classes for the live-moss class;
- a field read is not finite on some record;
- no record has moss patch area, since then nothing is checked and a tape without moss would pass;
- the `lnd_in`, the parameter file, or a history file cannot be read or parsed.

## What it reports

For each check, every violation is listed with its date and the values involved.

Exit status:

- 0: no violation. The last line gives the number of days with moss recruitment and, with `--expect-full`, the number of records on which moss crown area filled its patch. It also says when check 2 compared no day (a tape with no two consecutive days) and when check 3 judged no record (a tape whose first record is already at the first-burn cutoff).
- 1: at least one violation.
- 2: the inputs were refused; the reason is printed.
- 3: the script failed unexpectedly; the traceback is printed. This says nothing about the model either way.

## Choosing the tolerance

The default, 1e-9 of the moss patch area on a double-precision tape, is far above the rounding of a sum of patch areas, of order 1e-15 of the total, and far below the crown area one day's recruitment adds where the layer is open. Single-precision storage adds up to 6e-8 per value, so the default on such a tape is 1e-5.
