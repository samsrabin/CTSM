#!/usr/bin/env python3
"""Compare every record of a moss run's history with the same test run before the moss overlay.

Switching moss onto the overlay should change every test whose surface dataset has moss:
every moss variable, other PFTs' values through the shared soil column and canopy, and, in
the nocomp tests, the soil column itself through moss LAI and height. A test's BASELINE
comparison sees only the last file of each history tape, so a field that changes during the
run but matches on that record is listed there as unchanged. This script instead compares
every record of the daily (h0a) and 12-hourly (h1a) tapes of one run (the new run) with the
run of the same test from before the overlay (the reference).

The two runs share test, machine, compiler, namelist, and every source file but the FATES
code and moss parameter file, so any difference comes from FATES. Comparisons are therefore
exact: a tolerance would only hide small real changes, and "unchanged" has to mean
bit-for-bit identical for a claim that something changes to be judged false.

Inputs
------
In each run directory the script reads lnd_in, every lnd.log.* (gzipped or not; an ERS run
has one per leg), and the history files named exactly *.clm2.h0a.YYYY-MM-DD-SSSSS.nc and
*.clm2.h1a.YYYY-MM-DD-SSSSS.nc, which leaves out restart-history files and the .base and
.cprnc.out files CIME leaves beside a tape's last file. Files are paired by the part of
their name after ".clm2.", one pair is open at a time, and every history field (every
variable with a time dimension, apart from time, time_bounds, and the record bookkeeping
variables mcdate, mcsec, mdcur, mscur, nstep, date_written, and time_written) is compared
whole, record by record. A record is dated by the middle of its averaging interval.

Definitions
-----------
  - A field changes if any value differs between the runs on any record of any paired
    file, compared exactly, with NaN equal to NaN and the history fill value equal only to
    itself.
  - A field is zero in both runs if every value on every record of both runs is exactly 0.
  - Moss variables are the moss column (the PFT with fates_vascular 0) of every field with
    a fates_levpft dimension, on both tapes, and every field whose name begins FATES_MOSS_.
  - Other PFTs' values are the other columns of the fates_levpft fields. A non-moss PFT is
    present if its FATES_NOCOMP_PATCHAREA_PF is above 0 on any record of either run. Patch
    area is used, not plant number, because plants can die out while patch area stays fixed
    by the configuration, and not "any nonzero column", because some per-PFT fields are
    written for every PFT whether or not it is in the run (FATES_ELONG_FACTOR_PF and
    FATES_DROUGHT_STATUS_PF are site-level states copied to every PFT, and FATES_BTRAN_PF is
    accumulated for every PFT on every vegetated patch).
  - Fields on combined per-PFT dimensions (fates_levscpf, fates_levlupft, and the like) are
    not decoded; they count only toward (E1).

Claims, each a violation (exit 1) when it fails:
  (E1) The test changes: at least one field on either tape changes.
  (E2) Every moss variable changes, is zero in both runs, or is on the list of moss
       variables identical in both runs by construction (CONSTANT_BY_CONSTRUCTION_ALL and
       CONSTANT_BY_CONSTRUCTION_SP below, with the reasons). A moss variable that is unchanged, not zero in both runs, and not
       on the list is a violation, listed with its tape and whether it is constant in each
       run. Fields that are zero by construction in both runs cannot change: on SP tapes
       moss mortality, recruitment, seed-production (e.g. FATES_SEEDS_IN_PF; not the seed pools, which are on CONSTANT_BY_CONSTRUCTION_SP), and fire fields, since SP runs neither the
       demographic dynamics nor fire; in nocomp tests moss FATES_MORTALITY_HYDRAULIC_PF, since
       moss hydraulic-failure mortality is off in both parameter files.
  (E3) Other PFTs' values change: in a test with a present non-moss PFT, each such PFT has at
       least one fates_levpft field whose column changes. With no present non-moss PFT (a
       surface dataset with only bare ground and moss) the claim does not apply.
  (E4) Soil column fields change, nocomp only: with use_fates_sp false, each of TSOI,
       SOILLIQ, SOILICE, and SOILPSI changes. On SP tapes their status is reported for
       information only.

Refusals (exit 2, with the reason), when the two runs are not comparable or the comparison
would say nothing about the overlay:
  - either directory lacks lnd_in, an lnd.log.*, or any h0a file, or has two history files
    whose names share the part after ".clm2.";
  - the two runs are not the same test: the test name, the first five dot-separated fields
    of the tapes' case_id attribute (test type and options, grid, compset, machine and
    compiler, testmods), differs, or a case_id has fewer than six fields or differs between
    files of one run. A gnu run compared with an intel run would differ everywhere;
  - the two lnd_in files differ in any namelist entry other than fates_paramfile (comments
    are ignored);
  - the two runs' sets of paired file names differ, or a pair differs in its variable
    names, types, dimensions and their sizes, time units or calendar, or time and
    time_bounds values. A field added or removed between the two runs is refused, naming it;
  - the moss parameters the runs read cannot be established, or do not show a new run on the
    overlay and a reference before it. fates_paramfile may point into a checkout that has
    moved since the run, so the script reads what each run logged: the "Parameter: <name>"
    blocks of fates_vascular, fates_allom_lmode, fates_allom_d2bl2, and
    fates_allom_blca_expnt_diff in every lnd.log.*, with one data line per PFT. It refuses if
    a block is missing, has a data-line count different from the tapes' fates_levpft size,
    or differs between the logs of one run; unless exactly one PFT has fates_vascular 0, at
    the same index in both runs; unless the new run's moss values are fates_allom_lmode 2,
    fates_allom_d2bl2 1, and fates_allom_blca_expnt_diff -1 (to the logs' six decimals); and
    unless the reference's are not all three;
  - neither run has a record with moss plants (moss FATES_NPLANT_PF > 0 on the h0a tape), or
    only one does, since then the comparison says nothing about the overlay;
  - a field the claims need is missing from the h0a tape (FATES_NPLANT_PF and
    FATES_NOCOMP_PATCHAREA_PF, and in nocomp mode the four soil fields);
  - a history file has no records;
  - inputs that cannot be read or parsed.

Report: per claim, the outcome; for every moss variable and every soil field, whether it
changed and, if so, the date and time of the first differing record and the largest
absolute difference with its date; the moss variables zero in both runs and those on the
constant-by-construction list, each marked if it nevertheless changed (information, not a
violation); for each present non-moss PFT, the fields whose column changed; and, for
information, the numbers of other fields that changed and that did not.

Exit status: 0 if every applicable claim holds (the last line gives the numbers of moss
variables changed, zero in both runs, and constant by construction, and says when (E3) did
not apply); 1 if at least one claim fails (the last line names the failed claims and
fields); 2 if the inputs were refused; 3 if the script itself failed unexpectedly (the
traceback is printed), which says nothing about the model.

Run with the ctsm_pylib Python (needs numpy, netCDF4, and cftime).
"""
import argparse
import glob
import gzip
import os
import re
import sys
import traceback
from dataclasses import dataclass, field

import cftime
import netCDF4
import numpy as np

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_REFUSED = 2
EXIT_ERROR = 3

TAPES = ("h0a", "h1a")
HISTORY_NAME = re.compile(r"^.+\.clm2\.((h0a|h1a)\.\d{4}-\d{2}-\d{2}-\d{5}\.nc)$")

DIM_PFT = "fates_levpft"
MOSS_PREFIX = "FATES_MOSS_"

# Variables with a time dimension that record when a record was written rather than what
# the model computed. time and time_bounds are compared as part of the structure instead.
BOOKKEEPING = ("time", "time_bounds", "mcdate", "mcsec", "mdcur", "mscur", "nstep", "date_written", "time_written")

F_NPLANT = "FATES_NPLANT_PF"
F_PATCHAREA = "FATES_NOCOMP_PATCHAREA_PF"
SOIL_FIELDS = ("TSOI", "SOILLIQ", "SOILICE", "SOILPSI")

# Moss variables identical in both runs by construction, by tape, with the reasons. These
# are on the h0a tape of every test:
CONSTANT_BY_CONSTRUCTION_ALL = {
    # The summed area of patches labeled moss, set from the surface dataset's PFT fractions
    # under fixed biogeography; nocomp hands disturbed area back to PFTs in those fractions
    # (spawn_patches) and SP has no disturbance.
    F_PATCHAREA: "patch area fixed by the surface dataset",
    # The site's elong_factor, 1 on every record: a cold start sets it to 1 (EDInitMod),
    # phenology resets it to 1 every day for evergreen PFTs, moss is evergreen in both
    # parameter files, and SP never calls phenology.
    "FATES_ELONG_FACTOR_PF": "1 for an evergreen PFT",
}
# and these on the SP h0a tape, where they are fixed functions of the prescribed SP inputs
# and the moss patch area, which are the same in both runs, or are never computed:
CONSTANT_BY_CONSTRUCTION_SP = {
    # An SP run keeps one moss patch.
    "FATES_NOCOMP_NPATCHES_PF": "one moss patch under SP",
    # SP never calls phenology, so these keep their cold-start values: the drought status
    # stays phen_dstat_moiston, and the mean of the cold-start liqvol_memory is written
    # from the eleventh model day on.
    "FATES_DROUGHT_STATUS_PF": "cold-start value under SP",
    "FATES_MEANLIQVOL_DROUGHTPHEN_PF": "cold-start value under SP",
    # calculate_SP_properties snaps the cohort's crown area to the patch area, and nothing
    # recomputes it under SP; the cohort stays in canopy layer 1.
    "FATES_CROWNAREA_PF": "crown area snapped to patch area under SP",
    "FATES_CANOPYCROWNAREA_PF": "crown area snapped to patch area under SP",
    # assign_cohort_SP_properties sets SAI and height from the prescribed inputs, and
    # UpdateCohortLAI recomputes SAI only outside SP.
    "FATES_SAI_PF": "prescribed under SP",
    "FATES_MOSS_HEIGHT": "prescribed under SP",
    # Under SP a cold start (init_patches) sets every litter and seed pool to the unset
    # sentinel fates_unset_r8 (-1e36, not the history fill value), and nothing integrates
    # them: ed_integrate_state_variables, recruitment, and patch dynamics are all skipped
    # under SP. terminate_cohorts can still add a culled moss cohort's leaf and reproductive tissue to moss_fines
    # (SendCohortToLitter), but any such addend is lost to rounding against -1e36. So these
    # carry a sum of sentinels in both runs.
    "FATES_MOSS_FINES": "unset sentinel under SP: litter and seed pools are never integrated",
    "FATES_SEED_BANK_PF": "unset sentinel under SP: litter and seed pools are never integrated",
    "FATES_SEEDLING_POOL_PF": "unset sentinel under SP: litter and seed pools are never integrated",
    "FATES_UNGERM_SEED_BANK_PF": "unset sentinel under SP: litter and seed pools are never integrated",
}
# Moss FATES_LAI_PF on the SP tapes is deliberately not on the list: it is recomputed each
# step from leaf carbon that the overlay builds through a different SLA and crown area, so
# its last bits may differ.

LOGGED_PARAMETERS = ("fates_vascular", "fates_allom_lmode", "fates_allom_d2bl2", "fates_allom_blca_expnt_diff")
OVERLAY_VALUES = {"fates_allom_lmode": 2.0, "fates_allom_d2bl2": 1.0, "fates_allom_blca_expnt_diff": -1.0}

# What reading or parsing a malformed or unreadable input raises. These become refusals
# naming the file; anything else is unexpected.
READ_ERRORS = (OSError, ValueError, RuntimeError, UnicodeDecodeError, EOFError)


class Refusal(Exception):
    """The two runs are not comparable, or the comparison would say nothing about the overlay."""


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description=(
            "Compare every record of a moss run's h0a and h1a history tapes with the same test's run from before the "
            "moss overlay, and judge whether the test changes, every moss variable changes (or is zero or constant "
            "by construction), every present non-moss PFT changes, and, in nocomp tests, the soil column changes."
        ),
        epilog=(
            "Values are compared exactly. Exit status: 0 if every applicable claim holds; 1 otherwise; 2 if the inputs "
            "were refused, with the reason (for example different tests, namelists, or file sets, or moss parameters "
            "that do not show the new run on the overlay and the reference before it); 3 if the script failed "
            "unexpectedly, which says nothing about the model. See the module docstring for the reasoning."
        ),
    )
    parser.add_argument("run_dir", help="the new run's run directory (with lnd_in, lnd.log.*, and the history files)")
    parser.add_argument("--reference", required=True, metavar="REFDIR", help="the run directory of the same test from before the overlay")
    return parser.parse_args(argv)


# --- run directories -----------------------------------------------------------------------


@dataclass
class Run:
    role: str  # "new run" or "reference"
    directory: str
    lnd_in: str
    logs: list
    files: dict  # key (the name after ".clm2.") -> path


def gather(role, directory):
    if not os.path.isdir(directory):
        raise Refusal(f"{role} directory not found: {directory}")
    lnd_in = os.path.join(directory, "lnd_in")
    if not os.path.isfile(lnd_in):
        raise Refusal(f"the {role} directory {directory} has no lnd_in")
    logs = sorted(glob.glob(os.path.join(directory, "lnd.log.*")))
    if not logs:
        raise Refusal(f"the {role} directory {directory} has no lnd.log.*")
    files = {}
    for name in sorted(os.listdir(directory)):
        match = HISTORY_NAME.match(name)
        if not match:
            continue
        key = match.group(1)
        if key in files:
            raise Refusal(f"the {role} directory {directory} has two history files named *.clm2.{key}: {os.path.basename(files[key])} and {name}")
        files[key] = os.path.join(directory, name)
    if not any(key.startswith("h0a.") for key in files):
        raise Refusal(f"the {role} directory {directory} has no *.clm2.h0a.YYYY-MM-DD-SSSSS.nc file")
    return Run(role=role, directory=directory, lnd_in=lnd_in, logs=logs, files=files)


def example(names, limit=5):
    names = sorted(names)
    return ", ".join(names[:limit]) + (f", ... ({len(names)} in all)" if len(names) > limit else "")


def refuse_different_file_sets(new, reference):
    only_new = set(new.files) - set(reference.files)
    only_reference = set(reference.files) - set(new.files)
    if only_new or only_reference:
        parts = []
        if only_new:
            parts.append(f"only the new run has *.clm2.{example(only_new)}")
        if only_reference:
            parts.append(f"only the reference has *.clm2.{example(only_reference)}")
        raise Refusal(f"the two runs' history files do not pair: {'; '.join(parts)}")


# --- case_id -------------------------------------------------------------------------------


def case_id(path):
    try:
        with netCDF4.Dataset(path) as dataset:
            if "case_id" not in dataset.ncattrs():
                raise Refusal(f"{path} has no case_id attribute")
            return str(dataset.getncattr("case_id"))
    except READ_ERRORS as error:
        raise Refusal(f"cannot read history file {path}: {error}") from error


def test_name(identifier, path):
    fields = identifier.split(".")
    if len(fields) < 6:
        raise Refusal(f"{path} has case_id {identifier!r}, with fewer than six dot-separated fields, so its test name cannot be read")
    return ".".join(fields[:5])


# --- lnd_in --------------------------------------------------------------------------------


def strip_comment(line):
    """The line without a '!' comment, leaving a '!' inside a quoted string alone."""
    quote = None
    for position, character in enumerate(line):
        if quote:
            if character == quote:
                quote = None
        elif character in "'\"":
            quote = character
        elif character == "!":
            return line[:position]
    return line


def read_namelist(path):
    """Every namelist entry as {(group, name): value with whitespace collapsed}; comments dropped.

    Continuation lines of a list value are joined to their entry.
    """
    entries = {}
    group = None
    current = None
    entry = re.compile(r"^([A-Za-z_]\w*(?:\s*\([^)]*\))?)\s*=\s*(.*)$")
    try:
        with open(path) as handle:
            lines = handle.readlines()
    except READ_ERRORS as error:
        raise Refusal(f"cannot read {path}: {error}") from error
    for number, raw in enumerate(lines, start=1):
        line = strip_comment(raw).strip()
        if not line:
            continue
        if group is None:
            if line.startswith("&"):
                group = line[1:].split()[0].lower()
                current = None
                continue
            raise Refusal(f"{path}, line {number}: text outside a namelist group: {line!r}")
        if line == "/":
            group = None
            current = None
            continue
        match = entry.match(line)
        if match:
            current = (group, re.sub(r"\s+", "", match.group(1)).lower())
            if current in entries:
                raise Refusal(f"{path}, line {number}: {current[1]} appears twice in &{group}")
            entries[current] = match.group(2)
        elif current is not None:
            entries[current] += " " + line
        else:
            raise Refusal(f"{path}, line {number}: cannot parse {line!r}")
    if group is not None:
        raise Refusal(f"{path}: namelist group &{group} is not closed")
    return {key: " ".join(value.split()) for key, value in entries.items()}


def compare_namelists(new, reference):
    """Refuse lnd_in files that differ other than in fates_paramfile; return whether the run is FATES-SP."""
    ours = read_namelist(new.lnd_in)
    theirs = read_namelist(reference.lnd_in)
    differing = sorted(
        f"&{group} {name}"
        for group, name in set(ours) | set(theirs)
        if name != "fates_paramfile" and ours.get((group, name)) != theirs.get((group, name))
    )
    if differing:
        raise Refusal(f"the two lnd_in files differ in {example(differing, 10)}; only fates_paramfile may differ")
    raw = ours.get(("clm_inparm", "use_fates_sp"))
    if raw is None:
        raise Refusal(f"{new.lnd_in} has no use_fates_sp in &clm_inparm")
    value = raw.strip().lower().lstrip(".")
    if value.startswith("t"):
        return True
    if value.startswith("f"):
        return False
    raise Refusal(f"cannot read use_fates_sp = {raw} in {new.lnd_in} as a logical")


# --- lnd.log parameter blocks --------------------------------------------------------------


PARAMETER_LINE = re.compile(r"^\s*Parameter:\s*(\S+)\s*$")
DATA_LINE = re.compile(r"^\s*data:\s*(\S+)\s*$")
BLOCK_END = re.compile(r"^\s*-{5,}\s*$")


def open_log(path):
    with open(path, "rb") as handle:
        gzipped = handle.read(2) == b"\x1f\x8b"
    if gzipped:
        return gzip.open(path, "rt", errors="replace")
    return open(path, errors="replace")


def read_log(path):
    """The data lines of each logged parameter block of interest, {name: [text, ...]}."""
    blocks = {}
    current = None
    try:
        with open_log(path) as handle:
            for line in handle:
                match = PARAMETER_LINE.match(line)
                if match:
                    name = match.group(1)
                    current = None
                    if name in LOGGED_PARAMETERS:
                        current = []
                        blocks.setdefault(name, []).append(current)
                    continue
                if current is None:
                    continue
                if BLOCK_END.match(line):
                    current = None
                    continue
                data = DATA_LINE.match(line)
                if data:
                    current.append(data.group(1))
    except READ_ERRORS as error:
        raise Refusal(f"cannot read {path}: {error}") from error
    result = {}
    for name, copies in blocks.items():
        if any(copy != copies[0] for copy in copies):
            raise Refusal(f"{path} logs {name} more than once, with different values")
        result[name] = copies[0]
    return result


@dataclass
class LoggedMoss:
    index: int  # 0-based moss column
    values: dict  # name -> moss value


def logged_moss(run, npft):
    """The moss column and its logged allometry values, the same in every lnd.log.* of the run."""
    first = None
    for path in run.logs:
        blocks = read_log(path)
        for name in LOGGED_PARAMETERS:
            if name not in blocks:
                raise Refusal(f"{path} has no 'Parameter: {name}' block, so the {run.role}'s moss parameters cannot be established")
            if len(blocks[name]) != npft:
                raise Refusal(f"{path} logs {len(blocks[name])} values of {name}, but the tapes have {npft} PFTs")
        if first is None:
            first = (path, blocks)
        elif any(blocks[name] != first[1][name] for name in LOGGED_PARAMETERS):
            differing = [name for name in LOGGED_PARAMETERS if blocks[name] != first[1][name]]
            raise Refusal(f"{path} and {first[0]} log different values of {', '.join(differing)}")
    blocks = first[1]
    try:
        values = {name: [float(text) for text in blocks[name]] for name in LOGGED_PARAMETERS}
    except ValueError as error:
        raise Refusal(f"cannot read a logged parameter value in {first[0]}: {error}") from error
    nonvascular = [i for i, flag in enumerate(values["fates_vascular"]) if flag == 0]
    if len(nonvascular) != 1:
        raise Refusal(f"the {run.role}'s logs show non-vascular PFTs {[i + 1 for i in nonvascular]}; the comparison needs exactly one")
    index = nonvascular[0]
    return LoggedMoss(index=index, values={name: values[name][index] for name in OVERLAY_VALUES})


def check_logged_parameters(new, reference, npft):
    ours = logged_moss(new, npft)
    theirs = logged_moss(reference, npft)
    if ours.index != theirs.index:
        raise Refusal(f"moss is PFT {ours.index + 1} in the new run but PFT {theirs.index + 1} in the reference")
    describe = ", ".join(f"{name} {value:g}" for name, value in OVERLAY_VALUES.items())
    if ours.values != OVERLAY_VALUES:
        shown = ", ".join(f"{name} {value:g}" for name, value in ours.values.items())
        raise Refusal(f"the new run's logged moss parameters are {shown}, not the overlay's {describe}")
    if theirs.values == OVERLAY_VALUES:
        raise Refusal(f"the reference's logged moss parameters are already the overlay's ({describe}), so it is not a run from before the overlay")
    return ours.index, theirs.values


# --- comparison ----------------------------------------------------------------------------


def equal(a, b):
    """Elementwise exact equality, with NaN equal to NaN."""
    same = a == b
    if a.dtype.kind == "f" and b.dtype.kind == "f":
        same |= np.isnan(a) & np.isnan(b)
    return same


def records_first(values, dims):
    """The values with the time dimension first, and the remaining dimension names."""
    axis = dims.index("time")
    return np.moveaxis(values, axis, 0), dims[:axis] + dims[axis + 1 :]


@dataclass
class Stat:
    """What the report needs about one compared quantity, over every pair of files."""

    changed: bool = False
    first: str = None  # label of the first differing record
    largest: tuple = None  # (|difference|, label) over finite, non-fill differences
    special: int = 0  # differing values involving NaN or the fill value
    zero: list = field(default_factory=lambda: [True, True])  # [new run, reference]
    reference_slice: list = field(default_factory=lambda: [None, None])
    constant: list = field(default_factory=lambda: [True, True])

    def update(self, a, b, labels, fill):
        """a and b: (records, ...) arrays of the new run and the reference."""
        records = a.shape[0]
        same = equal(a, b)
        differs = ~same.reshape(records, -1).all(axis=1)
        if differs.any():
            if not self.changed:
                self.first = labels[int(np.argmax(differs))]
            self.changed = True
            usable = ~same & np.isfinite(a) & np.isfinite(b)
            if fill is not None:
                usable &= (a != fill) & (b != fill)
            self.special += int((~same & ~usable).sum())
            if usable.any():
                difference = np.where(usable, np.abs(a.astype(float) - b.astype(float)), -1.0).reshape(records, -1).max(axis=1)
                record = int(np.argmax(difference))
                if self.largest is None or difference[record] > self.largest[0]:
                    self.largest = (float(difference[record]), labels[record])
        for run, values in enumerate((a, b)):
            self.zero[run] &= bool(np.all(values == 0))
            if self.constant[run]:
                if self.reference_slice[run] is None:
                    self.reference_slice[run] = values[0].copy()
                self.constant[run] = bool(all(equal(values[t], self.reference_slice[run]).all() for t in range(records)))

    @property
    def zero_in_both(self):
        return self.zero[0] and self.zero[1]

    def describe(self):
        if not self.changed:
            return "unchanged" + (" (zero in both runs)" if self.zero_in_both else "")
        text = f"changed; first differing record {self.first}"
        if self.largest is not None:
            text += f"; largest |difference| {self.largest[0]:.6e} on {self.largest[1]}"
        if self.special:
            text += f"; {self.special} differing value(s) involve NaN or the fill value"
        return text


@dataclass
class Comparison:
    moss: dict = field(default_factory=dict)  # (tape, name) -> Stat of the moss variable
    soil: dict = field(default_factory=dict)  # name -> Stat, h0a tape
    whole: dict = field(default_factory=dict)  # (tape, name) -> whether the whole field changed
    columns: dict = field(default_factory=dict)  # PFT index -> set of (tape, name) whose column changed
    pft_fields: set = field(default_factory=set)  # (tape, name) of fields with a fates_levpft dimension
    moss_plants: list = field(default_factory=lambda: [False, False])  # [new run, reference]
    present: set = field(default_factory=set)  # indices of non-moss PFTs with patch area
    records: dict = field(default_factory=lambda: {tape: 0 for tape in TAPES})
    files: dict = field(default_factory=lambda: {tape: 0 for tape in TAPES})


@dataclass
class TapeFile:
    """Everything the comparison uses from one history file, read before any comparing."""

    path: str
    case_id: str  # None if the file has no case_id attribute
    variables: dict  # name -> (dtype, dimensions)
    dimensions: dict  # name -> size
    time_attributes: dict  # "units" and "calendar" -> value, or None if absent
    time: np.ndarray  # None if there is no time variable
    time_bounds: np.ndarray  # None if there is no time_bounds variable
    fields: dict  # name -> (values, dimensions, fill value or None), for every compared field


def compared(variable):
    """Whether a variable is a history field to compare: numeric, with a time dimension, not bookkeeping."""
    return "time" in variable.dimensions and variable.name not in BOOKKEEPING and getattr(variable.dtype, "kind", None) in ("f", "i", "u")


def read_tape_file(dataset, path):
    """Read every value and attribute the comparison uses from one open history file."""
    dataset.set_auto_maskandscale(False)
    variables = dataset.variables
    time = variables.get("time")
    return TapeFile(
        path=path,
        case_id=str(dataset.getncattr("case_id")) if "case_id" in dataset.ncattrs() else None,
        variables={name: (str(var.dtype), tuple(var.dimensions)) for name, var in variables.items()},
        dimensions={name: len(dim) for name, dim in dataset.dimensions.items()},
        time_attributes={
            attribute: (time.getncattr(attribute) if time is not None and attribute in time.ncattrs() else None)
            for attribute in ("units", "calendar")
        },
        time=None if time is None else np.asarray(time[:]),
        time_bounds=np.asarray(variables["time_bounds"][:]) if "time_bounds" in variables else None,
        fields={
            name: (np.asarray(var[:]), tuple(var.dimensions), var.getncattr("_FillValue") if "_FillValue" in var.ncattrs() else None)
            for name, var in variables.items()
            if compared(var)
        },
    )


def read_pair(key, new_path, reference_path):
    """Both files of a pair, read whole. Only netCDF reading is inside the try, so an error in
    the comparison itself is not mistaken for an unreadable file."""
    try:
        with netCDF4.Dataset(new_path) as ours, netCDF4.Dataset(reference_path) as theirs:
            return read_tape_file(ours, new_path), read_tape_file(theirs, reference_path)
    except READ_ERRORS as error:
        raise Refusal(f"cannot read *.clm2.{key} in one of the runs: {error}") from error


def refuse_different_structure(key, ours, theirs):
    variables, dimensions = ours.variables, ours.dimensions
    other_variables, other_dimensions = theirs.variables, theirs.dimensions
    if set(variables) != set(other_variables):
        only_new = set(variables) - set(other_variables)
        only_reference = set(other_variables) - set(variables)
        raise Refusal(
            f"*.clm2.{key} has different fields in the two runs"
            + (f"; only the new run has {example(only_new, 10)}" if only_new else "")
            + (f"; only the reference has {example(only_reference, 10)}" if only_reference else "")
        )
    differing = [name for name in variables if variables[name] != other_variables[name]]
    if differing:
        name = differing[0]
        raise Refusal(
            f"*.clm2.{key}: {example(differing, 10)} differ in type or dimensions between the runs (e.g. {name}: "
            f"{variables[name]} in the new run, {other_variables[name]} in the reference)"
        )
    if dimensions != other_dimensions:
        differing = sorted(name for name in set(dimensions) | set(other_dimensions) if dimensions.get(name) != other_dimensions.get(name))
        raise Refusal(f"*.clm2.{key}: dimensions {example(differing)} differ in size between the runs")
    if "time" not in variables:
        raise Refusal(f"*.clm2.{key} has no time variable")
    for attribute in ("units", "calendar"):
        values = [tape_file.time_attributes[attribute] for tape_file in (ours, theirs)]
        if values[0] != values[1]:
            raise Refusal(f"*.clm2.{key}: time {attribute} differ between the runs ({values[0]!r} and {values[1]!r})")
    for name in ("time", "time_bounds"):
        if name in variables and not equal(getattr(ours, name), getattr(theirs, name)).all():
            raise Refusal(f"*.clm2.{key}: {name} values differ between the runs")


def refuse_no_records(tape_file):
    """A file with no records would have nothing to compare, and an empty record axis breaks the comparison."""
    if tape_file.dimensions.get("time") == 0:
        raise Refusal(f"{tape_file.path} has no records (its time dimension has length 0)")


def record_labels(tape_file):
    """Each record dated by the middle of its averaging interval (or its time, without time_bounds)."""
    units = tape_file.time_attributes["units"]
    calendar = tape_file.time_attributes["calendar"] or "standard"
    if units is None:
        raise Refusal(f"{tape_file.path}: time has no units")
    if tape_file.time_bounds is not None:
        moments = np.asarray(tape_file.time_bounds, dtype=float).reshape(-1, 2).mean(axis=1)
    else:
        moments = np.asarray(tape_file.time, dtype=float).reshape(-1)
    try:
        return [when.strftime("%Y-%m-%d %H:%M") for when in cftime.num2date(moments, units, calendar)]
    except ValueError as error:
        raise Refusal(f"{tape_file.path}: cannot parse time units {units!r} with calendar {calendar!r}: {error}") from error


def positive(values, fill):
    usable = np.isfinite(values)
    if fill is not None:
        usable &= values != fill
    return usable & (values > 0)


def compare_pair(key, new_path, reference_path, test, moss, npft, comparison):
    tape = key[:3]
    ours, theirs = read_pair(key, new_path, reference_path)
    for tape_file, role in ((ours, "new run"), (theirs, "reference")):
        if tape_file.case_id != test[role]:
            raise Refusal(f"{tape_file.path} has case_id {tape_file.case_id!r}, but the {role}'s first h0a file has {test[role]!r}")
    for tape_file in (ours, theirs):
        refuse_no_records(tape_file)
    refuse_different_structure(key, ours, theirs)
    labels = record_labels(ours)
    comparison.records[tape] += len(labels)
    comparison.files[tape] += 1
    for name, (values, dims, fill) in ours.fields.items():
        a, rest = records_first(values, dims)
        b, _ = records_first(theirs.fields[name][0], dims)
        comparison.whole[(tape, name)] = comparison.whole.get((tape, name), False) or not equal(a, b).all()

        if DIM_PFT in rest:
            comparison.pft_fields.add((tape, name))
            axis = 1 + rest.index(DIM_PFT)
            same = np.moveaxis(equal(a, b), axis, -1).reshape(-1, npft).all(axis=0)
            for pft in np.flatnonzero(~same):
                comparison.columns.setdefault(int(pft), set()).add((tape, name))
            stat = comparison.moss.setdefault((tape, name), Stat())
            stat.update(np.take(a, moss, axis=axis), np.take(b, moss, axis=axis), labels, fill)
            if tape == "h0a" and name == F_NPLANT:
                for run, values_run in enumerate((a, b)):
                    comparison.moss_plants[run] |= bool(positive(np.take(values_run, moss, axis=axis), fill).any())
            if tape == "h0a" and name == F_PATCHAREA:
                for values_run in (a, b):
                    columns = positive(np.moveaxis(values_run, axis, -1).reshape(-1, npft), fill).any(axis=0)
                    comparison.present |= {int(p) for p in np.flatnonzero(columns) if p != moss}
        elif name.startswith(MOSS_PREFIX):
            comparison.moss.setdefault((tape, name), Stat()).update(a, b, labels, fill)
        if tape == "h0a" and name in SOIL_FIELDS:
            comparison.soil.setdefault(name, Stat()).update(a, b, labels, fill)


# --- claims and report ---------------------------------------------------------------------


def constant_by_construction(sp):
    listed = {("h0a", name): reason for name, reason in CONSTANT_BY_CONSTRUCTION_ALL.items()}
    if sp:
        listed.update({("h0a", name): reason for name, reason in CONSTANT_BY_CONSTRUCTION_SP.items()})
    return listed


def moss_label(key, comparison):
    tape, name = key
    return f"{tape} {name}" + (" (moss column)" if key in comparison.pft_fields else "")


def report(new, reference, test, sp, moss, reference_moss, comparison):
    """Print the report; return the exit status."""
    print(f"New run: {new.directory}")
    print(f"Reference: {reference.directory}")
    print(f"Test: {test}")
    print(f"Mode: {'SP' if sp else 'nocomp'} (use_fates_sp in lnd_in)")
    shown = ", ".join(f"{name} {value:g}" for name, value in reference_moss.items())
    print(f"Moss PFT {moss + 1}; reference moss {shown}")
    print("Compared: " + "; ".join(f"{tape} {comparison.files[tape]} file pair(s), {comparison.records[tape]} records" for tape in TAPES))
    print()

    failed = []

    changed_fields = sorted(key for key, changed in comparison.whole.items() if changed)
    e1 = bool(changed_fields)
    counts = "; ".join(
        f"{tape} {sum(1 for (t, _), c in comparison.whole.items() if t == tape and c)} of {sum(1 for (t, _) in comparison.whole if t == tape)}"
        for tape in TAPES
    )
    print(f"(E1) the test changes: {'holds' if e1 else 'FAILS'}; fields changed: {counts}")
    print()
    if not e1:
        failed.append("(E1) no field changed")

    listed = constant_by_construction(sp)
    changed, zero, constant, violations = [], [], [], []
    for key in sorted(comparison.moss):
        stat = comparison.moss[key]
        if stat.changed:
            changed.append(key)
        elif stat.zero_in_both:
            zero.append(key)
        elif key in listed:
            constant.append(key)
        else:
            violations.append(key)
    print(f"(E2) every moss variable changes: {'holds' if not violations else 'FAILS'}; {len(comparison.moss)} moss variables")
    for key in sorted(comparison.moss):
        print(f"  {moss_label(key, comparison)}: {comparison.moss[key].describe()}")
    print(f"  zero in both runs ({len(zero)}): {', '.join(moss_label(k, comparison) for k in zero) or 'none'}")
    on_list = [key for key in sorted(listed) if key in comparison.moss]
    print(f"  on the constant-by-construction list ({len(on_list)}):")
    for key in on_list:
        stat = comparison.moss[key]
        mark = "CHANGED NEVERTHELESS (information, not a violation)" if stat.changed else ("unchanged, zero in both runs" if stat.zero_in_both else "unchanged")
        print(f"    {moss_label(key, comparison)}: {mark}; {listed[key]}")
    if violations:
        print(f"  violations, unchanged and neither zero in both runs nor on the list ({len(violations)}):")
        for key in violations:
            stat = comparison.moss[key]
            status = ", ".join(f"{role} {'constant' if stat.constant[run] else 'not constant'}" for run, role in enumerate(("new run", "reference")))
            print(f"    {moss_label(key, comparison)}: {status}")
        failed.append(f"(E2) unchanged moss variables {', '.join(moss_label(k, comparison) for k in violations)}")
    print()

    present = sorted(comparison.present)
    e3_applies = bool(present)
    if not e3_applies:
        print("(E3) other PFTs' values change: does not apply; no non-moss PFT has patch area on any record of either run")
    else:
        unchanged = [p for p in present if not comparison.columns.get(p)]
        print(f"(E3) other PFTs' values change: {'holds' if not unchanged else 'FAILS'}; present non-moss PFTs {', '.join(str(p + 1) for p in present)}")
        for p in present:
            fields = sorted(comparison.columns.get(p, set()))
            listing = ", ".join(f"{tape} {name}" for tape, name in fields)
            print(f"  PFT {p + 1}: {len(fields)} field(s) whose column changed" + (f": {listing}" if fields else " (violation)"))
        if unchanged:
            failed.append(f"(E3) no fates_levpft column changed for PFT {', '.join(str(p + 1) for p in unchanged)}")
    print()

    print(f"(E4) soil column fields change{'' if not sp else ' (information only on SP tapes)'}:")
    unchanged_soil = []
    for name in SOIL_FIELDS:
        if name not in comparison.soil:
            print(f"  {name}: not on the h0a tape")
            continue
        stat = comparison.soil[name]
        print(f"  {name}: {stat.describe()}")
        if not stat.changed:
            unchanged_soil.append(name)
    if not sp:
        print(f"  {'holds' if not unchanged_soil else 'FAILS'}")
        if unchanged_soil:
            failed.append(f"(E4) unchanged soil fields {', '.join(unchanged_soil)}")
    print()

    other = [key for key in comparison.whole if key not in comparison.moss and key not in comparison.pft_fields]
    other_changed = sum(1 for key in other if comparison.whole[key])
    print(f"Information: other fields (neither per-PFT nor moss) changed {other_changed}, unchanged {len(other) - other_changed}")
    print()

    if failed:
        print(f"FAIL: {'; '.join(failed)}.")
        return EXIT_FAIL
    print(
        f"PASS: every applicable claim holds; moss variables changed {len(changed)}, zero in both runs {len(zero)}, "
        f"constant by construction {len(constant)}" + ("; (E3) did not apply (no present non-moss PFT)." if not e3_applies else ".")
    )
    return EXIT_PASS


def main(argv=None):
    args = parse_args(argv)
    try:
        new = gather("new run", args.run_dir)
        reference = gather("reference", args.reference)
        refuse_different_file_sets(new, reference)

        first_h0a = min(key for key in new.files if key.startswith("h0a."))
        test = {}
        for run in (new, reference):
            test[run.role] = case_id(run.files[first_h0a])
        names = {run.role: test_name(test[run.role], run.files[first_h0a]) for run in (new, reference)}
        if names["new run"] != names["reference"]:
            raise Refusal(f"the runs are different tests: {names['new run']} and {names['reference']}")

        sp = compare_namelists(new, reference)

        try:
            with netCDF4.Dataset(new.files[first_h0a]) as dataset:
                if DIM_PFT not in dataset.dimensions:
                    raise Refusal(f"{new.files[first_h0a]} has no {DIM_PFT} dimension")
                npft = len(dataset.dimensions[DIM_PFT])
                missing = [name for name in (F_NPLANT, F_PATCHAREA) + (() if sp else SOIL_FIELDS) if name not in dataset.variables]
        except READ_ERRORS as error:
            raise Refusal(f"cannot read history file {new.files[first_h0a]}: {error}") from error
        if missing:
            raise Refusal(f"the h0a tape lacks {', '.join(missing)}, which the claims need")
        moss, reference_moss = check_logged_parameters(new, reference, npft)

        comparison = Comparison()
        for key in sorted(new.files):
            compare_pair(key, new.files[key], reference.files[key], test, moss, npft, comparison)

        if not any(comparison.moss_plants):
            raise Refusal(f"neither run has a record with moss plants (moss {F_NPLANT} > 0), so the comparison says nothing about the overlay")
        if not all(comparison.moss_plants):
            lacking = "new run" if not comparison.moss_plants[0] else "reference"
            raise Refusal(f"the {lacking} has no record with moss plants (moss {F_NPLANT} > 0), so the comparison says nothing about the overlay")
        return report(new, reference, names["new run"], sp, moss, reference_moss, comparison)
    except Refusal as refusal:
        sys.stdout.flush()
        print(f"REFUSED: {refusal}", file=sys.stderr)
        return EXIT_REFUSED
    except Exception:  # pylint: disable=broad-except
        # A crash must not read as a failed claim (1) or a refusal (2).
        sys.stdout.flush()
        traceback.print_exc()
        print("ERROR: the script failed unexpectedly; this says nothing about the model.", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
