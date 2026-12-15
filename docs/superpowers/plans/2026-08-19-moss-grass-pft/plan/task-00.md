### Task 0: ALP2 baseline testmods, tests, and baselines

**Status: COMPLETE (2026-08-20).** Commits `2438f5ecb` (testmods, testlist, submodule
pointers) and `dedbfdf4c` (drop `fates_paramfile` — see Step 1). Sam confirmed both ALP2
tests pass on derecho intel/gnu and izumi/nag. **The ALP2 baselines exist** (Sam
confirmed 2026-08-20; he owns the tag and Claude does not need to know it). So from Task 2
onward the `use_fates_moss`-off b4b requirement is measurable, not just an argument from
the diff: every Fortran-touching task states "ALP2 baselines compare b4b" as an expected
outcome for Sam's review, and a b4b break is a real failure signal rather than an
untested claim.

**Files:**
- Create: `cime_config/testdefs/testmods_dirs/clm/FatesALP2Bare/user_nl_clm` (+
  `include_user_mods` if the NVP branch's version has one)
- Create: `cime_config/testdefs/testmods_dirs/clm/FatesALP2BareGrass/user_nl_clm` (+ ditto)
- Modify: `cime_config/testdefs/testlist_clm.xml`
- Modify: `.gitmodules` + submodule pointers for `ccs_config` and `cdeps`
- Modify: `.gitignore` (add `.worktrees/` under "REMOVE BEFORE MERGE")

**Interfaces:**
- Consumes: nothing (pure test infrastructure at the base code).
- Produces: runnable baseline tests at the ALP2 site, e.g.
  `SMS_Ld5_D_Mmpi-serial.1x1_ALP2.I2000Clm60FatesSpRsGs.clm-FatesColdSatPhen--clm-FatesALP2Bare`
  (and the `FatesALP2BareGrass` twin), **plus generated baselines** that every later
  Fortran-touching task compares against (standing verification rule).

Source material is on the NVP branch (worktree `.worktrees/nvp`):
`cime_config/testdefs/testmods_dirs/clm/FatesALP2Bare{,Grass}/` (each sets `fsurdat` to
`$DIN_LOC_ROOT/lnd/clm2/testdata/moss/fsurdat/surfdata_ALP2_hist_2000_16pfts_c260427_{bare,grass}.nc`
and `fates_paramfile` to a JSON under `$DIN_LOC_ROOT/lnd/clm2/testdata/moss/fates_paramfile/`),
plus `testlist_clm.xml` entries at grid `1x1_ALP2`, compset `I2000Clm60FatesSpRsGs`
(~lines 4969–5030 there). The `1x1_ALP2` grid definition requires the NVP branch's
`ccs_config` (`samsrabin/ccs_config_cesm.git` @ `b6387972b`) and `cdeps`
(@ `42f9a6b06`) fork pointers.

- [x] **Step 0 (orchestrator) — COMPLETE (2026-08-19).** NVP worktree created at
  `.worktrees/nvp` (branch `ctsm5.4.028_nvp`, tip `997cb054a`); testmod dirs and the
  `1x1_ALP2` testlist block (NVP lines 4905–5090) inspected. Resolutions from Sam:
  - **Submodules.** Point `ccs_config` at
    `https://github.com/samsrabin/ccs_config_cesm.git` @
    `b6387972bba85d25b0e81ebc03035864e283823c`, matching the NVP branch. For `cdeps`,
    bump `fxtag` to `42f9a6b064ca8d1843a7849c58cc733b3994f94e` but leave **both** `url`
    and `fxDONOTUSEurl` at upstream `https://github.com/ESCOMP/CDEPS.git` — that commit
    is reachable in upstream CDEPS (verified by fetch), and the NVP branch has these two
    fields swapped (fork URL parked in `fxDONOTUSEurl`). Standing caveat: the
    `ccs_config` fork pointer must be reverted or upstreamed before any merge to master.
  - **Categories.** Use the NVP branch's scheme verbatim — `fates` plus `fates_nvp`,
    `fates_nvp_short`, `fates_nvp_long`, `fates_nvp_nonvp`, `fates_nvp_short_nonvp`,
    `fates_nvp_long_nonvp`. No new `fates_moss` category. Short = `Ld5`, long = `Ly2`;
    ~~the `*_nonvp` categories hold the `FatesNvpOff` tests, which arrive in Task 5.~~
    **Superseded 2026-08-24 (Sam):** there is no `FatesNvpOff` — moss-off simply means "no
    moss testmod", so the `*_nonvp` categories hold plain `FatesALP2*` entries. See Task 5
    Step 0(e).
  - **Testmod names.** Keep the NVP branch's names verbatim (`FatesNvp`, `FatesALP2*`); do
    **not** rename to `FatesMoss*`. (`FatesNvpOff` was in this list; dropped 2026-08-24.)
  - **Testdata.** Verified present on derecho's `$DIN_LOC_ROOT`
    (`/glade/campaign/cesm/cesmdata/cseg/inputdata`): all `fsurdat`
    `surfdata_ALP2_hist_2000_16pfts_c260427*.nc` variants and the default/moss paramfile
    JSONs under `lnd/clm2/testdata/moss/`.
  - **Machines/compilers.** As the NVP entries do: derecho intel, derecho gnu, and izumi
    nag. ~~(Note the NVP branch omits izumi from the `*_nonvp` categories — mirror that.)~~
    **Superseded 2026-08-24 (Sam):** izumi nag carries the same categories as derecho on
    every entry, including the `*_nonvp` suites. Task 5 Step 2's entries follow the new rule;
    Task 0's two existing entries still follow the old one — see Task 5 Step 2.
  - **`use_bedrock`.** Set `use_bedrock = .true.` in **all** `FatesALP2*` testmods — it
    matters for running at this site — and **not** in `FatesNvp`. Task 5 must drop the
    `use_bedrock` line when it ports `FatesNvp`.
  - **`.gitignore`.** Add `.worktrees/` (done, under "REMOVE BEFORE MERGE").
  - **Finding for later tasks.** CIME keys baselines by full test name *including
    testmods*, so none of Task 5's new entries can compare against Task 0's baselines —
    they need baselines of their own, which Sam generates at Task 5 (see Task 5 Step 4(D)).
    Task 0's two plain tests carry no `FatesNvp*` testmod, so `use_fates_moss` takes its
    `.false.` default: those are the b4b sentinel for Tasks 1–4. (This bullet said
    "`FatesNvpOff` tests" until 2026-08-24; that testmod was dropped.)
  - Forward check: `FatesNvp` does not exist on this branch yet — it arrives (adapted) in
    Task 5 along with the remaining NVP-branch tests, without the `FatesNvpOff` that NVP
    pairs it with. Task 0's two
    baseline tests reference only `FatesColdSatPhen` + `FatesALP2Bare{,Grass}`.
- [x] **Step 1: copy the two testmod dirs** from the NVP worktree (each is a two-line
  `user_nl_clm` with only `fsurdat` and `fates_paramfile`, no `include_user_mods`), and
  add `use_bedrock = .true.` to each per Step 0. **Do NOT carry over the
  `fates_paramfile` line.** Every `fates_params_default.c*.json` under
  `$DIN_LOC_ROOT/lnd/clm2/testdata/moss/fates_paramfile/` is, despite the name, a
  15-PFT NVP-flavoured file whose 15th PFT sets
  `fates_allom_fnrt_prof_mode = 4` ("no roots (NVP)") — a mode that exists only in
  NVP-branch FATES. Our FATES pin implements modes 1–3 only, and `btran_ed` loops
  `do ft = 1,numpft` over **every** PFT on the parameter file regardless of what the
  surface dataset contains, so any vegetated patch aborts in `set_root_fraction`
  ("An undefined root profile type was specified"). Omitting the line lets the CTSM
  namelist default apply — the in-repo `src/fates/parameter_files/fates_params_default.json`
  (14 PFTs, all mode 3), which is version-locked to the FATES pin and is what every
  other FATES test uses. This is also what a no-moss baseline test *should* use.
- [x] **Step 2: update submodules.** Edit `.gitmodules` (`ccs_config`: url + fxtag;
  `cdeps`: fxtag only — see Step 0) and check out the corresponding submodule commits.
- [x] **Step 3: testlist entries.** Add the Bare and BareGrass tests (grid `1x1_ALP2`,
  compset `I2000Clm60FatesSpRsGs`, testmods `clm/FatesColdSatPhen--clm/FatesALP2Bare`
  and `...BareGrass`), machines/compilers/categories per Step 0. These are new
  constructions, not ports: every ALP2 entry on the NVP branch composes `FatesNvp` or
  `FatesNvpOff` (a testmod we do not port), so there is no no-moss ALP2 test there to copy. Model the `<machines>`
  and `<options>` blocks on the NVP branch's `FatesNvp--FatesALP2Bare{,Grass}` entries
  (NVP lines 4972, 4989), minus the `FatesNvp` testmod.
- [x] **Step 4: reviews, then commit** ("Add ALP2 bare and bare+grass baseline testmods
  and tests"). During post-commit review, Sam (optionally) runs the two tests and
  generates baselines from them; expected outcome is that both PASS at base code. Sam
  owns the baseline tag and its naming convention — Claude does not write the
  `run_sys_tests` invocations and does not need to know the tag.
