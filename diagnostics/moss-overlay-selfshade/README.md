# Moss self-shading leaf loss check

A moss cohort whose leaf area per crown area (`treelai`) exceeds a limit LAI_lim loses an extra fraction r(LAI) = exp(l_coef × (LAI − LAI_lim)) − 1 of its leaf each day (Druel et al. 2017, Eq. 4), and nothing at or below the limit. The rate on a day reads the `treelai` the previous day ended with. `check_selfshade_turnover.py` checks that on a run's daily history tape, day by day. On a FATES-SP run, where turnover never runs, it checks instead that both moss self-shading fields are 0 on every day. The module docstring gives the reasoning from the code behind every rule below.

## Running it

Use the `ctsm_pylib` conda environment (the script needs numpy, xarray, netCDF4, and cftime):

```
conda run -n ctsm_pylib python check_selfshade_turnover.py LND_IN HISTORY_FILE [HISTORY_FILE ...] [--expect-inactive] [--paramfile FILE] [--tolerance TOL]
```

- `LND_IN` is the run's `lnd_in`. The script reads LAI_lim and l_coef from it (`fates_moss_selfshade_lai_lim` and `fates_moss_selfshade_coef`), along with `use_fates_moss`, `use_fates_sp`, `use_fates_ed_st3`, and, unless `--paramfile` is given, the FATES parameter file from `fates_paramfile`.
- The history files must hold one record per day and carry `FATES_MOSS_SELFSHADE_TURNOVER_PF`, `FATES_MOSS_TREELAI_PF`, `FATES_NPLANT_PF`, `FATES_LAI_PF`, `FATES_CROWNAREA_PF`, `FATES_LEAFC_PF`, `FATES_RECRUITMENT_PF`, `FATES_MOSS_DCUM_PF`, and `FATES_NPLANT_SZPF`; a FATES-SP run needs only the first three. With the `FatesNvp` testmod these are the daily `*.clm2.h0a.*.nc` files.
- `--tolerance` sets the relative error above which a day fails check 1 or check 3. The default is 1e-9 on a double-precision tape and 1e-5 if any field read is single precision.
- `--expect-inactive` is for runs whose plan expectation is that Eq. 4 never acts, such as the default-parameter nocomp moss tests. With it, a record anywhere on the tape whose moss `FATES_MOSS_SELFSHADE_TURNOVER_PF` is not 0 is a violation. It changes nothing on a FATES-SP run, whose check already requires the loss to be 0. A refusal (exit 2) stops the script before this check, so it was then not evaluated.

For example, from a test's run directory, on a run where Eq. 4 is meant to act (or where nothing is expected either way), and on a FATES-SP run:

```
conda run -n ctsm_pylib python /path/to/diagnostics/moss-overlay-selfshade/check_selfshade_turnover.py lnd_in *.clm2.h0a.*.nc
```

and on a run where Eq. 4 is expected never to act:

```
conda run -n ctsm_pylib python /path/to/diagnostics/moss-overlay-selfshade/check_selfshade_turnover.py --expect-inactive lnd_in *.clm2.h0a.*.nc
```

## What it checks

### A run with dynamics

The identities need a single moss cohort, and moss recruitment ends that: a recruit is a separate cohort that cannot fuse with older ones on its recruitment day and may stay separate afterwards, and with several cohorts `FATES_MOSS_TREELAI_PF` is a crown-area-weighted mean whose weights change from day to day. So checks 1 to 3 judge only the window of records before the first record with moss recruitment (`FATES_RECRUITMENT_PF` > 0 for moss), and the report gives the window's last date and how many records it leaves out. On a run that recruits moss in its first year, the window cannot see an ERS test's restart (CIME's `COMPARE_base_rest` covers that).

Each check uses only records with moss (`FATES_NPLANT_PF` > 0), and a check that compares a day with the day before uses only days whose previous day is on the tape, in the window, with moss on both.

The script checks the recorded diagnostic (rate × leaf, which `MossMaintTurnover` sets before it calls `PRTMaintTurnover`), not that the loss was taken from the leaf pool.

1. **LAI carry-over:** `FATES_MOSS_TREELAI_PF` equals the previous day's `FATES_LAI_PF` ÷ `FATES_CROWNAREA_PF`. For one moss cohort the right side is the `treelai` the previous day ended with, so this checks that the rate reads it. It cannot be judged on a run's first day.
2. **Where the loss is non-zero:** `FATES_MOSS_SELFSHADE_TURNOVER_PF` is non-zero exactly where `FATES_MOSS_TREELAI_PF` > LAI_lim and exactly zero elsewhere. Days whose `FATES_MOSS_TREELAI_PF` is within rounding of LAI_lim are listed and not judged.
3. **Per-day fraction:** wherever r(`FATES_MOSS_TREELAI_PF`) > 0, the day's fraction `FATES_MOSS_SELFSHADE_TURNOVER_PF` × 86400 ÷ `FATES_NPLANT_PF`, divided by the previous day's `FATES_LEAFC_PF` ÷ `FATES_NPLANT_PF`, equals r computed from the `lnd_in` values. The comparison is per plant because the day's mortality lowers the plant count between the leaf the loss acts on and the day's record, while a plant's leaf is unchanged from the previous day's record to the moment of the loss.
4. **After the window, one direction only:** on a record with moss whose `FATES_MOSS_TREELAI_PF` is above LAI_lim by more than rounding, `FATES_MOSS_SELFSHADE_TURNOVER_PF` is above 0, since a crown-area-weighted mean above the limit means some cohort it averages was above it and lost leaf. The other direction does not follow there: a mean at or below the limit can hide a cohort above it.

The report also gives, for information, the largest `FATES_MOSS_TREELAI_PF` and the number of days with non-zero self-shading loss, in the window and on the whole tape. The last line of a pass always gives the counts of days with non-zero loss. Without `--expect-inactive`, a pass on a run where Eq. 4 never acted on a judged day in the window says so in its last line, since that makes the pass vacuous for a run meant to exercise Eq. 4.

With `--expect-inactive`, a record anywhere on the tape whose moss `FATES_MOSS_SELFSHADE_TURNOVER_PF` is not 0 is also a violation, and a pass says that the loss was 0 on every record. A `FATES_MOSS_TREELAI_PF` above LAI_lim is not by itself a violation: within the rounding band the recorded value can sit just above the limit while the rate read one at or below it, and outside the band a value above the limit with no loss already fails check 2 or 4.

### A FATES-SP run

`FATES_MOSS_TREELAI_PF` and `FATES_MOSS_SELFSHADE_TURNOVER_PF` are exactly 0 on every record. A non-finite value there is a violation.

## What it refuses

The script refuses (exit 2) with the reason when:

- there is not exactly one non-vascular PFT (`fates_vascular` = 0) in the parameter file;
- the run is ST3 or does not use moss;
- with dynamics, moss can be grazed (`fates_landuse_grazing_rate` × the moss `fates_landuse_grazing_palatability` > 0 for some land-use class), or the moss PFT is not evergreen (`fates_phen_leaf_habit` other than 1), since either changes leaf between the previous day's record and the day's loss;
- a record is not one day's values, or two records fall on the same day;
- a field is missing, the tape has more than one grid cell, or the tape's PFT count differs from the parameter file's;
- `FATES_NPLANT_PF` is not finite on some record; with dynamics, also the moss `FATES_RECRUITMENT_PF` on some record, or another field read on a record with moss;
- no record has moss (FATES-SP); with dynamics, no record before the first moss recruitment has moss, or no two consecutive days before it both have moss;
- with dynamics, a record in the window shows more than one moss cohort: moss plants in more than one size class of `FATES_NPLANT_SZPF`, or a `FATES_MOSS_DCUM_PF` that is not a whole number;
- the `lnd_in`, the parameter file, or a history file cannot be read or parsed.

Several moss cohorts in one size class with equal stress-day counts, such as copies of one cohort in patches split by disturbance, cannot be seen on the tape; checks 1 to 3 then hold only as far as those cohorts stay alike.

## What it reports

For each check, every violation is listed with its date and the values involved. Checks 1 and 3 also print the number of days compared and the largest relative error.

Exit status:

- 0: no violation. On a run with dynamics the last line gives the number of days with non-zero self-shading loss, out of the days with moss, in the window and on the whole tape, and with `--expect-inactive` says that the loss was 0 on every record. It also says when check 1 compared no day; when Eq. 4 never acted on a day judged in the window, so check 3 compared nothing (not said with `--expect-inactive`, which is meant for such runs); and when Eq. 4 acted but check 3 compared nothing, because every such day lacked a previous day with moss and leaf in the window (for example the run's first day).
- 1: at least one violation, including, with `--expect-inactive`, any record with non-zero moss `FATES_MOSS_SELFSHADE_TURNOVER_PF`.
- 2: the inputs were refused; the reason is printed.
- 3: the script failed unexpectedly; the traceback is printed. This says nothing about the model either way.

## Choosing the tolerance

Each record value is a few products and a daily mean of a value that is constant through the day, so on a double-precision tape its relative error is of order 1e-14, well below the 1e-9 default; single-precision storage adds up to 6e-8 per value, so the default on such a tape is 1e-5. Check 1 uses that relative tolerance alone.

Check 3 adds an absolute allowance, because just above the limit r is a small difference: rounding in the recorded `treelai` moves r by about l_coef × exp(l_coef × (LAI − LAI_lim)) × the rounding, and exp(x) − 1 computed directly, as the model and the script both do, is off by up to an ulp of exp(x). The allowance bounds the recorded `treelai`'s relative error by 1e-13 (double) or 1e-6 (single) and the error of the two exp(x) − 1 computations by 1e-15. The allowance, not the relative tolerance, decides days whose LAI exceeds the limit by less than about 1e-4 of the LAI on a double-precision tape, or a tenth of it on a single-precision one. The same bound on the recorded `treelai` sets the band around LAI_lim that checks 2 and 4 leave unjudged. Checks 2 and 4 and the SP check are otherwise exact.
