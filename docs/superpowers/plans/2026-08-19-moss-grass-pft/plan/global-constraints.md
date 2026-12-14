## Global Constraints

- **All new scalar settings — switches and science constants — go on the CTSM namelist**
  (`clm_inparm` → `set_fates_ctrlparms` `hlm_*`), never the FATES parameter file. Only
  array parameters (per-PFT, per-litterclass) go on the FATES parameter file. (Spec §8.)
- **`use_fates_moss = .false.` must be bit-for-bit with baseline**, including unchanged restart
  and history file shapes with a standard 6-litterclass parameter file. (Spec §10.) The one
  deliberate exception is the ESCOMP/CTSM#4198 cherry-pick (Task A of
  `2026-10-02-moss-fwet-subdaily.md`), which changes answers for every FATES run; after it,
  "baseline" means one generated after that change.
- **All existing CTSM/FATES conservation (balance) checks remain fatal** and must pass
  with `use_fates_moss` on and off. (Spec §5, §10.)
- `use_fates_moss` + `use_fates_planthydro` is a fatal namelist error. (Spec §5.)
- Target configuration: nocomp fixed-biogeography, SPITFIRE on. Choices must not
  foreclose full-competition mode. (Spec §2.)
- Fortran code follows surrounding CTSM/FATES style (naming, `_r8` literals, `endrun`
  with `fates_log()`/`iulog` messages).
- **Commits contain no unnecessary churn.** Touch only lines the change requires: no
  whitespace-only edits, no reflowing or re-indenting untouched code, no reformatting
  neighboring lines. In particular, do **not** re-align a block's `=`, `::`, or trailing
  comments just because a new line is longer or shorter — Sam does not care about
  preserving column alignment, and a realigned block buries the real change in the diff.
  Prefer adding a line that fits the existing alignment loosely over adjusting others.
- New moss history variables register **unconditionally** in
  `main/FatesHistoryInterfaceMod.F90` (`use_default='active'`, `hlms='CLM:ALM'`; patch→site
  averaging per existing helpers), each carrying a
  `! TODO: Before merge, change these to default 'inactive'` comment. This means a moss-off
  run's history file gains these fields too (populated with 0, since the underlying patch
  members are only ever written when `hlm_use_moss==itrue`) — Sam confirmed on 2026-09-01 that
  this is the right call for new fields, and that the `TODO` comments mark a required pre-merge
  sweep: every one of them must be revisited (flip the default, or reconsider the guard) before
  this branch merges. The first task to add one (Task 6, FATES `8bdc97783`) establishes the
  pattern; later tasks follow it. **Every task that adds a moss-specific history variable also
  adds it to the output list (`hist_fincl`) in the `FatesNvp` testmod's `user_nl_clm`, in that
  same task — using the append form `hist_fincl1 += 'VAR'`, never a plain assignment.** CIME
  applies testmods in order and later ones win (`cime/CIME/user_mod_support.py`), and the
  nocomp test composes `FatesNvp` after `clm/Fates`, which sets `hist_empty_htapes` plus the
  ~23-variable FATES list. A plain assignment would silently wipe `FATES_FUEL_AMOUNT`,
  `FATES_BURNFRAC` and the rest — on the only test that runs SPITFIRE, while looking harmless
  on the SP tests.
- Reference implementations to harvest are on `ctsm5.4.028_nvp` — a branch on the
  **`huitang-earth`** remote (`https://github.com/huitang-earth/CTSM.git`), *not* on
  `origin`; worktree at `.worktrees/nvp`, created 2026-08-19 at branch tip `997cb054a`.
  `git fetch huitang-earth ctsm5.4.028_nvp` also brings FATES commit `33640d372` into
  `src/fates`'s object store (it is not there beforehand); view files with
  `git -C src/fates show 33640d372:<path>`.
