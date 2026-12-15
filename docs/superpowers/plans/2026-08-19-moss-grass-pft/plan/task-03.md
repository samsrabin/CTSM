### Task 3: `fates_vascular` in FATES + moss identification

**Status: COMPLETE (2026-08-21).** FATES `ba14851d`; CTSM pointer bump below.
Three fix rounds; scoped re-review returned all findings addressed.

**Files:**
- Modify (FATES): `parteh/PRTParametersMod.F90` (add `vascular(:)` beside `woody`,
  ~line 121), `parteh/PRTParamsFATESMod.F90` (register/receive `fates_vascular`,
  pattern at lines 127–129)
- Modify (FATES): `main/FatesInterfaceMod.F90` (post-read consistency checks)
- Modify (FATES): `parameter_files/fates_params_default.json` (add `fates_vascular`,
  all 1, so default files remain valid)

**Interfaces:**
- Consumes: `hlm_use_moss` (Task 1); parameter file with `fates_vascular` (Task 2).
- Produces: `prt_params%vascular(ipft)` (integer 0/1), used exactly like
  `prt_params%woody`. Moss test everywhere later: `prt_params%vascular(ft) == ifalse`.
  Consistency guarantees for later tasks: `vascular==0` implies `woody==0`; when
  `hlm_use_moss==0` no `vascular==0` PFT exists (fatal otherwise) and vice versa.

- [x] **Step 0 (orchestrator) — COMPLETE (2026-08-21).** No open questions; the one item
  flagged for Sam resolved on evidence.
  - **Registration pattern.** `fates_woody` is a 3-line block at
    `parteh/PRTParamsFATESMod.F90:127-129` (`GetParamFromName` → `allocate(num_pft)` →
    `i_data_1d`), declared at `parteh/PRTParametersMod.F90:121` as
    `integer, allocatable :: woody(:)`. Mirror both exactly.
  - **Both checks go in `EDPftvarcon.F90`'s `FatesCheckParams`.** It already imports
    `itrue`/`ifalse` and the `hlm_use_*` family from `FatesInterfaceTypesMod` (:945, :950-952),
    already reads `prt_params%`, and already loops `do ipft = 1,npft`. `PRTCheckParams` owns
    `prt_params` but imports no `hlm_*`, so splitting the two checks across both routines
    would scatter related logic for no gain — ruling: keep them together in `FatesCheckParams`.
  - **Ordering is guaranteed.** CTSM calls `set_fates_ctrlparms('check_allset')`
    (`clmfates_interfaceMod.F90:693`) before `SetFatesGlobalElements2` (:708), which calls
    `FatesCheckParameters()` at `FatesInterfaceMod.F90:1112` under an explicit comment that it
    runs "after the parameter AND after all namelist settings because they are cross
    referenced". So `hlm_use_moss` is set before the check reads it.
  - **The Step 2 snippet below needs renaming before use.** It says `do ft = 1,numpft` and
    `vascular(1:numpft)`; in `FatesCheckParams` the local count is `npft` and the loop index
    convention is `ipft`. `numpft` does exist as a public global
    (`FatesInterfaceTypesMod.F90:384`) but importing it here would duplicate the local — use
    `npft`/`ipft`.
  - **All three check routines early-return on non-master** (`EDPftvarcon.F90:978`), so the
    new checks abort on the master rank only, like every existing one. Follow the convention.
  - **The `$DIN_LOC_ROOT` testdata-JSON worry is MOOT — nothing reads those files.** Task 0
    removed `fates_paramfile` from the ALP2 testmods, and the namelist default
    (`namelist_defaults_ctsm.xml:617`) is the in-repo
    `src/fates/parameter_files/fates_params_default.json`, which gained `fates_vascular` in
    Task 2. The only three testmods that set `fates_paramfile` — `FatesColdPRT2`,
    `FatesColdSeedDisp`, `FatesSetupParamBuild` — each `cp` the in-repo default first and
    then edit it, so they inherit the parameter. Repo-wide there are exactly two FULL
    parameter files (`fates_params_default.json`, `fates_params_moss.json`) and both carry it;
    `patch_default_bciopt224.json` and `patch_nocomp_noresm.json` are patch inputs with 2 and 1
    entries, not files FATES reads; `parameter_files/archive/` holds historical `.cdl`, not
    read at runtime. The FATES functional tests default to the in-repo file
    (`testing/run_functional_tests.py:42`). So no test breaks, and Sam need not touch
    `$DIN_LOC_ROOT`. Standing caveat for later: from this task on, any hand-rolled parameter
    file lacking `fates_vascular` aborts via `JSONFindTagPos`.
  - Forward check: Tasks 6, 7, 10, 11 branch on `prt_params%vascular`.
- [x] **Step 1: add the parameter.** Declare `integer,allocatable :: vascular(:)` in
  `prt_params`; register `fates_vascular` with dimension `fates_pft` and receive it in
  `PRTParamsFATESMod` mirroring `fates_woody`.
- [x] **Step 2: consistency checks.** Where FATES validates parameters after read, add:

```fortran
do ft = 1,numpft
   if (prt_params%vascular(ft) == ifalse .and. prt_params%woody(ft) == itrue) then
      write(fates_log(),*) 'Non-vascular PFTs must be non-woody; check PFT ',ft
      call endrun(msg=errMsg(sourcefile, __LINE__))
   end if
end do
if (hlm_use_moss == itrue .neqv. any(prt_params%vascular(1:numpft) == ifalse)) then
   write(fates_log(),*) 'use_fates_moss and the presence of a fates_vascular==0 PFT must agree'
   call endrun(msg=errMsg(sourcefile, __LINE__))
end if
```

- [x] **Step 3: default JSON — VERIFY ONLY.** Task 2 already added `fates_vascular`
  (all 1) to `parameter_files/fates_params_default.json`, because its generator could only
  override parameters the base file already had (Task 2 Step 0). Confirm it is present with
  metadata matching `fates_woody`, and that every other parameter file in
  `parameter_files/` also carries it — from this task on, the Fortran READS it, so a file
  missing it becomes fatal via `JSONFindTagPos`.
- [x] **Step 4: verify.** FATES functional suite reads the new parameter cleanly
  (`cd src/fates/testing && MPLBACKEND=Agg python run_functional_tests.py --save-figs -t allometry`,
  using the `ctsm_pylib` env — not the `fates_testing` env its `environment.yml` names, and
  do not create one; if `ctsm_pylib` cannot run it, stop and tell Sam); standing rule: ALP2
  baseline tests compare b4b
  (after resolving the testdata-JSON question from Step 0).
- [x] **Step 5: reviews, then commit** (FATES commit + CTSM pointer bump).
