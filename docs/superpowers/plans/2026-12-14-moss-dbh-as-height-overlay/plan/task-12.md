### Task 12: Guards at the sites that read dbh

A planning task followed by the implementation tasks it writes (Sam, 2026-12-14). The sites that read dbh, such as size-senescence mortality and the regeneration-model tests on `fates_allom_dbh_maxheight`, are safe for moss only because a parameter is unset, zero, or in range, so a parameter change could make one read mat height as a tree diameter (spec §7; 2026-11-12 review, finding 7). Each gets a guard that keeps it from being reached for a non-vascular PFT. Grazing is a separate case: `FatesGrazing` (`biogeochem/FatesLandUseChangeMod.F90`) reads height, not dbh, and only for woody PFTs, so for moss it reads no size, and it is safe only because every grazing rate is 0; it needs no guard (decided by the orchestrator in Sam's absence, 2026-12-18). The reproduction threshold is not a guard site either: it compares mat height with a moss parameter in mat-height units, and gets a startup check that it stays below the recruit's dbh (spec §5.7; decided by the orchestrator in Sam's absence, 2026-12-18). Plant hydraulics' rooting depth is not among them (spec, the same bullet). Whether new daily outputs are active by default is settled: they are, under the main plan's history rule (Sam, 2026-12-14).

**Files:** Create `docs/superpowers/specs/YYYY-MM-DD-moss-dbh-site-guards-design.md`, dated when written; create `plan/task-12a.md` onward in this plan, one per independently reviewable group of guards.

**Interfaces:**
- Produces: the guard spec, and sub-tasks 12a onward, each in this plan's task format.
