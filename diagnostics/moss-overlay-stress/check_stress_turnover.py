#!/usr/bin/env python3
"""Check moss leaf loss under prolonged carbon stress, day by day, on a FATES history tape.

A moss cohort counts its consecutive days with NPP at or below zero (d_cum) and, once the
count is past an onset, loses an extra fraction k_l(d_cum) of its leaf each day (Druel et
al. 2017, Eq. 3): zero up to and including d0, rising linearly to k_l_max at dm, falling
linearly back to zero at df, and zero from then on. d0, dm, df, and k_l_max are the lnd_in
reals fates_moss_stress_onset_days, _peak_days, _end_days, and fates_moss_stress_turnover_max.

What the model does each day, from src/fates:
  - MossMaintTurnover (biogeochem/FatesMossGrowthMod.F90) updates d_cum first and then
    takes the rate from the updated count, so the rate on a day uses that day's count.
  - A stress day is one whose NPP is at or below zero (MossStressDays); any positive NPP
    resets the count to zero. The NPP is the cohort's npp_acc for the day just integrated,
    set in ed_integrate_state_variables (main/EDMainMod.F90) just before grazing.
    FATES_NPP_PF on the same record is npp_acc_hold, set alongside it and the same quantity
    in other units, less excess respiration, which only the CNP allocation hypothesis has.
    So with carbon-only allocation the sign of FATES_NPP_PF on day D decides whether d_cum
    on day D went up by one or to zero.
  - The loss is rate x the cohort's leaf at that moment, which is after the day's grazing
    (FatesGrazing, called just before MossMaintTurnover) and before the day's growth,
    mortality, and every patch and cohort change. The leaf floor in PRTMaintTurnover can
    cut the actual loss short, but the diagnostic is still rate x leaf, so the floor does
    not affect what is checked here. Self-shading loss goes into the same turnover but is
    recorded separately, so it does not either.
  - FATES_MOSS_STRESS_TURNOVER_PF is the sum over moss cohorts of n / area x that loss /
    sec_per_day, kg m-2 s-1 (update_history_dyn in main/FatesHistoryInterfaceMod.F90),
    with n the plant count when history is written, after the day's mortality (the update
    of n at the end of ed_integrate_state_variables). FATES_MOSS_DCUM_PF is d_cum averaged
    over moss plants, weighted by n.
  - FATES dynamics run on the first timestep of each day (is_beg_curr_day in
    src/main/clm_driver.F90) and history is filled right after them (dynamics_driv in
    src/utils/clmfates_interfaceMod.F90), so a daily-mean record holds that day's dynamics
    values unchanged.

Between day D-1's history and day D's turnover nothing changes a moss plant's leaf except
day D's grazing: fire defoliation (in spawn_patches) comes after the day's turnover, and
an evergreen moss has no phenological leaf drop or flushing. The plant count, though,
falls by day D's mortality before day D's history. So for one moss cohort and no grazing,

    FATES_MOSS_STRESS_TURNOVER_PF[D] x sec_per_day / FATES_NPLANT_PF[D]
        = k_l(d_cum[D]) x FATES_LEAFC_PF[D-1] / FATES_NPLANT_PF[D-1]

exactly: the per-plant leaf, not the per-area leaf, carries over. Dividing by the previous
day's FATES_LEAFC_PF alone would be off by that day's surviving fraction of plants.

What is checked is the recorded diagnostic, rate x leaf, which MossMaintTurnover sets
before it calls PRTMaintTurnover; that the rate is then removed from the leaf pool is not
checked. A model that recorded the diagnostic but never passed the rate on as
extra_leaf_turnover would pass.

The checks need one moss cohort, and moss recruitment ends that. A recruit cohort starts
with d_cum 0, cannot fuse with older cohorts on the day it is recruited, and counts in the plant-weighted
FATES_MOSS_DCUM_PF and in FATES_NPLANT_PF while carrying its own count and its own stress
loss; recruits that survive may stay separate cohorts with counts of their own. So the checks
judge only the window of records before the first record with moss recruitment
(FATES_RECRUITMENT_PF > 0 for moss), and the report gives the window's last date and the
number of records left out. On a run that recruits moss in its first year the window
cannot see the next stress run, the next year's reset, or, in an ERS test,
continuity across the restart (which CIME's COMPARE_base_rest covers). The one exception is a reset
on the first recruitment day itself, which check 1 still judges (see check_dcum_steps). After the window the report
lists each stress run's start, peak count, and reset date, read from the plant-weighted
count; that listing is approximate, unchecked, and does not affect the exit status.

Checks, each on records in the window with moss (FATES_NPLANT_PF > 0) and, where a check
compares a day with the one before, only where the two records are consecutive days that
both have moss:
  1. d_cum steps: FATES_MOSS_DCUM_PF[D] is FATES_MOSS_DCUM_PF[D-1] + 1 where
     FATES_NPP_PF[D] <= 0, and 0 where it is > 0. Stress days and resets are counted
     separately, and a pass with no reset checked says so.
  2. Where the loss is non-zero: FATES_MOSS_STRESS_TURNOVER_PF[D] is non-zero exactly where
     d0 < d_cum[D] < df (both strict, as in MossStressTurnoverRate), and exactly zero
     elsewhere.
  3. Per-day fraction: the left side of the identity above divided by the per-plant leaf
     equals k_l(d_cum[D]), computed here from lnd_in, wherever k_l(d_cum[D]) > 0.
  4. Per stress run: each run of consecutive stress days is listed with its start, length,
     and the sum and product of (1 - fraction) of its per-day fractions. A run whose
     fractions are on the tape for every count with k_l > 0 is judged against the sum and
     product of k_l(d) over those counts, computed here from the parameters.

Refusals (exit 2, with the reason), for inputs the identities do not cover:
  - not exactly one non-vascular PFT (fates_vascular = 0) in the parameter file;
  - a FATES-SP or ST3 run, a run without use_fates_moss, or CNP allocation
    (fates_parteh_mode other than 1), where excess respiration makes FATES_NPP_PF differ
    from the NPP that decides a stress day;
  - moss that can be grazed (fates_landuse_grazing_rate x the moss
    fates_landuse_grazing_palatability > 0 for some land-use class), since grazing removes
    leaf between the two sides of the identity;
  - a moss PFT that is not evergreen (fates_phen_leaf_habit other than 1), since leaf drop
    or flushing at the start of a day changes leaf before the day's turnover;
  - a record that is not one day's values, or two records on the same day;
  - a missing field, a tape with more than one grid cell, or a PFT count that differs
    from the parameter file's;
  - a non-finite FATES_NPLANT_PF or moss FATES_RECRUITMENT_PF on any record (either would
    hide a record's moss or the window's end), or a non-finite value in any other field
    read on a record with moss;
  - no record with moss before the first moss recruitment, or no two consecutive days
    before it that both have moss;
  - evidence of more than one moss cohort on a record in the window: moss plants in more
    than one size class of FATES_NPLANT_SZPF, or a FATES_MOSS_DCUM_PF that is not a whole
    number (a single cohort's count always is, and a mean over cohorts whose counts differ
    is not). Several moss cohorts in one size class with equal counts cannot be seen on
    the tape; the identity in check 3 then holds only to the extent that the cohorts'
    mortality on the day is the same.
  - inputs that cannot be read or parsed.

Tolerance: the identity in check 3 is exact up to rounding. Each record value is a few
products and a time mean of a value that is constant through the day, and the script adds
four more operations, so on a double-precision tape the relative error is of order 1e-14
and the default tolerance is 1e-9. Single-precision storage adds up to 6e-8 per value,
about 2.4e-7 over the four values in the ratio, and the default is 1e-5 if any field read
is single precision. Check 4 uses the same tolerance: a run's sum has at most the per-day
relative error, and its product at most that times sum(k_l) / (1 - k_l_max). Checks 1
and 2 are exact.

Exit status: 0 if no violation in checks 1-3 and no judged run in check 4 fails; 1
otherwise; 2 if the inputs were refused; 3 if the script itself failed unexpectedly (the
traceback is printed), which says nothing about the model.

Run with the ctsm_pylib Python (needs numpy, xarray, netCDF4, and cftime).
"""
import argparse
import datetime
import json
import math
import os
import re
import sys
import traceback
from dataclasses import dataclass, field

import cftime
import netCDF4
import numpy as np
import xarray as xr

TOLERANCE_DOUBLE = 1e-9
TOLERANCE_SINGLE = 1e-5

# FATES's sec_per_day (src/fates/main/FatesConstantsMod.F90).
SEC_PER_DAY = 86400.0

# fates_phen_leaf_habit value of an evergreen PFT (ievergreen in FatesConstantsMod.F90).
EVERGREEN = 1

# fates_parteh_mode of the carbon-only allocation hypothesis.
PARTEH_CARBON_ONLY = 1

# How far FATES_MOSS_DCUM_PF may be from a whole number and still be read as one cohort's
# count. A single cohort's mean is (n x d) / n, which is d to within a few ulps.
DCUM_WHOLE_SLACK = 1e-6

# Days subtracted from a time before taking its date, so that a time exactly at midnight
# (the end of an averaging interval, or an instantaneous record written then) is dated by
# the day that just ended. Small enough not to cross back over any other day boundary.
DAY_EDGE_SLACK = 1e-6

ONE_DAY = datetime.timedelta(days=1)

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_REFUSED = 2
EXIT_ERROR = 3

FIELD_DCUM = "FATES_MOSS_DCUM_PF"
FIELD_STRESS = "FATES_MOSS_STRESS_TURNOVER_PF"
FIELD_LEAF = "FATES_LEAFC_PF"
FIELD_NPLANT = "FATES_NPLANT_PF"
FIELD_NPP = "FATES_NPP_PF"
FIELD_RECRUIT = "FATES_RECRUITMENT_PF"
FIELD_NPLANT_SZPF = "FATES_NPLANT_SZPF"
FIELDS = (FIELD_DCUM, FIELD_STRESS, FIELD_LEAF, FIELD_NPLANT, FIELD_NPP, FIELD_RECRUIT, FIELD_NPLANT_SZPF)

# Coordinate variables the check reads besides the fields.
COORDINATES = ("time", "fates_pftmap_levscpf")

# What reading or parsing a malformed or unreadable input raises, from open(), json,
# netCDF4, and xarray. These become refusals naming the file; anything else is unexpected.
READ_ERRORS = (OSError, ValueError, RuntimeError, UnicodeDecodeError)

DIM_PFT = "fates_levpft"
DIM_SCPF = "fates_levscpf"

STRESS_NAMELIST = {
    "d0": "fates_moss_stress_onset_days",
    "dm": "fates_moss_stress_peak_days",
    "df": "fates_moss_stress_end_days",
    "k_l_max": "fates_moss_stress_turnover_max",
}


class Refusal(Exception):
    """The inputs are outside what the checks cover, or cannot be read."""


@dataclass
class StressParams:
    """The stress-loss parameters, from lnd_in."""

    d0: float  # days
    dm: float  # days
    df: float  # days
    k_l_max: float  # 1/day

    def k_l(self, d_cum):
        """Daily stress-loss fraction; mirrors MossStressTurnoverRate in FatesMossGrowthMod.F90."""
        if self.d0 < d_cum < self.df:
            if d_cum <= self.dm:
                return self.k_l_max * (d_cum - self.d0) / (self.dm - self.d0)
            return self.k_l_max * (self.df - d_cum) / (self.df - self.dm)
        return 0.0

    def loss_days(self):
        """The whole-number counts with a non-zero fraction; d_cum only takes whole numbers."""
        return [d for d in range(1, math.ceil(self.df) + 1) if self.k_l(d) > 0]


@dataclass
class MossParams:
    """What the check needs from the FATES parameter file."""

    path: str
    pft: int  # 1-based
    npft: int


@dataclass
class Record:
    """One day's moss values at the tape's one grid cell."""

    day: object  # cftime datetime at 00:00 of the record's day
    label: str
    path: str
    nplant: float  # m-2
    leaf: float  # kgC m-2
    stress: float  # kgC m-2 s-1
    dcum: float  # days
    npp: float  # kgC m-2 s-1
    recruitment: float  # moss FATES_RECRUITMENT_PF
    size_classes: int  # moss size classes of FATES_NPLANT_SZPF holding plants
    size_classes_finite: bool  # whether every moss entry of FATES_NPLANT_SZPF is finite

    @property
    def has_moss(self):
        return bool(self.nplant > 0)


@dataclass
class Violation:
    label: str
    detail: str


@dataclass
class StressRun:
    start: str
    dcums: list = field(default_factory=list)
    fractions: list = field(default_factory=list)  # observed fraction or None, per day


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description=(
            "Check moss leaf loss under prolonged carbon stress, day by day, on a moss run's "
            "daily history tape: the stress-day count FATES_MOSS_DCUM_PF steps with the sign "
            "of FATES_NPP_PF, FATES_MOSS_STRESS_TURNOVER_PF is non-zero exactly where the "
            "count is between the onset and end days, and the per-day fraction of leaf lost "
            "matches the rate computed from lnd_in, day by day and over each stress run."
        ),
        epilog=(
            "Only records before the first moss recruitment are checked, since recruits are "
            "extra moss cohorts. Exit status: 0 if no violation and no judged stress run "
            "fails; 1 otherwise; 2 if the inputs were refused, with the reason (for example "
            "more than one non-vascular PFT, a FATES-SP run, records that are not one per "
            "day, a missing or non-finite field, no moss before the first moss recruitment, "
            "or evidence of more than one moss cohort before it); 3 if the script failed unexpectedly, which says nothing about the "
            "model. See the module docstring for the reasoning."
        ),
    )
    parser.add_argument(
        "lnd_in",
        help=(
            "the run's lnd_in (in the case's run directory or CaseDocs). The stress "
            "parameters, use_fates_sp, use_fates_ed_st3, use_fates_moss, and "
            "fates_parteh_mode are read from it, and so is fates_paramfile unless "
            "--paramfile is given"
        ),
    )
    parser.add_argument(
        "history_files",
        nargs="+",
        metavar="HISTORY_FILE",
        help=f"daily history files holding {', '.join(FIELDS)} (with the FatesNvp testmod, the *.clm2.h0a.*.nc files)",
    )
    parser.add_argument(
        "--paramfile",
        help="FATES parameter file (JSON or netCDF) to use instead of lnd_in's fates_paramfile",
    )
    parser.add_argument(
        "--tolerance",
        type=float,
        help=(
            "relative error above which a day (check 3) or a stress run (check 4) fails "
            f"(default {TOLERANCE_DOUBLE:g} on a double-precision tape, {TOLERANCE_SINGLE:g} "
            "if any field read is single precision)"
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
    """Refuse runs the checks do not cover; return the stress parameters and parameter file."""
    if not os.path.isfile(path):
        raise Refusal(f"lnd_in not found: {path}")
    try:
        clm_inparm = read_namelist_group(path, "clm_inparm")
    except READ_ERRORS as error:
        raise Refusal(f"cannot read lnd_in {path}: {error}") from error

    if not fortran_logical("use_fates_moss", required(clm_inparm, path, "use_fates_moss")):
        raise Refusal("use_fates_moss is false in lnd_in, so this is not a moss run")
    if fortran_logical("use_fates_sp", required(clm_inparm, path, "use_fates_sp")):
        raise Refusal("this is a FATES-SP run (use_fates_sp = .true. in lnd_in), which has no moss turnover")
    if fortran_logical("use_fates_ed_st3", required(clm_inparm, path, "use_fates_ed_st3")):
        raise Refusal("this is a FATES ST3 run (use_fates_ed_st3 = .true. in lnd_in), which has no moss turnover")
    parteh_raw = required(clm_inparm, path, "fates_parteh_mode")
    try:
        parteh = int(parteh_raw.strip())
    except ValueError as error:
        raise Refusal(f"cannot read fates_parteh_mode = {parteh_raw} in lnd_in as an integer") from error
    if parteh != PARTEH_CARBON_ONLY:
        raise Refusal(
            f"fates_parteh_mode is {parteh}, not {PARTEH_CARBON_ONLY} (carbon only); under CNP allocation "
            "excess respiration makes FATES_NPP_PF differ from the NPP that decides a stress day"
        )

    stress = StressParams(
        **{key: fortran_real(name, required(clm_inparm, path, name)) for key, name in STRESS_NAMELIST.items()}
    )

    if paramfile_override:
        return stress, paramfile_override
    paramfile = fortran_string(required(clm_inparm, path, "fates_paramfile"))
    return stress, os.path.join(os.path.dirname(os.path.abspath(path)), paramfile)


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

    habit = int(read_parameter(path, "fates_phen_leaf_habit")[i])
    if habit != EVERGREEN:
        raise Refusal(
            f"moss PFT {pft} has fates_phen_leaf_habit {habit}, not evergreen ({EVERGREEN}); leaf drop or "
            "flushing at the start of a day would change leaf between the two sides of the per-day identity"
        )

    palatability = float(read_parameter(path, "fates_landuse_grazing_palatability")[i])
    grazing = palatability * read_parameter(path, "fates_landuse_grazing_rate")
    if np.any(grazing > 0):
        raise Refusal(
            f"moss PFT {pft} can be grazed (fates_landuse_grazing_rate x fates_landuse_grazing_palatability = "
            f"{grazing.tolist()} by land-use class); grazing removes leaf between the two sides of the "
            "per-day identity"
        )

    return MossParams(path=path, pft=pft, npft=len(vascular))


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


def moss_series(dataset, name, pft):
    """A per-PFT field's moss values, one per record, at the tape's one grid cell."""
    selected = dataset[name].isel({DIM_PFT: pft - 1}).transpose("time", ...)
    return np.asarray(selected.values, dtype=float).reshape(dataset.sizes["time"])


def read_file(path, moss):
    """The file's records, and whether any field read is stored in single precision."""
    with open_history(path) as dataset:
        require_fields(dataset, path)
        if dataset.sizes.get(DIM_PFT) != moss.npft:
            raise Refusal(f"{path} has {dataset.sizes.get(DIM_PFT)} PFTs but {moss.path} has {moss.npft}; is it the run's parameter file?")
        cells = int(np.prod([dataset.sizes[dim] for dim in dataset[FIELD_DCUM].dims if dim not in ("time", DIM_PFT)]))
        if cells != 1:
            raise Refusal(f"{path} has {cells} grid cells; the check reads a single-site run")
        days = record_days(dataset, path)

        series = {name: moss_series(dataset, name, moss.pft) for name in FIELDS if name != FIELD_NPLANT_SZPF}

        pft_of = np.asarray(dataset["fates_pftmap_levscpf"].values, dtype=int)
        moss_classes = [index for index, pft in enumerate(pft_of) if pft == moss.pft]
        by_class = dataset[FIELD_NPLANT_SZPF].isel({DIM_SCPF: moss_classes}).transpose("time", DIM_SCPF, ...)
        by_class = np.asarray(by_class.values, dtype=float).reshape(dataset.sizes["time"], len(moss_classes))
        occupied = (by_class > 0).sum(axis=1)
        finite = np.isfinite(by_class).all(axis=1)

        records = []
        for t, day in enumerate(days):
            label = day.strftime("%Y-%m-%d")
            records.append(
                Record(
                    day=day,
                    label=label,
                    path=path,
                    nplant=series[FIELD_NPLANT][t],
                    leaf=series[FIELD_LEAF][t],
                    stress=series[FIELD_STRESS][t],
                    dcum=series[FIELD_DCUM][t],
                    npp=series[FIELD_NPP][t],
                    recruitment=series[FIELD_RECRUIT][t],
                    size_classes=int(occupied[t]),
                    size_classes_finite=bool(finite[t]),
                )
            )
        single = any(is_single_precision(dataset[name]) for name in FIELDS)
        return records, single


def refuse_non_finite(records):
    """Refuse a non-finite value where the checks would otherwise skip or misread it.

    A NaN plant count would hide a record's moss, and a NaN recruitment the window's end,
    so those two must be finite on every record; the other fields, on every record with
    moss.
    """
    for r in records:
        bad = [name for name, value in ((FIELD_NPLANT, r.nplant), (FIELD_RECRUIT, r.recruitment)) if not np.isfinite(value)]
        if r.has_moss:
            values = ((FIELD_LEAF, r.leaf), (FIELD_STRESS, r.stress), (FIELD_DCUM, r.dcum), (FIELD_NPP, r.npp))
            bad += [name for name, value in values if not np.isfinite(value)]
            if not r.size_classes_finite:
                bad.append(FIELD_NPLANT_SZPF)
        if bad:
            raise Refusal(f"{r.path}, {r.label}: non-finite moss {', '.join(bad)}")


def split_at_recruitment(records):
    """The records before the first with moss recruitment, and the rest."""
    for i, r in enumerate(records):
        if r.recruitment > 0:
            return records[:i], records[i:]
    return records, []


def refuse_several_cohorts(window):
    """Refuse a window showing more than one moss cohort; round each count to a whole number.

    The rounding removes the few ulps the plant-weighted mean (n x d) / n can leave, so
    that the checks can compare counts exactly.
    """
    for r in window:
        if r.has_moss and r.size_classes > 1:
            raise Refusal(
                f"{r.path}, {r.label}: moss plants are in {r.size_classes} size classes of {FIELD_NPLANT_SZPF}, so there is "
                "more than one moss cohort before the first moss recruitment; the checks need exactly one"
            )
    mixed = [r for r in window if r.has_moss and not abs(r.dcum - round(r.dcum)) <= DCUM_WHOLE_SLACK]
    if mixed:
        examples = ", ".join(f"{r.label} ({r.dcum:.9g})" for r in mixed[:5])
        raise Refusal(
            f"{FIELD_DCUM} is not a whole number on {len(mixed)} record(s) with moss before the first moss recruitment, "
            f"e.g. {examples}: a mean over moss cohorts whose counts differ, so there is more than one moss cohort; "
            "the checks need exactly one"
        )
    for r in window:
        if r.has_moss:
            r.dcum = float(round(r.dcum))


# --- checks --------------------------------------------------------------------------------


def previous_with_moss(records, i):
    """The record for the day before records[i], if both days have moss; else None."""
    if i == 0:
        return None
    previous, current = records[i - 1], records[i]
    if not (previous.has_moss and current.has_moss) or current.day - previous.day != ONE_DAY:
        return None
    return previous


def fraction(previous, current):
    """The day's stress-loss fraction of the per-plant leaf entering the day's turnover."""
    if not previous.leaf > 0:
        return None
    return current.stress * SEC_PER_DAY / current.nplant / (previous.leaf / previous.nplant)


def relative_error(observed, expected):
    if expected == 0:
        return 0.0 if observed == 0 else np.inf
    return abs(observed - expected) / abs(expected)


@dataclass
class StepResult:
    stress_days: int  # pairs checked where the count should go up by one
    resets: int  # pairs checked where the count should go to zero
    first_recruitment_judged: bool  # whether the first recruitment day was judged as a reset
    violations: list


def step_violation(previous, current, stress_day, expected):
    return Violation(
        label=current.label,
        detail=(
            f"d_cum {previous.dcum:g} -> {current.dcum:g}, NPP {current.npp:.6g} "
            f"({'stress day' if stress_day else 'not a stress day'}), expected {expected:g}"
        ),
    )


def check_dcum_steps(window, rest):
    """Check 1, on the window and, for resets only, on the first recruitment day."""
    result = StepResult(0, 0, False, [])
    for i, current in enumerate(window):
        previous = previous_with_moss(window, i)
        if previous is None:
            continue
        stress_day = current.npp <= 0
        expected = previous.dcum + 1 if stress_day else 0.0
        if stress_day:
            result.stress_days += 1
        else:
            result.resets += 1
        if current.dcum != expected:
            result.violations.append(step_violation(previous, current, stress_day, expected))

    # The first recruitment day D is judged in one direction only: positive NPP must reset
    # the count to exactly 0. Recruits enter with d_cum 0 (ZeroValues in FatesCohortMod.F90)
    # and cannot fuse with the old cohort on their recruitment day (fuse_cohorts fuses new
    # cohorts only with each other), and FATES_NPP_PF counts only cohorts that are not new
    # (update_history_dyn), so positive NPP on D proves the old moss cohort is there and is
    # its NPP. FATES_MOSS_DCUM_PF sums recruits at 0 with it, so a reset gives exactly 0,
    # and a missed one gives a non-zero value (the old cohort's count, diluted by the
    # recruits' plants). The other direction is not judged: NPP <= 0 with a count of 0 is also
    # what a terminated old cohort gives, and NPP can be exactly 0 on a live cohort.
    if window and rest:
        previous, current = window[-1], rest[0]
        consecutive = previous.has_moss and current.has_moss and current.day - previous.day == ONE_DAY
        if consecutive and current.npp > 0:
            result.resets += 1
            result.first_recruitment_judged = True
            if current.dcum != 0:
                result.violations.append(step_violation(previous, current, False, 0.0))
    return result


def check_nonzero(records, stress):
    """Check 2. Returns (records checked, violations)."""
    checked = 0
    violations = []
    for current in records:
        if not current.has_moss:
            continue
        checked += 1
        expect_loss = stress.d0 < current.dcum < stress.df
        has_loss = current.stress != 0
        if has_loss != expect_loss:
            violations.append(
                Violation(
                    label=current.label,
                    detail=(
                        f"d_cum {current.dcum:g}, {FIELD_STRESS} {current.stress:.6g}; expected "
                        f"{'non-zero' if expect_loss else 'zero'}"
                    ),
                )
            )
    return checked, violations


@dataclass
class FractionResult:
    compared: int
    not_computable: list  # labels of days with k_l > 0 but no fraction
    worst: tuple  # (relative error, label) or None
    violations: list


def check_fractions(records, stress, tolerance):
    """Check 3."""
    compared = 0
    not_computable = []
    worst = None
    violations = []
    for i, current in enumerate(records):
        if not current.has_moss:
            continue
        expected = stress.k_l(current.dcum)
        if expected <= 0:
            continue
        previous = previous_with_moss(records, i)
        observed = None if previous is None else fraction(previous, current)
        if observed is None:
            not_computable.append(current.label)
            continue
        compared += 1
        error = relative_error(observed, expected)
        if worst is None or not error <= worst[0]:
            worst = (error, current.label)
        # Written so that a NaN error counts as above the tolerance.
        if not error <= tolerance:
            violations.append(
                Violation(
                    label=current.label,
                    detail=f"d_cum {current.dcum:g}, fraction {observed:.9g}, k_l {expected:.9g}, relative error {error:.3e}",
                )
            )
    return FractionResult(compared, not_computable, worst, violations)


def stress_runs(records):
    """Runs of consecutive stress days, read from the tape's d_cum."""
    runs = []
    run = None
    for i, current in enumerate(records):
        previous = previous_with_moss(records, i)
        if not current.has_moss or current.dcum < 1:
            run = None
            continue
        continues = run is not None and previous is not None and current.dcum == previous.dcum + 1
        if not continues:
            run = StressRun(start=current.label)
            runs.append(run)
        run.dcums.append(current.dcum)
        run.fractions.append(None if previous is None else fraction(previous, current))
    return runs


@dataclass
class RunResult:
    run: StressRun
    total: float
    product: float
    expected_total: float
    expected_product: float
    verdict: str  # "pass", "FAIL", or "partial"


def judge_runs(runs, stress, tolerance):
    """Check 4."""
    loss_days = set(stress.loss_days())
    full_total = sum(stress.k_l(d) for d in loss_days)
    full_product = float(np.prod([1 - stress.k_l(d) for d in loss_days]))
    results = []
    for run in runs:
        known = [(d, f) for d, f in zip(run.dcums, run.fractions) if f is not None]
        total = sum(f for _, f in known)
        product = float(np.prod([1 - f for _, f in known]))
        expected_total = sum(stress.k_l(d) for d, _ in known)
        expected_product = float(np.prod([1 - stress.k_l(d) for d, _ in known]))
        if not (loss_days and loss_days <= {d for d, _ in known}):
            verdict = "partial"
        else:
            # Written so that a NaN error counts as above the tolerance.
            good = relative_error(total, full_total) <= tolerance and relative_error(product, full_product) <= tolerance
            verdict = "pass" if good else "FAIL"
        results.append(RunResult(run, total, product, expected_total, expected_product, verdict))
    return results, full_total, full_product


@dataclass
class LaterRun:
    start: str
    peak: int
    end: str = "no reset by end of tape"


def later_runs(rest):
    """Stress runs after the window, read from the plant-weighted count rounded to a whole
    number: a run starts where it rises from 0 and ends where it is back at 0."""
    runs = []
    run = None
    for i, r in enumerate(rest):
        if not r.has_moss:
            if run is not None:
                run.end = f"moss gone on {r.label}"
                run = None
            continue
        count = int(round(r.dcum))
        if run is None:
            if count >= 1:
                start = r.label if count == 1 or i > 0 else f"{r.label} (count {count} already)"
                run = LaterRun(start=start, peak=count)
                runs.append(run)
        elif count == 0:
            run.end = r.label
            run = None
        else:
            run.peak = max(run.peak, count)
    return runs


# --- report --------------------------------------------------------------------------------


def list_violations(title, violations):
    if not violations:
        return
    print(f"  {title} ({len(violations)}):")
    for v in violations:
        print(f"    {v.label}  {v.detail}")


def report(records, window, rest, nfiles, moss, stress, tolerance, single):
    """Print the report; return the exit status."""
    loss_days = stress.loss_days()
    print(f"Parameter file: {moss.path}")
    print(f"Moss PFT {moss.pft}")
    print(
        f"Stress parameters from lnd_in: d0 = {stress.d0:g} days, dm = {stress.dm:g} days, "
        f"df = {stress.df:g} days, k_l_max = {stress.k_l_max:g} per day"
    )
    print(f"Tape precision: {'single' if single else 'double'}; tolerance on relative error: {tolerance:g}")
    print(f"Records: {len(records)} from {nfiles} file(s), {records[0].label} to {records[-1].label}")
    if rest:
        print(
            f"Checked window: {window[0].label} to {window[-1].label}, the records before the first moss recruitment "
            f"({rest[0].label}); records left out: {len(rest)}"
        )
    else:
        print("Checked window: every record; there is no moss recruitment on the tape")
    with_moss = sum(r.has_moss for r in window)
    pairs = sum(previous_with_moss(window, i) is not None for i in range(len(window)))
    print(f"In the window: {with_moss} records with moss; {pairs} days whose previous day is in the window with moss on both")
    print()

    failed = False

    steps = check_dcum_steps(window, rest)
    print(
        f"Check 1, d_cum steps: stress days checked: {steps.stress_days}, resets checked: {steps.resets}; "
        "FATES_MOSS_DCUM_PF is the previous day's + 1 if FATES_NPP_PF <= 0, else 0"
    )
    if steps.first_recruitment_judged:
        print(f"  the first recruitment day, {rest[0].label}, is among the resets checked (judged for a reset only)")
    list_violations("violations", steps.violations)
    print(f"  violations: {len(steps.violations)}")
    failed |= bool(steps.violations)
    print()

    checked, violations = check_nonzero(window, stress)
    print(f"Check 2, where the loss is non-zero: {checked} days checked; {FIELD_STRESS} non-zero exactly where {stress.d0:g} < d_cum < {stress.df:g}")
    list_violations("violations", violations)
    print(f"  violations: {len(violations)}")
    failed |= bool(violations)
    print()

    result = check_fractions(window, stress, tolerance)
    print(
        f"Check 3, per-day fraction: {result.compared} days with k_l(d_cum) > 0 compared; fraction = "
        f"{FIELD_STRESS} x {SEC_PER_DAY:g} / {FIELD_NPLANT} over the previous day's {FIELD_LEAF} / {FIELD_NPLANT}"
    )
    if result.not_computable:
        print(
            f"  days with k_l(d_cum) > 0 but no previous day with moss and leaf in the window, not compared: "
            f"{len(result.not_computable)} ({', '.join(result.not_computable[:5])}{', ...' if len(result.not_computable) > 5 else ''})"
        )
    if result.worst is not None:
        print(f"  largest relative error: {result.worst[0]:.3e} on {result.worst[1]}")
    else:
        print("  no day compared: the stress loss never switched on (d_cum never above d0) on a comparable day")
    list_violations("above the tolerance", result.violations)
    print(f"  days above the tolerance: {len(result.violations)}")
    failed |= bool(result.violations)
    print()

    results, full_total, full_product = judge_runs(stress_runs(window), stress, tolerance)
    if loss_days:
        counts = f"d_cum {loss_days[0]} to {loss_days[-1]}"
    else:
        counts = "no d_cum"
    print(
        f"Check 4, per stress run: a run is judged if it has a fraction on every count with k_l > 0 ({counts}); "
        f"expected sum {full_total:.9g} (closed form (df - d0) / 2 x k_l_max = {(stress.df - stress.d0) / 2 * stress.k_l_max:.9g}, "
        f"equal for whole-number d0, dm, and df), expected product of (1 - k_l) {full_product:.9g}"
    )
    print("  The sum and product are over the run's days that have a fraction; 'expected' is over the same days.")
    if results:
        print(
            f"    {'start':<10}  {'days':>4}  {'d_cum':>9}  {'fractions':>9}  {'sum':>12}  {'expected':>12}  "
            f"{'product':>12}  {'expected':>12}  verdict"
        )
        for r in results:
            span = f"{r.run.dcums[0]:g}-{r.run.dcums[-1]:g}"
            nknown = sum(f is not None for f in r.run.fractions)
            print(
                f"    {r.run.start:<10}  {len(r.run.dcums):>4}  {span:>9}  {nknown:>9}  {r.total:12.9g}  "
                f"{r.expected_total:12.9g}  {r.product:12.9g}  {r.expected_product:12.9g}  {r.verdict}"
            )
    else:
        print("  no stress runs in the window")
    judged = [r for r in results if r.verdict in ("pass", "FAIL")]
    failing_runs = [r for r in results if r.verdict == "FAIL"]
    print(
        f"  runs: {len(results)}; judged: {len(judged)}; failed: {len(failing_runs)}; "
        f"not judged for lacking a fraction on some count with k_l > 0: {sum(r.verdict == 'partial' for r in results)}"
    )
    failed |= bool(failing_runs)
    print()

    if rest:
        print(
            "After the window (UNCHECKED, approximate: there are several moss cohorts here, so the count is a "
            "plant-weighted mean over cohorts, rounded; this listing does not affect the exit status):"
        )
        later = later_runs(rest)
        if later:
            print(f"    {'start':<10}  {'peak d_cum':>10}  reset")
            for r in later:
                print(f"    {r.start:<10}  {r.peak:>10}  {r.end}")
        else:
            print("  no stress runs after the window")
        print()

    if failed:
        print("FAIL: at least one violation or judged stress run above the tolerance in the checked window.")
        return EXIT_FAIL
    gaps = []
    if steps.resets == 0:
        gaps.append("no reset checked in check 1")
    if result.compared == 0:
        gaps.append("nothing compared in check 3")
    if not judged:
        gaps.append("no stress run judged in check 4")
    if gaps:
        print(f"PASS, but with {'; '.join(gaps)}; see above.")
    else:
        print("PASS: every day and every judged stress run in the checked window is within the tolerance.")
    return EXIT_PASS


def main(argv=None):
    args = parse_args(argv)
    try:
        stress, paramfile = read_lnd_in(args.lnd_in, args.paramfile)
        moss = read_moss_params(paramfile)
        records = []
        single = False
        for path in args.history_files:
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
        window, rest = split_at_recruitment(records)
        if not any(r.has_moss for r in window):
            if rest:
                raise Refusal(f"no record before the first moss recruitment ({rest[0].label}) has moss ({FIELD_NPLANT} > 0), so there is nothing to check")
            raise Refusal(f"no record in the {len(args.history_files)} history file(s) has moss ({FIELD_NPLANT} > 0); is this a moss run?")
        if not any(previous_with_moss(window, i) is not None for i in range(len(window))):
            raise Refusal(
                "no two consecutive days before the first moss recruitment both have moss, so no day can be compared "
                "with the one before"
            )
        refuse_several_cohorts(window)
        tolerance = args.tolerance
        if tolerance is None:
            tolerance = TOLERANCE_SINGLE if single else TOLERANCE_DOUBLE
        return report(records, window, rest, len(args.history_files), moss, stress, tolerance, single)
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
