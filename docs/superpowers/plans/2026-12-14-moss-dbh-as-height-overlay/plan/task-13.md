### Task 13: Parameterization

Literature work that determines the overlay's parameters, with the 2026-12-14 values as starting points (spec, "What the eventual plan has to include"; Sam, 2026-12-09 and 2026-12-14). Each step records its sources in the generator's comments. A parameter for which the literature yields no defensible value is a stop: report to Sam, who decides whether to search further, keep the starting value, or proceed some other way. A choice that needs new code, such as a temperature-dependent longevity, is not made here: stop and report, and Sam decides whether it becomes a task.

**Files (FATES):** `tools/make_moss_params.py` and the regenerated moss file. Namelist defaults in CTSM for a₁, b₁, or `k_l_max` if they move. Main spec where a value it states moves (orchestrator).

**Interfaces:**
- Consumes: Druel et al.'s reply to Task 1; Task 11's result.
