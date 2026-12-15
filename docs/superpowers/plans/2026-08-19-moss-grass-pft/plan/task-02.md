### Task 2: Moss parameter file (JSON)

**Status: COMPLETE (2026-08-21).** FATES `18f22ed0`; CTSM pointer bump below.
Three fix rounds; scoped re-review returned all findings addressed. The file is NOT
readable by the model until Task 4, so there is no test to run for it — see Interfaces.

**Files:**
- Create (FATES): `parameter_files/fates_params_moss.json` (committed — the default
  JSON is in-repo and read directly at runtime, so the moss file is too)
- Create (FATES): `tools/make_moss_params.py` — a standalone generator using only the
  `json` stdlib module. **Not** a `batch_patch_params.py` patch file: see Step 0.
- Modify (FATES): `parameter_files/fates_params_default.json` — add `fates_vascular`
  (all 1). Moved here from Task 3 Step 3; see Step 0.

**Interfaces:**
- Produces: a FATES parameter **JSON** with (a) a 15th PFT column `non_vascular_phototroph`;
  (b) new per-PFT variable `fates_vascular` (1 for PFTs 1–14, 0 for moss); (c)
  `fates_litterclass` dimension grown 6 → 8, with entries 7 (live moss) and 8 (dead
  moss) added to **all ten** litterclass-dimensioned variables: `fates_litterclass_name`,
  `fates_fire_SAV`, `fates_fire_FBD`, `fates_fire_min_moisture`, `fates_fire_mid_moisture`,
  `fates_fire_low_moisture_Coeff/Slope`, `fates_fire_mid_moisture_Coeff/Slope`,
  `fates_frag_maxdecomp`.
- **Thirteen moss PFT parameters are deferred to Tasks 10/10b/11** (Sam, 2026-08-24; the
  radiation six moved to Task 10b on 2026-09-01). The file
  was regenerated with them held at their `arctic_c3_grass` values; the generator keeps
  the moss values and the reason. Full list and rationale: Task 5 Step 4(C).
- **This file was NOT usable by a model run until Task 4 landed** (resolved 2026-08-24).
  Before that, `num_fuel_classes = 6` was a compile-time `parameter` and the `SF_val_*`
  arrays were fixed length-6, filled by `SF_val_SAV(:) = param_p%r_data_1d(:)` — a
  non-conforming array assignment for an 8-entry file, which traps in a bounds-checked build
  and is silently wrong otherwise. So Tasks 2 and 3 pointed no test at it. Its first consumer
  is Task 4's own Step 3b, not Task 5 as originally planned: making the count runtime is what
  makes the file readable, so the earliest CLM-level test of it belongs in that same task.

- [x] **Step 0 (orchestrator) — COMPLETE (2026-08-20).** Inspected
  `8382939b9:parameter_files/fates_params_default_moss.json`, its
  `..._mossMapsBrEvTrTree.json` sibling, our in-repo default, all five ALP2 fsurdats, and
  `tools/batch_patch_params.py` + `pft_index_swapper.py`. Findings and Sam's resolutions:
  - **Schema.** Top level is `{attributes, dimensions, parameters}`; each entry is
    `{dtype, dims, long_name, units, data}`. The key is `parameters`, **not** `variables`
    — Step 2's original snippet was wrong and is corrected below. In 2-D parameters
    `fates_pft` is the LAST (innermost) JSON dimension.
  - **Generator: standalone script.** `batch_patch_params.py` *can* add the PFT column —
    `pft_index_swapper.py` uses numpy fancy indexing, so a duplicate index in
    `pft_trim_list` (`1..14,12`) makes column 15 a copy of `arctic_c3_grass` and resets
    `dimensions.fates_pft`. But it cannot (i) change `dimensions.fates_litterclass` 6→8,
    nor (ii) create a parameter absent from the base file. Hence a standalone script.
  - **ONE moss paramfile, moss on HLM PFT 4** (Sam's decision). Change
    `fates_hlm_pft_map` row 4 from `fates_pft 1 (broadleaf_evergreen_tropical_tree) = 1.0`
    to `fates_pft 15 = 1.0`. `arctic_c3_grass` KEEPS its HLM 12 mapping;
    `broadleaf_evergreen_tropical_tree` becomes orphaned. `fates_hlm_pftno` stays 14 —
    moss can never get its own HLM index, because the fsurdat `natpft` dim is 15
    (index 0 = bare + 14 natural), so it must displace an existing one.
    We deliberately do **not** port NVP's second, HLM-12 variant: Sam considers that
    two-file split messy.
    Why HLM 4 is also safer than NVP's HLM 12: because `arctic_c3_grass` keeps HLM 12,
    `_grass.nc` stays a *grass* run under both the default and the moss paramfile. Under
    NVP's choice it would silently have become a moss run, on top of the grass b4b baseline.
  - **`fates_vascular` moves into this task.** Task 2 needs it on the moss file, but Task 3
    Step 3 was what added it to the default — and a generator can only override what the
    base file already has. Verified safe to add before any code reads it:
    `FatesInterfaceMod:827` loads the whole file into `pstruct`, logs every entry, and
    `FatesTransferParameters` claims BY NAME; the only fatal direction is
    code-asks-for-missing (`JSONFindTagPos`, `JSONParameterUtilsMod.F90:798`). An
    unclaimed extra parameter is harmless. Task 3 Step 3 becomes a verification.
  - **NVP moss column is a near-copy of `arctic_c3_grass`** — only 14 `fates_pft` params
    differ. Exactly one must NOT be copied: `fates_allom_fnrt_prof_mode = 4` (NVP-only
    mode; spec §3 explicitly rejects it, and it is the exact value that broke Task 0's
    tests). Everything else is harvested as-is, **including
    `fates_rad_leaf_clumping_index = 10.0`** — Sam's ruling (2026-08-21), reversing an
    earlier decision of mine to keep grass's 0.75 on the grounds that a clumping index is
    normally ≤ 1: "I don't care — it's what the other in-progress NVP branch had, so it's
    what we're going to use." Staying aligned with the NVP branch outweighs the
    plausibility argument, and the value is a tuning input rather than a conservation
    constraint. Do not reintroduce that objection in code comments or commit messages.
  - **`fates_frag_maxdecomp`** is read only for indices 1–4 (CWD) and 5
    (`fuel_classes%dead_leaves()`) — `EDPhysiologyMod.F90:3281-3302`. Index 6 (live grass)
    is never read, so its `999.0` is a never-read placeholder. Therefore: slot 7 (live
    moss) `= 999.0` mirroring live grass, slot 8 (dead moss) `= 1.0` like dead leaves,
    which Task 7 WILL read. (`SpitFireCheckParams` only requires `>= 0`, so 999.0 passes.)
  - **`fates_litterclass_name`** slots 7–8 are `'live moss'` and `'dead moss'`, matching
    the existing lowercase-with-space style.
  - **Not double-booked:** the namelist `fates_moss_bulk_density` is for mat-thickness
    allometry (§4); fire SAV/FBD for the new classes are paramfile arrays (spec §8).
    **Superseded 2026-09-02:** `fates_moss_bulk_density` was removed with the mat-thickness
    allometry (Task 11). Fire SAV/FBD stay paramfile arrays, and the moss fuel-bed bulk
    density is now Task 12 Step 6's open question.
  - **Forward check.** Task 3 reads `fates_vascular` (now already present). Task 4 requires
    exactly 8 litterclass entries when `use_fates_moss` is on. Task 5 points
    `fates_paramfile` at this committed JSON — and needs a path CIME can resolve to an
    in-repo file, which is NOT yet resolved; see Task 5.
- [x] **Step 1: build the moss JSON.** Write `tools/make_moss_params.py`, then run it to
  produce `parameter_files/fates_params_moss.json` from `fates_params_default.json`:
  **Note (2026-08-24):** thirteen of the values below are present in the generator but
  **not applied** — see the deferral pointer in Interfaces above and Task 5 Step 4(C). The
  bullets record what the moss column will hold once Tasks 10/10b/11 restore them.
  - Append a 15th PFT by copying the `arctic_c3_grass` column (index 12); name it
    `non_vascular_phototroph` (NVP's name — keep it verbatim).
  - Harvest from NVP's moss column: `fates_leaf_vcmax25top = 30.0` (dims
    `['fates_leafage_class','fates_pft']`), `fates_leaf_slatop = 0.027`, `fates_woody = 0`,
    `fates_leaf_stomatal_intercept = 0`, `fates_leaf_stomatal_slope_ballberry = 0`,
    `fates_leaf_stomatal_slope_medlyn = 0`, `fates_leaf_agross_btran_model = 0`,
    `fates_phen_leaf_habit = 1`, `fates_rad_leaf_taunir/tauvis = 0.01`,
    `fates_rad_stem_taunir/tauvis = 0.01`, `fates_rad_leaf_xl = 0.0`.
    plus `fates_rad_leaf_clumping_index = 10.0`.
    Do NOT harvest `fnrt_prof_mode = 4` — that one alone is rejected (Step 0).
  - Apply the spec §3 corrections: `fates_recruit_seed_dbh_repro_threshold = 0.001`,
    `fates_recruit_height_min = 0.02`, and a layer-1-concentrated rooting profile
    (`fates_allom_fnrt_prof_a = 30`, keeping `fnrt_prof_mode = 3`).
    **Note (now folded into spec §3):** the threshold drop is the *whole* reproduction
    fix. It puts moss on the mature branch, where the inherited `seed_alloc_mature = 0.25`
    applies. `fates_recruit_seed_alloc` stays at the grass/NVP value of 0 —
    Sam's ruling (2026-08-21), reverting an earlier 0.1 of mine that only raised
    allocation to 0.35 and had no correctness justification. Both `seed_alloc` and
    `seed_alloc_mature` are inherited and must not be removed from the moss column.
  - Add `fates_vascular` (dims `['fates_pft']`, dtype integer, metadata mirroring
    `fates_woody`): all 1, 0 for moss. Add it to `fates_params_default.json` too (all 1).
  - Grow `dimensions.fates_litterclass` 6 → 8 and extend all ten litterclass-dimensioned
    parameters. Slots 7–8 copy the dead-leaves (index 5) values as starting points —
    `SAV = 66.0`, `FBD = 4.0`, etc. — EXCEPT `fates_frag_maxdecomp` (999.0 / 1.0 per
    Step 0) and `fates_litterclass_name` (`'live moss'` / `'dead moss'`).
  - Set `fates_hlm_pft_map` row 4 to moss per Step 0.
  - Record in the file's `attributes` that this file is only sensible where HLM PFT 4
    carries no real area: at a tropical site it silently turns broadleaf evergreen
    tropical tree into moss.
- [x] **Step 2: generate and inspect.** Verify against the real schema:

```bash
python -c "
import json; p = json.load(open('parameter_files/fates_params_moss.json'))
P = p['parameters']
assert p['dimensions']['fates_pft'] == 15
assert p['dimensions']['fates_litterclass'] == 8
assert P['fates_pftname']['data'][-1] == 'non_vascular_phototroph'
v = P['fates_vascular']['data']; assert v[-1] == 0 and all(x == 1 for x in v[:-1])
assert P['fates_woody']['data'][-1] == 0
assert P['fates_allom_fnrt_prof_mode']['data'][-1] == 3   # NOT NVP mode 4
assert P['fates_litterclass_name']['data'][6:] == ['live moss', 'dead moss']
assert P['fates_frag_maxdecomp']['data'][6:] == [999.0, 1.0]
# every litterclass-dimensioned parameter grew to 8
for k, e in P.items():
    if 'fates_litterclass' in e['dims']:
        assert len(e['data']) == 8, k
# moss owns HLM row 4; arctic_c3_grass keeps row 12
m = P['fates_hlm_pft_map']['data']
assert m[3][14] == 1.0 and m[3][0] == 0.0
assert m[11][11] == 1.0
print('OK')"
```

  Also confirm `fates_params_default.json` still reads with 14 PFTs / 6 litterclasses and
  now carries `fates_vascular` (all 1).
- [x] **Step 3: reviews, then commit** (FATES commit: moss JSON + generator + the
  `fates_vascular` addition to the default file; CTSM pointer bump). No CTSM test points
  at the moss file yet — see the Interfaces note.
