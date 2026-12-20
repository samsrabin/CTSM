#!/usr/bin/env python3
"""Check, record by record on a moss run's daily history tape, what the moss overlay predicts.

Under the overlay, a moss plant's dbh is its mat height in cm, its leaf carbon is linear in
that height, it has no storage, and its crown area is one footprint A at any height. This
script judges the consequences that can be read from a daily history tape. It takes its mode
from lnd_in's use_fates_sp: a FATES-SP run is judged by the SP checks (P1) and (P2), any
other run by the nocomp checks (S), (C), (R), (H1), (H2), and (G). Code references are to
src/fates.

Common to both modes
--------------------
From the parameter file (lnd_in's fates_paramfile, or --paramfile) the script takes the moss
PFT, the one PFT with fates_vascular 0, and its footprint A, fates_allom_d2ca_coefficient_max,
which must equal _min. Both modes need every moss plant's crown area to be A whatever its
height. carea_2pwr (biogeochem/FatesAllometryMod.F90) raises dbh to the exponent
fates_allom_d2bl2 + fates_allom_blca_expnt_diff, so the script requires the moss column to
have fates_allom_lmode 2, fates_allom_d2bl2 1, and fates_allom_blca_expnt_diff -1. FATES's
startup check (FatesCheckParams in main/EDPftvarcon.F90) requires moss leaf mode 2 and
fates_allom_d2bl2 1 but not the crown-area exponent, so this refusal is the only guard on it.

Records are sorted by time. All fields are per m2 of land; "per plant" means a moss total
divided by moss FATES_NPLANT_PF on the same record. FATES dynamics run once a day, at the
day's first time step, and the history is updated right after them, so each daily-mean
record holds that day's post-dynamics values.

Nocomp mode
-----------
Leaf per plant on the overlay at height H (m) is k x H, with
k = fates_allom_d2bl1 / (fates_c2b x fates_allom_d2h1): d2blmax_2pwr gives
blmax = d2bl1 x dbh**d2bl2 / c2b, with d2bl2 1, at canopy trim 1, and d2h_2pwr gives
h = d2h1 x dbh**d2h2, with d2h2 1, below dbh_maxheight. Trim is 1 for every moss cohort:
cold-start cohorts start at 1 (EDInitMod), recruits get 1 from recruit_canopy_trim, and with
fates_trim_limit 1 trim_canopy cannot lower it. Recruits are fates_recruit_height_min (h_min)
tall, so a recruit's leaf is k x h_min.

Judged on every record:
  (S) Storage: moss FATES_STOREC_PF is exactly 0. With no storage cushion, every source of
      moss storage is 0 (bstore_allom gives leaf x cushion; the PARTEH refill and growth
      phases add shares of a storage deficit and storage derivative that are both 0; fusion
      averages zeros). A cohort whose deficit outruns its leaf can end its last day with
      negative storage, but terminate_cohorts culls it on its leaf test before history is
      written.
  (C) Carbon starvation: moss FATES_MORT_CSTARV_CONT_CFLUX_PF is exactly 0 on every record
      (the continuous carbon-starvation rate is 0 for moss). terminate_cohorts
      (biogeochem/EDCohortDynamicsMod.F90) also culls with the carbon-starvation type when
      leaf + sapwood + fine root is below 1e-10 kgC, when storage is below 1e-10 kgC (moss
      is exempt from this one when its storage cushion is 0), or when total biomass is
      negative. FATES_MORTALITY_CSTARV_PF counts all three, so the script tells them apart
      by the carbon the culled plants carried: under 1e-10 kgC per plant for a leaf cull,
      the whole leaf (about 5e-4 kgC for a recruit) for a storage cull. That carbon is not
      on the tape per PFT: update_history_dyn_sitelevel (main/FatesHistoryInterfaceMod.F90)
      adds the termination carbon to FATES_MORTALITY_CFLUX_CANOPY and _USTORY and zeroes it
      before the per-PFT FATES_MORTALITY_CFLUX_PF is filled. Every other term is the same
      on both sides, so
          D = FATES_MORTALITY_CFLUX_CANOPY + FATES_MORTALITY_CFLUX_USTORY
              - sum over PFTs of FATES_MORTALITY_CFLUX_PF   (kg m-2 s-1)
      is the day's termination carbon over all PFTs and termination types. Each cohort's
      share is at least 0 except for one culled for negative total biomass, so D bounds the
      moss carbon-starvation termination carbon from above unless such a cull happens the
      same day (a storage cull offset by an equal or larger overdraft that day would be
      missed). The judged quantity is the carbon per culled moss plant,
          c = max(0, D - 1e-12 x S) x 86400 / (moss FATES_MORTALITY_CSTARV_PF / 365),
      with S the sum of the absolute values of the terms of D; 1e-12 x S covers D being a
      difference of sums taken in different orders and averaged over the day's time steps.
      Both parts are per m2 per day (FATES_MORTALITY_CSTARV_PF is plants m-2 yr-1).
      On every record with moss FATES_MORTALITY_CSTARV_PF > 0: if moss
      FATES_MORTALITY_TERMINATION_PF is not 0, moss terminations of other types add to D,
      so the record is skipped and counted. Otherwise c below 1e-6 kgC passes (1e4 times the
      most a leaf cull carries); c at or above it is undecidable if a non-moss PFT has
      FATES_MORTALITY_CSTARV_PF or FATES_MORTALITY_TERMINATION_PF above 0 that day, since
      its terminations may be in D, and a violation otherwise. Without the storage
      exemption, every moss cohort would be culled on its first day as a non-new cohort,
      carrying about 5e-4 kgC per plant, so a storage cull is caught at its first
      occurrence. A storage cull of plants whose leaf is between 1e-10 and 1e-6 kgC would
      pass, but such a cohort escaped the cull on every earlier day, so its storage was at
      least 1e-10 kgC at those days' history writes, which (S) reports.
  (R) Recruit size: on every record with moss FATES_RECRUITMENT_PF > 0,
      FATES_RECRUITMENT_CFLUX_PF / FATES_RECRUITMENT_PF equals k x h_min to the relative
      tolerance. The numerator sums plant number x total biomass over cohorts still new at
      the history write, the denominator counts the plants recruitment made that day, both
      x 365, and a recruit's only nonzero pool is its leaf. Two things can change the
      ratio before the history write. Fire kills no moss plants (fire mortality is 0 for
      a non-woody PFT), but it burns leaf from the surviving non-woody cohorts, the day's
      recruits included (spawn_patches, after recruitment), which lowers the carbon per
      recruit. And the day's recruits can leave the count only when canopy_structure
      splits or demotes their cohort, which it does only on a day with a demotion or
      promotion carbon flux. So records with FATES_BURNFRAC > 0, and records with moss
      FATES_MORTALITY_TERMINATION_PF > 0 together with FATES_DEMOTION_CARBONFLUX > 0 or
      FATES_PROMOTION_CARBONFLUX > 0, are skipped and counted. A recruit at trim 0.8 would
      give 0.8 of the value, and any non-leaf pool would raise it. On a judged record whose
      previous calendar day has a record with no moss
      plants, every moss plant is that day's recruit, so FATES_MOSS_HEIGHT must also equal
      h_min; the report counts these records.

The single-cohort window. FATES_MOSS_HEIGHT is the crown-area-weighted mean height of moss
cohorts, counting a recruit on the day it is made, and moss NPP and seed are totals over
moss cohorts. So a deficit day and a fall in height can be read off the tape only while
there is one moss cohort. A nocomp cold start has one moss patch with one moss cohort; a
second comes from recruitment, from fire splitting the patch, or from canopy demotion
splitting the cohort, and fusion sets a fused cohort's dbh to its parents' plant-weighted
mean. The window runs from the first record and ends before the first record that has moss
FATES_RECRUITMENT_PF > 0, FATES_BURNFRAC > 0 (site-wide, so a fire that burns only grass
also ends it), moss FATES_CROWNAREA_PF not below moss FATES_NOCOMP_PATCHAREA_PF (a full
layer, where demotion can split the cohort), FATES_MOSS_HEIGHT at or above
fates_allom_d2h1 x fates_allom_dbh_maxheight (above it height stops following dbh), or no
record for its previous calendar day (an unseen day could hold any of these). Within the
window the checks use only records with moss plants, and checks comparing a record with
the previous day use only pairs of consecutive calendar days, both in the window and both
with moss.

The extension day. If the window ends at a record u with moss FATES_RECRUITMENT_PF > 0, u
is also judged by (H1), (H2), and (G), with the height and leaf of the window's cohort (the
mat) backed out of the moss totals, when all of these hold: u's previous calendar day is a
window record with moss; u has FATES_BURNFRAC 0, moss FATES_CROWNAREA_PF below moss
FATES_NOCOMP_PATCHAREA_PF, and FATES_MOSS_HEIGHT and H_mat (below) under the height cap;
(R) judged u and it passed; N - n_rec is at least half the previous day's moss
FATES_NPLANT_PF; and H_mat and the mat's leaf per plant are positive. Here N is moss
FATES_NPLANT_PF on u and n_rec = moss FATES_RECRUITMENT_PF / 365 the day's recruits. On u
the moss cohorts are the mat and one new recruit cohort: recruitment runs after the day's
turnover, allocation, and SeedUpdate, and fuse_cohorts never fuses a new cohort with an old
one. Every moss plant's crown area is A, so FATES_MOSS_HEIGHT on u is the plant-weighted
mean of the mat's height and h_min, and
    H_mat = (N x FATES_MOSS_HEIGHT - n_rec x h_min) / (N - n_rec),
    mat leaf per plant = (moss FATES_LEAFC_PF - n_rec x k x h_min) / (N - n_rec).
Moss FATES_NPP_PF leaves out new cohorts, so its sign on u is the mat's. Seeds per plant
divide by the previous day's plant number, as in (G). The subtraction amplifies rounding by
F_H = N x FATES_MOSS_HEIGHT / ((N - n_rec) x H_mat) in height and by
F_L = moss FATES_LEAFC_PF / ((N - n_rec) x mat leaf per plant) in leaf; on u the relative
tolerance of the fall and rise tests and the absolute term of (G) are multiplied by F_H, and
the relative tolerance of the leaf identity by max(F_H, F_L). No later record can be judged
this way: from the next day the recruits' own NPP, turnover, and seed enter the moss totals.

Deficit days and falls. A deficit day is a record whose moss FATES_NPP_PF is below 0; NPP of
exactly 0, as under snow, is not a deficit. FATES_NPP_PF is the cohort's npp_acc_hold, set
in ed_integrate_state_variables from the same GPP and respiration as the carbon balance
PARTEH's deficit draw tests, so with one cohort the two have the same sign unless NPP is at
the rounding level of GPP and respiration; every (H1) or (H2) violation therefore also
prints moss FATES_NPP_PF and FATES_GPP_PF. A fall is a height below the previous day's x
(1 - tolerance), and a rise one above it x (1 + tolerance). Judged in the window and on the
extension day, where the height is H_mat and leaf per plant is the mat's:
  (H1) Every fall is on a deficit day. Outside the deficit draw nothing in the window lowers
       the cohort's dbh: EvaluateAndCorrectDBH only raises it, growth only raises it, and
       turnover and the refill do not touch it.
  (H2) On every deficit day, leaf per plant is on the identity,
       |leaf per plant - k x H| <= tolerance x k x H, since the draw resets dbh from the leaf
       left after the day's turnover and the draw (dbh_from_bleaf) and nothing grows after
       it; and on every deficit day whose previous calendar day is in the window with moss,
       height falls (by at least the day's turnover share of its height, which is far above
       the tolerance). A deficit day without
       such a previous day (often the run's first record) has its identity judged but not
       its fall, and the report counts these days.
  (G)  On every window pair, and on the extension day, seeds per plant,
       FATES_SEEDS_IN_PF on day t x 86400 / moss FATES_NPLANT_PF on day t-1, equal
       r / (1 - r) x k x max(0, H_t - H_t-1), where r is fates_recruit_seed_alloc +
       fates_recruit_seed_alloc_mature if the previous day's dbh, H_t-1 / fates_allom_d2h1,
       is above fates_recruit_seed_dbh_repro_threshold, and fates_recruit_seed_alloc
       otherwise (as in AllomCGrowthDeriv). On a day that is not a deficit day, the refill
       brings leaf back to its target at the unchanged dbh first, and growth then puts
       (1 - r) of what is left into leaf and height together and r into reproduction, which
       SeedUpdate releases to the seed bank the same day, per plant x the plant number of
       the day before (plant number changes after SeedUpdate). On a deficit day height
       falls, so seeds must be 0. Allowed difference: tolerance x the larger of the two +
       r / (1 - r) x k x 1e-13 x H_t-1; the second term covers rounding in the difference of
       two daily-mean heights and is far below the smallest growth (growth runs only on a
       balance above calloc_abs_error, 1e-9 kgC). Also, on every window record and the
       extension day with seeds above 0, leaf per plant is on the identity as in (H2): a day
       with growth ends with leaf at its target, which shows that the day's turnover loss
       was refilled before growth.

The first growth day ends the window at the next record: growth puts seed into the bank,
part of the bank germinates the next day, and recruitment makes a cohort from any
germinated seed. So (G) judges growth on at most two days per run, the first growth day and,
if its conditions hold, the extension day; on the other window pairs it judges refill-only
and deficit days, whose predicted seed is 0. The report lists the dates on which (G) judged
growth (a rise) and says so when there were none.

For information the nocomp report also gives the smallest and largest leaf per plant /
(k x H) in the window. Values below 1 are expected on days whose balance did not cover the
day's turnover, including every snow-covered day, since moss height has no downward step on
days that are not deficit days.

SP mode
-------
On every record with moss patch area (moss FATES_NOCOMP_PATCHAREA_PF > 0):
  (P1) Plant number: moss FATES_NPLANT_PF x A equals moss FATES_NOCOMP_PATCHAREA_PF to the
       relative tolerance. calculate_SP_properties (biogeochem/EDPhysiologyMod.F90) sets the
       plant number to the patch area / one plant's crown area, which is A at any dbh.
  (P2) Flat SLA: moss FATES_LAI_PF equals 1000 x fates_leaf_slatop x moss FATES_LEAFC_PF to
       the relative tolerance of the larger (both 0 passes). With fates_leaf_slatop equal to
       fates_leaf_slamax, tree_lai's SLA profile is flat in every canopy layer, so LAI is
       leaf per crown area x SLA and leafc_from_treelai inverts it exactly.
Moss dbh is not on the tape, so "moss dbh is the prescribed height in cm" is not judged.

Refusals (exit 2, with the reason)
----------------------------------
  - not exactly one PFT with fates_vascular 0, a moss footprint that is not a single value,
    or a moss crown-area exponent that is not 0 (fates_allom_lmode 2, fates_allom_d2bl2 1,
    fates_allom_blca_expnt_diff -1);
  - history files with no records;
  - two records on one date, a record that is not one day's values, a tape with more than
    one grid cell or a PFT count different from the parameter file's, a missing field, or a
    non-finite or fill value in a field read;
  - no record with moss plants (moss FATES_NPLANT_PF > 0), so that a tape without moss
    cannot pass. In nocomp mode, if a record has moss FATES_MORTALITY_CSTARV_PF > 0, (S) and
    (C) are judged and reported first, and a violation there gives exit 1 instead: the most
    likely defect (C) targets, a storage cull of the cold-start cohort on its first day,
    leaves no record with moss at all.
  - in nocomp mode, inputs where the single-cohort window does not start from one cold-start
    moss cohort: a non-blank finidat or nrevsn, use_fates_inventory_init true, or files whose
    earliest record does not start at 0 days (the tape's time is in days since the run's
    start); land-use change and harvest, which split patches (use_fates_luh true or
    fates_harvest_mode other than 'no_harvest'); use_fates_nocomp false, use_fates_ed_st3 or
    use_fates_tree_damage true, fates_parteh_mode other than 1, fates_regeneration_model
    other than 'default' (under the TRS a PFT with dbh_maxheight above 15 cm, moss
    included, follows the tree reproduction rule), fates_seeddisp_cadence other than 0, or
    a moss fates_recruit_seed_supplement other than 0 (with either, FATES_SEEDS_IN_PF is not
    moss's own production); a moss column without fates_allom_hmode 3 and fates_allom_d2h2
    1, fates_phen_leaf_habit 1, fates_trim_limit 1, and fates_alloc_store_priority_frac 0;
    r >= 1; k (fates_allom_d2bl1 / (fates_c2b x fates_allom_d2h1)) not finite and positive;
    or a single-precision tape, since (G) differences consecutive heights.
  - in SP mode, a moss fates_leaf_slatop different from fates_leaf_slamax;
  - inputs that cannot be read or parsed.
A missing finidat or nrevsn counts as blank, and a missing use_fates_inventory_init as false.

Tolerance: 1e-9 relative by default on a double-precision tape, far above the rounding of
the few operations behind each value; 1e-5 if a field read is single precision (SP mode
only).

Exit status: 0 if no violation; 1 if at least one violation; 2 if the inputs were refused;
3 if the script failed unexpectedly (the traceback is printed), which says nothing about the
model; 4 if there is no violation but at least one (C) record was undecidable, so that it
cannot read as a pass. A violation takes precedence over an undecidable record.

Run with the ctsm_pylib Python (needs numpy, xarray, netCDF4, and cftime).
"""
import argparse
import datetime
import json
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

# FATES's days_per_year and sec_per_day (src/fates/main/FatesConstantsMod.F90).
DAYS_PER_YEAR = 365.0
SEC_PER_DAY = 86400.0

# Carbon per culled moss plant (kgC) at or above which a carbon-starvation cull is not a
# leaf cull. A leaf cull carries under 1e-10 kgC per plant; a storage cull, the whole leaf.
CSTARV_CARBON_THRESHOLD = 1e-6

# Allowance for rounding in D, relative to the sum of the absolute values of its terms.
CFLUX_ROUNDING = 1e-12

# Allowance for rounding in the difference of two daily-mean heights, relative to height.
HEIGHT_DIFFERENCE_ROUNDING = 1e-13

# Days subtracted from a time before taking its date, so that a time exactly at midnight
# (the end of an averaging interval, or an instantaneous record written then) is dated by
# the day that just ended. Small enough not to cross back over any other day boundary.
DAY_EDGE_SLACK = 1e-6

ONE_DAY = datetime.timedelta(days=1)

EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_REFUSED = 2
EXIT_ERROR = 3
EXIT_UNDECIDABLE = 4

F_NPLANT = "FATES_NPLANT_PF"
F_LEAFC = "FATES_LEAFC_PF"
F_CROWNAREA = "FATES_CROWNAREA_PF"
F_PATCHAREA = "FATES_NOCOMP_PATCHAREA_PF"
F_NPP = "FATES_NPP_PF"
F_GPP = "FATES_GPP_PF"
F_SEEDS = "FATES_SEEDS_IN_PF"
F_STOREC = "FATES_STOREC_PF"
F_CSTARV = "FATES_MORTALITY_CSTARV_PF"
F_CSTARV_CONT = "FATES_MORT_CSTARV_CONT_CFLUX_PF"
F_MORT_CFLUX = "FATES_MORTALITY_CFLUX_PF"
F_TERM = "FATES_MORTALITY_TERMINATION_PF"
F_RECRUIT = "FATES_RECRUITMENT_PF"
F_RECRUIT_CFLUX = "FATES_RECRUITMENT_CFLUX_PF"
F_LAI = "FATES_LAI_PF"
F_HEIGHT = "FATES_MOSS_HEIGHT"
F_CFLUX_CANOPY = "FATES_MORTALITY_CFLUX_CANOPY"
F_CFLUX_USTORY = "FATES_MORTALITY_CFLUX_USTORY"
F_DEMOTION = "FATES_DEMOTION_CARBONFLUX"
F_PROMOTION = "FATES_PROMOTION_CARBONFLUX"
F_BURNFRAC = "FATES_BURNFRAC"

NOCOMP_PFT_FIELDS = (
    F_NPLANT,
    F_LEAFC,
    F_CROWNAREA,
    F_PATCHAREA,
    F_NPP,
    F_GPP,
    F_SEEDS,
    F_STOREC,
    F_CSTARV,
    F_CSTARV_CONT,
    F_MORT_CFLUX,
    F_TERM,
    F_RECRUIT,
    F_RECRUIT_CFLUX,
)
NOCOMP_SITE_FIELDS = (F_HEIGHT, F_CFLUX_CANOPY, F_CFLUX_USTORY, F_DEMOTION, F_PROMOTION, F_BURNFRAC)
SP_PFT_FIELDS = (F_NPLANT, F_PATCHAREA, F_LAI, F_LEAFC)
SP_SITE_FIELDS = ()

# What reading or parsing a malformed or unreadable input raises, from open(), json,
# netCDF4, and xarray. These become refusals naming the file; anything else is unexpected.
READ_ERRORS = (OSError, ValueError, RuntimeError, UnicodeDecodeError)

DIM_PFT = "fates_levpft"

# Moss parameters each mode requires to have exactly these values.
REQUIRED_ALLOMETRY = {
    "fates_allom_lmode": 2,
    "fates_allom_d2bl2": 1.0,
    "fates_allom_blca_expnt_diff": -1.0,
}
REQUIRED_NOCOMP = {
    "fates_recruit_seed_supplement": 0.0,
    "fates_allom_hmode": 3,
    "fates_allom_d2h2": 1.0,
    "fates_phen_leaf_habit": 1,
    "fates_trim_limit": 1.0,
    "fates_alloc_store_priority_frac": 0.0,
}
NOCOMP_VALUES = (
    "fates_allom_d2bl1",
    "fates_c2b",
    "fates_allom_d2h1",
    "fates_allom_dbh_maxheight",
    "fates_recruit_height_min",
    "fates_recruit_seed_alloc",
    "fates_recruit_seed_alloc_mature",
    "fates_recruit_seed_dbh_repro_threshold",
)
SP_VALUES = ("fates_leaf_slatop", "fates_leaf_slamax")


class Refusal(Exception):
    """The inputs are outside what the checks cover, or cannot be read."""


@dataclass
class MossParams:
    """What the checks need from the FATES parameter file."""

    path: str
    pft: int  # 1-based
    npft: int
    footprint: float  # A, m2 crown per plant
    values: dict  # parameter name -> moss value

    @property
    def index(self):
        return self.pft - 1

    @property
    def k(self):
        """Leaf carbon per plant per m of height on the overlay, kgC m-1."""
        v = self.values
        # numpy division, so that a zero denominator gives a non-finite k, which is refused,
        # rather than an exception.
        with np.errstate(divide="ignore", invalid="ignore"):
            return float(np.float64(v["fates_allom_d2bl1"]) / (np.float64(v["fates_c2b"]) * np.float64(v["fates_allom_d2h1"])))

    @property
    def h_min(self):
        """Recruit height, m."""
        return self.values["fates_recruit_height_min"]

    @property
    def h_cap(self):
        """Height above which height stops following dbh, m."""
        return self.values["fates_allom_d2h1"] * self.values["fates_allom_dbh_maxheight"]

    def seed_fraction(self, height):
        """r for a plant of this height (m), as in AllomCGrowthDeriv."""
        v = self.values
        if height / v["fates_allom_d2h1"] > v["fates_recruit_seed_dbh_repro_threshold"]:
            return v["fates_recruit_seed_alloc"] + v["fates_recruit_seed_alloc_mature"]
        return v["fates_recruit_seed_alloc"]


@dataclass
class Tape:
    """The records of every history file given, sorted by day, at the tape's one grid cell."""

    days: list  # cftime datetime at 00:00 of each record's day
    labels: list
    paths: list
    lower: list  # time_bounds lower bound of each record, days, or None
    pft: dict  # name -> array (records, PFTs)
    site: dict  # name -> array (records,)
    single: bool
    moss_index: int  # 0-based

    def __len__(self):
        return len(self.days)

    def moss(self, name):
        return self.pft[name][:, self.moss_index]

    def others(self, name):
        return np.delete(self.pft[name], self.moss_index, axis=1)

    def previous_day(self, i):
        """Index of the record for the calendar day before record i, or None."""
        if i == 0 or self.days[i] - self.days[i - 1] != ONE_DAY:
            return None
        return i - 1


@dataclass
class Violation:
    label: str
    detail: str


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description=(
            "Check, record by record on a moss run's daily history tape, what the moss overlay predicts. A FATES-SP "
            "run (use_fates_sp in lnd_in) is checked for moss plant number = patch area / footprint and a flat SLA; "
            "any other run for zero moss storage, no moss storage culls, recruits of the recruit height, height falling only "
            "on deficit days, leaf on the height identity after a deficit draw, and r / (1 - r) of growth to seed."
        ),
        epilog=(
            "Exit status: 0 if no violation; 1 otherwise; 2 if the inputs were refused, with the reason (for example "
            "not exactly one non-vascular PFT, a moss crown-area exponent that is not 0, records that are not one per "
            "day, a missing or non-finite field, no record with moss plants, or a nocomp run that does not start "
            "from one cold-start moss cohort); 3 if the script failed unexpectedly, which says nothing about the "
            "model; 4 if there is no violation but some carbon-starvation record could not be judged. See the "
            "module docstring for the reasoning."
        ),
    )
    parser.add_argument(
        "lnd_in",
        help=(
            "the run's lnd_in (in the case's run directory or CaseDocs). The mode comes from use_fates_sp; the "
            "nocomp mode also reads the start and configuration settings it refuses on; fates_paramfile is read "
            "unless --paramfile is given"
        ),
    )
    parser.add_argument(
        "history_files",
        nargs="+",
        metavar="HISTORY_FILE",
        help="daily history files; with the FatesNvp testmod, the *.clm2.h0a.*.nc files, all of them from the run's start",
    )
    parser.add_argument(
        "--paramfile",
        help="FATES parameter file (JSON or netCDF) to use instead of lnd_in's fates_paramfile",
    )
    parser.add_argument(
        "--tolerance",
        type=float,
        help=(
            f"relative tolerance of every comparison (default {TOLERANCE_DOUBLE:g} on a double-precision tape, "
            f"{TOLERANCE_SINGLE:g} if any field read is single precision, which only the SP mode accepts)"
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


def fortran_integer(name, raw):
    try:
        return int(raw.strip())
    except ValueError as error:
        raise Refusal(f"cannot read {name} = {raw} in lnd_in as an integer") from error


def fortran_string(raw):
    return raw.strip().strip("'\"").strip()


def required(entries, path, name):
    if name not in entries:
        raise Refusal(f"{path} has no {name} in &clm_inparm")
    return entries[name]


def refuse_nocomp_settings(clm_inparm, path):
    """Refuse a nocomp run whose single-cohort window would not start from one cold-start moss cohort."""
    start = "the single-cohort window assumes the run begins as a cold start with one moss cohort"
    for name in ("finidat", "nrevsn"):
        # build-namelist writes only one of the two, and nrevsn only for a branch run.
        value = fortran_string(clm_inparm.get(name, "''"))
        if value:
            raise Refusal(f"{name} = '{value}' in lnd_in is not blank; {start}")
    if fortran_logical("use_fates_inventory_init", clm_inparm.get("use_fates_inventory_init", ".false.")):
        raise Refusal(f"use_fates_inventory_init is true in lnd_in; {start}")

    if not fortran_logical("use_fates_nocomp", required(clm_inparm, path, "use_fates_nocomp")):
        raise Refusal("use_fates_nocomp is false in lnd_in; the nocomp checks need one PFT per patch")
    if fortran_logical("use_fates_luh", required(clm_inparm, path, "use_fates_luh")):
        raise Refusal(
            "use_fates_luh is true in lnd_in; land-use change splits patches, which can give a second moss cohort "
            "the single-cohort window does not see"
        )
    harvest = fortran_string(required(clm_inparm, path, "fates_harvest_mode"))
    if harvest != "no_harvest":
        raise Refusal(
            f"fates_harvest_mode is '{harvest}' in lnd_in, not 'no_harvest'; harvest splits patches, which can give "
            "a second moss cohort the single-cohort window does not see"
        )
    if fortran_logical("use_fates_ed_st3", required(clm_inparm, path, "use_fates_ed_st3")):
        raise Refusal("use_fates_ed_st3 is true in lnd_in; an ST3 run has no growth, recruitment, or mortality to check")
    if fortran_logical("use_fates_tree_damage", required(clm_inparm, path, "use_fates_tree_damage")):
        raise Refusal("use_fates_tree_damage is true in lnd_in; damage changes the allometry the checks rely on")
    parteh = fortran_integer("fates_parteh_mode", required(clm_inparm, path, "fates_parteh_mode"))
    if parteh != 1:
        raise Refusal(f"fates_parteh_mode is {parteh} in lnd_in, not 1 (carbon only); moss allocation is carbon only")
    regeneration = fortran_string(required(clm_inparm, path, "fates_regeneration_model"))
    if regeneration != "default":
        raise Refusal(
            f"fates_regeneration_model is '{regeneration}' in lnd_in, not 'default'; under the TRS, a PFT whose "
            "fates_allom_dbh_maxheight is above 15 cm, moss included, follows the tree reproduction rule"
        )
    cadence = fortran_integer("fates_seeddisp_cadence", required(clm_inparm, path, "fates_seeddisp_cadence"))
    if cadence != 0:
        raise Refusal(
            f"fates_seeddisp_cadence is {cadence} in lnd_in, not 0; seed dispersal sends part of moss seed off-site, "
            f"so {F_SEEDS} is not moss's own production"
        )


def read_lnd_in(path, paramfile_override):
    """Return whether the run is FATES-SP and the parameter file to use; refuse nocomp runs the checks do not cover."""
    if not os.path.isfile(path):
        raise Refusal(f"lnd_in not found: {path}")
    try:
        clm_inparm = read_namelist_group(path, "clm_inparm")
    except READ_ERRORS as error:
        raise Refusal(f"cannot read lnd_in {path}: {error}") from error

    sp = fortran_logical("use_fates_sp", required(clm_inparm, path, "use_fates_sp"))
    if not sp:
        refuse_nocomp_settings(clm_inparm, path)

    if paramfile_override:
        return sp, paramfile_override
    paramfile = fortran_string(required(clm_inparm, path, "fates_paramfile"))
    return sp, os.path.join(os.path.dirname(os.path.abspath(path)), paramfile)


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


def moss_value(path, name, index, npft):
    """The moss PFT's value of a per-PFT parameter."""
    values = read_parameter(path, name)
    if values.size != npft:
        raise Refusal(f"{path}: {name} has {values.size} values, not one per PFT ({npft})")
    return float(values[index])


def read_moss_params(path, sp):
    if not os.path.isfile(path):
        raise Refusal(f"FATES parameter file not found: {path}")

    vascular = read_parameter(path, "fates_vascular")
    nonvascular = [i + 1 for i, flag in enumerate(vascular) if int(flag) == 0]
    if len(nonvascular) != 1:
        raise Refusal(f"{path} has non-vascular PFTs {nonvascular}; the checks need exactly one")
    pft = nonvascular[0]
    i = pft - 1
    npft = len(vascular)

    footprint_min = moss_value(path, "fates_allom_d2ca_coefficient_min", i, npft)
    footprint_max = moss_value(path, "fates_allom_d2ca_coefficient_max", i, npft)
    if footprint_min != footprint_max:
        raise Refusal(
            f"moss PFT {pft} has fates_allom_d2ca_coefficient_min {footprint_min} and _max {footprint_max}; every "
            "moss plant's crown area is one footprint only when they are equal"
        )

    for name, wanted in REQUIRED_ALLOMETRY.items():
        value = moss_value(path, name, i, npft)
        if value != wanted:
            raise Refusal(
                f"moss PFT {pft} has {name} {value:g}, not {wanted:g}; the checks need fates_allom_lmode 2, "
                "fates_allom_d2bl2 1, and fates_allom_blca_expnt_diff -1, so that the crown-area exponent "
                "d2bl2 + blca_expnt_diff is 0 and every moss plant's crown area is the footprint at any height"
            )

    values = {}
    if sp:
        for name in SP_VALUES:
            values[name] = moss_value(path, name, i, npft)
        if values["fates_leaf_slatop"] != values["fates_leaf_slamax"]:
            raise Refusal(
                f"moss PFT {pft} has fates_leaf_slatop {values['fates_leaf_slatop']:g} and fates_leaf_slamax "
                f"{values['fates_leaf_slamax']:g}; the flat-SLA check needs them equal"
            )
    else:
        for name, wanted in REQUIRED_NOCOMP.items():
            value = moss_value(path, name, i, npft)
            if value != wanted:
                raise Refusal(
                    f"moss PFT {pft} has {name} {value:g}, not {wanted:g}; the nocomp checks need "
                    + ", ".join(f"{n} {w:g}" for n, w in REQUIRED_NOCOMP.items())
                    + " (moss's own seed only, height linear in dbh, evergreen, untrimmed, no storage priority)"
                )
        for name in NOCOMP_VALUES:
            values[name] = moss_value(path, name, i, npft)
        r_mature = values["fates_recruit_seed_alloc"] + values["fates_recruit_seed_alloc_mature"]
        for r in (values["fates_recruit_seed_alloc"], r_mature):
            if not r < 1:
                raise Refusal(f"moss PFT {pft} has a seed allocation fraction r = {r:g}; the growth check needs r < 1")

    moss = MossParams(path=path, pft=pft, npft=npft, footprint=footprint_max, values=values)
    if not sp and not (np.isfinite(moss.k) and moss.k > 0):
        raise Refusal(
            f"moss PFT {pft}: k, the leaf per plant per m of height, fates_allom_d2bl1 / (fates_c2b x fates_allom_d2h1) "
            f"= {moss.k:g}, is not finite and positive"
        )
    return moss


# --- history files -------------------------------------------------------------------------


def require_fields(dataset, path, fields):
    missing = [name for name in fields + ("time",) if name not in dataset]
    if missing:
        raise Refusal(f"{path} lacks {', '.join(missing)}; this mode reads {', '.join(fields)}")


def is_instantaneous(variable):
    return variable.attrs.get("cell_methods", "").strip() == "time: instantaneous"


def is_single_precision(variable):
    return np.dtype(variable.encoding.get("dtype", variable.dtype)) == np.float32


def record_times(dataset, path, fields):
    """Each record's day (a cftime datetime at 00:00) and time_bounds lower bound (or None).

    Refuses a record that is not one day's values. A mean must cover an interval that lies
    within one day; that day is its date. An instantaneous record is dated by the day its
    time step ends in, so a value written at midnight belongs to the day that just ended.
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

    bounds = None
    if "time_bounds" in dataset:
        bounds = np.asarray(dataset["time_bounds"].values, dtype=float).reshape(dataset.sizes["time"], 2)

    if all(is_instantaneous(dataset[name]) for name in fields):
        days = [day_of(t - DAY_EDGE_SLACK) for t in np.asarray(time.values, dtype=float)]
        lowers = [None] * len(days) if bounds is None else [float(lower) for lower, _ in bounds]
        return days, lowers

    if bounds is None:
        raise Refusal(f"{path} has time-mean fields but no time_bounds, so whether each record is one day cannot be told")
    days = []
    for lower, upper in bounds:
        start = day_of(lower)
        end = day_of(upper - DAY_EDGE_SLACK)
        if start != end:
            raise Refusal(
                f"{path} has a record averaged from {moment(lower)} to {moment(upper)}, which is not a single day; "
                "the checks need one day's values per record"
            )
        days.append(start)
    return days, [float(lower) for lower, _ in bounds]


def open_history(path):
    try:
        return xr.open_dataset(path, decode_times=False)
    except READ_ERRORS as error:
        raise Refusal(f"cannot open history file {path}: {error}") from error


def field_values(dataset, name, path, per_pft):
    """A field at the tape's one grid cell: (records, PFTs) if per_pft, else (records,)."""
    variable = dataset[name]
    if "time" not in variable.dims:
        raise Refusal(f"{path}: {name} has no time dimension")
    if per_pft != (DIM_PFT in variable.dims):
        raise Refusal(f"{path}: {name} {'lacks' if per_pft else 'has'} a {DIM_PFT} dimension")
    cells = int(np.prod([dataset.sizes[dim] for dim in variable.dims if dim not in ("time", DIM_PFT)]))
    if cells != 1:
        raise Refusal(f"{path}: {name} has {cells} grid cells; the checks read a single-site run")
    ntime = dataset.sizes["time"]
    if per_pft:
        ordered = variable.transpose("time", DIM_PFT, ...)
        return np.asarray(ordered.values, dtype=float).reshape(ntime, dataset.sizes[DIM_PFT])
    return np.asarray(variable.values, dtype=float).reshape(ntime)


def read_file(path, moss, pft_fields, site_fields):
    with open_history(path) as dataset:
        fields = pft_fields + site_fields
        require_fields(dataset, path, fields)
        if dataset.sizes.get(DIM_PFT) != moss.npft:
            raise Refusal(f"{path} has {dataset.sizes.get(DIM_PFT)} PFTs but {moss.path} has {moss.npft}; is it the run's parameter file?")
        days, lowers = record_times(dataset, path, fields)
        pft = {name: field_values(dataset, name, path, True) for name in pft_fields}
        site = {name: field_values(dataset, name, path, False) for name in site_fields}
        single = any(is_single_precision(dataset[name]) for name in fields)
        return days, lowers, pft, site, single


def read_tape(history_files, moss, pft_fields, site_fields):
    """Every record of every file, sorted by day, refusing duplicate days and non-finite values."""
    rows = []
    single = False
    for path in history_files:
        try:
            days, lowers, pft, site, file_single = read_file(path, moss, pft_fields, site_fields)
        except (OSError, RuntimeError) as error:
            # netCDF4 raises these when a damaged file's data are read, after opening.
            raise Refusal(f"cannot read history file {path}: {error}") from error
        single |= file_single
        for t, day in enumerate(days):
            rows.append((day, lowers[t], path, {n: pft[n][t] for n in pft_fields}, {n: site[n][t] for n in site_fields}))
    rows.sort(key=lambda row: row[0])
    if not rows:
        raise Refusal("the history files given have no records")

    labels = [row[0].strftime("%Y-%m-%d") for row in rows]
    for i in range(1, len(rows)):
        if rows[i][0] == rows[i - 1][0]:
            raise Refusal(f"{rows[i - 1][2]} and {rows[i][2]} both have a record for {labels[i]}; the checks need one record per day")

    tape = Tape(
        days=[row[0] for row in rows],
        labels=labels,
        paths=[row[2] for row in rows],
        lower=[row[1] for row in rows],
        pft={n: np.array([row[3][n] for row in rows]).reshape(len(rows), moss.npft) for n in pft_fields},
        site={n: np.array([row[4][n] for row in rows]).reshape(len(rows)) for n in site_fields},
        single=single,
        moss_index=moss.index,
    )

    # A non-finite value (xarray reads the history fill value as NaN) would pass or skip a
    # comparison silently.
    for name, values in list(tape.pft.items()) + list(tape.site.items()):
        bad = ~np.isfinite(values)
        if bad.any():
            where = np.argwhere(bad)[0]
            i = int(where[0])
            column = f" for PFT {int(where[1]) + 1}" if values.ndim == 2 else ""
            raise Refusal(f"{tape.paths[i]}, {tape.labels[i]}: non-finite or fill value of {name}{column}")
    return tape


# --- nocomp checks -------------------------------------------------------------------------


@dataclass
class StorageResult:
    largest: tuple  # (|value|, label)
    violations: list


def check_storage(tape):
    """(S)."""
    store = tape.moss(F_STOREC)
    i = int(np.argmax(np.abs(store)))
    violations = [Violation(tape.labels[j], f"moss {F_STOREC} {store[j]:.6e} kgC m-2") for j in range(len(tape)) if store[j] != 0]
    return StorageResult(largest=(abs(store[i]), tape.labels[i]), violations=violations)


@dataclass
class CullRecord:
    label: str
    culled: float  # moss plants culled per m2 that day
    d: float  # D, kg m-2 s-1 (not judged on a skipped record)
    c: float  # kgC per culled moss plant (not judged on a skipped record)
    outcome: str  # "pass", "violation", "undecidable", or "skipped"


@dataclass
class CstarvResult:
    continuous: list  # Violations of the continuous flux
    records: list  # CullRecords, one per record with moss carbon-starvation mortality

    def with_outcome(self, outcome):
        return [r for r in self.records if r.outcome == outcome]

    @property
    def failed(self):
        return bool(self.continuous or self.with_outcome("violation"))


def check_cstarv(tape):
    """(C)."""
    continuous = tape.moss(F_CSTARV_CONT)
    result = CstarvResult(
        continuous=[
            Violation(tape.labels[i], f"moss {F_CSTARV_CONT} {continuous[i]:.6e} kg m-2 s-1")
            for i in range(len(tape))
            if continuous[i] != 0
        ],
        records=[],
    )
    cstarv = tape.moss(F_CSTARV)
    term = tape.moss(F_TERM)
    other_cstarv = tape.others(F_CSTARV)
    other_term = tape.others(F_TERM)
    canopy = tape.site[F_CFLUX_CANOPY]
    ustory = tape.site[F_CFLUX_USTORY]
    by_pft = tape.pft[F_MORT_CFLUX]
    for i in range(len(tape)):
        if not cstarv[i] > 0:
            continue
        culled = cstarv[i] / DAYS_PER_YEAR
        d = canopy[i] + ustory[i] - np.sum(by_pft[i])
        s = abs(canopy[i]) + abs(ustory[i]) + np.sum(np.abs(by_pft[i]))
        c = max(0.0, d - CFLUX_ROUNDING * s) * SEC_PER_DAY / culled
        if term[i] != 0:
            result.records.append(CullRecord(tape.labels[i], culled, d, c, "skipped"))
            continue
        if c < CSTARV_CARBON_THRESHOLD:
            outcome = "pass"
        elif np.any(other_cstarv[i] > 0) or np.any(other_term[i] > 0):
            outcome = "undecidable"
        else:
            outcome = "violation"
        result.records.append(CullRecord(tape.labels[i], culled, d, c, outcome))
    return result


@dataclass
class RecruitResult:
    status: dict  # record index -> "pass", "violation", or "skipped"
    skipped_fire: list  # labels
    skipped_canopy: list  # labels
    height_checked: int  # judged records whose previous day had no moss plants
    violations: list

    @property
    def judged(self):
        return sum(1 for s in self.status.values() if s != "skipped")


def check_recruitment(tape, moss, tolerance, has_moss):
    """(R)."""
    result = RecruitResult({}, [], [], 0, [])
    recruits = tape.moss(F_RECRUIT)
    carbon = tape.moss(F_RECRUIT_CFLUX)
    term = tape.moss(F_TERM)
    height = tape.site[F_HEIGHT]
    expected = moss.k * moss.h_min
    for i in range(len(tape)):
        if not recruits[i] > 0:
            continue
        label = tape.labels[i]
        if tape.site[F_BURNFRAC][i] > 0:
            result.status[i] = "skipped"
            result.skipped_fire.append(label)
            continue
        if term[i] > 0 and (tape.site[F_DEMOTION][i] > 0 or tape.site[F_PROMOTION][i] > 0):
            result.status[i] = "skipped"
            result.skipped_canopy.append(label)
            continue
        status = "pass"
        per_recruit = carbon[i] / recruits[i]
        if not abs(per_recruit - expected) <= tolerance * expected:
            status = "violation"
            result.violations.append(
                Violation(
                    label,
                    f"carbon per recruit {F_RECRUIT_CFLUX} / {F_RECRUIT} = {per_recruit:.9e} kgC, expected k x h_min = "
                    f"{expected:.9e} (relative deviation {abs(per_recruit - expected) / expected:.3e})",
                )
            )
        previous = tape.previous_day(i)
        if previous is not None and not has_moss[previous]:
            result.height_checked += 1
            if not abs(height[i] - moss.h_min) <= tolerance * moss.h_min:
                status = "violation"
                result.violations.append(
                    Violation(
                        label,
                        f"every moss plant is a recruit (no moss plants on {tape.labels[previous]}), but {F_HEIGHT} is "
                        f"{height[i]:.9e} m, not h_min = {moss.h_min:.9e} m",
                    )
                )
        result.status[i] = status
    return result


@dataclass
class Window:
    end: int  # index of the first record outside the window (len(tape) if none)
    reasons: list  # why record `end` ends the window


def find_window(tape, moss):
    recruits = tape.moss(F_RECRUIT)
    crown = tape.moss(F_CROWNAREA)
    patch = tape.moss(F_PATCHAREA)
    height = tape.site[F_HEIGHT]
    burn = tape.site[F_BURNFRAC]
    for i in range(len(tape)):
        reasons = []
        if i > 0 and tape.previous_day(i) is None:
            reasons.append("no record for its previous calendar day")
        if recruits[i] > 0:
            reasons.append(f"moss {F_RECRUIT} {recruits[i]:.6g} > 0")
        if burn[i] > 0:
            reasons.append(f"{F_BURNFRAC} {burn[i]:.6g} > 0")
        if not crown[i] < patch[i]:
            reasons.append(f"moss {F_CROWNAREA} {crown[i]:.12g} not below moss {F_PATCHAREA} {patch[i]:.12g}")
        if height[i] >= moss.h_cap:
            reasons.append(f"{F_HEIGHT} {height[i]:.9g} m at or above the height cap {moss.h_cap:.9g} m")
        if reasons:
            return Window(i, reasons)
    return Window(len(tape), [])


@dataclass
class DayView:
    """A judged day: a window record with moss, or the extension day with the mat backed out."""

    i: int
    label: str
    height: float  # m
    leaf_per_plant: float  # kgC
    previous: int  # index of the previous calendar day if it is in the window with moss, else None
    f_h: float = 1.0  # rounding amplification in height
    f_identity: float = 1.0  # rounding amplification in the leaf identity
    extension: bool = False


@dataclass
class Extension:
    index: int  # u, or None if no record ends the window by moss recruitment
    view: DayView  # None unless u is judged
    failed: list  # conditions that failed, or why there is no u


def extension_day(tape, moss, window, recruitment, has_moss):
    if window.end == len(tape):
        return Extension(None, None, ["the window runs to the last record, so no record ends it by moss recruitment"])
    u = window.end
    n_rec = tape.moss(F_RECRUIT)[u] / DAYS_PER_YEAR
    if not n_rec > 0:
        return Extension(None, None, [f"the window ended on {tape.labels[u]} by {'; '.join(window.reasons)}, not by moss recruitment"])

    failed = []
    previous = tape.previous_day(u)
    if previous is None or not has_moss[previous]:
        failed.append("its previous calendar day is not a window record with moss plants")
    if tape.site[F_BURNFRAC][u] != 0:
        failed.append(f"{F_BURNFRAC} is {tape.site[F_BURNFRAC][u]:.6g}, not 0")
    if not tape.moss(F_CROWNAREA)[u] < tape.moss(F_PATCHAREA)[u]:
        failed.append(f"moss {F_CROWNAREA} is not below moss {F_PATCHAREA}")
    height = tape.site[F_HEIGHT][u]
    if not height < moss.h_cap:
        failed.append(f"{F_HEIGHT} {height:.9g} m is not under the height cap {moss.h_cap:.9g} m")

    n = tape.moss(F_NPLANT)[u]
    leaf = tape.moss(F_LEAFC)[u]
    mat_n = n - n_rec
    h_mat = leaf_mat = None
    if not mat_n > 0:
        failed.append(f"N - n_rec = {mat_n:.6e} m-2 is not positive")
    else:
        h_mat = (n * height - n_rec * moss.h_min) / mat_n
        leaf_mat = (leaf - n_rec * moss.k * moss.h_min) / mat_n
        if not h_mat < moss.h_cap:
            failed.append(f"H_mat {h_mat:.9g} m is not under the height cap {moss.h_cap:.9g} m")
        if not (h_mat > 0 and leaf_mat > 0):
            failed.append(f"the mat's backed-out height ({h_mat:.6e} m) or leaf per plant ({leaf_mat:.6e} kgC) is not positive")
    if recruitment.status.get(u) != "pass":
        failed.append(f"(R) {'did not judge' if recruitment.status.get(u) == 'skipped' else 'failed on'} it")
    if previous is not None and has_moss[previous]:
        n_previous = tape.moss(F_NPLANT)[previous]
        if not mat_n >= 0.5 * n_previous:
            failed.append(f"N - n_rec = {mat_n:.6e} m-2 is less than half the previous day's moss {F_NPLANT} {n_previous:.6e}")
    if failed:
        return Extension(u, None, failed)

    f_h = n * height / (mat_n * h_mat)
    f_l = leaf / (mat_n * leaf_mat)
    view = DayView(
        i=u,
        label=tape.labels[u],
        height=h_mat,
        leaf_per_plant=leaf_mat,
        previous=previous,
        f_h=f_h,
        f_identity=max(f_h, f_l),
        extension=True,
    )
    return Extension(u, view, [])


def window_views(tape, window, has_moss):
    nplant = tape.moss(F_NPLANT)
    leaf = tape.moss(F_LEAFC)
    height = tape.site[F_HEIGHT]
    views = []
    for i in range(window.end):
        if not has_moss[i]:
            continue
        previous = tape.previous_day(i)
        if previous is not None and not has_moss[previous]:
            previous = None
        views.append(DayView(i=i, label=tape.labels[i], height=height[i], leaf_per_plant=leaf[i] / nplant[i], previous=previous))
    return views


@dataclass
class GrowthResult:
    deficit_days: int = 0
    falls: int = 0
    rises: list = field(default_factory=list)  # labels of days (G) judged growth on
    fall_unjudged: list = field(default_factory=list)  # labels of deficit days without a previous day
    pairs: int = 0
    h1: list = field(default_factory=list)
    h2_fall: list = field(default_factory=list)
    h2_identity: list = field(default_factory=list)
    g_seeds: list = field(default_factory=list)
    g_identity: list = field(default_factory=list)

    @property
    def violations(self):
        return self.h1 + self.h2_fall + self.h2_identity + self.g_seeds + self.g_identity


def judge_days(tape, moss, tolerance, views):
    """(H1), (H2), and (G) on the given days; counts are over these days."""
    result = GrowthResult()
    npp = tape.moss(F_NPP)
    gpp = tape.moss(F_GPP)
    seeds = tape.moss(F_SEEDS)
    nplant = tape.moss(F_NPLANT)
    height = tape.site[F_HEIGHT]
    k = moss.k

    def flux_note(v):
        return f"; moss {F_NPP} {npp[v.i]:.6e}, {F_GPP} {gpp[v.i]:.6e} kg m-2 s-1"

    def identity(v, collection, why):
        expected = k * v.height
        allowed = tolerance * v.f_identity * k * v.height
        if not abs(v.leaf_per_plant - expected) <= allowed:
            collection.append(
                Violation(
                    v.label,
                    f"{why}: leaf per plant {v.leaf_per_plant:.9e} kgC, k x H = {expected:.9e} "
                    f"(H {v.height:.9e} m{', the mat' if v.extension else ''}), deviation "
                    f"{abs(v.leaf_per_plant - expected):.3e} > allowed {allowed:.3e}" + flux_note(v),
                )
            )

    for v in views:
        deficit = npp[v.i] < 0
        result.deficit_days += deficit
        if v.previous is not None:
            result.pairs += 1
            h_previous = height[v.previous]
            fall = v.height < h_previous * (1 - tolerance * v.f_h)
            rise = v.height > h_previous * (1 + tolerance * v.f_h)
            result.falls += fall
            change = f"height {v.height:.9e} m{' (the mat)' if v.extension else ''}, previous day {h_previous:.9e} m"
            if fall and not deficit:
                result.h1.append(Violation(v.label, f"height fell on a day that is not a deficit day: {change}" + flux_note(v)))
            if deficit and not fall:
                result.h2_fall.append(Violation(v.label, f"height did not fall on a deficit day: {change}" + flux_note(v)))

            r = moss.seed_fraction(h_previous)
            per_plant = seeds[v.i] * SEC_PER_DAY / nplant[v.previous]
            predicted = r / (1 - r) * k * max(0.0, v.height - h_previous)
            allowed = tolerance * max(abs(per_plant), abs(predicted)) + r / (1 - r) * k * HEIGHT_DIFFERENCE_ROUNDING * h_previous * v.f_h
            if rise:
                result.rises.append(v.label)
            if not abs(per_plant - predicted) <= allowed:
                result.g_seeds.append(
                    Violation(
                        v.label,
                        f"seeds per plant {per_plant:.9e} kgC, predicted r / (1 - r) x k x max(0, dH) = {predicted:.9e} "
                        f"(r {r:g}; {change}), difference {abs(per_plant - predicted):.3e} > allowed {allowed:.3e}",
                    )
                )
        elif deficit:
            result.fall_unjudged.append(v.label)
        if deficit:
            identity(v, result.h2_identity, "deficit day not on the identity")
        if seeds[v.i] > 0:
            identity(v, result.g_identity, f"day with seed ({F_SEEDS} {seeds[v.i]:.6e}) not on the identity")
    return result


# --- report --------------------------------------------------------------------------------


def list_violations(title, violations):
    if not violations:
        return
    print(f"  {title} ({len(violations)}):")
    for v in violations:
        print(f"    {v.label}  {v.detail}")


def list_labels(labels, limit=5):
    return f"{len(labels)}" + (f" ({', '.join(labels[:limit])}{', ...' if len(labels) > limit else ''})" if labels else "")


def report_storage_and_cstarv(tape):
    """Print (S) and (C); return their results."""
    storage = check_storage(tape)
    print(f"(S) storage: moss {F_STOREC} is exactly 0 on all {len(tape)} records")
    print(f"  largest |moss {F_STOREC}|: {storage.largest[0]:.6e} kgC m-2 on {storage.largest[1]}")
    list_violations("violations", storage.violations)
    print(f"  violations: {len(storage.violations)}")
    print()

    cstarv = check_cstarv(tape)
    print(f"(C) carbon starvation: moss {F_CSTARV_CONT} is exactly 0 on all {len(tape)} records, and no moss carbon-starvation cull carries {CSTARV_CARBON_THRESHOLD:g} kgC per plant or more")
    list_violations(f"records with nonzero moss {F_CSTARV_CONT}", cstarv.continuous)
    print(f"  records with moss {F_CSTARV} > 0: {len(cstarv.records)}")
    for r in cstarv.records:
        if r.outcome == "skipped":
            print(
                f"    {r.label}  culled moss plants {r.culled:.6e} m-2, D {r.d:.6e} kg m-2 s-1, c {r.c:.6e} kgC per plant: "
                f"skipped, not judged, since moss {F_TERM} is nonzero and terminations of other types add their carbon to D"
            )
        else:
            print(f"    {r.label}  culled moss plants {r.culled:.6e} m-2, D {r.d:.6e} kg m-2 s-1, c {r.c:.6e} kgC per plant: {r.outcome}")
    print(
        f"  passed {len(cstarv.with_outcome('pass'))}, skipped {len(cstarv.with_outcome('skipped'))}, undecidable "
        f"{len(cstarv.with_outcome('undecidable'))}, violations {len(cstarv.with_outcome('violation')) + len(cstarv.continuous)}"
    )
    print()
    return storage, cstarv


def undecidable_note(cstarv):
    records = cstarv.with_outcome("undecidable")
    return "; ".join(f"{r.label} (c {r.c:.3e} kgC)" for r in records)


def report_header(tape, moss, tolerance, mode):
    print(f"Mode: {mode}")
    print(f"Parameter file: {moss.path}")
    print(f"Moss PFT {moss.pft}; footprint A (fates_allom_d2ca_coefficient_max) {moss.footprint:g} m2")
    if mode == "nocomp":
        print(
            f"k (leaf per plant per m of height) {moss.k:.9g} kgC m-1; recruit height h_min {moss.h_min:g} m, so a recruit "
            f"carries {moss.k * moss.h_min:.6g} kgC; height cap {moss.h_cap:g} m"
        )
    print(f"Tape precision: {'single' if tape.single else 'double'}; relative tolerance {tolerance:g}")
    print(f"Records: {len(tape)}, {tape.labels[0]} to {tape.labels[-1]}")
    print()


def report_no_moss(tape, moss, tolerance, nfiles):
    """The nocomp path for a tape with no moss plants but some moss carbon-starvation mortality."""
    report_header(tape, moss, tolerance, "nocomp")
    print(f"No record has moss plants, but some record has moss {F_CSTARV} > 0, so (S) and (C) are judged before refusing.")
    print()
    storage, cstarv = report_storage_and_cstarv(tape)
    sys.stdout.flush()
    refusal = f"no record in the {nfiles} history file(s) has moss plants (moss {F_NPLANT} > 0)"
    if storage.violations or cstarv.failed:
        failed = []
        if storage.violations:
            failed.append(f"(S) on {list_labels([v.label for v in storage.violations])}")
        if cstarv.failed:
            labels = [v.label for v in cstarv.continuous] + [r.label for r in cstarv.with_outcome("violation")]
            failed.append(f"(C) on {list_labels(labels)}")
        print(f"FAIL: violations in {'; '.join(failed)}; also, {refusal}.")
        return EXIT_FAIL
    note = undecidable_note(cstarv)
    print(f"REFUSED: {refusal}" + (f"; undecidable (C) records: {note}" if note else ""), file=sys.stderr)
    return EXIT_REFUSED


def report_nocomp(tape, moss, tolerance):
    report_header(tape, moss, tolerance, "nocomp")
    nplant = tape.moss(F_NPLANT)
    has_moss = nplant > 0
    print(f"Records with moss plants (moss {F_NPLANT} > 0): {int(has_moss.sum())}")
    print()

    storage, cstarv = report_storage_and_cstarv(tape)

    recruitment = check_recruitment(tape, moss, tolerance, has_moss)
    recruiting = int((tape.moss(F_RECRUIT) > 0).sum())
    print(f"(R) recruit size: {F_RECRUIT_CFLUX} / {F_RECRUIT} = k x h_min = {moss.k * moss.h_min:.6g} kgC on records with moss recruitment")
    print(f"  records with moss recruitment: {recruiting}; judged {recruitment.judged}")
    print(f"  skipped for {F_BURNFRAC} > 0: {list_labels(recruitment.skipped_fire)}")
    print(f"  skipped for moss {F_TERM} > 0 with a demotion or promotion carbon flux: {list_labels(recruitment.skipped_canopy)}")
    print(f"  judged records whose previous day had no moss plants, where {F_HEIGHT} = h_min was also checked: {recruitment.height_checked}")
    list_violations("violations", recruitment.violations)
    print(f"  violations: {len(recruitment.violations)}")
    print()

    window = find_window(tape, moss)
    views = window_views(tape, window, has_moss)
    print("Single-cohort window:")
    if window.end == 0:
        print(f"  empty: the first record, {tape.labels[0]}, ends it ({'; '.join(window.reasons)})")
    elif window.end == len(tape):
        print(f"  runs to the last record, {tape.labels[-1]}; no record ends it")
    else:
        print(f"  last date {tape.labels[window.end - 1]}; ended by {tape.labels[window.end]}: {'; '.join(window.reasons)}")
    print(f"  records in it: {window.end}, of which with moss plants: {len(views)}; records outside it: {len(tape) - window.end}")

    extension = extension_day(tape, moss, window, recruitment, has_moss)
    if extension.view is not None:
        v = extension.view
        print(
            f"  extension day {v.label}: judged, with H_mat {v.height:.9e} m, mat leaf per plant {v.leaf_per_plant:.9e} kgC, "
            f"F_H {v.f_h:.6g}, identity factor max(F_H, F_L) {v.f_identity:.6g}"
        )
    elif extension.index is not None:
        print(f"  extension day {tape.labels[extension.index]}: not judged, since {'; '.join(extension.failed)}")
    else:
        print(f"  extension day: none, since {extension.failed[0]}")
    print()

    in_window = judge_days(tape, moss, tolerance, views)
    on_extension = judge_days(tape, moss, tolerance, [extension.view] if extension.view is not None else [])
    growth_dates = in_window.rises + on_extension.rises
    print("(H1), (H2), (G) in the window" + (" and on the extension day" if extension.view is not None else ""))
    print(f"  window: deficit days {in_window.deficit_days}, falls {in_window.falls}, growth days {len(in_window.rises)}, pairs of consecutive days {in_window.pairs}")
    print(f"  window deficit days whose fall could not be judged (no previous day in the window with moss): {list_labels(in_window.fall_unjudged)}")
    if extension.view is not None:
        print(
            f"  extension day: deficit {'yes' if on_extension.deficit_days else 'no'}, fall {'yes' if on_extension.falls else 'no'}, "
            f"growth {'yes' if on_extension.rises else 'no'}"
        )
    if growth_dates:
        print(f"  dates on which (G) judged growth: {', '.join(growth_dates)}")
    else:
        print("  (G) judged growth on no date: no judged day's height rose")
    ratios = [(v.leaf_per_plant / (moss.k * v.height), v.label) for v in views if v.height > 0]
    if ratios:
        smallest, largest = min(ratios), max(ratios)
        print(f"  leaf per plant / (k x H) in the window (information): smallest {smallest[0]:.9g} on {smallest[1]}, largest {largest[0]:.9g} on {largest[1]}")
    for title, attribute in (
        ("(H1) falls on days that are not deficit days", "h1"),
        ("(H2) deficit days without a fall", "h2_fall"),
        ("(H2) deficit days off the identity", "h2_identity"),
        ("(G) seeds per plant", "g_seeds"),
        ("(G) days with seed off the identity", "g_identity"),
    ):
        list_violations(title, getattr(in_window, attribute) + getattr(on_extension, attribute))
    growth_violations = in_window.violations + on_extension.violations
    print(f"  violations: {len(growth_violations)}")
    print()

    notes = []
    if recruitment.judged == 0:
        notes.append("(R) judged no record" + (" (no moss recruitment)" if recruiting == 0 else " (every recruitment record was skipped)"))
    if not views:
        notes.append("the single-cohort window is empty")
    elif in_window.deficit_days + on_extension.deficit_days == 0:
        notes.append("no deficit day was judged")
    if views and not growth_dates:
        notes.append("(G) judged no growth day")
    if extension.view is None:
        if extension.index is not None:
            notes.append(f"the extension day {tape.labels[extension.index]} was not judged ({'; '.join(extension.failed)})")
        else:
            notes.append(f"there was no extension day ({extension.failed[0]})")
    undecidable = undecidable_note(cstarv)
    note_text = f" Notes: {'; '.join(notes)}." if notes else ""

    failed = []
    for name, violations in (
        ("(S)", storage.violations),
        ("(C)", cstarv.continuous + [Violation(r.label, "") for r in cstarv.with_outcome("violation")]),
        ("(R)", recruitment.violations),
        ("(H1)", in_window.h1 + on_extension.h1),
        ("(H2)", in_window.h2_fall + in_window.h2_identity + on_extension.h2_fall + on_extension.h2_identity),
        ("(G)", in_window.g_seeds + in_window.g_identity + on_extension.g_seeds + on_extension.g_identity),
    ):
        if violations:
            failed.append(f"{name} on {list_labels(sorted({v.label for v in violations}))}")
    if failed:
        print(f"FAIL: violations in {'; '.join(failed)}." + (f" Undecidable (C) records: {undecidable}." if undecidable else "") + note_text)
        return EXIT_FAIL
    if undecidable:
        print(f"UNDECIDABLE: no violation, but (C) could not judge {undecidable}." + note_text)
        return EXIT_UNDECIDABLE
    print(
        f"PASS: no violation ((R) judged {recruitment.judged} records; the window has {len(views)} records with moss, "
        f"{in_window.deficit_days + on_extension.deficit_days} deficit days judged, growth judged on "
        f"{len(growth_dates)} days)." + note_text
    )
    return EXIT_PASS


def relative_deviation(a, b):
    scale = max(abs(a), abs(b))
    return 0.0 if scale == 0 else abs(a - b) / scale


def report_sp(tape, moss, tolerance):
    report_header(tape, moss, tolerance, "SP")
    nplant = tape.moss(F_NPLANT)
    patch = tape.moss(F_PATCHAREA)
    lai = tape.moss(F_LAI)
    leaf = tape.moss(F_LEAFC)
    sla = moss.values["fates_leaf_slatop"]
    judged = [i for i in range(len(tape)) if patch[i] > 0]
    print(f"Records with moss patch area (moss {F_PATCHAREA} > 0): {len(judged)} judged; {len(tape) - len(judged)} skipped for having none")
    print()

    failed = []
    for name, title, left_name, right_name, left, right in (
        ("(P1)", "plant number", f"moss {F_NPLANT} x A", f"moss {F_PATCHAREA}", nplant * moss.footprint, patch),
        ("(P2)", "flat SLA", f"moss {F_LAI}", f"1000 x fates_leaf_slatop ({sla:g}) x moss {F_LEAFC}", lai, 1000.0 * sla * leaf),
    ):
        violations = []
        largest = None
        for i in judged:
            deviation = relative_deviation(left[i], right[i])
            if largest is None or deviation > largest[0]:
                largest = (deviation, tape.labels[i])
            if not abs(left[i] - right[i]) <= tolerance * max(abs(left[i]), abs(right[i])):
                violations.append(Violation(tape.labels[i], f"{left_name} {left[i]:.12g}, {right_name} {right[i]:.12g}, relative deviation {deviation:.3e}"))
        print(f"{name} {title}: {left_name} = {right_name} to the relative tolerance")
        if largest is not None:
            print(f"  largest relative deviation (information): {largest[0]:.3e} on {largest[1]}")
        list_violations("violations", violations)
        print(f"  violations: {len(violations)}")
        print()
        if violations:
            failed.append(f"{name} on {list_labels([v.label for v in violations])}")

    if failed:
        print(f"FAIL: violations in {'; '.join(failed)}.")
        return EXIT_FAIL
    print(f"PASS: no violation; (P1) judged {len(judged)} records and (P2) judged {len(judged)} records.")
    return EXIT_PASS



def main(argv=None):
    args = parse_args(argv)
    try:
        sp, paramfile = read_lnd_in(args.lnd_in, args.paramfile)
        moss = read_moss_params(paramfile, sp)
        if sp:
            tape = read_tape(args.history_files, moss, SP_PFT_FIELDS, SP_SITE_FIELDS)
        else:
            tape = read_tape(args.history_files, moss, NOCOMP_PFT_FIELDS, NOCOMP_SITE_FIELDS)
            if tape.single:
                raise Refusal("a field read is single precision; the nocomp growth check differences consecutive heights, which needs a double-precision tape")
            if tape.lower[0] != 0:
                raise Refusal(
                    f"the earliest record ({tape.labels[0]}, in {tape.paths[0]}) starts at "
                    f"{tape.lower[0] if tape.lower[0] is not None else 'an unknown time (no time_bounds)'} days, not 0; "
                    "the single-cohort window assumes the files given run from the run's start, so give every file"
                )
        tolerance = args.tolerance
        if tolerance is None:
            tolerance = TOLERANCE_SINGLE if tape.single else TOLERANCE_DOUBLE

        if not np.any(tape.moss(F_NPLANT) > 0):
            if not sp and np.any(tape.moss(F_CSTARV) > 0):
                return report_no_moss(tape, moss, tolerance, len(args.history_files))
            raise Refusal(
                f"no record in the {len(args.history_files)} history file(s) has moss plants (moss {F_NPLANT} > 0), "
                "so there is nothing to check; is this a moss run?"
            )
        if sp:
            return report_sp(tape, moss, tolerance)
        return report_nocomp(tape, moss, tolerance)
    except Refusal as refusal:
        sys.stdout.flush()
        print(f"REFUSED: {refusal}", file=sys.stderr)
        return EXIT_REFUSED
    except Exception:  # pylint: disable=broad-except
        # A crash must not read as a failed check (1), a refusal (2), or an undecidable record (4).
        sys.stdout.flush()
        traceback.print_exc()
        print("ERROR: the script failed unexpectedly; this says nothing about the model.", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
