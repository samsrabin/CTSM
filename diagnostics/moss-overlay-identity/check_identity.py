#!/usr/bin/env python3
"""Check that moss height on a FATES history tape equals the height implied by moss leaf.

In moss, dbh is the height of the mat in cm, and leaf carbon per plant is linear in it:
leaf = (dbh / 100) x A x rho, where A is the plant's crown footprint (m2) and rho is the
leaf carbon per m3 of mat (kgC m-3). The rho the model uses is the one built into the
leaf allometry, rho = 100 x fates_allom_d2bl1 / (fates_c2b x A). Since every moss plant's
crown area is A, the moss PFT's leaf carbon divided by its crown area and by rho is its
crown-area-weighted mean height, which is also what FATES_MOSS_HEIGHT reports from the
cohorts' heights. The two agree to rounding when the model is right, so for each record
this script compares

    height from leaf = FATES_LEAFC_PF / FATES_CROWNAREA_PF / rho    (moss PFT)
    FATES_MOSS_HEIGHT

and lists every record whose relative mismatch, |leaf height - FATES_MOSS_HEIGHT| /
FATES_MOSS_HEIGHT, is above a tolerance. Records with no moss crown area are skipped.

The comparison holds only under conditions the script checks first, refusing (exit 2) and
naming the reason when one fails:
  - one non-vascular PFT, since FATES_MOSS_HEIGHT pools every non-vascular PFT;
  - not a FATES-SP run (use_fates_sp in lnd_in), where the identity is not maintained;
  - every record holds one day's values: an instantaneous field, or a mean whose averaging
    interval lies within one day. Over a longer mean the two sides differ wherever moss
    cover changes;
  - the moss PFT has one crown footprint (fates_allom_d2ca_coefficient_min equal to _max),
    without which A, and therefore rho, is not defined;
  - at least one record has moss crown area, since otherwise nothing is compared and a
    tape without moss would pass.
It also refuses inputs it cannot read or parse, naming the file.

One more condition is needed for the two heights to agree: every mat is below the moss
fates_allom_dbh_maxheight. A run that breaks it is not refused; the records where moss may
be above the cap are marked instead (over-cap, below).

Two kinds of listed record are marked, and a marked record does not fail the check:
  - over-cap: moss has plants (FATES_NPLANT_SZPF > 0) in a size class whose upper edge is
    above the moss fates_allom_dbh_maxheight. Moss size classes are height classes, and
    above that cap height stops following dbh while leaf does not.
  - burn: the live-moss fuel class of FATES_FUEL_BURNT_BURNFRAC_FC is nonzero and the
    height from leaf is below FATES_MOSS_HEIGHT. A fire that defoliates moss without
    killing it removes leaf after that day's height update, so the day's leaf height is
    low; the next day's update restores the identity. The sign condition is needed because
    the live-moss burn fraction is also nonzero on days when only a non-moss patch burns.

The tolerance's default, 1e-5, sits above the model's own slack: the day's dbh update
leaves leaf within 1e-9 kgC of its target per plant, which is 2e-6 relative for a 2 cm
mat at a footprint of 0.005 m2 and rho of 5 kgC m-3, and exceeds 1e-5 only for mats under
0.4 cm. The comparison assumes a double-precision tape.

Exit status: 0 if no unmarked record is above the tolerance; 1 if any unmarked record is
above it; 2 if the inputs were refused; 3 if the script itself failed unexpectedly (the
traceback is printed), which says nothing about the identity.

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

DEFAULT_TOLERANCE = 1e-5

# Fuel class of live moss, 1-based as in FATES's fuel-class indices.
LIVE_MOSS_FUEL_CLASS = 7

# Conversion from dbh in cm to height in m under the moss allometry.
CM_PER_M = 100.0

# Days subtracted from a time before taking its date, so that a time exactly at midnight
# (the end of an averaging interval, or an instantaneous record written then) is dated by
# the day that just ended. Small enough not to cross back over any other day boundary.
DAY_EDGE_SLACK = 1e-6

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_REFUSED = 2
EXIT_ERROR = 3

FIELD_HEIGHT = "FATES_MOSS_HEIGHT"
FIELD_LEAF = "FATES_LEAFC_PF"
FIELD_CROWN = "FATES_CROWNAREA_PF"
FIELD_BURN = "FATES_FUEL_BURNT_BURNFRAC_FC"
FIELD_NPLANT = "FATES_NPLANT_SZPF"
FIELDS = (FIELD_HEIGHT, FIELD_LEAF, FIELD_CROWN, FIELD_BURN, FIELD_NPLANT)

# Coordinate variables the check reads besides the fields.
COORDINATES = ("time", "fates_levscls", "fates_pftmap_levscpf", "fates_scmap_levscpf")

# What reading or parsing a malformed or unreadable input raises, from open(), json,
# netCDF4, and xarray. These become refusals naming the file; anything else is unexpected.
READ_ERRORS = (OSError, ValueError, RuntimeError, UnicodeDecodeError)

DIM_PFT = "fates_levpft"
DIM_FUEL = "fates_levfuel"
DIM_SCPF = "fates_levscpf"


class Refusal(Exception):
    """The inputs are outside what the identity covers, or cannot be read."""


@dataclass
class MossParams:
    """What the check needs from the FATES parameter file."""

    path: str
    pft: int  # 1-based
    npft: int
    rho: float  # kgC m-3
    dbh_maxheight: float  # cm


@dataclass
class Record:
    """One history record at one grid cell with moss crown area."""

    date: str
    cell: int
    leaf_height: float  # m
    moss_height: float  # m
    mismatch: float
    burn: bool
    over_cap: bool

    def marks(self):
        names = []
        if self.burn:
            names.append("burn")
        if self.over_cap:
            names.append("over-cap")
        return names


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description=(
            "Check that FATES_MOSS_HEIGHT equals the moss height implied by moss leaf "
            "carbon (FATES_LEAFC_PF / FATES_CROWNAREA_PF / rho) on every record of a moss "
            "run's history tape."
        ),
        epilog=(
            "Records above the tolerance are listed. A listed record is marked 'over-cap' "
            "if moss has plants in a size class whose upper edge is above the moss "
            "fates_allom_dbh_maxheight, and 'burn' if the live-moss entry of "
            "FATES_FUEL_BURNT_BURNFRAC_FC is nonzero and the height from leaf is below "
            "FATES_MOSS_HEIGHT, the sign a fire that defoliates moss gives. Exit status: 0 "
            "if no unmarked record is above the tolerance; 1 if one is; 2 if the inputs "
            "were refused, with the reason (for example more than one non-vascular PFT, a "
            "FATES-SP run, a record that is not one day's values, no record with moss "
            "crown area, or a file that cannot be read); 3 if the script failed "
            "unexpectedly, which says nothing about the identity. Where the tape has "
            "more than one grid cell, records are labeled with the cell's index over the "
            "flattened spatial dimensions. See the module docstring for the reasoning."
        ),
    )
    parser.add_argument(
        "lnd_in",
        help=(
            "the run's lnd_in (in the case's run directory or CaseDocs). use_fates_sp is "
            "read from it, and so is fates_paramfile unless --paramfile is given"
        ),
    )
    parser.add_argument(
        "history_files",
        nargs="+",
        metavar="HISTORY_FILE",
        help=(
            f"history files holding {', '.join(FIELDS)} (with the FatesNvp testmod, the "
            "daily *.clm2.h0a.*.nc files)"
        ),
    )
    parser.add_argument(
        "--paramfile",
        help="FATES parameter file (JSON or netCDF) to use instead of lnd_in's fates_paramfile",
    )
    parser.add_argument(
        "--tolerance",
        type=float,
        default=DEFAULT_TOLERANCE,
        help=f"relative mismatch above which a record is listed (default {DEFAULT_TOLERANCE:g})",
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


def read_lnd_in(path, paramfile_override):
    """Refuse an SP run, and return the parameter file path to use."""
    if not os.path.isfile(path):
        raise Refusal(f"lnd_in not found: {path}")
    try:
        clm_inparm = read_namelist_group(path, "clm_inparm")
    except READ_ERRORS as error:
        raise Refusal(f"cannot read lnd_in {path}: {error}") from error
    if "use_fates_sp" not in clm_inparm:
        raise Refusal(f"{path} has no use_fates_sp in &clm_inparm, so whether this is a FATES-SP run is unknown")
    if fortran_logical("use_fates_sp", clm_inparm["use_fates_sp"]):
        raise Refusal("this is a FATES-SP run (use_fates_sp = .true. in lnd_in), where the identity is not maintained")
    if paramfile_override:
        return paramfile_override
    if "fates_paramfile" not in clm_inparm:
        raise Refusal(f"{path} has no fates_paramfile in &clm_inparm; pass --paramfile")
    paramfile = fortran_string(clm_inparm["fates_paramfile"])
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
        raise Refusal(
            f"{path} has non-vascular PFTs {nonvascular}; the check needs exactly one, because FATES_MOSS_HEIGHT pools every non-vascular PFT"
        )
    pft = nonvascular[0]
    i = pft - 1

    footprint_min = float(read_parameter(path, "fates_allom_d2ca_coefficient_min")[i])
    footprint_max = float(read_parameter(path, "fates_allom_d2ca_coefficient_max")[i])
    if footprint_min != footprint_max:
        raise Refusal(
            f"moss PFT {pft} has fates_allom_d2ca_coefficient_min {footprint_min} and _max {footprint_max}; "
            "the crown footprint, and so the leaf density rho, is defined only when they are equal"
        )
    d2bl1 = float(read_parameter(path, "fates_allom_d2bl1")[i])
    c2b = float(read_parameter(path, "fates_c2b")[i])
    rho = CM_PER_M * d2bl1 / (c2b * footprint_max)

    return MossParams(
        path=path,
        pft=pft,
        npft=len(vascular),
        rho=rho,
        dbh_maxheight=float(read_parameter(path, "fates_allom_dbh_maxheight")[i]),
    )


# --- history files -------------------------------------------------------------------------


def require_fields(dataset, path):
    missing = [name for name in FIELDS + COORDINATES if name not in dataset]
    if missing:
        raise Refusal(f"{path} lacks {', '.join(missing)}; the check reads {', '.join(FIELDS + COORDINATES)}")


def is_instantaneous(variable):
    return variable.attrs.get("cell_methods", "").strip() == "time: instantaneous"


def record_dates(dataset, path):
    """Each record's date (YYYY-MM-DD), refusing a record that is not one day's values.

    A mean must cover an interval that lies within one day; that day is its date. An
    instantaneous record is dated by the day its time step ends in, so a value written at
    midnight belongs to the day that just ended.
    """
    time = dataset["time"]
    units = time.attrs.get("units")
    calendar = time.attrs.get("calendar", "standard")
    if units is None:
        raise Refusal(f"{path}: time has no units")

    def day_of(value):
        try:
            return cftime.num2date(value, units, calendar)
        except ValueError as error:
            raise Refusal(f"{path}: cannot parse time units {units!r} with calendar {calendar!r}: {error}") from error

    all_instantaneous = all(is_instantaneous(dataset[name]) for name in FIELDS)
    if all_instantaneous:
        return [day_of(t - DAY_EDGE_SLACK).strftime("%Y-%m-%d") for t in np.asarray(time.values, dtype=float)]

    if "time_bounds" not in dataset:
        raise Refusal(f"{path} has time-mean fields but no time_bounds, so whether each record is one day cannot be told")
    dates = []
    for lower, upper in np.asarray(dataset["time_bounds"].values, dtype=float):
        start = day_of(lower)
        end = day_of(upper - DAY_EDGE_SLACK)
        if (start.year, start.month, start.day) != (end.year, end.month, end.day):
            raise Refusal(
                f"{path} has a record averaged from {start} to {day_of(upper)}, which is not a single day; "
                "the identity holds only for one day's values"
            )
        dates.append(start.strftime("%Y-%m-%d"))
    return dates


def check_dimension(dataset, path, dim, minimum_size, meaning):
    size = dataset.sizes.get(dim)
    if size is None or size < minimum_size:
        raise Refusal(f"{path}: dimension {dim} has size {size}, too small for {meaning}")


def values(variable, time_index, fates_dim=None, fates_index=None):
    """Values at one record as a (cells,) array, or (selected entries, cells) for a list index."""
    selected = variable.isel(time=time_index)
    if fates_dim is not None:
        selected = selected.isel({fates_dim: fates_index})
        if np.ndim(fates_index) > 0:
            selected = selected.transpose(fates_dim, ...)
            return np.asarray(selected.values, dtype=float).reshape(len(fates_index), -1)
    return np.asarray(selected.values, dtype=float).ravel()


def over_cap_entries(dataset, moss):
    """Indices along the size-by-PFT dimension of moss size classes reaching above the cap.

    fates_levscls holds each class's lower edge; a class's upper edge is the next class's
    lower edge, and the last class has none.
    """
    lower_edges = np.asarray(dataset["fates_levscls"].values, dtype=float)
    upper_edges = np.append(lower_edges[1:], np.inf)
    pft_of = np.asarray(dataset["fates_pftmap_levscpf"].values, dtype=int)
    class_of = np.asarray(dataset["fates_scmap_levscpf"].values, dtype=int)
    return [
        index
        for index, (pft, size_class) in enumerate(zip(pft_of, class_of))
        if pft == moss.pft and upper_edges[size_class - 1] > moss.dbh_maxheight
    ]


def open_history(path):
    try:
        return xr.open_dataset(path, decode_times=False)
    except READ_ERRORS as error:
        raise Refusal(f"cannot open history file {path}: {error}") from error


def read_file(path, moss):
    """Records with moss crown area, the number of records skipped for having none, and the
    number of grid cells on the tape."""
    with open_history(path) as dataset:
        require_fields(dataset, path)
        if dataset.sizes.get(DIM_PFT) != moss.npft:
            raise Refusal(f"{path} has {dataset.sizes.get(DIM_PFT)} PFTs but {moss.path} has {moss.npft}; is it the run's parameter file?")
        check_dimension(dataset, path, DIM_FUEL, LIVE_MOSS_FUEL_CLASS, "the live-moss fuel class")
        dates = record_dates(dataset, path)
        over_cap_index = over_cap_entries(dataset, moss)

        records = []
        skipped = 0
        for t, date in enumerate(dates):
            crown = values(dataset[FIELD_CROWN], t, DIM_PFT, moss.pft - 1)
            leaf = values(dataset[FIELD_LEAF], t, DIM_PFT, moss.pft - 1)
            moss_height = values(dataset[FIELD_HEIGHT], t)
            burnt = values(dataset[FIELD_BURN], t, DIM_FUEL, LIVE_MOSS_FUEL_CLASS - 1)
            if over_cap_index:
                over_cap = (values(dataset[FIELD_NPLANT], t, DIM_SCPF, over_cap_index) > 0).any(axis=0)
            else:
                over_cap = np.zeros_like(crown, dtype=bool)

            for cell in range(crown.size):
                # "not > 0" also skips fill values, which read as NaN.
                if not crown[cell] > 0:
                    skipped += 1
                    continue
                leaf_height = leaf[cell] / crown[cell] / moss.rho
                records.append(
                    Record(
                        date=date,
                        cell=cell,
                        leaf_height=leaf_height,
                        moss_height=moss_height[cell],
                        mismatch=relative_mismatch(leaf_height, moss_height[cell]),
                        burn=bool(burnt[cell] > 0 and leaf_height < moss_height[cell]),
                        over_cap=bool(over_cap[cell]),
                    )
                )
        cells = int(np.prod([dataset.sizes[dim] for dim in dataset[FIELD_HEIGHT].dims if dim != "time"]))
        return records, skipped, cells


def relative_mismatch(leaf_height, moss_height):
    if moss_height == 0:
        return 0.0 if leaf_height == 0 else np.inf
    return abs(leaf_height - moss_height) / abs(moss_height)


def above(record, tolerance):
    # Written so that a NaN mismatch counts as above the tolerance.
    return not record.mismatch <= tolerance


# --- report --------------------------------------------------------------------------------


def label(record, multiple_cells):
    return f"{record.date} cell {record.cell}" if multiple_cells else record.date


def report(records, skipped, moss, tolerance, multiple_cells):
    """Print the listing and summary; return the exit status."""
    print(f"Parameter file: {moss.path}")
    print(f"Moss PFT {moss.pft}; rho = {moss.rho:.6g} kgC m-3; fates_allom_dbh_maxheight = {moss.dbh_maxheight:g} cm")
    print(f"Tolerance on the relative mismatch: {tolerance:g}")
    print()

    failing = [r for r in records if above(r, tolerance)]
    if failing:
        print(f"Records above the tolerance ({len(failing)}):")
        print(f"  {'date':<{len(label(failing[0], multiple_cells))}}  {'leaf height (m)':>16}  {'FATES_MOSS_HEIGHT (m)':>21}  {'mismatch':>10}  marks")
        for r in failing:
            print(f"  {label(r, multiple_cells)}  {r.leaf_height:16.9g}  {r.moss_height:21.9g}  {r.mismatch:10.3e}  {', '.join(r.marks())}")
        print()

    print(f"Records checked: {len(records)}; skipped for having no moss crown area: {skipped}")
    worst = max(records, key=lambda r: np.inf if np.isnan(r.mismatch) else r.mismatch)
    marks = f" ({', '.join(worst.marks())})" if worst.marks() else ""
    print(f"Largest mismatch: {worst.mismatch:.3e} on {label(worst, multiple_cells)}{marks}")
    print(f"Above the tolerance and marked burn: {sum(r.burn for r in failing)}")
    print(f"Above the tolerance and marked over-cap: {sum(r.over_cap for r in failing)}")
    unmarked = [r for r in failing if not r.marks()]
    print(f"Above the tolerance and unmarked: {len(unmarked)}")

    if unmarked:
        print("FAIL: the identity is broken on an unmarked record.")
        return EXIT_FAIL
    print("PASS: the identity holds on every unmarked record.")
    return EXIT_PASS


def main(argv=None):
    args = parse_args(argv)
    try:
        moss = read_moss_params(read_lnd_in(args.lnd_in, args.paramfile))
        records = []
        skipped = 0
        most_cells = 0
        for path in args.history_files:
            try:
                file_records, file_skipped, file_cells = read_file(path, moss)
            except (OSError, RuntimeError) as error:
                # netCDF4 raises these when a damaged file's data are read, after opening.
                raise Refusal(f"cannot read history file {path}: {error}") from error
            records.extend(file_records)
            skipped += file_skipped
            most_cells = max(most_cells, file_cells)
        # Over all files together: one file of a run may hold no moss while others do.
        if not records:
            raise Refusal(
                f"no record in the {len(args.history_files)} history file(s) has moss crown area "
                f"({skipped} skipped), so there is nothing to compare; is this a moss run?"
            )
        records.sort(key=lambda r: (r.date, r.cell))
        # Label records by cell whenever a tape has several, even if moss is in only one.
        return report(records, skipped, moss, args.tolerance, multiple_cells=most_cells > 1)
    except Refusal as refusal:
        print(f"REFUSED: {refusal}", file=sys.stderr)
        return EXIT_REFUSED
    except Exception:  # pylint: disable=broad-except
        # A crash must not read as a broken identity (1) or a refusal (2).
        traceback.print_exc()
        print("ERROR: the script failed unexpectedly; this says nothing about the identity.", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
