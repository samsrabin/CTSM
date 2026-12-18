# Moss height and leaf identity check

**This directory is deleted before the branch is merged.**

In moss, dbh is the mat's height in cm and leaf carbon per plant is linear in it, so a moss run's leaf carbon and its height are one quantity in two units. `check_identity.py` checks that on a run's history tape: for every record it computes the moss height implied by leaf, `FATES_LEAFC_PF ÷ FATES_CROWNAREA_PF ÷ ρ` for the moss PFT, and compares it with `FATES_MOSS_HEIGHT`, which FATES reports from the cohorts' heights. ρ is the leaf carbon per m³ of mat built into the moss leaf allometry, `100 × fates_allom_d2bl1 ÷ (fates_c2b × A)`, with A the moss crown footprint (`fates_allom_d2ca_coefficient_min`, which must equal `_max`). A mismatch means the link between leaf and height has broken somewhere, so this is the first thing to look at in a moss run.

## Running it

Use the `ctsm_pylib` conda environment (the script needs numpy, xarray, netCDF4, and cftime):

```
conda run -n ctsm_pylib python check_identity.py LND_IN HISTORY_FILE [HISTORY_FILE ...] [--paramfile FILE] [--tolerance TOL]
```

- `LND_IN` is the run's `lnd_in`. The script reads `use_fates_sp` from it and, unless `--paramfile` is given, the FATES parameter file from `fates_paramfile`.
- The history files must carry `FATES_MOSS_HEIGHT`, `FATES_LEAFC_PF`, `FATES_CROWNAREA_PF`, `FATES_FUEL_BURNT_BURNFRAC_FC`, and `FATES_NPLANT_SZPF`. With the `FatesNvp` testmod these are the daily `*.clm2.h0a.*.nc` files.
- `--tolerance` sets the relative mismatch above which a record is listed (default 1e-5).

For example, from a test's run directory:

```
conda run -n ctsm_pylib python /path/to/diagnostics/moss-overlay-identity/check_identity.py lnd_in *.clm2.h0a.*.nc
```

## When the comparison holds, and what the script refuses

The two quantities agree only when all of these are true, and the script refuses (exit 2) with the reason when one is not:

- **There is exactly one non-vascular PFT** in the parameter file (`fates_vascular` = 0). `FATES_MOSS_HEIGHT` averages over every non-vascular PFT, while the leaf side is computed for one.
- **The run is not FATES-SP** (`use_fates_sp` false in `lnd_in`).
- **Every record holds one day's values:** either the fields are instantaneous, or their averaging interval lies within one day. Over a mean of several days the two sides differ wherever moss cover changes.

They also need every mat to be below the moss `fates_allom_dbh_maxheight`, above which height stops following dbh while leaf does not. The script does not refuse a run that breaks this; it marks the records where moss may be above the cap instead (over-cap, below).

Records whose moss crown area is zero are skipped and counted, but the script refuses a set of history files in which no record has moss crown area, since then nothing is compared and a tape without moss would pass. The test is over all the files together, so one file without moss in a run where others have it is not refused.

It also refuses when the moss crown footprint is not a single value, when the history file's PFT count differs from the parameter file's, when a field it reads is missing, and when the `lnd_in`, the parameter file, or a history file cannot be read or parsed.

## What it reports

Every record whose relative mismatch is above the tolerance is listed with its date, the two heights, and the mismatch. Two kinds of listed record are marked, and marked records do not fail the check:

- **over-cap:** moss has plants (`FATES_NPLANT_SZPF` > 0) in a size class whose upper edge is above the moss `fates_allom_dbh_maxheight`. Moss size classes are height classes, and above that cap height stops following dbh while leaf keeps growing with it.
- **burn:** the live-moss fuel class (the 7th) of `FATES_FUEL_BURNT_BURNFRAC_FC` is nonzero and the height from leaf is below `FATES_MOSS_HEIGHT`. A fire that defoliates moss without killing it removes leaf after that day's height update, so that day's height from leaf is low, and the next day's update restores the identity. The sign condition matters because the live-moss burn fraction is also nonzero on days when only a non-moss patch burns.

It then prints the number of records checked and skipped, the largest mismatch and its date, and the number of listed records with each mark.

Exit status:

- 0: no unmarked record is above the tolerance.
- 1: at least one unmarked record is above the tolerance.
- 2: the inputs were refused; the reason is printed.
- 3: the script failed unexpectedly; the traceback is printed. This says nothing about the identity either way.

## Choosing the tolerance

The default, 1e-5, sits above the model's own slack. Each day's dbh update leaves leaf within 1e-9 kgC per plant of the value implied by height, which is 2e-6 relative for a 2 cm mat with a 0.005 m² footprint and ρ of 5 kgC m⁻³, and exceeds 1e-5 only for mats under 0.4 cm. The comparison assumes a double-precision tape, which the FATES nocomp system tests write.
