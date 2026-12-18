#!/usr/bin/env python3
"""Check moss leaf loss to self-shading, day by day, on a FATES history tape.

A moss cohort whose leaf area per crown area (its treelai) exceeds a limit LAI_lim loses
an extra fraction r(LAI) = exp(l_coef x (LAI - LAI_lim)) - 1 of its leaf each day (Druel
et al. 2017, Eq. 4), and nothing at or below the limit. LAI_lim and l_coef are the lnd_in
reals fates_moss_selfshade_lai_lim and fates_moss_selfshade_coef.

What the model does each day, from src/fates:
  - MossMaintTurnover (biogeochem/FatesMossGrowthMod.F90) takes the rate from the cohort's
    treelai as it stands at that moment (MossSelfShadingTurnoverRate, strict ">" at the
    limit), records rate x leaf as moss_selfshade_turnover, and records the treelai it read
    as moss_selfshade_lai, both before it calls PRTMaintTurnover. The leaf is the cohort's
    leaf after the day's grazing (FatesGrazing, called just before it in
    ed_integrate_state_variables, main/EDMainMod.F90). The leaf floor in PRTMaintTurnover
    can cut the actual loss short, and the stress loss (Eq. 3) is added to the same
    turnover, but neither touches the recorded value.
  - treelai is set by canopy_summarization (biogeochem/EDCanopyStructureMod.F90,
    UpdateCohortLAI), which runs once a day after the dynamics, from
    wrap_update_hlmfates_dyn just before history is filled (dynamics_driv in
    src/utils/clmfates_interfaceMod.F90). Nothing else sets a moss cohort's treelai between
    one day's history and the next day's turnover: the other writers are cohort creation,
    trim_canopy (inside ed_update_site, before canopy_summarization), SP mode, and the
    restart read. So the rate on day D reads the treelai behind day D-1's history.
  - After a restart, treelai is read from the restart file and then recomputed by
    canopy_summarization from the restored state (restart in clmfates_interfaceMod.F90),
    so the first day after a restart reads what the run without the restart would have.
    moss_selfshade_lai and moss_selfshade_turnover are not restarted (zeroed on the
    restored cohorts), but every day's turnover sets them before that day's history.
  - History (update_history_dyn, main/FatesHistoryInterfaceMod.F90):
      FATES_MOSS_SELFSHADE_TURNOVER_PF = sum over moss cohorts of n / area x
        moss_selfshade_turnover / sec_per_day, kg m-2 s-1, with n the plant count after
        the day's mortality. Cohorts created today carry 0.
      FATES_MOSS_TREELAI_PF = moss_selfshade_lai averaged over moss cohorts not created
        today, weighted by crown area (c_area as history is written).
      FATES_LAI_PF = sum over cohorts not created today of treelai x c_area / area.
      FATES_CROWNAREA_PF = sum over all cohorts, including those created today, of
        c_area / area.
    So for one moss cohort that is not new, FATES_LAI_PF / FATES_CROWNAREA_PF is its
    end-of-day treelai, and FATES_MOSS_TREELAI_PF is the treelai its turnover read.
  - FATES dynamics run on the first timestep of each day (is_beg_curr_day in
    src/main/clm_driver.F90) and history is filled right after them, so a daily-mean
    record holds that day's dynamics values unchanged.
  - In FATES-SP mode ed_integrate_state_variables is never called (ed_ecosystem_dynamics
    calls bypass_dynamics instead), so MossMaintTurnover never runs and both moss fields
    keep the 0 they get when a cohort is created.

As in the stress-turnover check (diagnostics/moss-overlay-stress), between day D-1's
history and day D's turnover nothing changes a moss plant's leaf except grazing, and an
evergreen moss has no phenological leaf drop or flushing; but day D's mortality lowers the
plant count before day D's history. So for one moss cohort and no grazing,

    FATES_MOSS_SELFSHADE_TURNOVER_PF[D] x sec_per_day / FATES_NPLANT_PF[D]
        = r(FATES_MOSS_TREELAI_PF[D]) x FATES_LEAFC_PF[D-1] / FATES_NPLANT_PF[D-1]

and FATES_MOSS_TREELAI_PF[D] = FATES_LAI_PF[D-1] / FATES_CROWNAREA_PF[D-1], both exact up
to rounding. What is checked is the recorded diagnostic, rate x leaf; that the rate is then
removed from the leaf pool is not checked.

The identities need one moss cohort. A moss recruit is a separate cohort that cannot fuse
with older ones on its recruitment day and may stay separate afterwards, and with several
cohorts FATES_MOSS_TREELAI_PF is a crown-area-weighted mean whose weights change from one
day to the next. So checks 1 to 3 judge only the window of records before the first record
with moss recruitment (FATES_RECRUITMENT_PF > 0 for moss), and the report gives the
window's last date and the number of records left out. On a run that recruits moss in its
first year, the window cannot see an ERS test's restart; CIME's COMPARE_base_rest covers
that.

Checks on a run with dynamics (not FATES-SP), each on records with moss
(FATES_NPLANT_PF > 0), and, where a check compares a day with the one before, only where
the two records are consecutive days that both have moss:
  1. LAI carry-over, in the window: FATES_MOSS_TREELAI_PF[D] equals
     FATES_LAI_PF[D-1] / FATES_CROWNAREA_PF[D-1]: the rate reads the previous day's
     end-of-day treelai. Not judged on a run's first day, which has no previous record.
  2. Where the loss is non-zero, in the window: FATES_MOSS_SELFSHADE_TURNOVER_PF[D] is
     non-zero exactly where FATES_MOSS_TREELAI_PF[D] > LAI_lim, and exactly zero
     elsewhere. Days whose FATES_MOSS_TREELAI_PF is within rounding of LAI_lim are not
     judged, since rounding can put the recorded value on the other side of the limit from
     the one the rate read.
  3. Per-day fraction, in the window: wherever r(FATES_MOSS_TREELAI_PF[D]) > 0, the left
     side of the identity above divided by the previous day's leaf per plant equals r,
     computed here from lnd_in.
  4. After the window, one direction only: on a record with moss whose
     FATES_MOSS_TREELAI_PF is above LAI_lim by more than rounding,
     FATES_MOSS_SELFSHADE_TURNOVER_PF is above 0. The crown-area-weighted mean can exceed
     the limit only if some cohort it averages does, and that cohort (not new, so through
     the day's turnover) then lost leaf, as long as it had leaf; fusion averages both of a
     cohort's recorded values weighted by plants (fuse_cohorts), which keeps this true. The other direction does not follow: a
     mean at or below the limit can hide a cohort above it.
The report also gives, for information, the largest FATES_MOSS_TREELAI_PF and the number of
days with non-zero self-shading loss, in the window and on the whole tape, and says whether
Eq. 4 acted at all, so that a run at default parameters that unexpectedly crossed the
limit, or a run meant to exercise Eq. 4 where it never acted, shows. The last line of a
pass always carries those counts of days with non-zero loss.

With --expect-inactive, meant for runs whose plan expectation is that Eq. 4 never acts
(the default-parameter nocomp moss tests), a record anywhere on the tape whose moss
FATES_MOSS_SELFSHADE_TURNOVER_PF is not 0 is also a violation. A FATES_MOSS_TREELAI_PF
above the limit is not by itself one: within the rounding band the recorded value can sit
just above the limit while the rate read one at or below it, and outside the band a
treelai above the limit with no loss already fails check 2 or 4. On a FATES-SP run the
flag changes nothing, since the SP check already requires the loss to be 0. A refusal (exit 2)
stops the script before this check, so it was then not evaluated.

Check on a FATES-SP run: FATES_MOSS_TREELAI_PF and FATES_MOSS_SELFSHADE_TURNOVER_PF are
exactly 0 on every record; a non-finite value is a violation.

Refusals (exit 2, with the reason), for inputs the identities do not cover:
  - not exactly one non-vascular PFT (fates_vascular = 0) in the parameter file;
  - a FATES ST3 run, or a run without use_fates_moss;
  - with dynamics only: moss that can be grazed (fates_landuse_grazing_rate x the moss
    fates_landuse_grazing_palatability > 0 for some land-use class), or a moss PFT that is
    not evergreen (fates_phen_leaf_habit other than 1), since either changes leaf between
    the two sides of the identity in check 3;
  - a record that is not one day's values, or two records on the same day;
  - a missing field, a tape with more than one grid cell, or a PFT count that differs
    from the parameter file's;
  - a non-finite FATES_NPLANT_PF on any record; with dynamics, also a non-finite moss
    FATES_RECRUITMENT_PF on any record, or a non-finite value in any other field read on a
    record with moss;
  - no record with moss (FATES-SP), or no record with moss before the first moss
    recruitment, or no two consecutive days before it that both have moss (with dynamics);
  - with dynamics, evidence of more than one moss cohort on a record in the window: moss
    plants in more than one size class of FATES_NPLANT_SZPF, or a FATES_MOSS_DCUM_PF that is
    not a whole number. Several moss cohorts in one size class with equal counts (for
    example copies of one cohort in patches split by disturbance) cannot be seen on the
    tape; checks 1 to 3 then hold only as far as those cohorts stay alike.
  - inputs that cannot be read or parsed.

Tolerances: each record value is a few products and a time mean of a value that is
constant through the day, so on a double-precision tape its relative error is of order
1e-14 and the default relative tolerance is 1e-9; single-precision storage adds up to 6e-8
per value, and the default is 1e-5 if any field read is single precision. Check 1 uses the
relative tolerance alone. Check 3 adds an absolute allowance to it, because r is a
difference near 0 just above the limit: an error dLAI in the recorded treelai moves r by
about l_coef x exp(l_coef x (LAI - LAI_lim)) x dLAI, and exp(x) - 1 computed directly (as
the model and this script both do) is off by up to an ulp of exp(x). The allowance is
l_coef x LAI x exp(...) x LAI_REL_ERR + exp(...) x EXPM1_ABS_ERR, with LAI_REL_ERR (1e-13
double, 1e-6 single) a generous bound on the recorded treelai's relative error and
EXPM1_ABS_ERR = 1e-15 one on both computations of exp(x) - 1. The same LAI_REL_ERR sets
the band around LAI_lim that checks 2 and 4 leave unjudged. Checks 2 and 4 and the SP check
are otherwise exact.

Exit status: 0 if no violation; 1 otherwise; 2 if the inputs were refused; 3 if the script
itself failed unexpectedly (the traceback is printed), which says nothing about the model.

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
from dataclasses import dataclass

import cftime
import netCDF4
import numpy as np
import xarray as xr

TOLERANCE_DOUBLE = 1e-9
TOLERANCE_SINGLE = 1e-5

# Bounds on the recorded treelai's relative error, and on the absolute error of exp(x) - 1
# in the model and here together; see the module docstring.
LAI_REL_ERR_DOUBLE = 1e-13
LAI_REL_ERR_SINGLE = 1e-6
EXPM1_ABS_ERR = 1e-15

# FATES's sec_per_day (src/fates/main/FatesConstantsMod.F90).
SEC_PER_DAY = 86400.0

# fates_phen_leaf_habit value of an evergreen PFT (ievergreen in FatesConstantsMod.F90).
EVERGREEN = 1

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

FIELD_SELFSHADE = "FATES_MOSS_SELFSHADE_TURNOVER_PF"
FIELD_TREELAI = "FATES_MOSS_TREELAI_PF"
FIELD_LAI = "FATES_LAI_PF"
FIELD_CROWNAREA = "FATES_CROWNAREA_PF"
FIELD_LEAF = "FATES_LEAFC_PF"
FIELD_NPLANT = "FATES_NPLANT_PF"
FIELD_RECRUIT = "FATES_RECRUITMENT_PF"
FIELD_DCUM = "FATES_MOSS_DCUM_PF"
FIELD_NPLANT_SZPF = "FATES_NPLANT_SZPF"
FIELDS_SP = (FIELD_SELFSHADE, FIELD_TREELAI, FIELD_NPLANT)
FIELDS_DYNAMICS = FIELDS_SP + (FIELD_LAI, FIELD_CROWNAREA, FIELD_LEAF, FIELD_RECRUIT, FIELD_DCUM, FIELD_NPLANT_SZPF)

# Coordinate variables read besides the fields.
COORDINATES_SP = ("time",)
COORDINATES_DYNAMICS = ("time", "fates_pftmap_levscpf")

# What reading or parsing a malformed or unreadable input raises, from open(), json,
# netCDF4, and xarray. These become refusals naming the file; anything else is unexpected.
READ_ERRORS = (OSError, ValueError, RuntimeError, UnicodeDecodeError)

DIM_PFT = "fates_levpft"
DIM_SCPF = "fates_levscpf"

SELFSHADE_NAMELIST = {
    "lai_lim": "fates_moss_selfshade_lai_lim",
    "l_coef": "fates_moss_selfshade_coef",
}


class Refusal(Exception):
    """The inputs are outside what the checks cover, or cannot be read."""


@dataclass
class SelfShadeParams:
    """The self-shading parameters, from lnd_in."""

    lai_lim: float  # m2 leaf / m2 crown
    l_coef: float  # m2 crown / m2 leaf

    def rate(self, lai):
        """Daily self-shading loss fraction; mirrors MossSelfShadingTurnoverRate in FatesMossGrowthMod.F90."""
        if lai > self.lai_lim:
            return math.exp(self.l_coef * (lai - self.lai_lim)) - 1.0
        return 0.0

    def rate_allowance(self, lai, lai_rel_err):
        """Absolute error allowed in a fraction compared with rate(lai), on top of the relative tolerance."""
        growth = math.exp(self.l_coef * (lai - self.lai_lim))
        return self.l_coef * abs(lai) * growth * lai_rel_err + growth * EXPM1_ABS_ERR


@dataclass
class MossParams:
    """What the check needs from the FATES parameter file."""

    path: str
    pft: int  # 1-based
    npft: int


@dataclass
class Record:
    """One day's moss values at the tape's one grid cell. Fields not read are None."""

    day: object  # cftime datetime at 00:00 of the record's day
    label: str
    path: str
    nplant: float  # m-2
    selfshade: float  # kgC m-2 s-1
    treelai: float  # m2 leaf / m2 crown
    lai: float = None  # m2 leaf / m2 land
    crownarea: float = None  # m2 crown / m2 land
    leaf: float = None  # kgC m-2
    recruitment: float = None  # moss FATES_RECRUITMENT_PF
    dcum: float = None  # days
    size_classes: int = None  # moss size classes of FATES_NPLANT_SZPF holding plants
    size_classes_finite: bool = None  # whether every moss entry of FATES_NPLANT_SZPF is finite

    @property
    def has_moss(self):
        return bool(self.nplant > 0)


@dataclass
class Violation:
    label: str
    detail: str


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description=(
            "Check moss leaf loss to self-shading (Druel et al. 2017, Eq. 4), day by day, on a moss run's daily "
            "history tape. With dynamics: FATES_MOSS_TREELAI_PF is the previous day's FATES_LAI_PF / "
            "FATES_CROWNAREA_PF, FATES_MOSS_SELFSHADE_TURNOVER_PF is non-zero exactly where FATES_MOSS_TREELAI_PF "
            "exceeds the limit, and the per-day fraction of leaf lost matches the rate computed from lnd_in. On a "
            "FATES-SP run: both moss fields are 0 on every day."
        ),
        epilog=(
            "With dynamics, checks 1 to 3 judge only records before the first moss recruitment, since recruits are "
            "extra moss cohorts; check 4 judges one direction after it. Exit status: 0 if no violation; 1 otherwise; "
            "2 if the inputs were refused, with the reason (for example more than one non-vascular PFT, records that "
            "are not one per day, a missing or non-finite field, no moss, or evidence of more than one moss cohort "
            "before the first moss recruitment); 3 if the script failed unexpectedly, which says nothing about the "
            "model. See the module docstring for the reasoning."
        ),
    )
    parser.add_argument(
        "--expect-inactive",
        action="store_true",
        help=(
            f"also count as a violation any record whose moss {FIELD_SELFSHADE} is not 0, anywhere on the tape. "
            "For runs whose plan expectation is that Eq. 4 never acts, such as the default-parameter nocomp moss "
            "tests. Changes nothing on a FATES-SP run, whose check already requires the loss to be 0"
        ),
    )
    parser.add_argument(
        "lnd_in",
        help=(
            "the run's lnd_in (in the case's run directory or CaseDocs). The self-shading parameters, "
            "use_fates_moss, use_fates_sp, and use_fates_ed_st3 are read from it, and so is fates_paramfile unless "
            "--paramfile is given"
        ),
    )
    parser.add_argument(
        "history_files",
        nargs="+",
        metavar="HISTORY_FILE",
        help=(
            f"daily history files holding {', '.join(FIELDS_DYNAMICS)} (only {', '.join(FIELDS_SP)} on a FATES-SP "
            "run); with the FatesNvp testmod, the *.clm2.h0a.*.nc files"
        ),
    )
    parser.add_argument(
        "--paramfile",
        help="FATES parameter file (JSON or netCDF) to use instead of lnd_in's fates_paramfile",
    )
    parser.add_argument(
        "--tolerance",
        type=float,
        help=(
            "relative error above which a day fails check 1 or check 3 (default "
            f"{TOLERANCE_DOUBLE:g} on a double-precision tape, {TOLERANCE_SINGLE:g} if any field read is single "
            "precision); check 3 adds an absolute allowance for rounding near the limit"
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
    """Refuse runs the checks do not cover; return the parameters, the parameter file, and whether it is FATES-SP."""
    if not os.path.isfile(path):
        raise Refusal(f"lnd_in not found: {path}")
    try:
        clm_inparm = read_namelist_group(path, "clm_inparm")
    except READ_ERRORS as error:
        raise Refusal(f"cannot read lnd_in {path}: {error}") from error

    if not fortran_logical("use_fates_moss", required(clm_inparm, path, "use_fates_moss")):
        raise Refusal("use_fates_moss is false in lnd_in, so this is not a moss run")
    if fortran_logical("use_fates_ed_st3", required(clm_inparm, path, "use_fates_ed_st3")):
        raise Refusal("this is a FATES ST3 run (use_fates_ed_st3 = .true. in lnd_in), which the checks do not cover")
    is_sp = fortran_logical("use_fates_sp", required(clm_inparm, path, "use_fates_sp"))

    selfshade = SelfShadeParams(
        **{key: fortran_real(name, required(clm_inparm, path, name)) for key, name in SELFSHADE_NAMELIST.items()}
    )

    if paramfile_override:
        return selfshade, paramfile_override, is_sp
    paramfile = fortran_string(required(clm_inparm, path, "fates_paramfile"))
    return selfshade, os.path.join(os.path.dirname(os.path.abspath(path)), paramfile), is_sp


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


def read_moss_params(path, is_sp):
    if not os.path.isfile(path):
        raise Refusal(f"FATES parameter file not found: {path}")

    vascular = read_parameter(path, "fates_vascular")
    nonvascular = [i + 1 for i, flag in enumerate(vascular) if int(flag) == 0]
    if len(nonvascular) != 1:
        raise Refusal(f"{path} has non-vascular PFTs {nonvascular}; the check needs exactly one")
    pft = nonvascular[0]
    i = pft - 1

    # On a FATES-SP run turnover never runs, so leaf changes before it do not matter.
    if not is_sp:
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


def require_fields(dataset, path, fields, coordinates):
    missing = [name for name in fields + coordinates if name not in dataset]
    if missing:
        raise Refusal(f"{path} lacks {', '.join(missing)}; the check reads {', '.join(fields + coordinates)}")


def is_instantaneous(variable):
    return variable.attrs.get("cell_methods", "").strip() == "time: instantaneous"


def is_single_precision(variable):
    return np.dtype(variable.encoding.get("dtype", variable.dtype)) == np.float32


def record_days(dataset, path, fields):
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

    if all(is_instantaneous(dataset[name]) for name in fields):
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


def read_file(path, moss, is_sp):
    """The file's records, and whether any field read is stored in single precision."""
    fields = FIELDS_SP if is_sp else FIELDS_DYNAMICS
    coordinates = COORDINATES_SP if is_sp else COORDINATES_DYNAMICS
    with open_history(path) as dataset:
        require_fields(dataset, path, fields, coordinates)
        if dataset.sizes.get(DIM_PFT) != moss.npft:
            raise Refusal(f"{path} has {dataset.sizes.get(DIM_PFT)} PFTs but {moss.path} has {moss.npft}; is it the run's parameter file?")
        cells = int(np.prod([dataset.sizes[dim] for dim in dataset[FIELD_TREELAI].dims if dim not in ("time", DIM_PFT)]))
        if cells != 1:
            raise Refusal(f"{path} has {cells} grid cells; the check reads a single-site run")
        days = record_days(dataset, path, fields)

        series = {name: moss_series(dataset, name, moss.pft) for name in fields if name != FIELD_NPLANT_SZPF}

        if not is_sp:
            pft_of = np.asarray(dataset["fates_pftmap_levscpf"].values, dtype=int)
            moss_classes = [index for index, pft in enumerate(pft_of) if pft == moss.pft]
            by_class = dataset[FIELD_NPLANT_SZPF].isel({DIM_SCPF: moss_classes}).transpose("time", DIM_SCPF, ...)
            by_class = np.asarray(by_class.values, dtype=float).reshape(dataset.sizes["time"], len(moss_classes))
            occupied = (by_class > 0).sum(axis=1)
            finite = np.isfinite(by_class).all(axis=1)

        records = []
        for t, day in enumerate(days):
            record = Record(
                day=day,
                label=day.strftime("%Y-%m-%d"),
                path=path,
                nplant=series[FIELD_NPLANT][t],
                selfshade=series[FIELD_SELFSHADE][t],
                treelai=series[FIELD_TREELAI][t],
            )
            if not is_sp:
                record.lai = series[FIELD_LAI][t]
                record.crownarea = series[FIELD_CROWNAREA][t]
                record.leaf = series[FIELD_LEAF][t]
                record.recruitment = series[FIELD_RECRUIT][t]
                record.dcum = series[FIELD_DCUM][t]
                record.size_classes = int(occupied[t])
                record.size_classes_finite = bool(finite[t])
            records.append(record)
        single = any(is_single_precision(dataset[name]) for name in fields)
        return records, single


def refuse_non_finite(records, is_sp):
    """Refuse a non-finite value where the checks would otherwise skip or misread it.

    A NaN plant count would hide a record's moss, and a NaN recruitment the window's end,
    so those must be finite on every record; with dynamics, the other fields on every record
    with moss. On a FATES-SP run the two moss fields are not refused here: a non-finite value
    there is not 0, so the SP check reports it as a violation.
    """
    for r in records:
        bad = [] if np.isfinite(r.nplant) else [FIELD_NPLANT]
        if not is_sp:
            if not np.isfinite(r.recruitment):
                bad.append(FIELD_RECRUIT)
            if r.has_moss:
                values = (
                    (FIELD_SELFSHADE, r.selfshade),
                    (FIELD_TREELAI, r.treelai),
                    (FIELD_LAI, r.lai),
                    (FIELD_CROWNAREA, r.crownarea),
                    (FIELD_LEAF, r.leaf),
                    (FIELD_DCUM, r.dcum),
                )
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
    """Refuse a window showing more than one moss cohort."""
    for r in window:
        if r.has_moss and r.size_classes > 1:
            raise Refusal(
                f"{r.path}, {r.label}: moss plants are in {r.size_classes} size classes of {FIELD_NPLANT_SZPF}, so there is "
                "more than one moss cohort before the first moss recruitment; checks 1 to 3 need exactly one"
            )
    mixed = [r for r in window if r.has_moss and not abs(r.dcum - round(r.dcum)) <= DCUM_WHOLE_SLACK]
    if mixed:
        examples = ", ".join(f"{r.label} ({r.dcum:.9g})" for r in mixed[:5])
        raise Refusal(
            f"{FIELD_DCUM} is not a whole number on {len(mixed)} record(s) with moss before the first moss recruitment, "
            f"e.g. {examples}: a mean over moss cohorts whose stress-day counts differ, so there is more than one moss "
            "cohort; checks 1 to 3 need exactly one"
        )


# --- checks --------------------------------------------------------------------------------


def previous_with_moss(records, i):
    """The record for the day before records[i], if both days have moss; else None."""
    if i == 0:
        return None
    previous, current = records[i - 1], records[i]
    if not (previous.has_moss and current.has_moss) or current.day - previous.day != ONE_DAY:
        return None
    return previous


def relative_error(observed, expected):
    if expected == 0:
        return 0.0 if observed == 0 else np.inf
    return abs(observed - expected) / abs(expected)


def near_limit(lai, params, lai_rel_err):
    """Whether lai is within the recorded treelai's rounding of the limit."""
    return abs(lai - params.lai_lim) <= lai_rel_err * max(abs(lai), params.lai_lim)


@dataclass
class CarryOverResult:
    compared: int
    not_computable: list  # labels of days with a previous day but no crown area on it
    worst: tuple  # (relative error, label) or None
    violations: list


def check_carry_over(window, tolerance):
    """Check 1."""
    result = CarryOverResult(0, [], None, [])
    for i, current in enumerate(window):
        previous = previous_with_moss(window, i)
        if previous is None:
            continue
        if not previous.crownarea > 0:
            result.not_computable.append(current.label)
            continue
        expected = previous.lai / previous.crownarea
        result.compared += 1
        error = relative_error(current.treelai, expected)
        if result.worst is None or not error <= result.worst[0]:
            result.worst = (error, current.label)
        # Written so that a NaN error counts as above the tolerance.
        if not error <= tolerance:
            result.violations.append(
                Violation(
                    label=current.label,
                    detail=(
                        f"{FIELD_TREELAI} {current.treelai:.12g}, previous day's {FIELD_LAI} / {FIELD_CROWNAREA} "
                        f"{expected:.12g}, relative error {error:.3e}"
                    ),
                )
            )
    return result


@dataclass
class NonzeroResult:
    checked: int
    near_limit: list  # labels of days not judged for being within rounding of the limit
    with_rate: int  # judged days with FATES_MOSS_TREELAI_PF above the limit
    violations: list


def check_nonzero(window, params, lai_rel_err):
    """Check 2."""
    result = NonzeroResult(0, [], 0, [])
    for current in window:
        if not current.has_moss:
            continue
        if near_limit(current.treelai, params, lai_rel_err):
            result.near_limit.append(current.label)
            continue
        result.checked += 1
        expect_loss = current.treelai > params.lai_lim
        result.with_rate += expect_loss
        has_loss = current.selfshade != 0
        if has_loss != expect_loss:
            result.violations.append(
                Violation(
                    label=current.label,
                    detail=(
                        f"{FIELD_TREELAI} {current.treelai:.9g}, {FIELD_SELFSHADE} {current.selfshade:.6g}; expected "
                        f"{'non-zero' if expect_loss else 'zero'}"
                    ),
                )
            )
    return result


@dataclass
class FractionResult:
    compared: int
    not_computable: list  # labels of days with r > 0 but no fraction
    worst: tuple  # (relative error, label) or None
    violations: list


def check_fractions(window, params, tolerance, lai_rel_err):
    """Check 3."""
    result = FractionResult(0, [], None, [])
    for i, current in enumerate(window):
        if not current.has_moss:
            continue
        expected = params.rate(current.treelai)
        if expected <= 0:
            continue
        previous = previous_with_moss(window, i)
        if previous is None or not previous.leaf > 0:
            result.not_computable.append(current.label)
            continue
        observed = current.selfshade * SEC_PER_DAY / current.nplant / (previous.leaf / previous.nplant)
        result.compared += 1
        error = relative_error(observed, expected)
        if result.worst is None or not error <= result.worst[0]:
            result.worst = (error, current.label)
        allowed = tolerance * expected + params.rate_allowance(current.treelai, lai_rel_err)
        # Written so that a NaN difference counts as above the allowance.
        if not abs(observed - expected) <= allowed:
            result.violations.append(
                Violation(
                    label=current.label,
                    detail=(
                        f"{FIELD_TREELAI} {current.treelai:.9g}, fraction {observed:.9g}, rate {expected:.9g}, "
                        f"relative error {error:.3e}, allowed {allowed / expected:.3e}"
                    ),
                )
            )
    return result


@dataclass
class AfterResult:
    judged: int  # days after the window with FATES_MOSS_TREELAI_PF above the limit by more than rounding
    violations: list


def check_after_window(rest, params, lai_rel_err):
    """Check 4."""
    result = AfterResult(0, [])
    for current in rest:
        if not current.has_moss:
            continue
        if not current.treelai > params.lai_lim or near_limit(current.treelai, params, lai_rel_err):
            continue
        result.judged += 1
        if not current.selfshade > 0:
            result.violations.append(
                Violation(
                    label=current.label,
                    detail=f"{FIELD_TREELAI} {current.treelai:.9g} > {params.lai_lim:g}, {FIELD_SELFSHADE} {current.selfshade:.6g}",
                )
            )
    return result


@dataclass
class Activity:
    """How much Eq. 4 acted on some records, for information."""

    with_moss: int
    largest_treelai: tuple  # (value, label) or None
    nonzero_loss: list  # labels of records with moss and non-zero FATES_MOSS_SELFSHADE_TURNOVER_PF


def activity(records):
    with_moss = [r for r in records if r.has_moss]
    largest = None
    for r in with_moss:
        if largest is None or r.treelai > largest[0]:
            largest = (r.treelai, r.label)
    return Activity(len(with_moss), largest, [r.label for r in with_moss if r.selfshade != 0])


# --- report --------------------------------------------------------------------------------


def list_violations(title, violations):
    if not violations:
        return
    print(f"  {title} ({len(violations)}):")
    for v in violations:
        print(f"    {v.label}  {v.detail}")


def list_labels(labels):
    return f"{len(labels)} ({', '.join(labels[:5])}{', ...' if len(labels) > 5 else ''})"


def describe_activity(name, act, params):
    if act.largest_treelai is None:
        print(f"  {name}: no record with moss")
        return
    value, label = act.largest_treelai
    side = "above" if value > params.lai_lim else "at or below"
    print(
        f"  {name}: largest {FIELD_TREELAI} {value:.9g} on {label} ({side} LAI_lim {params.lai_lim:g}); "
        f"days with non-zero {FIELD_SELFSHADE}: {len(act.nonzero_loss)} of {act.with_moss} with moss"
        + (f", first {act.nonzero_loss[0]}, last {act.nonzero_loss[-1]}" if act.nonzero_loss else "")
    )


def print_header(records, nfiles, moss, params, single):
    print(f"Parameter file: {moss.path}")
    print(f"Moss PFT {moss.pft}")
    print(f"Self-shading parameters from lnd_in: LAI_lim = {params.lai_lim:g}, l_coef = {params.l_coef:g}")
    print(f"Tape precision: {'single' if single else 'double'}")
    print(f"Records: {len(records)} from {nfiles} file(s), {records[0].label} to {records[-1].label}")


def report_sp(records, nfiles, moss, params, single, expect_inactive):
    """Print the FATES-SP report; return the exit status."""
    print_header(records, nfiles, moss, params, single)
    print("FATES-SP run: turnover never runs, so both moss self-shading fields must be exactly 0 on every record")
    if expect_inactive:
        print("--expect-inactive adds nothing here: the SP check already requires the loss to be 0")
    print(f"Records with moss ({FIELD_NPLANT} > 0): {sum(r.has_moss for r in records)}")
    print()
    violations = [
        Violation(label=r.label, detail=f"{FIELD_TREELAI} {r.treelai:.9g}, {FIELD_SELFSHADE} {r.selfshade:.6g}")
        for r in records
        if not (r.treelai == 0 and r.selfshade == 0)
    ]
    print(f"SP check: {len(records)} records checked; {FIELD_TREELAI} and {FIELD_SELFSHADE} exactly 0")
    list_violations("violations", violations)
    print(f"  violations: {len(violations)}")
    print()
    if violations:
        print("FAIL: a moss self-shading field is not 0 on a FATES-SP run.")
        return EXIT_FAIL
    print("PASS: both moss self-shading fields are 0 on every record.")
    return EXIT_PASS


def check_inactive(records):
    """The --expect-inactive check: every record's moss self-shading loss is exactly 0."""
    # Written so that a non-finite value counts as not 0.
    return [
        Violation(label=r.label, detail=f"{FIELD_SELFSHADE} {r.selfshade:.6g}, {FIELD_TREELAI} {r.treelai:.9g}")
        for r in records
        if not r.selfshade == 0
    ]


def report_dynamics(records, window, rest, nfiles, moss, params, tolerance, lai_rel_err, single, expect_inactive):
    """Print the report for a run with dynamics; return the exit status."""
    print_header(records, nfiles, moss, params, single)
    print(f"Relative tolerance: {tolerance:g}; recorded treelai's relative rounding allowed: {lai_rel_err:g}")
    if rest:
        print(
            f"Checked window: {window[0].label} to {window[-1].label}, the records before the first moss recruitment "
            f"({rest[0].label}); records left out of checks 1 to 3: {len(rest)}"
        )
    else:
        print("Checked window: every record; there is no moss recruitment on the tape")
    with_moss = sum(r.has_moss for r in window)
    pairs = sum(previous_with_moss(window, i) is not None for i in range(len(window)))
    print(f"In the window: {with_moss} records with moss; {pairs} days whose previous day is in the window with moss on both")
    print()

    failed = False

    carry = check_carry_over(window, tolerance)
    print(f"Check 1, LAI carry-over: {carry.compared} days compared; {FIELD_TREELAI} = the previous day's {FIELD_LAI} / {FIELD_CROWNAREA}")
    if carry.not_computable:
        print(f"  days with no previous-day crown area, not compared: {list_labels(carry.not_computable)}")
    if carry.worst is not None:
        print(f"  largest relative error: {carry.worst[0]:.3e} on {carry.worst[1]}")
    list_violations("above the tolerance", carry.violations)
    print(f"  days above the tolerance: {len(carry.violations)}")
    failed |= bool(carry.violations)
    print()

    nonzero = check_nonzero(window, params, lai_rel_err)
    print(
        f"Check 2, where the loss is non-zero: {nonzero.checked} days checked; {FIELD_SELFSHADE} non-zero exactly where "
        f"{FIELD_TREELAI} > {params.lai_lim:g}"
    )
    print(f"  days checked with {FIELD_TREELAI} above LAI_lim (Eq. 4 acting): {nonzero.with_rate}")
    if nonzero.near_limit:
        print(f"  days within rounding of LAI_lim, not judged: {list_labels(nonzero.near_limit)}")
    list_violations("violations", nonzero.violations)
    print(f"  violations: {len(nonzero.violations)}")
    failed |= bool(nonzero.violations)
    print()

    fractions = check_fractions(window, params, tolerance, lai_rel_err)
    print(
        f"Check 3, per-day fraction: {fractions.compared} days with r({FIELD_TREELAI}) > 0 compared; fraction = "
        f"{FIELD_SELFSHADE} x {SEC_PER_DAY:g} / {FIELD_NPLANT} over the previous day's {FIELD_LEAF} / {FIELD_NPLANT}"
    )
    if fractions.not_computable:
        print(f"  days with r > 0 but no previous day with moss and leaf in the window, not compared: {list_labels(fractions.not_computable)}")
    if fractions.worst is not None:
        print(f"  largest relative error: {fractions.worst[0]:.3e} on {fractions.worst[1]}")
    else:
        print("  no day compared: Eq. 4 did not act on a comparable day in the window")
    list_violations("above the tolerance", fractions.violations)
    print(f"  days above the tolerance: {len(fractions.violations)}")
    failed |= bool(fractions.violations)
    print()

    after = check_after_window(rest, params, lai_rel_err)
    if rest:
        print(
            f"Check 4, after the window (one direction): {after.judged} days with {FIELD_TREELAI} above LAI_lim by more "
            f"than rounding; on each, {FIELD_SELFSHADE} must be above 0"
        )
        list_violations("violations", after.violations)
        print(f"  violations: {len(after.violations)}")
        failed |= bool(after.violations)
    else:
        print("Check 4, after the window: no records after the window")
    print()

    if expect_inactive:
        inactive = check_inactive(records)
        print(
            f"Expect-inactive check (--expect-inactive): {len(records)} records on the whole tape; "
            f"{FIELD_SELFSHADE} exactly 0 on each"
        )
        list_violations("violations", inactive)
        print(f"  violations: {len(inactive)}")
        failed |= bool(inactive)
        print()

    window_activity = activity(window)
    tape_activity = activity(records)
    print("Eq. 4 activity (information):")
    describe_activity("in the window", window_activity, params)
    describe_activity("whole tape", tape_activity, params)
    print()

    if failed:
        print("FAIL: at least one violation.")
        return EXIT_FAIL
    gaps = []
    if carry.compared == 0:
        gaps.append("nothing compared in check 1")
    # With --expect-inactive a pass has already confirmed that Eq. 4 never acted, which is
    # what that run is meant to show, so an empty check 3 is not a gap there.
    if nonzero.with_rate == 0 and not expect_inactive:
        largest = window_activity.largest_treelai
        gaps.append(
            f"Eq. 4 never acted on a day judged in the window (largest {FIELD_TREELAI} there {largest[0]:.6g}, "
            f"LAI_lim {params.lai_lim:g}), so check 3 compared nothing: vacuous for a run meant to exercise Eq. 4"
        )
    elif fractions.compared == 0 and nonzero.with_rate > 0:
        gaps.append("nothing compared in check 3")
    counts = (
        f"non-zero self-shading loss on {len(window_activity.nonzero_loss)} of {window_activity.with_moss} days "
        f"with moss in the window, {len(tape_activity.nonzero_loss)} of {tape_activity.with_moss} on the whole tape"
    )
    if expect_inactive:
        counts += f"; --expect-inactive: {FIELD_SELFSHADE} is 0 on every record, so Eq. 4 did not act"
    if gaps:
        print(f"PASS, but with {'; '.join(gaps)}; see above ({counts}).")
    else:
        print(f"PASS: every judged day is within the tolerance ({counts}).")
    return EXIT_PASS


def read_records(history_files, moss, is_sp):
    records = []
    single = False
    for path in history_files:
        try:
            file_records, file_single = read_file(path, moss, is_sp)
        except (OSError, RuntimeError) as error:
            # netCDF4 raises these when a damaged file's data are read, after opening.
            raise Refusal(f"cannot read history file {path}: {error}") from error
        records.extend(file_records)
        single |= file_single
    records.sort(key=lambda r: r.day)
    for earlier, later in zip(records, records[1:]):
        if earlier.day == later.day:
            raise Refusal(f"{earlier.path} and {later.path} both have a record for {later.label}; the checks need one record per day")
    refuse_non_finite(records, is_sp)
    return records, single


def main(argv=None):
    args = parse_args(argv)
    try:
        params, paramfile, is_sp = read_lnd_in(args.lnd_in, args.paramfile)
        moss = read_moss_params(paramfile, is_sp)
        records, single = read_records(args.history_files, moss, is_sp)
        nfiles = len(args.history_files)

        if is_sp:
            if not any(r.has_moss for r in records):
                raise Refusal(f"no record in the {nfiles} history file(s) has moss ({FIELD_NPLANT} > 0), so the zeros would say nothing")
            return report_sp(records, nfiles, moss, params, single, args.expect_inactive)

        window, rest = split_at_recruitment(records)
        if not any(r.has_moss for r in window):
            if rest:
                raise Refusal(f"no record before the first moss recruitment ({rest[0].label}) has moss ({FIELD_NPLANT} > 0), so there is nothing to check")
            raise Refusal(f"no record in the {nfiles} history file(s) has moss ({FIELD_NPLANT} > 0); is this a moss run?")
        if not any(previous_with_moss(window, i) is not None for i in range(len(window))):
            raise Refusal(
                "no two consecutive days before the first moss recruitment both have moss, so no day can be compared "
                "with the one before"
            )
        refuse_several_cohorts(window)
        tolerance = args.tolerance
        if tolerance is None:
            tolerance = TOLERANCE_SINGLE if single else TOLERANCE_DOUBLE
        lai_rel_err = LAI_REL_ERR_SINGLE if single else LAI_REL_ERR_DOUBLE
        return report_dynamics(
            records, window, rest, nfiles, moss, params, tolerance, lai_rel_err, single, args.expect_inactive
        )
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
