### Task 1: `use_fates_moss` and moss scalar namelist plumbing

**Status: COMPLETE (2026-08-20).** FATES `030e41a1` + `d9b28108`; CTSM `66266d8eb`,
`13a5caed3`, `9cf3be6f9`. Nothing pushed.

**Two of the eight names were later removed (2026-09-02).** `fates_moss_height_allom` and
`fates_moss_bulk_density` (with `hlm_moss_height_allom` and `hlm_moss_bulk_density`) went
away with the mat-thickness allometry — see Task 11. The Files, Interfaces and Steps below
are left as the as-built record of this task; six of the eight survive.

**Files:**
- Modify: `bld/namelist_files/namelist_definition_ctsm.xml` (near `use_fates_sp`, ~line 771)
- Modify: `bld/namelist_files/namelist_defaults_ctsm.xml`
- Modify: `bld/CLMBuildNamelist.pm` (`setup_logic_fates`, ~line 4880)
- Modify: `src/main/clm_varctl.F90` (FATES block, ~lines 321–379)
- Modify: `src/main/controlMod.F90` (`clm_inparm` namelist, consistency checks, `mpi_bcast`)
- Modify: `src/utils/clmfates_interfaceMod.F90` (`CLMFatesGlobals1`/`2`)
- Modify (FATES): `main/FatesInterfaceTypesMod.F90`, `main/FatesInterfaceMod.F90`
  (`set_fates_ctrlparms`)
- Modify: `.gitmodules` (fates `url` → `https://github.com/samsrabin/fates`, `fxtag` →
  new FATES branch commit)

**Interfaces:**
- Produces (CTSM): `use_fates_moss` (logical), `fates_moss_height_allom` (char:
  `'grass_powerlaw'`/`'mat_thickness'`), `fates_moss_bulk_density` (r8, kg m-3),
  `fates_moss_fuel_moisture_live_intercept`, `fates_moss_fuel_moisture_live_slope`, `fates_moss_fuel_moisture_dead_intercept`,
  `fates_moss_fuel_moisture_dead_slope`, `fates_moss_max_burn_frac` (r8) in `clm_varctl`.
- Produces (FATES): public module variables in `FatesInterfaceTypesMod`:
  `hlm_use_moss` (integer 0/1), `hlm_moss_height_allom` (integer: 1=grass_powerlaw,
  2=mat_thickness), `hlm_moss_bulk_density`, `hlm_moss_fuel_moisture_live_intercept`, `hlm_moss_fuel_moisture_live_slope`,
  `hlm_moss_fuel_moisture_dead_intercept`, `hlm_moss_fuel_moisture_dead_slope`, `hlm_moss_max_burn_frac` (r8). All later
  FATES tasks read these.

- [x] **Step 0 (orchestrator):** Read `setup_logic_fates` and the `use_fates_sp` +
  `fates_spitfire_mode` plumbing end to end. Confirm `set_fates_ctrlparms` real-scalar
  handling (precedent: `hlm_hio_ignore_val`, `FatesInterfaceMod.F90:2210`). Forward
  check: names above are consumed verbatim by Tasks 4, 9, 10, 11. Known open questions
  for Sam: (a) confirm the name `use_fates_moss` over the CTSM convention `use_fates_*`
  (Sam has specified `use_fates_moss`; re-ask only if a build-namelist constraint forces the
  prefix); (b) default values for the four fuel-moisture coefficients (suggest
  live a=0.3, b=0.7; dead a=0.05, b=0.75 as placeholder defaults pending tuning —
  confirm Sam is OK with placeholders that will be tuned in Task 12).
- [x] **Step 1: FATES branch setup.** In `src/fates/`:
  `git checkout -b adrianna-moss-grass-pft e027a4030d2a0f09039fb337ad67ced7461dd4f0`,
  and add/verify the SSH push remote `git@github.com:samsrabin/fates.git`.
- [x] **Step 2: XML definitions.** Add to `namelist_definition_ctsm.xml` (group
  `clm_inparm`), following the `use_fates_sp` entry format:

```xml
<entry id="use_fates_moss" type="logical" category="physics"
       group="clm_inparm" valid_values="" value=".false.">
Toggle to turn on the moss plant functional type in FATES
(only relevant if FATES is being used).
</entry>
<entry id="fates_moss_height_allom" type="char*32" category="physics"
       group="clm_inparm" valid_values="grass_powerlaw,mat_thickness">
Height allometry applied to moss PFTs (only relevant if use_fates_moss is true).
</entry>
<entry id="fates_moss_bulk_density" type="real" category="physics" group="clm_inparm">
Moss mat bulk density (kg m-3) used by the mat_thickness height allometry
(only relevant if use_fates_moss is true).
</entry>
<entry id="fates_moss_fuel_moisture_live_intercept" type="real" category="physics" group="clm_inparm">
Intercept of live-moss fuel moisture as a function of the moss wetness proxy
(only relevant if use_fates_moss is true).
</entry>
```

  ...and analogous entries for `fates_moss_fuel_moisture_live_slope`, `fates_moss_fuel_moisture_dead_intercept`,
  `fates_moss_fuel_moisture_dead_slope`, plus:

```xml
<entry id="fates_moss_max_burn_frac" type="real" category="physics" group="clm_inparm">
Maximum fraction of live moss fuel that can burn in a fire
(only relevant if use_fates_moss is true).
</entry>
```

  Add defaults to `namelist_defaults_ctsm.xml`: `fates_moss_height_allom = 'grass_powerlaw'`,
  `fates_moss_bulk_density = 10.`, the four fuel-moisture coefficients (Step 0 values), and
  `fates_moss_max_burn_frac = 1.0` (see Task 9 Step 2 for why 1.0, not grass's 0.8).
- [x] **Step 3: build-namelist logic.** In `setup_logic_fates`, add the eight names to
  the `add_default` list and add fatal checks: `use_fates_moss` requires `use_fates`;
  `use_fates_moss` + `use_fates_planthydro` is fatal (message: "use_fates_moss is incompatible with
  use_fates_planthydro").
- [x] **Step 4: clm_varctl + controlMod.** Declare the eight variables in the FATES
  block of `clm_varctl.F90` with the same defaults as the XML; add to the `clm_inparm`
  namelist read, the `use_fates` consistency-check block (error if `use_fates_moss` and
  `.not. use_fates`), and the `mpi_bcast` block in `controlMod.F90`.
- [x] **Step 5: pass to FATES.** In `clmfates_interfaceMod.F90` `CLMFatesGlobals2`,
  mirror the `use_sp` pattern:

```fortran
if(use_fates_moss) then
   pass_use_moss = 1
else
   pass_use_moss = 0
end if
call set_fates_ctrlparms('use_moss',ival=pass_use_moss)
select case (trim(fates_moss_height_allom))
case ('grass_powerlaw')
   call set_fates_ctrlparms('moss_height_allom',ival=1)
case ('mat_thickness')
   call set_fates_ctrlparms('moss_height_allom',ival=2)
end select
call set_fates_ctrlparms('moss_bulk_density',rval=fates_moss_bulk_density)
call set_fates_ctrlparms('moss_fuel_moisture_live_intercept',rval=fates_moss_fuel_moisture_live_intercept)
```

  ...and the remaining three coefficients likewise.
- [x] **Step 6: FATES side.** In `FatesInterfaceTypesMod.F90` declare the eight
  `hlm_*` variables (integer/real, public). In `FatesInterfaceMod.F90`
  `set_fates_ctrlparms`: flush each to unset in the flush block, add
  `case('use_moss')` etc. to the assignment `select case`, and add "was it set?"
  checks in the verification block (pattern: `FatesInterfaceMod.F90:1837-1840`).
- [x] **Step 7: verify.** (a) `cd bld/unit_testers && ./build-namelist_test.pl` — no new
  failures; (b) manual build-namelist checks: `use_fates_moss=.true.` without FATES fails
  fatally; `use_fates_moss=.true.` + `use_fates_planthydro=.true.` fails fatally; defaults
  appear in `lnd_in` when `use_fates_moss=.true.` with FATES; (c) standing rule: ALP2
  baseline tests compare b4b.
- [x] **Step 8: reviews, then commit** (FATES commit "Add hlm_use_moss and moss scalar
  ctrlparms"; CTSM commit "Add use_fates_moss and moss scalar namelist plumbing" including
  `.gitmodules` update and submodule pointer bump).
