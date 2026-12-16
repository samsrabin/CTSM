### Task 14: Parameterization

Literature work that determines the overlay's parameters, with the 2026-12-14 values as starting points (spec §7; Sam, 2026-12-09 and 2026-12-14). Each step records its sources in the generator's comments, or, for a namelist value (a₁, b₁, `k_l_max`), in its description in `namelist_definition_ctsm.xml`. A parameter for which the literature yields no defensible value is a stop: report to Sam, who decides whether to search further, keep the starting value, or proceed some other way. A choice that needs new code, such as a temperature-dependent longevity, is not made here: stop and report, and Sam decides whether it becomes a task. The moss SLA of 0.01 m² gC⁻¹ comes from Druel's `run.def`; Table 2's 0.0084 may be a reasonable alternative (Sam, 2026-12-16).

**Files (FATES):** `tools/make_moss_params.py` and the regenerated moss file; `biogeophys/LeafBiophysicsMod.F90`, the comment at a₁ and b₁. Namelist defaults in CTSM for a₁, b₁, or `k_l_max` if they move, and their descriptions in `bld/namelist_files/namelist_definition_ctsm.xml`. Main spec where a value it states moves (orchestrator).

**Interfaces:**
- Consumes: Druel et al.'s reply to Task 1; Task 11's run and analysis script, rerun in Step 3 after Task 13; Task 13's change to what the moss CO₂ film reads, which raises the film factor, and with it moss net uptake at a given model state, wherever a moss patch's top soil layer is wetter than its canopy.
