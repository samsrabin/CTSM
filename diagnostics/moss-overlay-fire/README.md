# Moss fire mortality check

SPITFIRE kills moss plants in proportion to the live-moss fuel it consumes: a moss cohort's fire mortality is its patch's burnt fraction of the live-moss fuel class, and the plants it kills are those in the patch's burned area. Survivors keep their leaf. `check_moss_fire.py` checks the consequences on a moss run's daily history tape, day by day: moss has fire mortality only on days the live-moss fuel class burns and only after a day with moss plants, and on each day with moss fire mortality, moss plants are not gained net of that day's recruits, and are lost wherever the carbon fire killed implies a clear loss. It also reports how often the site, the live-moss fuel, and moss plants burned. The module docstring gives the reasoning from the code behind every rule below.

## Running it

Use the `ctsm_pylib` conda environment (the script needs numpy, xarray, netCDF4, and cftime):

```
conda run -n ctsm_pylib python check_moss_fire.py LND_IN HISTORY_FILE [HISTORY_FILE ...] [--paramfile FILE] [--tolerance TOL] [--gate-multiple G]
```

- `LND_IN` is the run's `lnd_in`. The script reads `use_fates_sp`, `use_fates_ed_st3`, and `fates_spitfire_mode` from it and, unless `--paramfile` is given, the FATES parameter file from `fates_paramfile`. From the parameter file it takes the moss PFT, the one PFT with `fates_vascular` = 0.
- The history files must hold one record per day and carry `FATES_MORTALITY_FIRE_CFLUX_PF`, `FATES_VEGC_PF`, `FATES_NPLANT_PF`, `FATES_RECRUITMENT_PF`, `FATES_FUEL_BURNT_BURNFRAC_FC`, and `FATES_BURNFRAC`. With the `FatesNvp` testmod these are the daily `*.clm2.h0a.*.nc` files. The files may be given in any order; the records are sorted by time.
- `--tolerance` sets the relative tolerance on the plant loss and the implied loss (see below). The default is 1e-9 on a double-precision tape and 1e-5 if any field read is single precision.
- `--gate-multiple` sets the gate, as a multiple of the tolerance, above which an implied loss must be matched by a plant loss. The default is 100.

For example, from a test's run directory:

```
conda run -n ctsm_pylib python /path/to/diagnostics/moss-overlay-fire/check_moss_fire.py lnd_in *.clm2.h0a.*.nc
```

## What it checks

`FATES_BURNFRAC` is the site's, and `FATES_FUEL_BURNT_BURNFRAC_FC` is read at its live-moss (7th) fuel class; every other field is the moss PFT's, per m² of land. On a day D whose previous calendar day also has a record:

- the **relative plant loss net of recruits** is 1 − (`FATES_NPLANT_PF`[D] − `FATES_RECRUITMENT_PF`[D] ÷ 365) ÷ `FATES_NPLANT_PF`[D−1]. FATES writes the day's recruits multiplied by 365 days per year. Recruitment runs before the day's fire deaths, and nothing else adds moss plants between one day's history and the next, so this is never negative beyond rounding, and it is positive on a day fire kills moss plants;
- the **implied loss** is `FATES_MORTALITY_FIRE_CFLUX_PF`[D] × 86400 ÷ `FATES_VEGC_PF`[D−1]. The flux, in kg m⁻² s⁻¹, is the carbon of the moss plants fire killed that day spread over one day, so this is the fraction of the previous day's moss carbon that fire killed.

The checks:

1. **Fire mortality only where live moss burns,** on every record: moss `FATES_MORTALITY_FIRE_CFLUX_PF` is not nonzero on a day whose live-moss entry of `FATES_FUEL_BURNT_BURNFRAC_FC` is zero. This is an exact comparison: both are exactly zero on a day nothing burns, and the live-moss entry sums non-negative terms, one per patch, so it is nonzero whenever a patch with a nonzero live-moss burnt fraction burns. Those fractions are still in place when history is written: `spawn_patches` leaves the burned patch's patch and fuel burnt fractions on its remaining area (at least 0.1% of it, since a day's disturbance is capped), the new patch starts with both at 0, and patch fusion area-weights both. Nothing resets them before the next day's fire model.
2. **No gain on a fire day,** on each day with moss fire mortality whose previous calendar day also has a record with moss plants: the relative plant loss net of recruits is not below −tolerance.
3. **Plant loss where the fire flux implies one,** on the days check 2 judges: where the implied loss is above the gate (the gate multiple × the tolerance), the relative plant loss net of recruits is above the tolerance. A day whose implied loss is above the tolerance but not above the gate is listed without being judged. A day whose previous day has moss plants but no moss carbon (`FATES_VEGC_PF` ≤ 0) is a violation, since moss plants cannot carry zero carbon, and the implied loss is not defined there.
4. **Fire mortality only on moss that existed the day before,** on each day with moss fire mortality whose previous calendar day also has a record: the previous day's moss `FATES_NPLANT_PF` is above 0. The fire model sets each moss cohort's fire mortality before the day's recruitment, recruits start with none, and cohort fusion conserves plants × fire mortality, so fire kills only plants that existed when the day began. Moss fire mortality after a day with no moss plants is therefore a defect. Checks 2 and 3 do not judge such a day, since the plant loss is not defined there.

The implied loss is only an estimate of the plants lost, hence the gate. It weights each dead plant by its carbon and divides by the site's moss carbon, while the plant loss counts plants. The two agree only when the burned plants carry the site-average moss carbon per plant, which under the moss overlay scales with mat height, so it differs wherever mats of different heights coexist; fire splits a moss patch, so they can. The carbon in the flux also leaves out reproductive tissue, which `FATES_VEGC_PF` includes.

A day with moss fire mortality but no record for its previous day (the first record, or one after a gap in the tape) is listed and not judged by checks 2, 3, and 4. Check 1 judges every record.

`FATES_MORTALITY_PF` cannot show moss fire mortality: nothing sets the per-fire-type mortality it sums, for any PFT. That is why the check reads the fire carbon flux.

The report also gives:

- the number of days with `FATES_BURNFRAC` nonzero. A grass patch can burn alone, so this does not say that moss burned;
- the number of days with the live-moss entry of `FATES_FUEL_BURNT_BURNFRAC_FC` nonzero, and the first such date. This can be nonzero on a day only a non-moss patch burns;
- the number of days with moss `FATES_MORTALITY_FIRE_CFLUX_PF` nonzero, the first such date, and each such day's values, relative plant loss net of recruits, and implied loss.

A run in which moss never has fire mortality passes.

## What it refuses

The script refuses (exit 2) with the reason when:

- there is not exactly one non-vascular PFT (`fates_vascular` = 0) in the parameter file;
- the run is FATES-SP or FATES ST3, or has fire off (`fates_spitfire_mode` = 0): in each, fire never runs, so the run would pass with nothing checked;
- a record is not one day's values, or two records fall on the same day;
- a field is missing, the tape has more than one grid cell, the tape's PFT count differs from the parameter file's, or it has too few fuel classes for the live-moss class;
- a field read is not finite on some record;
- no record has moss plants, since then nothing is checked and a tape without moss would pass;
- the `lnd_in`, the parameter file, or a history file cannot be read or parsed.

## What it reports

For each check, every violation is listed with its date and the values involved, and every day with moss fire mortality is listed with its values.

Exit status:

- 0: no violation. The last line says whether moss ever had fire mortality and, if it did, how many days checks 2, 3, and 4 judged. It also says when a day with moss fire mortality could not be judged for want of a record for its previous day, and when a day's implied loss was above the tolerance but not above the gate.
- 1: at least one violation.
- 2: the inputs were refused; the reason is printed.
- 3: the script failed unexpectedly; the traceback is printed. This says nothing about the model either way.

## Choosing the tolerance and the gate

Plant number and recruitment reach the tape through daily means of area-weighted sums that patch splitting, fusion, and the yearly-rate conversion conserve only to rounding, of order 1e-15 relative. The default tolerance, 1e-9 on a double-precision tape, is far above that. Single-precision storage adds up to 6e-8 per value, so the default on such a tape is 1e-5.

The gate, 100 × the tolerance by default, sits well above the tolerance because the implied loss is carbon-weighted and the plant loss number-weighted. The implied loss is the plant loss from fire times the ratio of the burned plants' carbon per plant to the previous day's site-average moss carbon per plant, and other deaths only add to the plant loss. So on a correct model, check 3 can fail on a day only if the plants fire killed carried more than the gate multiple times the site-average moss carbon per plant.
