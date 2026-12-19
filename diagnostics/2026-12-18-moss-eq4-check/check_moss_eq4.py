#!/usr/bin/env python3
"""Report, year by year on a FATES moss run's daily history tape, whether self-shading removes moss leaf.

A moss cohort whose leaf area per crown area (its treelai) exceeds a limit LAI_lim loses an
extra fraction exp(l_coef x (LAI - LAI_lim)) - 1 of its leaf each day (Druel et al. 2017,
Eq. 4), and nothing at or below the limit. Whether that ever happens depends on the leaf
longevity and on the model's own NPP, so it is measured on a run rather than computed
beforehand. This script reads the run's daily history tape and reports, for each calendar
year:
  - the days with Eq. 4 loss (moss FATES_MOSS_SELFSHADE_TURNOVER_PF > 0), and the first
    and last such date;
  - the Eq. 4 loss as a share of all moss leaf loss, and beside it as a share of leaf
    turnover alone, with each component's share of both;
  - the distribution of moss FATES_MOSS_TREELAI_PF, the LAI Eq. 4 reads, against LAI_lim;
  - annual moss NPP per m2 of moss crown area, beside the NPP above which Eq. 4 acts on
    the annual mean;
  - the trend of moss leaf carbon, so that the approach to steady state can be judged.
"Eq. 4 never acts" is a finding, not a failure, so the exit status does not depend on it.

What the history fields hold, for the moss PFT (main/FatesHistoryInterfaceMod.F90). FATES
sets each once a day, after the day's dynamics, so a daily-mean record holds that day's
value. All but FATES_MOSS_HEIGHT are per PFT and per m2 of land:
  - FATES_MOSS_SELFSHADE_TURNOVER_PF, FATES_MOSS_LONGEVITY_TURNOVER_PF, and
    FATES_MOSS_STRESS_TURNOVER_PF, kg m-2 s-1: the day's leaf loss to Eq. 4, to the leaf
    longevity (fates_turnover_leaf_canopy and _ustory), and to carbon stress (Eq. 3),
    spread over one day. Together they are the day's moss leaf turnover, also on a day the
    moss leaf floor cuts that turnover short, when each records its share of the leaf
    actually removed.
  - FATES_MORTALITY_CFLUX_PF, kg m-2 s-1: the biomass of the plants that died, from the
    cohort mortality rates x biomass x plants, plus the fire, impact, and termination
    fluxes. For moss that biomass is leaf, to within the reproductive pool (emptied into
    the seed bank daily) and, on a cohort's floor-limited last day, its storage. Its rate
    part is the day's rates x the current biomass, not the carbon actually removed.
  - FATES_NPP_PF, kg m-2 s-1: NPP summed over cohorts not created that day. A day with
    negative moss NPP draws the deficit from moss leaf, down to the leaf floor.
  - FATES_MOSS_TREELAI_PF, m2 m-2: the treelai Eq. 4 read (the previous day's ending
    value), as a crown-area-weighted mean over moss cohorts not created that day.
  - FATES_LEAFC_PF, kg m-2; FATES_CROWNAREA_PF, m2 m-2 (all cohorts, new ones included);
    FATES_MOSS_HEIGHT, m, a site value averaged over every non-vascular PFT.

The figures, per calendar year, summing or averaging over the records present (each record's
year is that of the day its time_bounds cover, not of its time, which for a daily mean is
the next day's midnight). The year's number of records is printed, so a partial first or
last year shows, and a year with fewer records than the calendar's days is marked partial:
  - Leaf loss, gC per m2 of land: each field x 86400 s x 1000 g kg-1, summed over the
    year's records, for the three turnover fields, mortality, and the deficit draw,
    max(-FATES_NPP_PF, 0). The share of all loss divides by the sum of all five; the share
    of turnover by the sum of the three turnover fields. Two of the five are estimates:
      * the mortality term counts the dead plants' total biomass at the day's rates, so it
        is leaf only to within the reproductive pool and a last day's storage;
      * the deficit term is exact for one moss cohort except on a floor-limited last day,
        where the draw stops at the floor and the term slightly overstates it, and it is a
        lower bound when moss cohorts' NPP differs in sign, since the PFT sum nets them.
  - LAI, over the year's days with moss crown area (FATES_CROWNAREA_PF > 0): the mean,
    median, and maximum of FATES_MOSS_TREELAI_PF, and the days above LAI_lim. A mean at or
    below LAI_lim can hide a cohort above it, so the days with Eq. 4 loss whose mean LAI is
    at or below LAI_lim are counted, not treated as errors.
  - NPP, gC per m2 of moss crown: FATES_NPP_PF x 86400 x 1000 / FATES_CROWNAREA_PF, summed
    over the year's days with moss crown area. FATES_NPP_PF leaves out cohorts created that
    day and FATES_CROWNAREA_PF does not, so the figure is slightly low on days with moss
    recruits. Beside it, the NPP above which Eq. 4 acts on the annual mean,
        LAI_lim / (SLA x (1 - repro fraction) x longevity),
    from the run's own values: SLA the moss fates_leaf_slatop (m2 gC-1), the repro fraction
    fates_recruit_seed_alloc + fates_recruit_seed_alloc_mature (the value for a cohort whose dbh, its mat height in cm, is above the moss fates_recruit_seed_dbh_repro_threshold, under the default fates_regeneration_model),
    and the longevity the moss fates_turnover_leaf_canopy (yr). At steady state
    leaf per m2 of mat is (1 - repro fraction) x NPP x longevity and its LAI that times SLA.
    The formula is exact only when fates_leaf_slamax equals fates_leaf_slatop and
    fates_turnover_leaf_ustory equals fates_turnover_leaf_canopy; the report says when they
    differ, when fates_regeneration_model is not default, and when the moss
    fates_recruit_seed_dbh_repro_threshold is at or above the smallest daily crown-area-weighted mean mat height on the tape (100 x FATES_MOSS_HEIGHT, cm, over days with moss crown area). That last note is one-sided: a cohort below the mean can be at or below the threshold while the mean is above it.
  - Leaf trend: the mean of FATES_LEAFC_PF / FATES_CROWNAREA_PF x 1000 (gC per m2 of moss
    crown, what Eq. 4 reads) over the year's days with moss crown area, and its change from
    the previous calendar year; beside it the means of FATES_LEAFC_PF, FATES_CROWNAREA_PF,
    and FATES_MOSS_HEIGHT over all the year's records, since cover can drift on its own,
    slower timescale through mortality and recruitment.

Refusals (exit 2, with the reason), for inputs the report does not cover:
  - not exactly one non-vascular PFT (fates_vascular = 0) in the parameter file, or a moss
    leaf longevity given for more than one leaf age class (FATES runs moss only with one);
  - a FATES-SP or FATES ST3 run (use_fates_sp, use_fates_ed_st3), where moss turnover never
    runs, or a run without use_fates_moss, where the moss fields are never set;
  - a record that is not one day's values, or two records on the same day;
  - a missing field (FATES_MORTALITY_CFLUX_PF included), a tape with more than one grid
    cell, or a PFT count that differs from the parameter file's;
  - a non-finite value in any field read;
  - no record, or no record with moss crown area, since then nothing is measured and a tape
    without moss would report that Eq. 4 never acts;
  - inputs that cannot be read or parsed.

Exit status: 0 when the report was produced, whether or not Eq. 4 acted; 2 if the inputs
were refused; 3 if the script itself failed unexpectedly (the traceback is printed), which
says nothing about the model.

Run with the ctsm_pylib Python (needs numpy, xarray, netCDF4, and cftime).
"""
import argparse
import json
import os
import re
import sys
import traceback
from dataclasses import dataclass

import cftime
import netCDF4
import numpy as np
import xarray as xr

# FATES's sec_per_day (src/fates/main/FatesConstantsMod.F90). FATES spreads each day's
# moss losses and NPP over this many seconds.
SEC_PER_DAY = 86400.0

G_PER_KG = 1000.0

# Days subtracted from a time before taking its date, so that a time exactly at midnight
# (the end of an averaging interval, or an instantaneous record written then) is dated by
# the day that just ended. Small enough not to cross back over any other day boundary.
DAY_EDGE_SLACK = 1e-6

EXIT_OK = 0
EXIT_REFUSED = 2
EXIT_ERROR = 3

FIELD_SELFSHADE = "FATES_MOSS_SELFSHADE_TURNOVER_PF"
FIELD_LONGEVITY = "FATES_MOSS_LONGEVITY_TURNOVER_PF"
FIELD_STRESS = "FATES_MOSS_STRESS_TURNOVER_PF"
FIELD_MORTALITY = "FATES_MORTALITY_CFLUX_PF"
FIELD_NPP = "FATES_NPP_PF"
FIELD_TREELAI = "FATES_MOSS_TREELAI_PF"
FIELD_LEAFC = "FATES_LEAFC_PF"
FIELD_CROWNAREA = "FATES_CROWNAREA_PF"
FIELD_HEIGHT = "FATES_MOSS_HEIGHT"

# Record attribute for each per-PFT field, read at the moss PFT.
FIELDS_PFT = {
    FIELD_SELFSHADE: "selfshade",
    FIELD_LONGEVITY: "longevity",
    FIELD_STRESS: "stress",
    FIELD_MORTALITY: "mortality",
    FIELD_NPP: "npp",
    FIELD_TREELAI: "treelai",
    FIELD_LEAFC: "leafc",
    FIELD_CROWNAREA: "crownarea",
}
# Record attribute for each site field.
FIELDS_SITE = {FIELD_HEIGHT: "height"}
FIELDS = tuple(FIELDS_PFT) + tuple(FIELDS_SITE)

# Coordinate variables read besides the fields.
COORDINATES = ("time",)

# What reading or parsing a malformed or unreadable input raises, from open(), json,
# netCDF4, and xarray. These become refusals naming the file; anything else is unexpected.
READ_ERRORS = (OSError, ValueError, RuntimeError, UnicodeDecodeError)

DIM_PFT = "fates_levpft"

NAMELIST_LAI_LIM = "fates_moss_selfshade_lai_lim"

PARAM_VASCULAR = "fates_vascular"
PARAM_SLATOP = "fates_leaf_slatop"
PARAM_SLAMAX = "fates_leaf_slamax"
PARAM_SEED_ALLOC = "fates_recruit_seed_alloc"
PARAM_SEED_ALLOC_MATURE = "fates_recruit_seed_alloc_mature"
PARAM_LONGEVITY_CANOPY = "fates_turnover_leaf_canopy"
PARAM_LONGEVITY_USTORY = "fates_turnover_leaf_ustory"
PARAM_REPRO_THRESHOLD = "fates_recruit_seed_dbh_repro_threshold"

NAMELIST_REGENERATION = "fates_regeneration_model"
# The fates_regeneration_model under which a moss cohort's repro fraction is the fixed
# fates_recruit_seed_alloc + fates_recruit_seed_alloc_mature split for every moss
# fates_allom_dbh_maxheight; build-namelist's default.
DEFAULT_REGENERATION = "default"

# Under the moss overlay dbh is mat height in cm.
CM_PER_M = 100.0


class Refusal(Exception):
    """The inputs are outside what the report covers, or cannot be read."""


@dataclass
class MossParams:
    """What the report needs from the FATES parameter file, for the moss PFT."""

    path: str
    pft: int  # 1-based
    npft: int
    slatop: float  # m2 gC-1
    slamax: float  # m2 gC-1
    repro_fraction: float  # fates_recruit_seed_alloc + fates_recruit_seed_alloc_mature
    longevity_canopy: float  # yr
    longevity_ustory: float  # yr
    dbh_repro_threshold: float  # cm; a cohort at or below it allocates only fates_recruit_seed_alloc to reproduction

    def threshold_npp(self, lai_lim):
        """Annual-mean NPP (gC m-2 of moss crown yr-1) above which Eq. 4 acts on the mean; None if not defined."""
        denominator = self.slatop * (1.0 - self.repro_fraction) * self.longevity_canopy
        if not denominator > 0:
            return None
        return lai_lim / denominator


@dataclass
class Record:
    """One day's values at the tape's one grid cell; all but height are the moss PFT's."""

    day: object  # cftime datetime at 00:00 of the record's day
    label: str
    path: str
    selfshade: float  # kg m-2 s-1
    longevity: float  # kg m-2 s-1
    stress: float  # kg m-2 s-1
    mortality: float  # kg m-2 s-1
    npp: float  # kg m-2 s-1
    treelai: float  # m2 m-2
    leafc: float  # kg m-2
    crownarea: float  # m2 m-2
    height: float  # m, site

    @property
    def has_crown(self):
        return self.crownarea > 0


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description=(
            "Report, per calendar year of a moss run's daily history tape, whether self-shading (Druel et al. 2017, Eq. 4) "
            f"removes moss leaf: days with moss {FIELD_SELFSHADE} > 0 and the first and last such date; the Eq. 4 loss as a "
            "share of all moss leaf loss and of leaf turnover alone, with each component's share; moss "
            f"{FIELD_TREELAI} against LAI_lim; annual moss NPP per m2 of moss crown beside the NPP above which Eq. 4 acts on "
            "the annual mean; and the trend of moss leaf carbon."
        ),
        epilog=(
            "Exit status: 0 when the report was produced, whether or not Eq. 4 acted; 2 if the inputs were refused, with "
            "the reason (for example more than one non-vascular PFT, a FATES-SP or ST3 run, records that are not one per "
            "day, a missing or non-finite field, or no moss crown area); 3 if the script failed unexpectedly, which says "
            "nothing about the model. See the module docstring for what each figure is."
        ),
    )
    parser.add_argument(
        "lnd_in",
        help=(
            "the run's lnd_in (in the case's run directory or CaseDocs). use_fates_sp, use_fates_ed_st3, use_fates_moss, "
            f"{NAMELIST_LAI_LIM}, and {NAMELIST_REGENERATION} are read from it, and so is fates_paramfile unless --paramfile is given"
        ),
    )
    parser.add_argument(
        "history_files",
        nargs="+",
        metavar="HISTORY_FILE",
        help=f"daily history files holding {', '.join(FIELDS)}; with the FatesNvp testmod, the *.clm2.h0a.*.nc files",
    )
    parser.add_argument(
        "--paramfile",
        help="FATES parameter file (JSON or netCDF) to use instead of lnd_in's fates_paramfile",
    )
    return parser.parse_args(argv)


# --- lnd_in --------------------------------------------------------------------------------


def read_namelist_group(path, group):
    """Entries of one namelist group as {name: raw value string}.

    lnd_in is written one entry per line; continuation lines of a list value are ignored,
    which is enough for the scalar entries read here.
    """
    entries = {}
    in_group = False
    entry = re.compile(r"^(\w+)\s*=\s*(.*?)\s*$")
    with open(path) as handle:
        for line in handle:
            text = line.strip()
            if text.startswith("&"):
                in_group = text[1:].strip().lower() == group
            elif text == "/":
                in_group = False
            elif in_group:
                match = entry.match(text)
                if match:
                    entries[match.group(1).lower()] = match.group(2)
    return entries


def fortran_logical(name, raw):
    value = raw.strip().lower().lstrip(".")
    if value.startswith("t"):
        return True
    if value.startswith("f"):
        return False
    raise Refusal(f"cannot read {name} = {raw} in lnd_in as a logical")


def fortran_real(name, raw):
    try:
        return float(raw.strip().lower().replace("d", "e"))
    except ValueError as error:
        raise Refusal(f"cannot read {name} = {raw} in lnd_in as a real") from error


def fortran_string(raw):
    return raw.strip().strip("'\"")


def required(entries, path, name):
    if name not in entries:
        raise Refusal(f"{path} has no {name} in &clm_inparm")
    return entries[name]


def read_lnd_in(path, paramfile_override):
    """Refuse runs the report does not cover; return LAI_lim, the regeneration model, and the parameter file path."""
    if not os.path.isfile(path):
        raise Refusal(f"lnd_in not found: {path}")
    try:
        clm_inparm = read_namelist_group(path, "clm_inparm")
    except READ_ERRORS as error:
        raise Refusal(f"cannot read lnd_in {path}: {error}") from error

    if fortran_logical("use_fates_sp", required(clm_inparm, path, "use_fates_sp")):
        raise Refusal("this is a FATES-SP run (use_fates_sp = .true. in lnd_in), where moss turnover never runs")
    if fortran_logical("use_fates_ed_st3", required(clm_inparm, path, "use_fates_ed_st3")):
        raise Refusal("this is a FATES ST3 run (use_fates_ed_st3 = .true. in lnd_in), where moss turnover never runs")
    if not fortran_logical("use_fates_moss", required(clm_inparm, path, "use_fates_moss")):
        raise Refusal("use_fates_moss is false in lnd_in, so the moss leaf-loss fields are never set")
    lai_lim = fortran_real(NAMELIST_LAI_LIM, required(clm_inparm, path, NAMELIST_LAI_LIM))
    # build-namelist writes it under FATES; a missing entry means the model's default.
    regeneration = fortran_string(clm_inparm.get(NAMELIST_REGENERATION, DEFAULT_REGENERATION))

    if paramfile_override:
        return lai_lim, regeneration, paramfile_override
    paramfile = fortran_string(required(clm_inparm, path, "fates_paramfile"))
    return lai_lim, regeneration, os.path.join(os.path.dirname(os.path.abspath(path)), paramfile)


# --- parameter file ------------------------------------------------------------------------


def read_parameter(path, name):
    """One parameter's values as an array with the file's shape (PFT last), from a JSON or netCDF FATES parameter file."""
    try:
        if path.endswith(".json"):
            with open(path) as handle:
                return np.asarray(json.load(handle)["parameters"][name]["data"])
        with netCDF4.Dataset(path) as dataset:
            return np.asarray(np.ma.filled(dataset[name][:]))
    except KeyError as error:
        raise Refusal(f"{path} has no parameter {name}") from error
    except READ_ERRORS as error:
        raise Refusal(f"cannot read FATES parameter file {path}: {error}") from error


def moss_value(path, name, pft, npft):
    """A per-PFT parameter's value for the moss PFT, refusing one that has more than one value per PFT."""
    values = read_parameter(path, name)
    if values.ndim == 0 or values.shape[-1] != npft:
        raise Refusal(f"{path}: {name} has shape {values.shape}, not one value per PFT ({npft})")
    moss = np.ravel(values[..., pft - 1])
    if moss.size != 1:
        raise Refusal(
            f"{path}: {name} has {moss.size} values for the moss PFT (one per leaf age class); FATES runs moss only with "
            "one leaf age class"
        )
    return float(moss[0])


def read_moss_params(path):
    if not os.path.isfile(path):
        raise Refusal(f"FATES parameter file not found: {path}")

    vascular = np.ravel(read_parameter(path, PARAM_VASCULAR))
    nonvascular = [i + 1 for i, flag in enumerate(vascular) if int(flag) == 0]
    if len(nonvascular) != 1:
        raise Refusal(f"{path} has non-vascular PFTs {nonvascular}; the report needs exactly one")
    pft = nonvascular[0]
    npft = len(vascular)

    def value(name):
        return moss_value(path, name, pft, npft)

    return MossParams(
        path=path,
        pft=pft,
        npft=npft,
        slatop=value(PARAM_SLATOP),
        slamax=value(PARAM_SLAMAX),
        repro_fraction=value(PARAM_SEED_ALLOC) + value(PARAM_SEED_ALLOC_MATURE),
        longevity_canopy=value(PARAM_LONGEVITY_CANOPY),
        longevity_ustory=value(PARAM_LONGEVITY_USTORY),
        dbh_repro_threshold=value(PARAM_REPRO_THRESHOLD),
    )


# --- history files -------------------------------------------------------------------------


def require_fields(dataset, path):
    missing = [name for name in FIELDS + COORDINATES if name not in dataset]
    if missing:
        raise Refusal(f"{path} lacks {', '.join(missing)}; the report reads {', '.join(FIELDS + COORDINATES)}")


def is_instantaneous(variable):
    return variable.attrs.get("cell_methods", "").strip() == "time: instantaneous"


def record_days(dataset, path):
    """Each record's day (a cftime datetime at 00:00), refusing a record that is not one day's values.

    A mean must cover an interval that lies within one day; that day is its date. An
    instantaneous record is dated by the day its time step ends in, so a value written at
    midnight belongs to the day that just ended.
    """
    time = dataset["time"]
    units = time.attrs.get("units")
    calendar = time.attrs.get("calendar", "standard")
    if units is None:
        raise Refusal(f"{path}: time has no units")

    def moment(value):
        try:
            return cftime.num2date(value, units, calendar)
        except ValueError as error:
            raise Refusal(f"{path}: cannot parse time units {units!r} with calendar {calendar!r}: {error}") from error

    def day_of(value):
        when = moment(value)
        return cftime.datetime(when.year, when.month, when.day, calendar=calendar)

    if all(is_instantaneous(dataset[name]) for name in FIELDS):
        return [day_of(t - DAY_EDGE_SLACK) for t in np.asarray(time.values, dtype=float)]

    if "time_bounds" not in dataset:
        raise Refusal(f"{path} has time-mean fields but no time_bounds, so whether each record is one day cannot be told")
    days = []
    for lower, upper in np.asarray(dataset["time_bounds"].values, dtype=float).reshape(-1, 2):
        start = day_of(lower)
        end = day_of(upper - DAY_EDGE_SLACK)
        if start != end:
            raise Refusal(
                f"{path} has a record averaged from {moment(lower)} to {moment(upper)}, which is not a single day; "
                "the report sums and averages one day's values per record"
            )
        days.append(start)
    return days


def open_history(path):
    try:
        return xr.open_dataset(path, decode_times=False)
    except READ_ERRORS as error:
        raise Refusal(f"cannot open history file {path}: {error}") from error


def series(dataset, name, dim=None, index=None):
    """One value per record at the tape's one grid cell, at one entry of a FATES dimension if given."""
    selected = dataset[name]
    if dim is not None:
        selected = selected.isel({dim: index})
    selected = selected.transpose("time", ...)
    return np.asarray(selected.values, dtype=float).reshape(dataset.sizes["time"])


def grid_cells(dataset, name, fates_dim=None):
    return int(np.prod([dataset.sizes[dim] for dim in dataset[name].dims if dim not in ("time", fates_dim)]))


def read_file(path, moss):
    """The file's records."""
    with open_history(path) as dataset:
        require_fields(dataset, path)
        for name in FIELDS_PFT:
            if DIM_PFT not in dataset[name].dims:
                raise Refusal(f"{path}: {name} has dimensions {dataset[name].dims}, without {DIM_PFT}")
        if dataset.sizes.get(DIM_PFT) != moss.npft:
            raise Refusal(f"{path} has {dataset.sizes.get(DIM_PFT)} PFTs but {moss.path} has {moss.npft}; is it the run's parameter file?")
        cells = max(
            [grid_cells(dataset, name, DIM_PFT) for name in FIELDS_PFT] + [grid_cells(dataset, name) for name in FIELDS_SITE]
        )
        if cells != 1:
            raise Refusal(f"{path} has {cells} grid cells; the report reads a single-site run")
        days = record_days(dataset, path)

        values = {attr: series(dataset, name, DIM_PFT, moss.pft - 1) for name, attr in FIELDS_PFT.items()}
        values.update({attr: series(dataset, name) for name, attr in FIELDS_SITE.items()})

        return [
            Record(day=day, label=day.strftime("%Y-%m-%d"), path=path, **{attr: column[t] for attr, column in values.items()})
            for t, day in enumerate(days)
        ]


def refuse_non_finite(records):
    """Refuse a non-finite value, which would otherwise spoil a sum or skip a comparison silently."""
    fields = {**FIELDS_PFT, **FIELDS_SITE}
    for r in records:
        bad = [name for name, attr in fields.items() if not np.isfinite(getattr(r, attr))]
        if bad:
            raise Refusal(f"{r.path}, {r.label}: non-finite {', '.join(bad)}")


def read_records(history_files, moss):
    records = []
    for path in history_files:
        try:
            records.extend(read_file(path, moss))
        except (OSError, RuntimeError) as error:
            # netCDF4 raises these when a damaged file's data are read, after opening.
            raise Refusal(f"cannot read history file {path}: {error}") from error
    records.sort(key=lambda r: r.day)
    for earlier, later in zip(records, records[1:]):
        if earlier.day == later.day:
            raise Refusal(f"{earlier.path} and {later.path} both have a record for {later.label}; the report needs one record per day")
    refuse_non_finite(records)
    return records


# --- per-year figures ----------------------------------------------------------------------


def to_grams(rate):
    """kg m-2 s-1 held for one day -> g m-2 over that day."""
    return rate * SEC_PER_DAY * G_PER_KG


@dataclass
class Losses:
    """A year's moss leaf losses, gC per m2 of land."""

    selfshade: float
    longevity: float
    stress: float
    mortality: float
    deficit: float

    @property
    def turnover(self):
        return self.selfshade + self.longevity + self.stress

    @property
    def total(self):
        return self.turnover + self.mortality + self.deficit


@dataclass
class Year:
    """One calendar year's figures."""

    year: int
    records: list
    days_in_year: int
    eq4_days: list  # Records with Eq. 4 loss
    eq4_days_at_or_below_lim: int
    losses: Losses
    negative_loss_records: int  # records with a negative loss field, which the shares do not expect
    crown_days: list  # Records with moss crown area
    lai_mean: object  # None without crown days
    lai_median: object
    lai_max: object
    lai_days_above: int
    npp_per_crown: object  # gC m-2 of moss crown, summed over crown days; None without them
    leaf_per_crown: object  # gC m-2 of moss crown, mean over crown days; None without them
    leafc_mean: float  # gC m-2 of land
    crownarea_mean: float  # m2 m-2
    height_mean: float  # m

    @property
    def partial(self):
        return len(self.records) < self.days_in_year


def days_in_year(day):
    """Days in the calendar year of a cftime datetime, in its own calendar."""
    calendar = day.calendar
    start = cftime.datetime(day.year, 1, 1, calendar=calendar)
    end = cftime.datetime(day.year + 1, 1, 1, calendar=calendar)
    return (end - start).days


def summarize_year(year, records, lai_lim):
    eq4_days = [r for r in records if r.selfshade > 0]
    losses = Losses(
        selfshade=sum(to_grams(r.selfshade) for r in records),
        longevity=sum(to_grams(r.longevity) for r in records),
        stress=sum(to_grams(r.stress) for r in records),
        mortality=sum(to_grams(r.mortality) for r in records),
        deficit=sum(to_grams(max(-r.npp, 0.0)) for r in records),
    )
    negative = sum(1 for r in records if min(r.selfshade, r.longevity, r.stress, r.mortality) < 0)

    crown_days = [r for r in records if r.has_crown]
    lai = np.array([r.treelai for r in crown_days])
    have = bool(crown_days)
    return Year(
        year=year,
        records=records,
        days_in_year=days_in_year(records[0].day),
        eq4_days=eq4_days,
        eq4_days_at_or_below_lim=sum(1 for r in eq4_days if r.treelai <= lai_lim),
        losses=losses,
        negative_loss_records=negative,
        crown_days=crown_days,
        lai_mean=float(lai.mean()) if have else None,
        lai_median=float(np.median(lai)) if have else None,
        lai_max=float(lai.max()) if have else None,
        lai_days_above=int(np.sum(lai > lai_lim)),
        npp_per_crown=sum(to_grams(r.npp) / r.crownarea for r in crown_days) if have else None,
        leaf_per_crown=float(np.mean([r.leafc * G_PER_KG / r.crownarea for r in crown_days])) if have else None,
        leafc_mean=float(np.mean([r.leafc * G_PER_KG for r in records])),
        crownarea_mean=float(np.mean([r.crownarea for r in records])),
        height_mean=float(np.mean([r.height for r in records])),
    )


def by_year(records, lai_lim):
    years = {}
    for r in records:
        years.setdefault(r.day.year, []).append(r)
    return [summarize_year(year, group, lai_lim) for year, group in sorted(years.items())]


# --- report --------------------------------------------------------------------------------


def number(value, spec=".6g"):
    return "n/a" if value is None else format(value, spec)


def share(part, whole):
    """A percentage, or n/a when the whole is not positive."""
    if not whole > 0:
        return "n/a"
    return f"{100.0 * part / whole:.4g}%"


def year_label(y):
    return f"{y.year}" + (" (partial)" if y.partial else "")


def print_table(header, rows):
    widths = [max(len(str(cell)) for cell in column) for column in zip(header, *rows)]
    for line in [header] + rows:
        cells = [str(cell).ljust(width) if i == 0 else str(cell).rjust(width) for i, (cell, width) in enumerate(zip(line, widths))]
        print("  " + "  ".join(cells))


def report(records, nfiles, moss, lai_lim, regeneration):
    """Print the report; return the exit status."""
    years = by_year(records, lai_lim)
    threshold = moss.threshold_npp(lai_lim)

    print(f"Parameter file: {moss.path}")
    print(f"Moss PFT {moss.pft}")
    print(f"LAI_lim ({NAMELIST_LAI_LIM} in lnd_in): {lai_lim:g}")
    print(
        f"Moss {PARAM_SLATOP} {moss.slatop:g} m2 gC-1; repro fraction ({PARAM_SEED_ALLOC} + {PARAM_SEED_ALLOC_MATURE}, for dbh above {PARAM_REPRO_THRESHOLD} {moss.dbh_repro_threshold:g} cm) "
        f"{moss.repro_fraction:g}; {PARAM_LONGEVITY_CANOPY} {moss.longevity_canopy:g} yr"
    )
    if threshold is None:
        print("Threshold NPP for Eq. 4 on the annual mean: not defined (SLA x (1 - repro fraction) x longevity is not positive)")
    else:
        print(
            f"Threshold NPP for Eq. 4 on the annual mean, LAI_lim / (SLA x (1 - repro fraction) x longevity): "
            f"{threshold:.6g} gC m-2 of moss crown yr-1"
        )
    if moss.slamax != moss.slatop:
        print(f"  Not exact: moss {PARAM_SLAMAX} ({moss.slamax:g}) differs from {PARAM_SLATOP} ({moss.slatop:g}).")
    if moss.longevity_ustory != moss.longevity_canopy:
        print(
            f"  Not exact: moss {PARAM_LONGEVITY_USTORY} ({moss.longevity_ustory:g} yr) differs from "
            f"{PARAM_LONGEVITY_CANOPY} ({moss.longevity_canopy:g} yr)."
        )
    # FATES_MOSS_HEIGHT is 0 on a day without moss crown area, so only days with it count.
    # It is a crown-area-weighted mean, so a mean at or below the threshold means some
    # cohort was immature, while a mean above it does not rule one out.
    min_mat_cm = CM_PER_M * min(r.height for r in records if r.has_crown)
    if moss.dbh_repro_threshold >= min_mat_cm:
        print(
            f"  Not exact: moss {PARAM_REPRO_THRESHOLD} ({moss.dbh_repro_threshold:g} cm) is at or above the smallest daily "
            f"crown-area-weighted mean moss mat height on the tape (100 x {FIELD_HEIGHT}, {min_mat_cm:g} cm); moss cohorts "
            f"at or below it allocate only {PARAM_SEED_ALLOC} to reproduction."
        )
    if regeneration != DEFAULT_REGENERATION:
        print(
            f"  Not exact: {NAMELIST_REGENERATION} is '{regeneration}'; the repro fraction above holds only for the "
            "default model or a moss fates_allom_dbh_maxheight below 15 cm."
        )
    print(f"Records: {len(records)} from {nfiles} file(s), {records[0].label} to {records[-1].label}, dated by time_bounds")
    print(f"Records with moss crown area ({FIELD_CROWNAREA} > 0): {sum(r.has_crown for r in records)}")
    negative = sum(y.negative_loss_records for y in years)
    if negative:
        print(
            f"WARNING: {negative} record(s) have a negative moss {FIELD_SELFSHADE}, {FIELD_LONGEVITY}, {FIELD_STRESS}, or "
            f"{FIELD_MORTALITY}, which should not happen; the loss shares below then do not partition the loss."
        )
    print()

    print(f"Eq. 4 days (moss {FIELD_SELFSHADE} > 0), per calendar year:")
    print_table(
        ["year", "records", "Eq. 4 days", "first", "last", "share of all loss", "share of turnover"],
        [
            [
                year_label(y),
                len(y.records),
                len(y.eq4_days),
                y.eq4_days[0].label if y.eq4_days else "-",
                y.eq4_days[-1].label if y.eq4_days else "-",
                share(y.losses.selfshade, y.losses.total),
                share(y.losses.selfshade, y.losses.turnover),
            ]
            for y in years
        ],
    )
    print()

    print(
        "Moss leaf loss, gC per m2 of land, summed over each year's records (each field x 86400 s x 1000 g kg-1; "
        f"deficit = max(-{FIELD_NPP}, 0); mortality and deficit are estimates, see the README):"
    )
    for y in years:
        losses = y.losses
        print(f" {year_label(y)}, {len(y.records)} records:")
        components = [
            ("Eq. 4 (self-shading)", losses.selfshade, True),
            ("longevity", losses.longevity, True),
            ("Eq. 3 (stress)", losses.stress, True),
            ("turnover, the three above", losses.turnover, True),
            ("mortality", losses.mortality, False),
            ("deficit draw", losses.deficit, False),
            ("all loss", losses.total, False),
        ]
        print_table(
            ["component", "gC m-2", "share of all loss", "share of turnover"],
            [
                [name, f"{value:.6g}", share(value, losses.total), share(value, losses.turnover) if in_turnover else "-"]
                for name, value, in_turnover in components
            ],
        )
    print()

    print(f"Moss {FIELD_TREELAI} against LAI_lim = {lai_lim:g}, over each year's days with moss crown area:")
    print_table(
        ["year", "crown days", "mean", "median", "max", "days > LAI_lim", "Eq. 4 days with mean <= LAI_lim"],
        [
            [
                year_label(y),
                len(y.crown_days),
                number(y.lai_mean, ".4f"),
                number(y.lai_median, ".4f"),
                number(y.lai_max, ".4f"),
                y.lai_days_above,
                y.eq4_days_at_or_below_lim,
            ]
            for y in years
        ],
    )
    print()

    print(
        f"Moss NPP per m2 of moss crown ({FIELD_NPP} x 86400 x 1000 / {FIELD_CROWNAREA}), gC m-2, summed over each year's "
        "days with moss crown area (slightly low on days with moss recruits):"
    )
    print_table(
        ["year", "records", "crown days", "NPP", "threshold (gC m-2 yr-1)"],
        [[year_label(y), len(y.records), len(y.crown_days), number(y.npp_per_crown), number(threshold)] for y in years],
    )
    print()

    print(
        f"Moss leaf trend: leaf per m2 of moss crown ({FIELD_LEAFC} x 1000 / {FIELD_CROWNAREA}, gC m-2), mean over each "
        f"year's days with moss crown area, and its change from the previous calendar year; means over all the year's "
        f"records of {FIELD_LEAFC} (gC m-2 of land), {FIELD_CROWNAREA} (m2 m-2), and {FIELD_HEIGHT} (m):"
    )
    rows = []
    previous = None
    for y in years:
        change = None
        if previous is not None and previous.year == y.year - 1 and None not in (previous.leaf_per_crown, y.leaf_per_crown):
            change = y.leaf_per_crown - previous.leaf_per_crown
        rows.append(
            [
                year_label(y),
                number(y.leaf_per_crown),
                number(change, "+.6g"),
                f"{y.leafc_mean:.6g}",
                f"{y.crownarea_mean:.6g}",
                f"{y.height_mean:.6g}",
            ]
        )
        previous = y
    print_table(["year", "leaf per crown", "change", FIELD_LEAFC, FIELD_CROWNAREA, FIELD_HEIGHT], rows)
    print()

    eq4 = [r for r in records if r.selfshade > 0]
    if eq4:
        total = sum(y.losses.total for y in years)
        turnover = sum(y.losses.turnover for y in years)
        selfshade = sum(y.losses.selfshade for y in years)
        print(
            f"Eq. 4 acts: moss {FIELD_SELFSHADE} > 0 on {len(eq4)} of {len(records)} days, first {eq4[0].label}, last "
            f"{eq4[-1].label}; over all records, {share(selfshade, total)} of all moss leaf loss and "
            f"{share(selfshade, turnover)} of moss leaf turnover."
        )
    else:
        print(f"Eq. 4 never acts: moss {FIELD_SELFSHADE} is not above 0 on any of the {len(records)} days.")
    return EXIT_OK


def main(argv=None):
    args = parse_args(argv)
    try:
        lai_lim, regeneration, paramfile = read_lnd_in(args.lnd_in, args.paramfile)
        moss = read_moss_params(paramfile)
        records = read_records(args.history_files, moss)
        nfiles = len(args.history_files)
        if not records:
            raise Refusal(f"the {nfiles} history file(s) hold no records")
        if not any(r.has_crown for r in records):
            raise Refusal(
                f"no record in the {nfiles} history file(s) has moss crown area ({FIELD_CROWNAREA} > 0), so there is "
                "nothing to measure; is this a moss run?"
            )
        return report(records, nfiles, moss, lai_lim, regeneration)
    except Refusal as refusal:
        print(f"REFUSED: {refusal}", file=sys.stderr)
        return EXIT_REFUSED
    except Exception:  # pylint: disable=broad-except
        # A crash must not read as a report (0) or a refusal (2).
        traceback.print_exc()
        print("ERROR: the script failed unexpectedly; this says nothing about the model.", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
