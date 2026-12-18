# Moss carbon-stress leaf loss check

A moss cohort counts its consecutive days with NPP at or below zero (`d_cum`) and, once the count is past an onset, loses an extra fraction k_l(d_cum) of its leaf each day (Druel et al. 2017, Eq. 3): zero up to and including d0, rising linearly to k_l_max at dm, falling linearly to zero at df, and zero from then on. `check_stress_turnover.py` checks that on a run's daily history tape, day by day and over each run of stress days. The module docstring gives the reasoning from the code behind every rule below.

## Running it

Use the `ctsm_pylib` conda environment (the script needs numpy, xarray, netCDF4, and cftime):

```
conda run -n ctsm_pylib python check_stress_turnover.py LND_IN HISTORY_FILE [HISTORY_FILE ...] [--paramfile FILE] [--tolerance TOL]
```

- `LND_IN` is the run's `lnd_in`. The script reads d0, dm, df, and k_l_max from it (`fates_moss_stress_onset_days`, `fates_moss_stress_peak_days`, `fates_moss_stress_end_days`, and `fates_moss_stress_turnover_max`), along with `use_fates_moss`, `use_fates_sp`, `use_fates_ed_st3`, `fates_parteh_mode`, and, unless `--paramfile` is given, the FATES parameter file from `fates_paramfile`.
- The history files must hold one record per day and carry `FATES_MOSS_DCUM_PF`, `FATES_MOSS_STRESS_TURNOVER_PF`, `FATES_LEAFC_PF`, `FATES_NPLANT_PF`, `FATES_NPP_PF`, `FATES_RECRUITMENT_PF`, and `FATES_NPLANT_SZPF`. With the `FatesNvp` testmod these are the daily `*.clm2.h0a.*.nc` files.
- `--tolerance` sets the relative error above which a day (check 3) or a stress run (check 4) fails. The default is 1e-9 on a double-precision tape and 1e-5 if any field read is single precision.

For example, from a test's run directory:

```
conda run -n ctsm_pylib python /path/to/diagnostics/moss-overlay-stress/check_stress_turnover.py lnd_in *.clm2.h0a.*.nc
```

## What it checks

Each check uses only records with moss (`FATES_NPLANT_PF` > 0), and a check that compares a day with the day before uses only days whose previous day is on the tape with moss on both.

1. **d_cum steps:** `FATES_MOSS_DCUM_PF` is the previous day's value + 1 on a day whose `FATES_NPP_PF` is at or below zero, and 0 on a day whose `FATES_NPP_PF` is above zero. The NPP that decides a day is on that day's own record.
2. **Where the loss is non-zero:** `FATES_MOSS_STRESS_TURNOVER_PF` is non-zero exactly where d0 < d_cum < df (both strict) and exactly zero elsewhere.
3. **Per-day fraction:** wherever k_l(d_cum) > 0, the day's fraction `FATES_MOSS_STRESS_TURNOVER_PF` × 86400 ÷ `FATES_NPLANT_PF`, divided by the previous day's `FATES_LEAFC_PF` ÷ `FATES_NPLANT_PF`, equals k_l(d_cum) computed from the `lnd_in` values. The comparison is per plant because the day's mortality lowers the plant count between the leaf the loss acts on and the day's record, while a plant's leaf is unchanged from the previous day's record to the moment of the loss.
4. **Per stress run:** every run of consecutive stress days is listed with its start date, length, range of d_cum, and the sum and the product of (1 − fraction) of its per-day fractions, next to the same quantities computed from k_l over the same days. A run with a fraction on every count where k_l > 0 is judged against the sum and product of k_l over all those counts. With whole-number d0, dm, and df the sum is (df − d0) ÷ 2 × k_l_max.

## What it refuses

The script refuses (exit 2) with the reason when:

- there is not exactly one non-vascular PFT (`fates_vascular` = 0) in the parameter file;
- the run is FATES-SP or ST3, does not use moss, or uses CNP allocation (`fates_parteh_mode` other than 1), where excess respiration makes `FATES_NPP_PF` differ from the NPP that decides a stress day;
- moss can be grazed (`fates_landuse_grazing_rate` × the moss `fates_landuse_grazing_palatability` > 0 for some land-use class), or the moss PFT is not evergreen (`fates_phen_leaf_habit` other than 1), since either changes leaf between the previous day's record and the day's loss;
- a record is not one day's values, or two records fall on the same day;
- a field is missing, the tape has more than one grid cell, or the tape's PFT count differs from the parameter file's;
- no record has moss, or no two consecutive days both have moss;
- a record shows more than one moss cohort: moss plants in more than one size class of `FATES_NPLANT_SZPF`, or a `FATES_MOSS_DCUM_PF` that is not a whole number;
- the `lnd_in`, the parameter file, or a history file cannot be read or parsed.

Several moss cohorts in one size class with equal counts cannot be seen on the tape. They arise when a disturbance such as fire splits the moss patch, and check 3 then holds only as far as the cohorts' mortality on the day is the same.

## What it reports

For each of checks 1 to 3, every violation is listed with its date and the values involved. Check 3 also prints the number of days compared and the largest relative error. On a day with moss recruitment (`FATES_RECRUITMENT_PF` > 0) the new plants count in `FATES_NPLANT_PF` but carry no stress loss, and on fusing they can bring a different count, so violations on such days are marked `recruit` and do not fail the check. A stress run with recruitment on a day where k_l > 0 is not judged.

Exit status:

- 0: no unmarked violation in checks 1 to 3, and no judged stress run outside the tolerance. The last line says so when check 3 compared no day or check 4 judged no run.
- 1: at least one unmarked violation, or a judged stress run outside the tolerance.
- 2: the inputs were refused; the reason is printed.
- 3: the script failed unexpectedly; the traceback is printed. This says nothing about the model either way.

## Choosing the tolerance

Checks 1 and 2 are exact. The identity in check 3 is exact up to rounding: on a double-precision tape the relative error is of order 1e-14, well below the 1e-9 default. Single-precision storage adds up to 6e-8 per value, about 2.4e-7 over the four values in the ratio, so the default on such a tape is 1e-5.
