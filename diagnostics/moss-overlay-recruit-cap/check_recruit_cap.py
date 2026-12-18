#!/usr/bin/env python3
"""Check, day by day on a FATES history tape, that moss recruitment stays within open area.

Moss cover grows only through recruitment, so FATES caps a non-vascular PFT's recruits at
the number whose crowns fit in the open area of the canopy layer they enter: that layer's
capacity, the patch area, less the crown area of every cohort already in it, clamped at 0
(recruitment in biogeochem/EDPhysiologyMod.F90, with MossRecruitCap in
biogeochem/FatesMossGrowthMod.F90 and CanopyLayerCrownArea in
biogeochem/EDCanopyStructureMod.F90). Each recruit's crown is the moss footprint A,
fates_allom_d2ca_coefficient_max, which the script requires to equal _min; with the moss
crown-area exponent at 0, a moss plant's crown area is A at any height. FATES stops at
startup unless that exponent, fates_allom_d2bl2 + fates_allom_blca_expnt_diff, is 0 for a
non-vascular PFT (FatesCheckParams in main/EDPftvarcon.F90). In nocomp mode a
patch holds one PFT, so the moss patches hold only moss.

What the model does each day, from src/fates:
  - ed_ecosystem_dynamics (main/EDMainMod.F90) runs ed_integrate_state_variables, which
    applies the day's non-disturbance mortality (every rate in dndt) to each cohort's plant count, then recruitment,
    then cohort termination and fusion, then patch disturbance (spawn_patches, where fire
    acts). ed_update_site then updates the canopy spread and canopy structure, and
    history is written after it.
  - So between day D-1's history and day D's recruitment, moss crown area changes only
    through day D's non-disturbance mortality (every rate in dndt), which can only lower it, and moss patch area
    does not change. The open area recruits see on day D is therefore at least day D-1's
    open moss area as the tape records it, and equal to it on a day without moss
    mortality.
  - History (main/FatesHistoryInterfaceMod.F90), per PFT, per m2 of land:
      FATES_CROWNAREA_PF = sum over cohorts, including those recruited today, of c_area,
        m2 m-2;
      FATES_NOCOMP_PATCHAREA_PF = sum of the areas of patches labeled with the PFT, m2 m-2;
      FATES_RECRUITMENT_PF = the plants recruited since the last history write x
        days_per_year (365) / m2_per_ha, m-2 yr-1. On a daily tape that is one day's
        recruits, so FATES_RECRUITMENT_PF x A / 365 is the crown area recruited that day,
        m2 m-2.
  - FATES dynamics run on the first timestep of each day and history is filled right after
    them, so a daily-mean record holds that day's dynamics values unchanged.
  - Recruitment runs only when both ST3 and SP are off (ed_ecosystem_dynamics).

Checks 1 and 2 judge moss site totals, summed over every moss patch, and nothing on the
tape is per patch. Fire splits the moss patch (spawn_patches makes a new patch from the
disturbed area even when the live-moss burn fraction is 0), so a run can have several moss
patches. Once area opens in one moss patch, an overfill in another can be masked in the
totals. And since recruits are capped per patch, the totals could also fail check 2 on a
correct model once one moss patch is overfilled while another is open, which already
requires the cap to have failed.

Checks, on the moss PFT, each against a relative tolerance tol:
  1. Crown area within patch area, on every record: FATES_CROWNAREA_PF does not exceed
     FATES_NOCOMP_PATCHAREA_PF by more than tol x FATES_NOCOMP_PATCHAREA_PF. (Crown area on
     a record with no moss patch area fails.)
  2. Recruited area within the previous day's open area, on every record whose previous
     calendar day also has a record: FATES_RECRUITMENT_PF[D] x A / 365 does not exceed
     max(0, FATES_NOCOMP_PATCHAREA_PF[D-1] - FATES_CROWNAREA_PF[D-1]) by more than tol x
     FATES_NOCOMP_PATCHAREA_PF[D-1]. A record whose previous day is missing from the tape
     (the first record, or one after a gap) is skipped and counted. This holds on any day
     without moss mortality, whether or not the layer is full; on a day moss plants die,
     the recruits may also fill the crown area those plants left, so a run with moss
     mortality can fail this check on such a day without breaking the cap.
  3. With --expect-full, meant for a run that starts with a moss mat covering its patch
     (the closed-mat test): moss crown area fills its patch, FATES_CROWNAREA_PF >=
     FATES_NOCOMP_PATCHAREA_PF x (1 - tol), on every record before the first-burn cutoff.
     A fire that burns moss can kill or defoliate it, so fill is not expected after one.
     The cutoff is the first record whose live-moss fuel class (the 7th) of
     FATES_FUEL_BURNT_BURNFRAC_FC is nonzero; that record and every later one are not
     judged, and the report names the cutoff date. The live-moss class can be nonzero on
     a day only a non-moss patch burns, so the cutoff can come early, which errs toward
     judging fewer days. A judged record with no moss patch area is a violation.

The report also gives, for information: the number of days with moss recruitment; the
largest recruited crown area on a day whose previous day's moss crown area filled its
patch (to within tol); the largest excess of crown area over patch area; the smallest
ratio of moss crown area to patch area; and the largest relative change in moss
FATES_NPLANT_PF from the first record. On a closed mat with no moss mortality and no
burn, the last two say that no plants were added or lost.

Refusals (exit 2, with the reason), for inputs the checks do not cover:
  - not exactly one non-vascular PFT (fates_vascular = 0) in the parameter file, or a moss
    footprint that is not a single value (fates_allom_d2ca_coefficient_min not equal to
    _max);
  - a FATES-SP run (use_fates_sp) or a FATES ST3 run (use_fates_ed_st3), where
    recruitment never runs, or a run not in nocomp
    mode (use_fates_nocomp), where FATES_NOCOMP_PATCHAREA_PF does not give the area moss
    can occupy;
  - a record that is not one day's values, or two records on the same day;
  - a missing field, a tape with more than one grid cell, a PFT count that differs from
    the parameter file's, or too few fuel classes for the live-moss class;
  - a non-finite value in any field read;
  - no record with moss patch area, since then nothing is checked and a tape without moss
    would pass;
  - inputs that cannot be read or parsed.

Tolerance: the default, 1e-9 relative to patch area on a double-precision tape, is far
above the rounding of a sum of patch areas, of order 1e-15 of the total, and far below the
crown area one day's recruitment adds where the layer is open. Single-precision storage
adds up to 6e-8 per value, so the default is 1e-5 if any field read is single precision.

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

# FATES's days_per_year (src/fates/main/FatesConstantsMod.F90), by which the history
# multiplies the day's recruits to give FATES_RECRUITMENT_PF per year.
DAYS_PER_YEAR = 365.0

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

FIELD_CROWNAREA = "FATES_CROWNAREA_PF"
FIELD_PATCHAREA = "FATES_NOCOMP_PATCHAREA_PF"
FIELD_RECRUIT = "FATES_RECRUITMENT_PF"
FIELD_NPLANT = "FATES_NPLANT_PF"
FIELD_BURN = "FATES_FUEL_BURNT_BURNFRAC_FC"
FIELDS_PFT = (FIELD_CROWNAREA, FIELD_PATCHAREA, FIELD_RECRUIT, FIELD_NPLANT)
FIELDS = FIELDS_PFT + (FIELD_BURN,)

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
    footprint: float  # m2 crown per plant


@dataclass
class Record:
    """One day's moss values at the tape's one grid cell."""

    day: object  # cftime datetime at 00:00 of the record's day
    label: str
    path: str
    crownarea: float  # m2 m-2
    patcharea: float  # m2 m-2
    recruitment: float  # m-2 yr-1
    nplant: float  # m-2
    burnt: float  # live-moss class of FATES_FUEL_BURNT_BURNFRAC_FC

    @property
    def has_patch(self):
        return bool(self.patcharea > 0)

    @property
    def open_area(self):
        """Open moss area, m2 m-2."""
        return max(0.0, self.patcharea - self.crownarea)


@dataclass
class Violation:
    label: str
    detail: str


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description=(
            "Check, day by day on a nocomp moss run's daily history tape, that moss recruitment stays within the "
            f"open area of its patch: moss {FIELD_CROWNAREA} never exceeds {FIELD_PATCHAREA}, and the "
            f"crown area recruited each day, {FIELD_RECRUIT} x footprint / 365, never exceeds the previous day's open "
            "moss area. With --expect-full, also that moss crown area fills its patch until moss first burns."
        ),
        epilog=(
            "Each check allows the tolerance times the moss patch area. Exit status: 0 if no violation; 1 otherwise; "
            "2 if the inputs were refused, with the reason (for example more than one non-vascular PFT, a FATES-SP or "
            "ST3 or non-nocomp run, records that are not one per day, a missing or non-finite field, or no moss patch); 3 if "
            "the script failed unexpectedly, which says nothing about the model. See the module docstring for the "
            "reasoning."
        ),
    )
    parser.add_argument(
        "--expect-full",
        action="store_true",
        help=(
            f"also count as a violation any record before the first-burn cutoff that has no moss patch area or whose moss {FIELD_CROWNAREA} is below "
            f"{FIELD_PATCHAREA} x (1 - tolerance). For a run that starts with a moss mat covering its patch, such as "
            f"the closed-mat moss test. The cutoff is the first record whose live-moss class of {FIELD_BURN} is "
            "nonzero; it and later records are not judged"
        ),
    )
    parser.add_argument(
        "lnd_in",
        help=(
            "the run's lnd_in (in the case's run directory or CaseDocs). use_fates_sp, use_fates_ed_st3, and use_fates_nocomp are read "
            "from it, and so is fates_paramfile unless --paramfile is given"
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
            f"allowance in every check, relative to the moss patch area (default {TOLERANCE_DOUBLE:g} on a "
            f"double-precision tape, {TOLERANCE_SINGLE:g} if any field read is single precision)"
        ),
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


def fortran_string(raw):
    return raw.strip().strip("'\"")


def required(entries, path, name):
    if name not in entries:
        raise Refusal(f"{path} has no {name} in &clm_inparm")
    return entries[name]


def read_lnd_in(path, paramfile_override):
    """Refuse runs the checks do not cover, and return the parameter file path to use."""
    if not os.path.isfile(path):
        raise Refusal(f"lnd_in not found: {path}")
    try:
        clm_inparm = read_namelist_group(path, "clm_inparm")
    except READ_ERRORS as error:
        raise Refusal(f"cannot read lnd_in {path}: {error}") from error

    if fortran_logical("use_fates_sp", required(clm_inparm, path, "use_fates_sp")):
        raise Refusal("this is a FATES-SP run (use_fates_sp = .true. in lnd_in), where recruitment never runs")
    if fortran_logical("use_fates_ed_st3", required(clm_inparm, path, "use_fates_ed_st3")):
        raise Refusal("this is a FATES ST3 run (use_fates_ed_st3 = .true. in lnd_in), where recruitment never runs")
    if not fortran_logical("use_fates_nocomp", required(clm_inparm, path, "use_fates_nocomp")):
        raise Refusal(
            f"this run is not in nocomp mode (use_fates_nocomp = .false. in lnd_in), so {FIELD_PATCHAREA} does not "
            "give the area moss can occupy"
        )

    if paramfile_override:
        return paramfile_override
    paramfile = fortran_string(required(clm_inparm, path, "fates_paramfile"))
    return os.path.join(os.path.dirname(os.path.abspath(path)), paramfile)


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
    pft = nonvascular[0]
    i = pft - 1

    footprint_min = float(read_parameter(path, "fates_allom_d2ca_coefficient_min")[i])
    footprint_max = float(read_parameter(path, "fates_allom_d2ca_coefficient_max")[i])
    if footprint_min != footprint_max:
        raise Refusal(
            f"moss PFT {pft} has fates_allom_d2ca_coefficient_min {footprint_min} and _max {footprint_max}; "
            "a recruit's crown area is a single footprint only when they are equal"
        )
    return MossParams(path=path, pft=pft, npft=len(vascular), footprint=footprint_max)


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


def series(dataset, name, dim, index):
    """One entry of a FATES dimension, one value per record, at the tape's one grid cell."""
    selected = dataset[name].isel({dim: index}).transpose("time", ...)
    return np.asarray(selected.values, dtype=float).reshape(dataset.sizes["time"])


def read_file(path, moss):
    """The file's records, and whether any field read is stored in single precision."""
    with open_history(path) as dataset:
        require_fields(dataset, path)
        if dataset.sizes.get(DIM_PFT) != moss.npft:
            raise Refusal(f"{path} has {dataset.sizes.get(DIM_PFT)} PFTs but {moss.path} has {moss.npft}; is it the run's parameter file?")
        nfuel = dataset.sizes.get(DIM_FUEL)
        if nfuel is None or nfuel < LIVE_MOSS_FUEL_CLASS:
            raise Refusal(f"{path}: dimension {DIM_FUEL} has size {nfuel}, too small for the live-moss fuel class ({LIVE_MOSS_FUEL_CLASS})")
        cells = int(np.prod([dataset.sizes[dim] for dim in dataset[FIELD_CROWNAREA].dims if dim not in ("time", DIM_PFT)]))
        if cells != 1:
            raise Refusal(f"{path} has {cells} grid cells; the check reads a single-site run")
        days = record_days(dataset, path)

        by_pft = {name: series(dataset, name, DIM_PFT, moss.pft - 1) for name in FIELDS_PFT}
        burnt = series(dataset, FIELD_BURN, DIM_FUEL, LIVE_MOSS_FUEL_CLASS - 1)

        records = [
            Record(
                day=day,
                label=day.strftime("%Y-%m-%d"),
                path=path,
                crownarea=by_pft[FIELD_CROWNAREA][t],
                patcharea=by_pft[FIELD_PATCHAREA][t],
                recruitment=by_pft[FIELD_RECRUIT][t],
                nplant=by_pft[FIELD_NPLANT][t],
                burnt=burnt[t],
            )
            for t, day in enumerate(days)
        ]
        single = any(is_single_precision(dataset[name]) for name in FIELDS)
        return records, single


def refuse_non_finite(records):
    """Refuse a non-finite value, which would otherwise pass or skip a comparison silently."""
    for r in records:
        values = (
            (FIELD_CROWNAREA, r.crownarea),
            (FIELD_PATCHAREA, r.patcharea),
            (FIELD_RECRUIT, r.recruitment),
            (FIELD_NPLANT, r.nplant),
            (FIELD_BURN, r.burnt),
        )
        bad = [name for name, value in values if not np.isfinite(value)]
        if bad:
            raise Refusal(f"{r.path}, {r.label}: non-finite moss {', '.join(bad)}")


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


def recruited_area(record, moss):
    """Crown area recruited on the record's day, m2 m-2."""
    return record.recruitment * moss.footprint / DAYS_PER_YEAR


def fills(record, tolerance):
    """Whether moss crown area fills its patch to within the tolerance."""
    return record.has_patch and record.crownarea >= record.patcharea * (1.0 - tolerance)


def check_within_patch(records, tolerance):
    """Check 1."""
    violations = []
    for r in records:
        # Written so that a NaN difference counts as above the allowance.
        if not r.crownarea - r.patcharea <= tolerance * r.patcharea:
            violations.append(
                Violation(
                    label=r.label,
                    detail=(
                        f"{FIELD_CROWNAREA} {r.crownarea:.12g}, {FIELD_PATCHAREA} {r.patcharea:.12g}, excess "
                        f"{r.crownarea - r.patcharea:.3e}"
                        + (f" ({(r.crownarea - r.patcharea) / r.patcharea:.3e} of patch area)" if r.has_patch else "")
                    ),
                )
            )
    return violations


@dataclass
class RecruitedResult:
    compared: int
    skipped: list  # labels of records with no record for the previous day
    skipped_with_recruitment: list  # those of them with moss recruitment
    violations: list


def check_recruited(records, moss, tolerance):
    """Check 2."""
    result = RecruitedResult(0, [], [], [])
    for i, current in enumerate(records):
        previous = previous_day(records, i)
        if previous is None:
            result.skipped.append(current.label)
            if current.recruitment > 0:
                result.skipped_with_recruitment.append(current.label)
            continue
        result.compared += 1
        recruited = recruited_area(current, moss)
        open_area = previous.open_area
        if not recruited - open_area <= tolerance * previous.patcharea:
            result.violations.append(
                Violation(
                    label=current.label,
                    detail=(
                        f"recruited crown area {recruited:.6e} ({FIELD_RECRUIT} {current.recruitment:.6g}), previous "
                        f"day's open moss area {open_area:.6e} ({FIELD_PATCHAREA} {previous.patcharea:.12g}, "
                        f"{FIELD_CROWNAREA} {previous.crownarea:.12g}), excess {recruited - open_area:.3e}"
                    ),
                )
            )
    return result


def first_burn(records):
    """Index of the first record whose live-moss burn fraction is nonzero, or None."""
    for i, r in enumerate(records):
        if r.burnt != 0:
            return i
    return None


@dataclass
class FillResult:
    judged: int
    smallest: tuple  # (crown area / patch area, label) over judged records with a moss patch, or None
    violations: list


def check_fill(judged_records, tolerance):
    """Check 3, on the records before the first-burn cutoff."""
    result = FillResult(len(judged_records), None, [])
    for r in judged_records:
        if r.has_patch:
            ratio = r.crownarea / r.patcharea
            if result.smallest is None or ratio < result.smallest[0]:
                result.smallest = (ratio, r.label)
        # A record with no moss patch area has no mat to fill it, so it is not filled.
        if not fills(r, tolerance):
            result.violations.append(
                Violation(
                    label=r.label,
                    detail=(
                        f"{FIELD_CROWNAREA} {r.crownarea:.12g}, {FIELD_PATCHAREA} {r.patcharea:.12g}, shortfall "
                        f"{r.patcharea - r.crownarea:.3e}"
                        + (f" ({(r.patcharea - r.crownarea) / r.patcharea:.3e} of patch area)" if r.has_patch else " (no moss patch area)")
                    ),
                )
            )
    return result


# --- report --------------------------------------------------------------------------------


def list_violations(title, violations):
    if not violations:
        return
    print(f"  {title} ({len(violations)}):")
    for v in violations:
        print(f"    {v.label}  {v.detail}")


def list_labels(labels):
    return f"{len(labels)} ({', '.join(labels[:5])}{', ...' if len(labels) > 5 else ''})"


def describe_information(records, moss, tolerance):
    print("Information:")
    recruiting = [r for r in records if r.recruitment > 0]
    print(
        f"  days with moss recruitment ({FIELD_RECRUIT} > 0): {len(recruiting)} of {len(records)}"
        + (f", first {recruiting[0].label}, last {recruiting[-1].label}" if recruiting else "")
    )

    largest = None
    for i, current in enumerate(records):
        previous = previous_day(records, i)
        if previous is None or not fills(previous, tolerance):
            continue
        recruited = recruited_area(current, moss)
        if largest is None or recruited > largest[0]:
            largest = (recruited, current.label, previous.patcharea)
    if largest is None:
        print("  largest recruited crown area on a day whose previous day's moss crown area filled its patch: no such day")
    else:
        print(
            "  largest recruited crown area on a day whose previous day's moss crown area filled its patch: "
            f"{largest[0]:.3e} m2 m-2 ({largest[0] / largest[2]:.3e} of patch area) on {largest[1]}"
        )

    with_patch = [r for r in records if r.has_patch]
    excess = max(with_patch, key=lambda r: (r.crownarea - r.patcharea) / r.patcharea)
    print(
        f"  largest excess of crown area over patch area: {excess.crownarea - excess.patcharea:.3e} m2 m-2 "
        f"({(excess.crownarea - excess.patcharea) / excess.patcharea:.3e} of patch area) on {excess.label}"
    )
    smallest = min(with_patch, key=lambda r: r.crownarea / r.patcharea)
    print(f"  smallest ratio of moss crown area to patch area: {smallest.crownarea / smallest.patcharea:.12g} on {smallest.label}")

    first = records[0]
    if first.nplant > 0:
        change = max(records, key=lambda r: abs(r.nplant - first.nplant))
        print(
            f"  largest relative change in moss {FIELD_NPLANT} from the first record ({first.label}, "
            f"{first.nplant:.9g} m-2): {abs(change.nplant - first.nplant) / first.nplant:.3e} on {change.label}"
        )
    else:
        print(f"  largest relative change in moss {FIELD_NPLANT} from the first record: not defined, the first record ({first.label}) has no moss plants")
    return len(recruiting)


def report(records, nfiles, moss, tolerance, single, expect_full):
    """Print the report; return the exit status."""
    print(f"Parameter file: {moss.path}")
    print(f"Moss PFT {moss.pft}; footprint (fates_allom_d2ca_coefficient_max) {moss.footprint:g} m2")
    print(f"Tape precision: {'single' if single else 'double'}")
    print(f"Tolerance, relative to the moss patch area: {tolerance:g}")
    print(f"Records: {len(records)} from {nfiles} file(s), {records[0].label} to {records[-1].label}")
    print(f"Records with moss patch area ({FIELD_PATCHAREA} > 0): {sum(r.has_patch for r in records)}")
    print()

    failed = False

    within = check_within_patch(records, tolerance)
    print(f"Check 1, crown area within patch area: {len(records)} records; {FIELD_CROWNAREA} <= {FIELD_PATCHAREA} x (1 + tolerance)")
    list_violations("violations", within)
    print(f"  violations: {len(within)}")
    failed |= bool(within)
    print()

    recruited = check_recruited(records, moss, tolerance)
    print(
        f"Check 2, recruited area within the previous day's open area: {recruited.compared} days compared; "
        f"{FIELD_RECRUIT} x {moss.footprint:g} / {DAYS_PER_YEAR:g} <= max(0, previous day's {FIELD_PATCHAREA} - "
        f"{FIELD_CROWNAREA}) + tolerance x previous day's {FIELD_PATCHAREA}"
    )
    print(f"  days with no record for the previous day, not compared: {list_labels(recruited.skipped)}")
    if recruited.skipped_with_recruitment:
        print(f"  of which with moss recruitment: {list_labels(recruited.skipped_with_recruitment)}")
    list_violations("violations", recruited.violations)
    print(f"  violations: {len(recruited.violations)}")
    failed |= bool(recruited.violations)
    print()

    fill = None
    if expect_full:
        cutoff = first_burn(records)
        if cutoff is None:
            print(f"Check 3, fill (--expect-full): no record has a nonzero live-moss {FIELD_BURN}; every record judged")
            judged = records
        else:
            judged = records[:cutoff]
            print(
                f"Check 3, fill (--expect-full): first-burn cutoff {records[cutoff].label}, the first record whose "
                f"live-moss {FIELD_BURN} is nonzero ({records[cutoff].burnt:.6g}); {len(records) - cutoff} records from "
                "it on not judged"
            )
        fill = check_fill(judged, tolerance)
        print(f"  {fill.judged} records judged; {FIELD_PATCHAREA} > 0 and {FIELD_CROWNAREA} >= {FIELD_PATCHAREA} x (1 - tolerance)")
        if fill.smallest is not None:
            print(f"  smallest ratio of crown area to patch area among them: {fill.smallest[0]:.12g} on {fill.smallest[1]}")
        list_violations("violations", fill.violations)
        print(f"  violations: {len(fill.violations)}")
        failed |= bool(fill.violations)
        print()

    recruiting_days = describe_information(records, moss, tolerance)
    print()

    if failed:
        print("FAIL: at least one violation.")
        return EXIT_FAIL
    gaps = []
    if recruited.compared == 0:
        gaps.append("check 2 compared no day, since no record has a record for its previous day")
    if fill is not None and fill.judged == 0:
        gaps.append("check 3 judged no record, since the first record is already at the first-burn cutoff")
    counts = f"moss recruitment on {recruiting_days} of {len(records)} days"
    if fill is not None and fill.judged > 0:
        counts += f"; --expect-full: moss crown area filled its patch on all {fill.judged} records judged"
    if gaps:
        print(f"PASS, but {'; '.join(gaps)} ({counts}).")
    else:
        print(f"PASS: every check holds within the tolerance ({counts}).")
    return EXIT_PASS


def main(argv=None):
    args = parse_args(argv)
    try:
        moss = read_moss_params(read_lnd_in(args.lnd_in, args.paramfile))
        records, single = read_records(args.history_files, moss)
        nfiles = len(args.history_files)
        if not any(r.has_patch for r in records):
            raise Refusal(
                f"no record in the {nfiles} history file(s) has moss patch area ({FIELD_PATCHAREA} > 0), so there is "
                "nothing to check; is this a moss run?"
            )
        tolerance = args.tolerance
        if tolerance is None:
            tolerance = TOLERANCE_SINGLE if single else TOLERANCE_DOUBLE
        return report(records, nfiles, moss, tolerance, single, args.expect_full)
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
