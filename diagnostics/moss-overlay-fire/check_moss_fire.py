#!/usr/bin/env python3
"""Check, day by day on a FATES history tape, that fire kills moss only where live moss burns.

SPITFIRE kills moss plants in proportion to the live-moss fuel it consumes: a moss cohort's
fire mortality is its patch's burnt fraction of the live-moss fuel class, and the plants
it kills are those in the patch's burned area (CalculatePostFireMortality in
fire/SFMainMod.F90; spawn_patches in biogeochem/EDPatchDynamicsMod.F90). Survivors keep
their leaf. This script reads a run's daily history tape and checks the consequences for
the moss PFT on each day moss has fire mortality.

What the model does each day, from src/fates:
  - ed_ecosystem_dynamics (main/EDMainMod.F90) runs the fire model, then
    ed_integrate_state_variables (the day's non-disturbance mortality, which lowers each
    cohort's plant count), then recruitment, then cohort termination and fusion, then
    spawn_patches, where fire kills plants in the burned area. History is written after
    them. Fire, recruitment, and spawn_patches run only when both ST3 and SP are off.
  - So, apart from that day's recruits, nothing between one day's history and the next
    adds moss plants: day D's moss plant count less day D's recruits is at most day D-1's
    count, and below it on a day moss plants die by fire.
  - The fire model sets each moss cohort's fire mortality (fire_mort) before recruitment,
    and a recruit starts with none (ZeroValues in biogeochem/FatesCohortMod.F90); cohort
    fusion conserves n x fire_mort. So fire kills only moss plants that existed when the
    day's dynamics began, which are those on day D-1's record: on a day after one with no
    moss plants, moss fire mortality is exactly 0.
  - History (main/FatesHistoryInterfaceMod.F90), per m2 of land:
      FATES_MORTALITY_FIRE_CFLUX_PF = per PFT, the carbon of the plants fire killed that
        day, (fmort_carbonflux_canopy + fmort_carbonflux_ustory) / g_per_kg, kg m-2 s-1.
        spawn_patches accumulates each burned cohort's plants killed, n x fire_mort, times
        its carbon per plant (sapwood, structure, leaf, fine root, and storage), spread
        over one day (days_per_sec). So x 86400 s it is the moss carbon fire killed that
        day, kg m-2;
      FATES_VEGC_PF = per PFT, the sum of n x total carbon per plant, kg m-2;
      FATES_NPLANT_PF = per PFT, the plants, m-2;
      FATES_RECRUITMENT_PF = per PFT, the plants recruited since the last history write x
        days_per_year (365) / m2_per_ha, m-2 yr-1. On a daily tape, / 365 gives that day's
        recruits, m-2;
      FATES_FUEL_BURNT_BURNFRAC_FC = per fuel class, the sum over patches of the class's
        burnt fraction x the patch's burnt fraction x its share of the site, 1. Every term
        is non-negative, so the live-moss (7th) entry is nonzero on any day a patch with
        a nonzero live-moss burnt fraction burns. Those fractions are still in place when
        history is written: spawn_patches leaves the burned patch's patch and fuel burnt
        fractions on its remaining area (at least 0.1% of it, since a day's disturbance is
        capped at max_daily_disturbance_rate), the new patch starts with both at 0, and
        patch fusion area-weights both (fuse_2_patches, and fuel%Fuse in
        fire/FatesFuelMod.F90). Nothing resets them before the next day's fire model. The
        entry can also be nonzero on a day only a non-moss patch burns;
      FATES_BURNFRAC = the site's burned area fraction per second, s-1. A grass patch can
        burn alone, so it does not say that moss burned.
  - FATES dynamics run on the first timestep of each day and history is filled right after
    them, so a daily-mean record holds that day's dynamics values unchanged.
  - FATES_MORTALITY_PF cannot show moss fire mortality: nothing sets the per-fire-type
    mortality it sums, for any PFT. Hence the carbon flux.

Checks, on the moss PFT, against a relative tolerance tol and a gate of G x tol (G, the
gate multiple, defaults to 100):
  1. Fire mortality only where live moss burns, on every record: moss
     FATES_MORTALITY_FIRE_CFLUX_PF is not nonzero on a day whose live-moss entry of
     FATES_FUEL_BURNT_BURNFRAC_FC is zero. An exact comparison: both sides are exactly
     zero when nothing burns, and on a correct model the entry is nonzero at history time
     wherever moss fire mortality is (see FATES_FUEL_BURNT_BURNFRAC_FC above).
  2. No gain on a fire day, on each day with moss fire mortality whose previous calendar
     day also has a record with moss plants: the relative plant loss net of recruits,
         loss = 1 - (FATES_NPLANT_PF[D] - FATES_RECRUITMENT_PF[D] / 365) / FATES_NPLANT_PF[D-1],
     is not below -tol.
  3. Plant loss where the fire flux implies one, on the days check 2 judges: where the
     implied loss,
         implied = FATES_MORTALITY_FIRE_CFLUX_PF[D] x 86400 / FATES_VEGC_PF[D-1],
     is above the gate, loss is above tol. A day whose implied loss is above tol but not
     above the gate is listed without being judged. A day whose previous day has moss
     plants but no moss carbon (FATES_VEGC_PF[D-1] <= 0) is a violation, since moss plants
     cannot carry zero carbon, and the implied loss is not defined there.
  The implied loss is only an estimate of the plants lost. It weights each dead plant by
  its carbon and divides by the site's moss carbon, while loss counts plants. The two agree
  only when the burned plants carry the site-average moss carbon per plant, which under the
  moss overlay scales with mat height, so it differs wherever mats of different heights
  coexist (fire splits a moss patch, so they can). The carbon in the flux also leaves out
  reproductive tissue, which FATES_VEGC_PF includes. The implied loss is the plant loss
  from fire times the ratio of the burned plants' carbon per plant to the previous day's
  site-average moss carbon per plant, and other deaths only add to the plant loss, so on a correct
  model check 3 can fail on a day only if the plants fire killed carried more than G times
  the site-average moss carbon per plant.
  4. Fire mortality only on moss that existed the day before, on each day with moss fire
     mortality whose previous calendar day also has a record: moss FATES_NPLANT_PF[D-1] is
     above 0. Fire kills only plants that existed before the day's recruitment, so moss
     fire mortality after a day with no moss plants is a defect; checks 2 and 3 do not
     judge such a day, since loss is not defined there.

A day with moss fire mortality but no record for its previous day (the first record, or one
after a gap) is listed and not judged by checks 2, 3, and 4. Check 1 judges every record.

The report gives, for information: the number of days with FATES_BURNFRAC nonzero; the
number with the live-moss entry of FATES_FUEL_BURNT_BURNFRAC_FC nonzero, and the first such
date; and the number with moss FATES_MORTALITY_FIRE_CFLUX_PF nonzero, the first such date,
and each such day's values, relative plant loss net of recruits, and implied loss. A run in
which moss never has fire mortality passes.

Refusals (exit 2, with the reason), for inputs the checks do not cover:
  - not exactly one non-vascular PFT (fates_vascular = 0) in the parameter file;
  - a FATES-SP run (use_fates_sp) or a FATES ST3 run (use_fates_ed_st3), or a run with fire
    off (fates_spitfire_mode = 0): in each, fire never runs, so a run would pass with
    nothing checked;
  - a record that is not one day's values, or two records on the same day;
  - a missing field, a tape with more than one grid cell, a PFT count that differs from the
    parameter file's, or too few fuel classes for the live-moss class;
  - a non-finite value in any field read;
  - no record with moss plants, since then nothing is checked and a tape without moss would
    pass;
  - inputs that cannot be read or parsed.

Tolerance: the default, 1e-9 on a double-precision tape, allows for plant number and
recruitment reaching the tape through area-weighted sums that patch splitting, fusion, and
the yearly-rate conversion conserve only to rounding, of order 1e-15 relative. Single-
precision storage adds up to 6e-8 per value, so the default is 1e-5 if any field read is
single precision.

Exit status: 0 if no violation; 1 otherwise; 2 if the inputs were refused; 3 if the script
itself failed unexpectedly (the traceback is printed), which says nothing about the model.

Run with the ctsm_pylib Python (needs numpy, xarray, netCDF4, and cftime).
"""
import argparse
import datetime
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

TOLERANCE_DOUBLE = 1e-9
TOLERANCE_SINGLE = 1e-5

# Multiple of the tolerance above which the implied loss must be matched by a plant loss.
# The implied loss is carbon-weighted and the plant loss number-weighted, so the gate sits
# well above the tolerance.
GATE_MULTIPLE = 100.0

# FATES's days_per_year (src/fates/main/FatesConstantsMod.F90), by which the history
# multiplies the day's recruits to give FATES_RECRUITMENT_PF per year.
DAYS_PER_YEAR = 365.0

# FATES's sec_per_day (src/fates/main/FatesConstantsMod.F90). spawn_patches spreads the
# carbon fire kills in a day over this many seconds (days_per_sec).
SEC_PER_DAY = 86400.0

# Fuel class of live moss, 1-based as in FATES's fuel-class indices.
LIVE_MOSS_FUEL_CLASS = 7

# Days subtracted from a time before taking its date, so that a time exactly at midnight
# (the end of an averaging interval, or an instantaneous record written then) is dated by
# the day that just ended. Small enough not to cross back over any other day boundary.
DAY_EDGE_SLACK = 1e-6

ONE_DAY = datetime.timedelta(days=1)

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_REFUSED = 2
EXIT_ERROR = 3

FIELD_FIRE = "FATES_MORTALITY_FIRE_CFLUX_PF"
FIELD_VEGC = "FATES_VEGC_PF"
FIELD_NPLANT = "FATES_NPLANT_PF"
FIELD_RECRUIT = "FATES_RECRUITMENT_PF"
FIELD_BURNT = "FATES_FUEL_BURNT_BURNFRAC_FC"
FIELD_BURNFRAC = "FATES_BURNFRAC"
FIELDS_PFT = (FIELD_FIRE, FIELD_VEGC, FIELD_NPLANT, FIELD_RECRUIT)
FIELDS = FIELDS_PFT + (FIELD_BURNT, FIELD_BURNFRAC)

# Coordinate variables read besides the fields.
COORDINATES = ("time",)

# What reading or parsing a malformed or unreadable input raises, from open(), json,
# netCDF4, and xarray. These become refusals naming the file; anything else is unexpected.
READ_ERRORS = (OSError, ValueError, RuntimeError, UnicodeDecodeError)

DIM_PFT = "fates_levpft"
DIM_FUEL = "fates_levfuel"


class Refusal(Exception):
    """The inputs are outside what the checks cover, or cannot be read."""


@dataclass
class MossParams:
    """What the check needs from the FATES parameter file."""

    path: str
    pft: int  # 1-based
    npft: int


@dataclass
class Record:
    """One day's values at the tape's one grid cell; all but burnfrac are the moss PFT's."""

    day: object  # cftime datetime at 00:00 of the record's day
    label: str
    path: str
    fire: float  # FATES_MORTALITY_FIRE_CFLUX_PF, kg m-2 s-1
    vegc: float  # kg m-2
    nplant: float  # m-2
    recruitment: float  # m-2 yr-1
    burnt: float  # live-moss class of FATES_FUEL_BURNT_BURNFRAC_FC
    burnfrac: float  # FATES_BURNFRAC, site, s-1

    @property
    def recruits(self):
        """Moss plants recruited on the record's day, m-2."""
        return self.recruitment / DAYS_PER_YEAR


@dataclass
class Violation:
    label: str
    detail: str


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description=(
            "Check, day by day on a moss run's daily history tape, that fire kills moss only where live moss burns: "
            f"moss {FIELD_FIRE} is nonzero only on days whose live-moss (7th) entry of {FIELD_BURNT} is nonzero and "
            "only after a day with moss plants, and on each day with moss fire mortality moss plants are not gained net of that day's recruits, and are "
            "lost where the fire flux implies a loss above the gate."
        ),
        epilog=(
            "The relative plant loss net of recruits on day D is 1 - (moss FATES_NPLANT_PF[D] - FATES_RECRUITMENT_PF[D] / "
            f"365) / FATES_NPLANT_PF[D-1]; the implied loss is moss {FIELD_FIRE}[D] x 86400 / {FIELD_VEGC}[D-1]. Exit "
            "status: 0 if no violation; 1 otherwise; 2 if the inputs were refused, with the reason (for example more "
            "than one non-vascular PFT, a FATES-SP or ST3 run or one with fire off, records that are not one per day, "
            "a missing or non-finite field, or no moss plants); 3 if the script failed unexpectedly, which says "
            "nothing about the model. See the module docstring for the reasoning."
        ),
    )
    parser.add_argument(
        "lnd_in",
        help=(
            "the run's lnd_in (in the case's run directory or CaseDocs). use_fates_sp, use_fates_ed_st3, and "
            "fates_spitfire_mode are read from it, and so is fates_paramfile unless --paramfile is given"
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
    parser.add_argument(
        "--tolerance",
        type=float,
        help=(
            f"relative tolerance on the plant loss and the implied loss (default {TOLERANCE_DOUBLE:g} on a "
            f"double-precision tape, {TOLERANCE_SINGLE:g} if any field read is single precision)"
        ),
    )
    parser.add_argument(
        "--gate-multiple",
        type=float,
        default=GATE_MULTIPLE,
        help=(
            "the gate, as a multiple of the tolerance: on a day whose implied loss is above the gate, a plant loss "
            f"net of recruits not above the tolerance is a violation (default {GATE_MULTIPLE:g})"
        ),
    )
    args = parser.parse_args(argv)
    if args.tolerance is not None and not args.tolerance >= 0:
        parser.error("--tolerance must be a non-negative number")
    if not args.gate_multiple >= 1:
        parser.error("--gate-multiple must be at least 1")
    return args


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


def fortran_integer(name, raw):
    try:
        return int(raw.strip())
    except ValueError as error:
        raise Refusal(f"cannot read {name} = {raw} in lnd_in as an integer") from error


def fortran_string(raw):
    return raw.strip().strip("'\"")


def required(entries, path, name):
    if name not in entries:
        raise Refusal(f"{path} has no {name} in &clm_inparm")
    return entries[name]


def read_lnd_in(path, paramfile_override):
    """Refuse runs the checks do not cover; return the parameter file path and the fire mode."""
    if not os.path.isfile(path):
        raise Refusal(f"lnd_in not found: {path}")
    try:
        clm_inparm = read_namelist_group(path, "clm_inparm")
    except READ_ERRORS as error:
        raise Refusal(f"cannot read lnd_in {path}: {error}") from error

    if fortran_logical("use_fates_sp", required(clm_inparm, path, "use_fates_sp")):
        raise Refusal("this is a FATES-SP run (use_fates_sp = .true. in lnd_in), where fire never runs")
    if fortran_logical("use_fates_ed_st3", required(clm_inparm, path, "use_fates_ed_st3")):
        raise Refusal("this is a FATES ST3 run (use_fates_ed_st3 = .true. in lnd_in), where fire never runs")
    spitfire_mode = fortran_integer("fates_spitfire_mode", required(clm_inparm, path, "fates_spitfire_mode"))
    if spitfire_mode == 0:
        raise Refusal("this run has fire off (fates_spitfire_mode = 0 in lnd_in), so nothing would be checked")

    if paramfile_override:
        return paramfile_override, spitfire_mode
    paramfile = fortran_string(required(clm_inparm, path, "fates_paramfile"))
    return os.path.join(os.path.dirname(os.path.abspath(path)), paramfile), spitfire_mode


# --- parameter file ------------------------------------------------------------------------


def read_parameter(path, name):
    """One parameter's values as a flat array, from a JSON or netCDF FATES parameter file."""
    try:
        if path.endswith(".json"):
            with open(path) as handle:
                return np.ravel(np.asarray(json.load(handle)["parameters"][name]["data"]))
        with netCDF4.Dataset(path) as dataset:
            return np.ravel(np.ma.filled(dataset[name][:]))
    except KeyError as error:
        raise Refusal(f"{path} has no parameter {name}") from error
    except READ_ERRORS as error:
        raise Refusal(f"cannot read FATES parameter file {path}: {error}") from error


def read_moss_params(path):
    if not os.path.isfile(path):
        raise Refusal(f"FATES parameter file not found: {path}")

    vascular = read_parameter(path, "fates_vascular")
    nonvascular = [i + 1 for i, flag in enumerate(vascular) if int(flag) == 0]
    if len(nonvascular) != 1:
        raise Refusal(f"{path} has non-vascular PFTs {nonvascular}; the check needs exactly one")
    return MossParams(path=path, pft=nonvascular[0], npft=len(vascular))


# --- history files -------------------------------------------------------------------------


def require_fields(dataset, path):
    missing = [name for name in FIELDS + COORDINATES if name not in dataset]
    if missing:
        raise Refusal(f"{path} lacks {', '.join(missing)}; the check reads {', '.join(FIELDS + COORDINATES)}")


def is_instantaneous(variable):
    return variable.attrs.get("cell_methods", "").strip() == "time: instantaneous"


def is_single_precision(variable):
    return np.dtype(variable.encoding.get("dtype", variable.dtype)) == np.float32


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
    for lower, upper in np.asarray(dataset["time_bounds"].values, dtype=float):
        start = day_of(lower)
        end = day_of(upper - DAY_EDGE_SLACK)
        if start != end:
            raise Refusal(
                f"{path} has a record averaged from {moment(lower)} to {moment(upper)}, which is not a single day; "
                "the checks compare one day's values with the previous day's"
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
    """The file's records, and whether any field read is stored in single precision."""
    with open_history(path) as dataset:
        require_fields(dataset, path)
        if dataset.sizes.get(DIM_PFT) != moss.npft:
            raise Refusal(f"{path} has {dataset.sizes.get(DIM_PFT)} PFTs but {moss.path} has {moss.npft}; is it the run's parameter file?")
        nfuel = dataset.sizes.get(DIM_FUEL)
        if nfuel is None or nfuel < LIVE_MOSS_FUEL_CLASS:
            raise Refusal(f"{path}: dimension {DIM_FUEL} has size {nfuel}, too small for the live-moss fuel class ({LIVE_MOSS_FUEL_CLASS})")
        cells = max(grid_cells(dataset, FIELD_NPLANT, DIM_PFT), grid_cells(dataset, FIELD_BURNFRAC))
        if cells != 1:
            raise Refusal(f"{path} has {cells} grid cells; the check reads a single-site run")
        days = record_days(dataset, path)

        by_pft = {name: series(dataset, name, DIM_PFT, moss.pft - 1) for name in FIELDS_PFT}
        burnt = series(dataset, FIELD_BURNT, DIM_FUEL, LIVE_MOSS_FUEL_CLASS - 1)
        burnfrac = series(dataset, FIELD_BURNFRAC)

        records = [
            Record(
                day=day,
                label=day.strftime("%Y-%m-%d"),
                path=path,
                fire=by_pft[FIELD_FIRE][t],
                vegc=by_pft[FIELD_VEGC][t],
                nplant=by_pft[FIELD_NPLANT][t],
                recruitment=by_pft[FIELD_RECRUIT][t],
                burnt=burnt[t],
                burnfrac=burnfrac[t],
            )
            for t, day in enumerate(days)
        ]
        single = any(is_single_precision(dataset[name]) for name in FIELDS)
        return records, single


def refuse_non_finite(records):
    """Refuse a non-finite value, which would otherwise pass or skip a comparison silently."""
    for r in records:
        values = (
            (FIELD_FIRE, r.fire),
            (FIELD_VEGC, r.vegc),
            (FIELD_NPLANT, r.nplant),
            (FIELD_RECRUIT, r.recruitment),
            (FIELD_BURNT, r.burnt),
            (FIELD_BURNFRAC, r.burnfrac),
        )
        bad = [name for name, value in values if not np.isfinite(value)]
        if bad:
            raise Refusal(f"{r.path}, {r.label}: non-finite {', '.join(bad)}")


def read_records(history_files, moss):
    records = []
    single = False
    for path in history_files:
        try:
            file_records, file_single = read_file(path, moss)
        except (OSError, RuntimeError) as error:
            # netCDF4 raises these when a damaged file's data are read, after opening.
            raise Refusal(f"cannot read history file {path}: {error}") from error
        records.extend(file_records)
        single |= file_single
    records.sort(key=lambda r: r.day)
    for earlier, later in zip(records, records[1:]):
        if earlier.day == later.day:
            raise Refusal(f"{earlier.path} and {later.path} both have a record for {later.label}; the checks need one record per day")
    refuse_non_finite(records)
    return records, single


# --- checks --------------------------------------------------------------------------------


def previous_day(records, i):
    """The record for the calendar day before records[i], if the tape has one; else None."""
    if i == 0:
        return None
    previous = records[i - 1]
    if records[i].day - previous.day != ONE_DAY:
        return None
    return previous


@dataclass
class FireDay:
    """A day with moss fire mortality, and what checks 2, 3, and 4 make of it."""

    record: Record
    previous: object  # the previous day's Record, or None
    loss: object  # relative plant loss net of recruits, or None if not defined
    implied: object  # implied loss, or None if not defined
    not_judged: object  # why checks 2, 3, and 4 do not judge the day, or None
    note: str = ""


def fire_days(records):
    """Every day with moss fire mortality, with its relative and implied losses where defined."""
    days = []
    for i, current in enumerate(records):
        if current.fire == 0:
            continue
        previous = previous_day(records, i)
        if previous is None:
            days.append(FireDay(current, None, None, None, "no record for the previous day"))
            continue
        # Both are left undefined where their denominator is not positive; check 4 and
        # check 3 count those days as violations.
        loss = implied = None
        if previous.nplant > 0:
            loss = 1.0 - (current.nplant - current.recruits) / previous.nplant
            if previous.vegc > 0:
                implied = current.fire * SEC_PER_DAY / previous.vegc
        days.append(FireDay(current, previous, loss, implied, None))
    return days


def check_live_moss_burnt(records):
    """Check 1."""
    violations = []
    for r in records:
        if r.fire != 0 and r.burnt == 0:
            violations.append(
                Violation(
                    label=r.label,
                    detail=f"moss {FIELD_FIRE} {r.fire:.6e} kg m-2 s-1, live-moss {FIELD_BURNT} 0",
                )
            )
    return violations


@dataclass
class LossResult:
    compared: int  # days with a previous-day record, judged by check 4
    judged: int  # of them, days whose previous day has moss plants, judged by check 2
    gated: int  # of those, days judged by check 3
    gains: list  # check 2 violations
    no_loss: list  # check 3 violations
    below_gate: list  # FireDays whose implied loss is above the tolerance but not above the gate
    no_moss_before: list  # check 4 violations


def add_note(d, note):
    d.note = ", ".join(filter(None, (d.note, note)))


def check_losses(days, tolerance, gate):
    """Checks 2, 3, and 4, on the days with moss fire mortality whose previous day has a record."""
    result = LossResult(0, 0, 0, [], [], [], [])
    for d in days:
        if d.not_judged is not None:
            continue
        result.compared += 1
        if d.loss is None:
            # Fire kills only plants that existed before the day's recruitment.
            add_note(d, "no moss plants the day before")
            result.no_moss_before.append(Violation(label=d.record.label, detail=describe_day(d)))
            continue
        result.judged += 1
        if d.loss < -tolerance:
            add_note(d, "gain")
            result.gains.append(Violation(label=d.record.label, detail=describe_day(d)))
        if d.implied is None:
            # Moss plants cannot carry zero carbon, so the tape contradicts itself.
            result.gated += 1
            add_note(d, "moss plants but no moss carbon the day before")
            result.no_loss.append(Violation(label=d.record.label, detail=describe_day(d)))
        elif d.implied > gate:
            result.gated += 1
            if not d.loss > tolerance:
                add_note(d, "no plant loss above the gate")
                result.no_loss.append(Violation(label=d.record.label, detail=describe_day(d)))
        elif d.implied > tolerance:
            add_note(d, "implied loss below the gate, not judged by check 3")
            result.below_gate.append(d)
    return result


# --- report --------------------------------------------------------------------------------


def describe_day(d):
    r = d.record
    text = f"{FIELD_FIRE} {r.fire:.6e}, live-moss {FIELD_BURNT} {r.burnt:.6g}"
    if d.previous is not None:
        text += f", {FIELD_NPLANT} {d.previous.nplant:.12g} -> {r.nplant:.12g}"
    else:
        text += f", {FIELD_NPLANT} {r.nplant:.12g}"
    text += f", recruits {r.recruits:.6g} m-2"
    if d.not_judged is not None:
        return text + f"; not judged: {d.not_judged}"
    if d.loss is None:
        return text + "; relative loss net of recruits not defined (no moss plants the day before)"
    text += f"; relative loss net of recruits {d.loss:.6e}"
    if d.implied is None:
        return text + f", implied loss not defined (previous day's {FIELD_VEGC} {d.previous.vegc:.6g})"
    return text + f", implied loss {d.implied:.6e}"


def list_violations(title, violations):
    if not violations:
        return
    print(f"  {title} ({len(violations)}):")
    for v in violations:
        print(f"    {v.label}  {v.detail}")


def first_label(records):
    return f", first {records[0].label}" if records else ""


def report(records, nfiles, moss, spitfire_mode, tolerance, gate_multiple, single):
    """Print the report; return the exit status."""
    gate = gate_multiple * tolerance
    print(f"Parameter file: {moss.path}")
    print(f"Moss PFT {moss.pft}; fates_spitfire_mode {spitfire_mode}")
    print(f"Tape precision: {'single' if single else 'double'}")
    print(f"Tolerance: {tolerance:g}; gate: {gate_multiple:g} x tolerance = {gate:g}")
    print(f"Records: {len(records)} from {nfiles} file(s), {records[0].label} to {records[-1].label}")
    print(f"Records with moss plants ({FIELD_NPLANT} > 0): {sum(r.nplant > 0 for r in records)}")
    print()

    burning = [r for r in records if r.burnfrac != 0]
    live_moss = [r for r in records if r.burnt != 0]
    with_fire = [r for r in records if r.fire != 0]
    print("Burn days:")
    print(f"  days with {FIELD_BURNFRAC} nonzero: {len(burning)} of {len(records)}")
    print(f"  days with the live-moss entry of {FIELD_BURNT} nonzero: {len(live_moss)}{first_label(live_moss)}")
    print(f"  days with moss {FIELD_FIRE} nonzero: {len(with_fire)}{first_label(with_fire)}")
    print()

    failed = False

    burnt_violations = check_live_moss_burnt(records)
    print(f"Check 1, fire mortality only where live moss burns: {len(records)} records; moss {FIELD_FIRE} nonzero only where the live-moss entry of {FIELD_BURNT} is nonzero")
    list_violations("violations", burnt_violations)
    print(f"  violations: {len(burnt_violations)}")
    failed |= bool(burnt_violations)
    print()

    days = fire_days(records)
    losses = check_losses(days, tolerance, gate)
    not_judged = [d for d in days if d.not_judged is not None]

    print(
        f"Check 2, no gain on a fire day: {losses.judged} days judged; relative plant loss net of recruits, 1 - "
        f"({FIELD_NPLANT} - {FIELD_RECRUIT} / {DAYS_PER_YEAR:g}) / previous day's {FIELD_NPLANT}, >= -tolerance"
    )
    if not_judged:
        print(f"  days with moss fire mortality and no record for the previous day, not judged by checks 2, 3, and 4: {len(not_judged)}")
    list_violations("violations", losses.gains)
    print(f"  violations: {len(losses.gains)}")
    failed |= bool(losses.gains)
    print()

    print(
        f"Check 3, plant loss where the fire flux implies one: {losses.gated} days judged, those whose implied loss, "
        f"{FIELD_FIRE} x {SEC_PER_DAY:g} / previous day's {FIELD_VEGC}, is above the gate (relative plant loss net of "
        f"recruits > tolerance) or whose previous day has moss plants but no moss carbon (a violation)"
    )
    print(f"  days with implied loss above the tolerance but not above the gate, not judged: {len(losses.below_gate)}")
    for d in losses.below_gate:
        print(f"    {d.record.label}  {describe_day(d)}")
    list_violations("violations", losses.no_loss)
    print(f"  violations: {len(losses.no_loss)}")
    failed |= bool(losses.no_loss)
    print()

    print(
        f"Check 4, fire mortality only on moss that existed the day before: {losses.compared} days judged; previous "
        f"day's {FIELD_NPLANT} > 0"
    )
    list_violations("violations", losses.no_moss_before)
    print(f"  violations: {len(losses.no_moss_before)}")
    failed |= bool(losses.no_moss_before)
    print()

    print(f"Days with moss fire mortality ({len(days)}):")
    for d in days:
        print(f"  {d.record.label}  {describe_day(d)}" + (f"  [{d.note}]" if d.note else ""))
    print()

    if failed:
        print("FAIL: at least one violation.")
        return EXIT_FAIL
    if not days:
        print(f"PASS: moss never has fire mortality ({len(live_moss)} days with live moss burnt, {len(burning)} days with {FIELD_BURNFRAC} nonzero).")
        return EXIT_PASS
    counts = f"moss fire mortality on {len(days)} days; {losses.judged} judged by check 2, {losses.gated} by check 3, {losses.compared} by check 4"
    gaps = []
    if not_judged:
        gaps.append(f"{len(not_judged)} day(s) with moss fire mortality had no record for the previous day, so checks 2, 3, and 4 could not judge them")
    if losses.below_gate:
        gaps.append(f"{len(losses.below_gate)} day(s) had an implied loss above the tolerance but not above the gate, not judged by check 3")
    if gaps:
        print(f"PASS, but {'; '.join(gaps)} ({counts}).")
    else:
        print(f"PASS: every check holds within the tolerance ({counts}).")
    return EXIT_PASS


def main(argv=None):
    args = parse_args(argv)
    try:
        paramfile, spitfire_mode = read_lnd_in(args.lnd_in, args.paramfile)
        moss = read_moss_params(paramfile)
        records, single = read_records(args.history_files, moss)
        nfiles = len(args.history_files)
        if not any(r.nplant > 0 for r in records):
            raise Refusal(
                f"no record in the {nfiles} history file(s) has moss plants ({FIELD_NPLANT} > 0), so there is nothing "
                "to check; is this a moss run?"
            )
        tolerance = args.tolerance
        if tolerance is None:
            tolerance = TOLERANCE_SINGLE if single else TOLERANCE_DOUBLE
        return report(records, nfiles, moss, spitfire_mode, tolerance, args.gate_multiple, single)
    except Refusal as refusal:
        print(f"REFUSED: {refusal}", file=sys.stderr)
        return EXIT_REFUSED
    except Exception:  # pylint: disable=broad-except
        # A crash must not read as a failed check (1) or a refusal (2).
        traceback.print_exc()
        print("ERROR: the script failed unexpectedly; this says nothing about the model.", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
