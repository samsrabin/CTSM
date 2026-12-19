# Does moss self-shading ever remove leaf?

A moss cohort whose leaf area per crown area (`treelai`) exceeds a limit LAI_lim loses an extra fraction exp(l_coef × (LAI − LAI_lim)) − 1 of its leaf each day (Druel et al. 2017, Eq. 4), and nothing at or below the limit. Whether that ever happens depends on the leaf longevity and on the model's own NPP, so it is measured on a run rather than computed beforehand. `check_moss_eq4.py` reads a moss run's daily history tape and reports, for each calendar year, whether and when Eq. 4 removed leaf, its share of moss leaf loss, moss LAI against LAI_lim, annual moss NPP beside the NPP above which Eq. 4 acts on the annual mean, and the trend of moss leaf carbon toward steady state. "Eq. 4 never acts" is a finding, not a failure: the script exits 0 either way. The module docstring gives what each history field holds and how each figure is computed.

## Running it

Use the `ctsm_pylib` conda environment (the script needs numpy, xarray, netCDF4, and cftime):

```
conda run -n ctsm_pylib python check_moss_eq4.py LND_IN HISTORY_FILE [HISTORY_FILE ...] [--paramfile FILE]
```

- `LND_IN` is the run's `lnd_in`, for a case its `CaseDocs/lnd_in`. The script reads `use_fates_sp`, `use_fates_ed_st3`, `use_fates_moss`, LAI_lim (`fates_moss_selfshade_lai_lim`), and `fates_regeneration_model` from its `&clm_inparm` group and, unless `--paramfile` is given, the FATES parameter file from `fates_paramfile`.
- From the parameter file (JSON or netCDF) it takes the moss PFT, the one PFT with `fates_vascular` = 0, and that PFT's `fates_leaf_slatop`, `fates_leaf_slamax`, `fates_recruit_seed_alloc`, `fates_recruit_seed_alloc_mature`, `fates_recruit_seed_dbh_repro_threshold`, `fates_turnover_leaf_canopy`, and `fates_turnover_leaf_ustory`.
- The history files must hold one day's values per record and carry `FATES_MOSS_SELFSHADE_TURNOVER_PF`, `FATES_MOSS_LONGEVITY_TURNOVER_PF`, `FATES_MOSS_STRESS_TURNOVER_PF`, `FATES_MORTALITY_CFLUX_PF`, `FATES_NPP_PF`, `FATES_MOSS_TREELAI_PF`, `FATES_LEAFC_PF`, `FATES_CROWNAREA_PF`, and `FATES_MOSS_HEIGHT`. With the `FatesNvp` testmod these are the daily `*.clm2.h0a.*.nc` files. A file may hold any number of records, and the files may be given in any order; the records are sorted by date.

For example, with `CASE` set to the case directory and short-term archiving on:

```
conda run -n ctsm_pylib python /path/to/diagnostics/2026-12-18-moss-eq4-check/check_moss_eq4.py $CASE/CaseDocs/lnd_in $(cd $CASE && ./xmlquery --value DOUT_S_ROOT)/lnd/hist/*.clm2.h0a.*.nc
```

## Years and records

Each record belongs to the calendar year of the day its `time_bounds` cover, not of its `time`, which for a daily mean is the next day's midnight; so the last record of a year written as 365 daily means is counted in that year, not the next. Each year's figures sum or average over the records present, and each year's number of records is printed. A year with fewer records than its calendar has days is marked "(partial)", as the first and last years of a run that does not start and end on 1 January are. A partial year's sums cover only part of the seasonal cycle, and its means are weighted toward the season it covers.

## What it reports

All fields are the moss PFT's, per m² of land, except `FATES_MOSS_HEIGHT`, a site value over every non-vascular PFT. FATES sets each once a day, so a daily mean is that day's value.

For each year:

- **Eq. 4 days:** the number of days with moss `FATES_MOSS_SELFSHADE_TURNOVER_PF` > 0, the first and last such date, and the Eq. 4 loss as a share of all moss leaf loss and of leaf turnover alone.
- **Leaf loss,** in gC per m² of land: each loss field × 86,400 s × 1,000 g kg⁻¹, summed over the year's records, with each component's share of all loss and, for the turnover components, of turnover. The components are:
  - turnover: Eq. 4 (`FATES_MOSS_SELFSHADE_TURNOVER_PF`), the leaf longevity (`FATES_MOSS_LONGEVITY_TURNOVER_PF`), and carbon stress, Eq. 3 (`FATES_MOSS_STRESS_TURNOVER_PF`). These three sum to the day's moss leaf turnover, also on a day the moss leaf floor cuts it short;
  - mortality: moss `FATES_MORTALITY_CFLUX_PF`;
  - the deficit draw: moss max(−`FATES_NPP_PF`, 0), the leaf drawn on days moss NPP is negative.
- **LAI:** over the year's days with moss crown area (`FATES_CROWNAREA_PF` > 0), the mean, median, and maximum of `FATES_MOSS_TREELAI_PF` and the days above LAI_lim, and the number of days with Eq. 4 loss whose `FATES_MOSS_TREELAI_PF` is at or below LAI_lim.
- **NPP per m² of moss crown,** in gC m⁻²: `FATES_NPP_PF` × 86,400 × 1,000 ÷ `FATES_CROWNAREA_PF`, summed over the year's days with moss crown area. Beside it, the threshold NPP above which Eq. 4 acts on the annual mean (below).
- **Leaf trend:** the mean of `FATES_LEAFC_PF` × 1,000 ÷ `FATES_CROWNAREA_PF` (gC per m² of moss crown, the leaf Eq. 4 reads through LAI) over the year's days with moss crown area, and its change from the previous calendar year; beside it the means of `FATES_LEAFC_PF` (in gC per m² of land), `FATES_CROWNAREA_PF`, and `FATES_MOSS_HEIGHT` (m) over all the year's records, since cover can drift on its own, slower timescale through mortality and recruitment.

If any record has a negative moss turnover or mortality flux, which should not happen, the report warns that the shares do not then partition the loss. The last line says whether Eq. 4 acted anywhere on the tape and, if it did, on how many days, the first and last date, and its share of all moss leaf loss and of turnover over all records.

## The threshold NPP

At steady state, leaf per m² of moss mat is (1 − repro fraction) × NPP × longevity, and its LAI is that × SLA, so Eq. 4 acts on the annual mean once annual NPP per m² of moss crown exceeds

LAI_lim ÷ (SLA × (1 − repro fraction) × longevity)

with SLA the moss `fates_leaf_slatop` (m² gC⁻¹), the repro fraction `fates_recruit_seed_alloc` + `fates_recruit_seed_alloc_mature` (the value for a cohort whose dbh, its mat height in cm, is above the moss `fates_recruit_seed_dbh_repro_threshold`, under the default `fates_regeneration_model`), and the longevity the moss `fates_turnover_leaf_canopy` (yr). The script computes it from the run's own `lnd_in` and parameter file. It is exact only when the moss `fates_leaf_slamax` equals `fates_leaf_slatop` and `fates_turnover_leaf_ustory` equals `fates_turnover_leaf_canopy`; the report says when either pair differs. It also says when `fates_regeneration_model` is not `default`, and when the repro threshold is at or above the smallest daily crown-area-weighted mean mat height on the tape (100 × `FATES_MOSS_HEIGHT`, over days with moss crown area), which a smaller cohort below that mean can escape. Since Eq. 3, Eq. 4, mortality, and the deficit draw also remove leaf, and NPP varies through the year, Eq. 4 can act on some days below the threshold and need not act on every day above it.

## What the figures cannot tell

- **The mortality term is an estimate.** It is the dead plants' total biomass: the cohort mortality rates × biomass × plants, plus the fire, impact, and termination fluxes. For moss that biomass is leaf only to within the reproductive pool, which is emptied into the seed bank daily, and, on a cohort's floor-limited last day, its storage. Its rate part is the day's rates × the current biomass, not the carbon actually removed.
- **The deficit term is an estimate.** It is exact for one moss cohort except on a cohort's floor-limited last day, where the draw stops at the leaf floor and the term slightly overstates it. It is a lower bound when moss cohorts' NPP differs in sign, since `FATES_NPP_PF` sums them and nets the positive against the negative.
- **The NPP figure is slightly low on days with moss recruits,** since `FATES_NPP_PF` leaves out cohorts created that day while `FATES_CROWNAREA_PF` includes them.
- **A mean LAI at or below LAI_lim can hide a cohort above it.** `FATES_MOSS_TREELAI_PF` is the crown-area-weighted mean, over moss cohorts not created that day, of the `treelai` Eq. 4 read, which is the previous day's ending value. So a day with Eq. 4 loss can have a mean at or below LAI_lim; the script counts such days rather than treating them as errors.

## What it refuses

The script refuses (exit 2) with the reason when:

- there is not exactly one non-vascular PFT (`fates_vascular` = 0) in the parameter file, or the moss leaf longevity is given for more than one leaf age class (FATES runs moss only with one);
- the run is FATES-SP or FATES ST3, where moss turnover never runs, or `use_fates_moss` is false, where the moss leaf-loss fields are never set;
- a record is not one day's values, or two records fall on the same day;
- a field is missing (`FATES_MORTALITY_CFLUX_PF` among them), the tape has more than one grid cell, or its PFT count differs from the parameter file's;
- a field read is not finite on some record;
- there are no records, or no record has moss crown area, since then nothing is measured and a tape without moss would report that Eq. 4 never acts;
- the `lnd_in`, the parameter file, or a history file cannot be read or parsed.

## Exit status

- 0: the report was produced, whether or not Eq. 4 acted.
- 2: the inputs were refused; the reason is printed.
- 3: the script failed unexpectedly; the traceback is printed. This says nothing about the model.
