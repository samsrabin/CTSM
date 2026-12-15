# Review of the moss dbh-as-height overlay plan

This reviews the plan in `docs/superpowers/plans/2026-12-14-moss-dbh-as-height-overlay/plan/` as of CTSM commit `11c6cd364`, with its code citations checked against FATES `aad460bd8`. The plan was first reviewed at `99b9eef5c`, and the review was then updated for commits `bae351feb` and `11c6cd364`, which changed the plan; the plan's spec is now `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md`. Every step of every task was checked under five numbered checks: (1) cited code, that each claim about existing code is true; (2) proposed code, that the proposed code, interfaces, and tests are correct and sufficient for the task's goal; (3) expected to change, that each task that can change answers states what changes and how, completely and correctly; (4) sourced numbers, that every number has a followable source and correct arithmetic; and (5) line numbers, that the plan does not cite line numbers. Scientific validity of the plan's decisions was out of scope. Each `Rn-Fk` finding was checked against the code by a second, independent reviewer; the `U1-Fk` findings, added in the update, were not. A finding that the update resolved or partly resolved ends with a Status bullet.

Severities (the table counts open findings by severity, partly resolved ones included, and resolved findings separately):

- **blocking:** an implementer following the plan would produce wrong code, insufficient code, or a failing build.
- **significant:** the plan says something false or incomplete that an implementer would likely catch, or a wrong or missing expected change.
- **minor:** neither of the above.

| Task | Blocking | Significant | Minor | Open | Resolved |
| --- | --- | --- | --- | --- | --- |
| Plan-wide | 0 | 0 | 1 | 1 | 0 |
| 1 | 0 | 1 | 1 | 2 | 0 |
| 2 | 1 | 6 | 5 | 12 | 0 |
| 3 | 0 | 5 | 8 | 13 | 1 |
| 4 | 0 | 0 | 6 | 6 | 0 |
| 5 | 1 | 7 | 6 | 14 | 0 |
| 6 | 2 | 5 | 8 | 15 | 2 |
| 7 | 1 | 1 | 4 | 6 | 0 |
| 8 | 0 | 5 | 4 | 9 | 0 |
| 9 | 0 | 3 | 3 | 6 | 0 |
| 10 | 0 | 5 | 7 | 12 | 0 |
| 11 | 0 | 2 | 1 | 3 | 0 |
| 12 | 0 | 1 | 3 | 4 | 0 |
| 13 | 0 | 2 | 2 | 4 | 0 |
| **Total** | **5** | **43** | **59** | **107** | **3** |

## Plan-wide pages

### U1-F1. `design-history.md` says `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` carries the Table 2 decisions in §5.6 and §5.7, but most of the A-labelled ones are elsewhere

- **Where:** `design-history.md`, "The spec carries its decisions in §5.6 and §5.7, under the same labels."
- **Severity:** minor
- **Check:** cited code
- **Finding:** Of the labels in `docs/brainstorming/2026-11-12-moss-dbh-as-height-overlay-review-druel-param-equivalents.md`, only the B labels and A7 are decided in `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.6 and §5.7. A1 is in §5.1, A2 in §5.2, A3, A4, A5, and A8 in §5.3, and the C labels in §2 and §5.6. A reader who looks up a label's decision in §5.6 and §5.7 misses most of the A-labelled ones.
- **Evidence:** `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.1, "Evergreen is Druel's own choice and is used (A1; Sam, 2026-12-04)"; §5.2, "Reproduction is 5% of growth (A2; Sam, 2026-12-04)"; §5.3, "values reconfirmed in the Table 2 pass as A3 and A5, with `k_l_max` changed as A4" and "(A8; Sam, 2026-12-04)"; §2, "Druel's root profile (C1), hydric stress response (C2, C3), moss thermal layer (C4), and LAI ceiling (A8)".
- **Suggested fix:** "`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` carries its decisions under the same labels, the A labels mostly in §5.1 to §5.3 and the B and C labels in §5.6 and §5.7."

No findings under checks 2, 3, 4, and 5 in the plan-wide pages the commits changed (`global-constraints.md`, `overview.md`, `review-focus.md`, `self-review.md`, `design-history.md`); `self-review.md`'s §5.4 mapping is part of U1-F7.

## Task 1: Ask Druel et al. about the conductance term's VPD parameters

### R7-F1. No step records Druel et al.'s reply, although Task 13 is gated on it and reads its content

- **Where:** Task 1, `task-01.md`, "Produces: the date the message was sent, recorded in Step 1, and later the reply, which Task 13 Step 0 checks for"; `task-01-step-01.md`, "The orchestrator records the date here when Sam reports it"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** Task 1 claims to produce "later the reply", but its only recording step records the date the message was sent. No step says where the reply's arrival, or what it says, is written down. Task 13 consumes both: Step 0 ("If Druel et al. have not replied to Task 1, stop and wait") needs to know whether a reply exists, and Steps 5 ("With Druel et al.'s reply, settle a₁ and b₁") and 6 ("If the reply shows the paper's runs used 0.05 d⁻¹") need its answers on b₁, on the VPD reached, and on `k_l_max`. Task 13 will run in a later session, possibly months on, and an orchestrator there has nothing in the plan to read.
- **Evidence:** `task-01-step-01.md` is the only step that records anything; `task-13-step-00.md`, `task-13-step-05.md`, and `task-13-step-06.md` as quoted.
- **Suggested fix:** Add to `task-01-step-01.md` (or a Step 2 run by Sam) that, when Sam reports a reply, the orchestrator records in this plan the date it arrived and its answer to each of the three Step 0 points (which b₁ and a₁ their runs used and what the text meant; whether their runs reached a VPD of 2.07 kPa; which `k_l_max` their runs used), and that Task 13 Step 0 checks that record.

### R7-F2. Step 0 paraphrases the paper's VPD sentence in the one way that dissolves the contradiction it asks about

- **Where:** Task 1, `task-01-step-00.md`, "a₁ and b₁ were chosen so that conductance is almost independent of VPD"
- **Severity:** minor
- **Check:** cited code
- **Finding:** The paper's sentence names `fvpd`: `docs/brainstorming/2026-11-12-moss-dbh-as-height-overlay-review.md` quotes it as "We thus defined the coefficients a1 and b1 (see Table 2) so that the VPD dependence of leaf stomatal conductance fvpd in Eq. (2) is almost independent of VPD". The same review identifies the only reading that reconciles b₁ = 0.41 with the text as one where the sentence describes total conductance, since a large b₁ shuts off the assimilation term and leaves conductance near g₀. Paraphrasing the sentence as "conductance is almost independent of VPD" states that reconciling reading as the paper's claim, so bullets built on it would invite the reply that there is no contradiction.
- **Evidence:** `docs/brainstorming/2026-11-12-moss-dbh-as-height-overlay-review.md`, decision 6a: the quoted sentence, and "The one reading that could reconcile the text is that it describes total conductance ... that reading still contradicts a sentence that names `fvpd`".
- **Suggested fix:** Quote the sentence verbatim in the bullet, and add the point that the supplement's search range for b₁ (0.15 to 0.45, `docs/brainstorming/2026-11-12-moss-dbh-as-height-overlay-review.md`, decision 6a) lies wholly above the grass 0.14, so the fit could not have produced a flatter `fvpd` than grass's.
- **Note:** The plan's paraphrase follows the looser wording of `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` ("Druel et al.'s text says a₁ and b₁ were defined so that the VPD dependence of conductance is almost independent of VPD", §5.6, the "b₁ is under question" bullet), but drops even "the VPD dependence of".

No findings under checks 3, 4, and 5.

## Task 2: Make the shared paths safe for zero storage and a zero crown-area exponent

### R1-F1. The two new `.pf` files cannot each initialize FATES globals the way the phase-3 test does, because they share one executable and the initializers abort on a second call

- **Where:** Task 2, `task-02-step-01.md`, "running phase 1 of `DailyPRTAllometricCarbon` on a cohort built as the phase-3 test builds one"; `task-02.md`, "Test (new): `testing/tests/unit/moss_overlay_test/` with `CMakeLists.txt`, `test_MossCrownAreaInverse.pf`, and `test_MossStorageRefill.pf`"
- **Severity:** blocking
- **Check:** proposed code
- **Finding:** The plan puts two `.pf` files in one test directory, which `add_pfunit_ctest` links into one executable, and tells the writer to build cohorts "as the phase-3 test builds one". The phase-3 test guards its one-time setup with a module-level `logical, save :: globals_initialized` and calls `ReadParameters` and `InitializeGlobals` behind it. Copied into two `.pf` modules, that gives two independent flags, so the second suite to run calls both routines a second time, and both allocate allocatables with no guard. The whole executable then aborts with `forrtl: severe (151): allocatable array is already allocated`. The crown-area suite needs only `ReadParameters`, but that alone is enough to cause the abort. Tasks 3, 5, 6, 7, and 10 add more `.pf` files to the same directory, so the problem grows with every task that inherits the layout. The plan also does not say that the new `CMakeLists.txt` needs the `FATES_MOSS_PARAM_FILE` compile definition the phase-3 directory uses to find the moss file.
- **Evidence:** `testing/tests/fortran_shr/FatesFactoryMod.F90`, `InitializeGlobals`: `allocate(element_list(num_elements))`, where `element_list` is `integer, allocatable, public` in `parteh/PRTGenericMod.F90`. `testing/tests/fortran_shr/FatesUnitTestParamReaderMod.F90`, `ReadParameters`: it calls `TransferParamsPRT`, whose `allocate(prt_params%vascular(num_pft))` is unguarded (`parteh/PRTParamsFATESMod.F90`), and `param_derived%Init`, whose `allocate(this%jmax25top(numpft,nleafage))` targets an allocatable (`main/FatesParameterDerivedMod.F90`). The phase-3 test's own comment says "Neither may run twice in one executable: InitializeGlobals allocates module arrays without a guard." `moss_prt_phase3_test/CMakeLists.txt` has `target_compile_definitions(MossPrtPhase3 PRIVATE FATES_MOSS_PARAM_FILE=...)`. No existing FATES unit-test directory has more than one `.pf` file that reads parameters.
- **Suggested fix:** Have Step 1 create one shared, once-per-executable fixture for `moss_overlay`, and require every `.pf` in that directory, now and in later tasks, to use it. Options: a plain Fortran helper module in `moss_overlay_test/`, listed in its `CMakeLists.txt`, that holds the single `initialized` flag and calls `ReadParameters` and `InitializeGlobals`; or making `InitializeGlobals` idempotent in `tests/fortran_shr/`. `ReadParameters` would also need to become idempotent or be called only through the helper. Have each suite's `setUp` still write every in-memory parameter override it depends on, since the suites share `prt_params`. State that `moss_overlay_test/CMakeLists.txt` defines `FATES_MOSS_PARAM_FILE` as the phase-3 one does.
- **Note:** At the test commit the red-first traps (R1-F4) kill the executable first and hide this abort, so it first shows at Step 2, where the implementer may not edit a test file to fix it.

### R1-F2. The FATES branch is never created, and Task 2 Step 1 makes the plan's first FATES commit

- **Where:** Task 2, `task-02-step-00.md` (the whole step); `task-02-step-01.md`, "Commit the tests alone, in FATES."
- **Severity:** significant
- **Check:** proposed code
- **Finding:** The plan's Process says FATES work goes on a new FATES branch, `moss-dbh-as-height-overlay`, "created from the tip of `daily-wetness-proxy` (`5597c5222`) before the first FATES commit". Task 2 Step 1 makes that first commit, but neither Step 0 nor Step 1 creates the branch. Under this project's dispatch rules, the test-writing agent receives only its task text and the Global Constraints, not the Process section. It would therefore commit onto whatever is checked out. In `src/fates` today that is `daily-wetness-proxy`, and no `moss-dbh-as-height-overlay` branch exists.
- **Evidence:** `execution-process.md`, "FATES work is committed on a FATES branch of the same name, created from the tip of `daily-wetness-proxy` (`5597c5222`) before the first FATES commit." `git -C src/fates branch --show-current` prints `daily-wetness-proxy`. `git branch --list "moss-dbh*"` prints nothing.
- **Suggested fix:** Add to Task 2 Step 0 (orchestrator): create and check out the FATES branch `moss-dbh-as-height-overlay` at `5597c5222` before dispatching Step 1, leaving the uncommitted phase-3 test files in place.

### R1-F3. Two named mutations target code that Step 2 writes, so the Step 1 test writer cannot run them

- **Where:** Task 2, `task-02-step-01.md`, "its mutation makes the new zero-exponent return unconditional" and "its mutation raises the floor to a value above the target"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** Step 1 runs before the implementer, but the mutations it names for both green-throughout mirrors change code that only Step 2 adds: the zero-exponent return in `carea_2pwr` and the `nearzero` floor in the refill. At the Step 1 test commit there is nothing to mutate. The plan does not say who runs these mutations, at which commit, or whether they are committed and then reverted after Step 2's implementation commit. The test writer would have to invent that, or substitute a different mutation. The forward test `carea_forward_zeroExponent_isFootprintAtAnyDbh` "owes a mutation" but none is named.
- **Evidence:** `task-02-step-02.md` adds both constructs ("Floor the divisor ... `store_c / max(target_store_c, nearzero)`"; "set `dbh = fates_unset_r8` and return before the division"). At `aad460bd8`, `carea_2pwr` has no early return, and the refill reads `store_target_fraction  = max(0.0_r8, store_c/target_store_c )`.
- **Suggested fix:** State that these two mutations run after Step 2's FATES commit, by the implementer or a named reviewer, and are committed, shown red, and reverted. Alternatively, give Step 1 mutations it can run against today's code. For the crown-area mirror, for example, make `carea_2pwr`'s inverse return `fates_unset_r8` unconditionally. For the refill mirror, replace `target_store_c` in the fraction with a larger constant. Name one mutation for the forward test as well, for example dropping `crown_area_to_dbh_exponent` from the forward power.

### R1-F4. Both red-first tests abort the whole `moss_overlay` executable, so one run at the test commit cannot show the second test red or the mirrors green

- **Where:** Task 2, `task-02-step-01.md`, "Red-first: today the division by zero traps under the harness's `-fpe0` build, and the abort is the red." and "Red-first: the 0 ÷ 0 traps today."; "Run `run_unit_tests.py -t moss_overlay` ... confirm the new tests ran."
- **Severity:** significant
- **Check:** proposed code
- **Finding:** A `-fpe0` trap kills the process; it does not fail a single test. At the test commit, `moss_overlay` aborts at the first red-first test it reaches. Every test after that one in run order produces no result, and that always includes the other red-first test. If the tests run in the order the plan lists them, the crown-area zero-exponent test runs first, so no other test produces a result. The writer cannot show the second red, cannot show the mirrors green at the test commit (the invariance evidence the skill asks for), and cannot "confirm the new tests ran". `run_unit_tests.py -t` selects an executable, not a test.
- **Evidence:** `carea_2pwr` at `aad460bd8`: `dbh = (c_area / spreadterm) ** (1./crown_area_to_dbh_exponent)` divides by zero when the exponent is 0. Phase 1 at `aad460bd8`: `store_c/target_store_c` is 0 ÷ 0 when both are 0. The pFUnit 4.8.0 library the harness links (`PFUNIT-4.8/lib/libfunit.a` under `/glade/campaign/cesm/cesmdata/tools/pFUnit/pFUnit4.8.0_derecho_Intel2023.2.1_noMPI_noOpenMP/`) contains a `--filter` option.
- **Suggested fix:** Tell the writer to run the `moss_overlay` executable directly, once per test, with `--filter <test name>` (or `-v` to attribute the abort). Record a separate abort, with its `forrtl` error number and traceback, for each red-first test, and a green result for each other test, at the test commit.

### R1-F5. As specified, the storage-refill mirror can pass even if the divisor is wrong, so its mutation may never redden

- **Where:** Task 2, `task-02-step-01.md`, "`phase1_positiveStorageTarget_refillUnchanged`: a mirror on a grass column with a positive target and storage below it"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** The refill flux is `min(store_below_target, carbon_balance × max(exp(−f⁴) − exp(−1), 0))` with `f = store_c ÷ target`. Two setups allowed by "storage below it" make the flux independent of the divisor, so changing the divisor (the floor mutation, or any wrong floor) does not change it:
  - Storage of 0 gives `f = 0` whatever the divisor is.
  - A balance large enough that `store_below_target` is the minimum makes the exponential term irrelevant. At storage = half the target, `exp(−0.0625) − exp(−1) ≈ 0.5715`, so `store_below_target` wins whenever the balance exceeds `0.5 ÷ 0.5715 ≈ 0.875` of the target.

  The plan specifies neither the storage value nor the balance.
- **Evidence:** Phase 1, `case(1)` of `DailyPRTAllometricCarbon` at `aad460bd8`: `store_c_flux = min(store_below_target,carbon_balance * max(exp(-1.*store_target_fraction**4._r8) - exp( -1.0_r8 ),0.0_r8))`. The arithmetic is above.
- **Suggested fix:** Require `0 < store_c < target_store_c`, and a balance small enough that the exponential term sets the flux. Say this in the test's comment. Also require the grass cohort to have leaves on, so that a deciduous habit does not reach the dormant branch, which raises `target_store_c`. The grass columns in the moss file have `fates_phen_leaf_habit` 2 and 3.
- **Note:** Of the grass columns, only `fates_phen_leaf_habit` 3 (`ihard_stress_decid`) can set `is_hydecid_dormant`, the flag that adds `max(0.0_r8,carbon_balance)` to `target_store_c`. Habit 2 cannot. "Leaves on" covers both.

### R1-F6. The example phase-3 mutation can redden only the leaf-share assertion, not "the 95/5 assertions", and the test's other assertions get no mutation

- **Where:** Task 2, `task-02-step-01.md`, "make `AllomCGrowthDeriv` use `seed_alloc` alone on the mature branch (`PRTAllometricCarbonMod.F90:1077`), commit, show the 95/5 assertions red, and revert"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** The moss column's `seed_alloc` is 0, so the mutation sends the whole gain to leaf. In `RunPhase3AndCheck` the leaf-increment assertion comes first and fails, and pFUnit returns from the test at the first failed assertion. The reproduction-share assertion is therefore never reached, so the 5% side cannot be shown red by this mutation. The routine's remaining green-throughout assertions get no mutation from the plan: dbh on the identity, residual balance, the four zero pools, and the Euler step width.
- **Evidence:** `test_MossPrtPhase3.pf`, `RunPhase3AndCheck`: the assertion order is `message="leaf increment"`, then `message="reproduction increment"`, then the rest. The moss file sets `fates_recruit_seed_alloc` to `0.0` in the moss column, and the test's `test_mossColumn_fileSettings_matchPhase3Assumptions` asserts it. In `AllomCGrowthDeriv` at `aad460bd8`, the mature branch is `repro_fraction = prt_params%seed_alloc(ipft) + prt_params%seed_alloc_mature(ipft)`.
- **Suggested fix:** Say that this mutation reddens the leaf-share assertion. Name further mutations that reach later assertions, for example:
  - A reproduction mutation that leaves the leaf share right: write reproduction as the day's flux rather than adding it. The `repro_start_marker` case catches that.
  - A dbh mutation: perturb the `dbh` update in the phase-3 integration.

  Alternatively, state that one mutation per test routine is accepted for this retrofitted test.

### R1-F7. `PRTDerivedParams()` has nothing to do with phase 1's turnover, and calling it adds another unguarded allocation

- **Where:** Task 2, `task-02-step-01.md`, "call `prt%ZeroRates()` after setting state, and `PRTDerivedParams()` after reading parameters, or phase 1 silently reads uninitialised turnover"
- **Severity:** significant
- **Check:** cited code
- **Finding:** The `ZeroRates` half of the claim holds. The cohort factory leaves `turnover` at `un_initialized` (−9.9e32, a finite number). Phase 1's `max(0.0_r8, leaf_stor_priority*sum(turnover))` therefore silently yields 0, and `ZeroRates` sets turnover to 0. The `PRTDerivedParams` half is false. That routine only allocates and fills `prt_params%organ_param_id`, and phase 1 of `DailyPRTAllometricCarbon` never reads that array. Its readers are nitrogen and phosphorus stoichiometry and retranslocation lookups, and the organ checks in `PRTLossFluxesMod`'s flush and turnover routines, none of which phase 1 calls. The phase-3 test never calls `PRTDerivedParams` and still runs. `PRTDerivedParams` also does `allocate(prt_params%organ_param_id(num_organ_types))` on an allocatable with no guard, which adds another abort-on-second-call to the shared executable (see R1-F1).
- **Evidence:** `parteh/PRTParamsFATESMod.F90`, `PRTDerivedParams`: its body is the `organ_param_id` allocation and fill. Outside that routine, `git grep organ_param_id` at `aad460bd8` finds two kinds of use:
  - `nitr_stoich_p1`/`phos_stoich_p1`/`turnover_*_retrans` lookups, in `EDCohortDynamicsMod.F90`, `EDPhysiologyMod.F90`, `PRTAllometricCNPMod.F90`, the factory's nitrogen and phosphorus cases, and others.
  - `organ_param_id(organ_id) < 1` checks in `PRTLossFluxesMod` (`PRTPhenologyFlush`, `DeciduousTurnoverSimpleRetranslocation`, `MaintTurnoverSimpleRetranslocation`).

  `PRTAllometricCarbonMod.F90` has no reference to `organ_param_id` or to `PRTLossFluxesMod`. `parteh/PRTGenericMod.F90`, `InitializeInitialConditions`: `this%variables(i_var)%turnover(:)  = un_initialized`. `ZeroRates`: `this%variables(i_var)%turnover(:)  = 0.0_r8`.
- **Suggested fix:** Drop `PRTDerivedParams()` from the instruction and keep "call `prt%ZeroRates()` after setting state, or phase 1 silently reads the factory's `un_initialized` turnover".

### R1-F8. The exemption test has no red or green label and no mutation, and the CNP startup stop gets no test even though the harness can assert an `endrun`

- **Where:** Task 2, `task-02-step-01.md`, "**Exemption test**, only if Step 0 found `terminate_cohorts` reachable: a moss cohort with storage 0 and positive leaf survives a level-2 call, and a grass mirror with storage 0 is terminated as C-starved."; `task-02-step-02.md`, "In `FatesCheckParams`, ... stop with an `endrun` message"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** Every other test in this step is labelled, but the exemption test is not. The moss case is red-first: today `store_c < 1e-10_r8` terminates it. The grass mirror is green-throughout and owes a mutation, for example applying the exemption to every PFT. The CNP stop added in Step 2 has no test, and the plan does not say why. In the FATES unit harness, `endrun` throws rather than exits, so `@assertExceptionRaised` can pin it, as `validate_cohorts_test` does. Without a test, nothing shows that the new stop fires.
- **Evidence:** `terminate_cohorts` at `aad460bd8`: `if ( ( sapw_c+leaf_c+fnrt_c ) < 1e-10_r8  .or.  & store_c  < 1e-10_r8) then`. The `pfunit-tests` skill's FATES companion, "Testing an `endrun` path": the harness links `shr_abort_mod.abortthrows.F90`.
- **Suggested fix:** Label the moss exemption case red-first and the grass mirror green-throughout, with the mutation named. Then either add a `FatesCheckParams` test or say why the stop is left to inspection. The test would set `hlm_parteh_mode = prt_cnp_flex_allom_hyp` and `hlm_use_moss` on, read the moss file, and call with `is_master = .true.`. It cannot match an exact message the way `validate_cohorts_test` does unless the new stop's `endrun` passes a message string of its own. `FatesCheckParams`'s existing stops pass `msg=errMsg(sourcefile, __LINE__)`, which puts a line number in the thrown text. So have Step 2 give the new `endrun` its own `msg` and assert it with `endrun_msg`. Otherwise use `@assertExceptionRaised` with no message, which only shows that some stop fired.

### R1-F9. The interface claim about the crown-area inverse holds only for leaf modes that route through `carea_2pwr`

- **Where:** Task 2, `task-02.md`, "`carea_allom(dbh, nplant, site_spread, ipft, crowndamage, c_area, inverse=.true.)` sets `dbh = fates_unset_r8` when `fates_allom_d2bl2 + fates_allom_blca_expnt_diff` is 0"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** Step 2 guards only `carea_2pwr`, which `carea_allom` calls for leaf modes 1, 2, 3, and 5. Leaf mode 4 goes to `carea_3pwr`, whose inverse also raises to `1.0_r8 / dh2ca_p2` and is not guarded. As written, the interface promises the behavior for every PFT. Moss uses mode 2 after Task 3, so nothing in this plan breaks, but a later task that relies on the stated interface could be misled.
- **Evidence:** `carea_allom` at `aad460bd8`: `case(4)` calls `carea_3pwr`. `carea_3pwr`: `size = ( c_area / dh2ca_p1 ) ** ( 1.0_r8 / dh2ca_p2 )`.
- **Suggested fix:** Qualify the interface: "for leaf modes 1, 2, 3, and 5 (those using `carea_2pwr`)".
- **Note:** The guard in `carea_2pwr` also covers leaf modes 1, 3, and 5. There, `carea_allom`'s `if (capped_allom .and. do_inverse)` block copies `dbh_eff` (now `fates_unset_r8`, which is below `dbh_maxh`) into `dbh`, so the proposed qualification is exact.

### R1-F10. Task 2 makes a statement in `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md` §3 untrue but lists no amendment

- **Where:** Task 2, `task-02.md`, "**Files (FATES ...)**" (Task 2 has no CTSM spec-amendment line)
- **Severity:** minor
- **Check:** proposed code
- **Finding:** The plan's Process says `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md` is amended in the commit of the task whose change makes its text untrue. After Task 2, the `store_c` termination floor no longer applies to moss. `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md` §3 still says moss is subject to "termination floors (`store_c` and number-density minima, which apply in all modes, not just full competition)". Task 3 amends §3 one task later, but the rule places the amendment in Task 2.
- **Evidence:** `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md`, §3, the "Recruit height (`hgt_min`)" bullet. `execution-process.md`, "Spec amendments".
- **Suggested fix:** Add "Modify (orchestrator): `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md` §3, the `store_c` termination-floor clause" to Task 2's files.

### R1-F11. Several numbers in Task 2 carry no source or rationale

- **Where:** Task 2, `task-02-step-03.md`, "crown-area exponent 1.2222"; `task-02-step-01.md`, "a crown area of 0.01 m² for 3 plants", "at dbh 0.7 and at dbh 13", "`blca_expnt_diff` −0.5", "to 1e-12 relative"
- **Severity:** minor
- **Check:** sourced numbers
- **Finding:** "1.2222" is correct, but the plan does not say where it comes from: it is the moss column's `fates_allom_d2bl2` 1.7092 plus `fates_allom_blca_expnt_diff` −0.487 in `fates_params_moss.json`, summed per `carea_2pwr`'s `crown_area_to_dbh_exponent = d2bl_p2 + d2bl_ediff`. The test inputs 0.01 m², 3 plants, dbh 0.7 and 13 cm, exponent offset −0.5, and tolerance 1e-12 have no stated rationale. 0.005 m² is sourced, as the footprint in `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` (§5.1, "The footprint A is 50 cm² (Sam, 2026-11-10, "to start and tuned later"), set as the crown-area coefficient", and §5.7, "the footprint A = 0.005 m²").
- **Evidence:** `parameter_files/fates_params_moss.json`, moss column (`fates_allom_d2bl2` 1.7092, `fates_allom_blca_expnt_diff` −0.487). The arithmetic is 1.7092 − 0.487 = 1.2222.
- **Suggested fix:** Cite the moss file and the sum for 1.2222. For the test inputs, add a clause saying what each is chosen for, for example "two dbh values more than an order of magnitude apart", "any nonzero exponent; 0.5 keeps the round trip exact to rounding", or "1e-12, about four orders of magnitude above double-precision machine epsilon (2.2e-16, IEEE 754 binary64)". Alternatively, mark them as arbitrary test values whose rationale goes in the test's comments.

### R1-F12. Task 2's pages cite line numbers, and one of them is off by one

- **Where:** Task 2, `task-02.md`, `task-02-step-00.md`, `task-02-step-01.md`
- **Severity:** minor
- **Check:** line numbers
- **Finding:** Every line-number reference in Task 2, with whether its claim holds at `aad460bd8` and what to anchor it to:
  - `task-02.md`, "the storage-target fraction in phase 1, `:604`": holds. Anchor: `store_target_fraction  = max(0.0_r8, store_c/target_store_c )` in `DailyPRTAllometricCarbon`, phase 1.
  - `task-02.md`, "before the inverse at `:2676`": holds. Anchor: `dbh = (c_area / spreadterm) ** (1./crown_area_to_dbh_exponent)` in `carea_2pwr`.
  - `task-02.md` and `task-02-step-00.md`, "the storage disjunct at `:367-368`" and "`EDCohortDynamicsMod.F90:367-368`": holds. Anchor: `store_c  < 1e-10_r8` in `terminate_cohorts`.
  - `task-02.md`, "the moss/vascular consistency check at `:1007-1020`": the claim holds, but the block's `end if` is one line later. Anchor: the `if ( (hlm_use_moss == itrue) .neqv. any(prt_params%vascular(1:npft) == ifalse) )` block in `FatesCheckParams`, just before `select case (hlm_parteh_mode)`.
  - `task-02.md`, "fusion's existing fallback (`EDCohortDynamicsMod.F90:887-889`)": holds. Anchor: `if (abs(dbh-fates_unset_r8)<nearzero)` after the `inverse=.true.` call in `fuse_cohorts`.
  - `task-02-step-00.md` and `task-02-step-01.md`, "`PRTAllometricCarbonMod.F90:603-607`" and "the refill formula at `:603-607`": holds. Anchor: the `else` branch of `if( carbon_balance < 0.0_r8 )` in phase 1, from `store_below_target     = max(0.0_r8,target_store_c - store_c)` to `store_c_flux`.
  - `task-02-step-00.md`, "(`:552-555`, `:575-586`)": holds. Anchors: `case(2)   ! "2par_pwr")` with `capped_allom = .false.`, and `if (capped_allom .and. do_inverse) then` in `carea_allom`.
  - `task-02-step-01.md`, "the mature branch (`PRTAllometricCarbonMod.F90:1077`)": holds. Anchor: `repro_fraction = prt_params%seed_alloc(ipft) + prt_params%seed_alloc_mature(ipft)` in `AllomCGrowthDeriv`.
- **Evidence:** Read at `git show aad460bd8:<file>` for each file named above.
- **Suggested fix:** Replace each reference with the anchor given.

No findings under check 3.

## Task 3: Switch moss to the overlay

### R2-F1. The recruit trim is read at nine call sites in two routines, and the second routine is not `UpdateRecruitStoich`

- **Where:** Task 3, `task-03.md`, "The recruit trim is set in five places, not one" and "`UpdateRecruitStoich` at `parteh/PRTParamsFATESMod.F90:1359-1365`"; `task-03-step-03.md`, "use it at the five sites listed in this task's summary"
- **Severity:** significant
- **Check:** cited code
- **Finding:** The plan says five places and then lists six: four allometry calls and the `create_cohort` call in `recruitment`, plus "`UpdateRecruitStoich`". The code in `parteh/PRTParamsFATESMod.F90` that reads `init_recruit_trim` is the function `NewRecruitTotalStoichiometry` (module `PRTInitParamsFatesMod`), and it reads it four times, not once. `UpdateRecruitStoich` is a different routine, in `biogeochem/EDPhysiologyMod.F90`, which calls `NewRecruitTotalStoichiometry` and never reads `init_recruit_trim` itself. `NewRecruitTotalStoichiometry` is also called from `main/EDInitMod.F90` for initial seed stoichiometry. An implementer who searches for `UpdateRecruitStoich` finds a routine with nothing to change, and one who follows "five sites" may change only one of the four stoichiometry calls.
- **Evidence:** `git grep init_recruit_trim aad460bd8` finds, besides the parameter in `main/EDTypesMod.F90` and two `use` lines, exactly nine reads: in `recruitment`, `call bleaf(dbh, ft, crowndamage, init_recruit_trim, efleaf_coh,`, `call bfineroot(dbh, ft, init_recruit_trim, l2fr, effnrt_coh, c_fnrt)`, `call bsap_allom(dbh, ft, crowndamage, init_recruit_trim,`, `call bstore_allom(dbh, ft, crowndamage, init_recruit_trim, c_store)`, and `leaf_status, recruitstatus, init_recruit_trim, 0.0_r8,` in the `create_cohort` call; in `function NewRecruitTotalStoichiometry(ft,l2fr,element_id)`, `call bleaf(dbh,ft,not_damaged,init_recruit_trim, 1.0_r8, c_leaf)`, `call bfineroot(dbh,ft,init_recruit_trim,l2fr, 1.0_r8,c_fnrt)`, `call bsap_allom(dbh,ft,not_damaged,init_recruit_trim, 1.0_r8,a_sapw, c_sapw)`, and `call bstore_allom(dbh,ft,not_damaged,init_recruit_trim,c_store)`. `subroutine UpdateRecruitStoich(csite)` is in `EDPhysiologyMod.F90` and contains `NewRecruitTotalStoichiometry(ft,rec_l2fr_pft,nitrogen_element)`. The "Where it goes in the code" bullet of `docs/brainstorming/2026-11-11-moss-dbh-as-height-overlay.md` as of `99b9eef5c` carries the same misnaming.
- **Suggested fix:** "The recruit trim is read at nine call sites: the four allometry calls (`bleaf`, `bfineroot`, `bsap_allom`, `bstore_allom`) and the `create_cohort` call in `EDPhysiologyMod`'s `recruitment`, and the four allometry calls in `PRTInitParamsFatesMod`'s `NewRecruitTotalStoichiometry` (file `parteh/PRTParamsFATESMod.F90`), which `UpdateRecruitStoich` and `EDInitMod` call." Step 3: "use it at all nine call sites".
- **Status:** resolved in `bae351feb`: `task-03.md` now names all nine reads of `init_recruit_trim`, the four allometry calls in `NewRecruitTotalStoichiometry` (which `UpdateRecruitStoich` calls) among them, and Step 3 uses the trim at every site the summary lists.

### R2-F2. A moss cohort whose leaf reaches the floor is culled the same day, not the next

- **Where:** Task 3, `task-03-step-03.md`, "so a cohort that reaches it is culled as C-starved the next day"
- **Severity:** significant
- **Check:** cited code
- **Finding:** The deficit draw runs in phase 1 inside `ed_integrate_state_variables`. `ed_ecosystem_dynamics` calls `terminate_cohorts` at level 2 later in the same daily call, after recruitment and fusion, and the cohort's `isnew` flag is already false by then, so the leaf + sapwood + fine-root test culls a cohort at the floor the same day. The implementer would write the false "next day" into a code comment. `review-focus.md` item 1 makes the same claim ("the cohort is culled the next day by the leaf test").
- **Evidence:** `main/EDMainMod.F90`, `ed_ecosystem_dynamics`: `call ed_integrate_state_variables(currentSite, bc_in, bc_out )`, then in the patch loop `call terminate_cohorts(currentSite, currentPatch, 2, 10, bc_in )`. `ed_integrate_state_variables` sets `currentCohort%isnew = .false.` after `DailyPRT(phase=3)`. `biogeochem/EDCohortDynamicsMod.F90`, `terminate_cohorts`: `if_level_2: if (.not.currentCohort%isnew .and. level == 2) then` ... `if ( ( sapw_c+leaf_c+fnrt_c ) < 1e-10_r8  .or.  &` ... `termination_type = i_term_mort_type_cstarv`. A floor of 1e-11 kgC is below that 1e-10.
- **Suggested fix:** "so a cohort that reaches it is culled as C-starved by `terminate_cohorts` later the same day". Correct `review-focus.md` item 1 likewise.
- **Note:** Same-day culling assumes the cohort is not first merged by `fuse_cohorts`, which `ed_ecosystem_dynamics` calls between the level-1 and level-2 `terminate_cohorts` calls; the plan's "next day" carried the same assumption, so the suggested fix stands. `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` makes the same "next day" claim, twice in §5.2 and once in §5.9's list of cases the tests must cover. Correcting `task-03-step-03.md` and `review-focus.md` alone would leave the plan contradicting that spec, so it needs the same correction.

### R2-F3. The two green-throughout deficit tests owe mutations of code that does not exist when they are committed, and no step runs them

- **Where:** Task 3, `task-03-step-02.md`, "`phase1_mossSurplus_leafUnchanged` ... Green-throughout; its mutation applies the draw to any nonzero balance" and "`phase1_grassDeficit_drawsFromStorage` ... Green-throughout; its mutation removes the vascular test from the draw"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** Both mutations edit the deficit draw, which Step 3 writes. At the Step 2 test commit there is no draw to mutate, so the test-writing agent cannot produce the evidence the `writing-tests-before-the-implementer` skill requires of a green-throughout test, and under that skill a test with no evidence is cut. No later step (Step 3's implementer, or a reviewer) is told to run these two mutations after the draw lands. The process step the plan inherits ("Mutation checks are committed, shown red, then `git revert`ed") needs someone and a point in the task to do it.
- **Evidence:** `task-03-step-01.md` scaffolds only `dbh_from_bleaf` and `recruit_canopy_trim` ("Do not wire either into any caller yet"); the draw first appears in `task-03-step-03.md`, "**The deficit draw,** in phase 1 of `DailyPRTAllometricCarbon`".
- **Suggested fix:** In Step 2, say the two green-throughout tests are committed with the red ones and their mutation evidence is deferred; in Step 3 (or a new step after it, before Step 4), assign the two mutations to a named agent other than the implementer, committed, shown red on the named assertion, and reverted, after the draw is committed.

### R2-F4. The surplus test's stated mutation is an equivalent mutant: the draw's own "never negative" clamp absorbs it

- **Where:** Task 3, `task-03-step-02.md`, "`phase1_mossSurplus_leafUnchanged` ... its mutation applies the draw to any nonzero balance"; `task-03-step-03.md`, "take `min(−carbon_balance, leaf_c(1) − moss_leaf_floor)`, never negative"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** With a positive balance, `min(−carbon_balance, leaf − floor)` is negative, and Step 3 clamps the draw at 0, so removing only the "negative balance" condition still draws nothing and leaves leaf unchanged. The `dbh_from_bleaf` call the mutation would then make runs on a cohort that the test starts on the identity, so it returns the starting dbh to rounding. The surplus test passes under the mutation, which then proves nothing about the test.
- **Evidence:** Step 3's draw as quoted above; Step 2's setup, "phase 1 on a moss cohort on the identity".
- **Suggested fix:** Mutate both guards at once: draw `min(−carbon_balance, leaf_c(1) − moss_leaf_floor)` for any moss balance, without the sign test or the clamp, so that a positive balance adds itself to leaf; the test's "leaf unchanged" assertion then catches it.

### R2-F5. `test_MossDbhFromLeaf` holds every term but trim at its identity value, so it cannot see three of the four things Step 3 requires the inverse to honor

- **Where:** Task 3, `task-03-step-02.md`, "at trim 1 and at trim 0.8, with `elongf_leaf` 1" and "Apply the overlay parameters ... `d2bl2` 1"; `task-03-step-03.md`, "invert `bleaf` exactly as `bleaf` computes it under leaf mode 2, including `canopy_trim`, `elongf_leaf`, and the crown-damage reduction"
- **Severity:** minor. The gap is in test coverage, not in model answers: moss is the only caller of `dbh_from_bleaf` (Task 3's deficit draw and the non-vascular branch of `EvaluateAndCorrectDBH` in Task 5), and Step 3's own startup check pins every non-vascular PFT to `fates_allom_d2bl2` = 1 and evergreen leaf habit, so the untested `1 ÷ d2bl2` power cannot arise for moss.
- **Check:** proposed code
- **Finding:** The test fixes `elongf_leaf` at 1, the exponent `d2bl2` at 1, and (by not naming it) the crown-damage class at undamaged, where `bleaf` applies no reduction. An inverse that ignores `elongf_leaf`, ignores the crown reduction, or omits the `1 ÷ d2bl2` power passes every case. The `Interfaces` call it "the exact inverse of `bleaf` under leaf mode 2", which Task 5 reuses, so the general case is what the plan promises.
- **Evidence:** `biogeochem/FatesAllometryMod.F90`, `bleaf`: `bl = blmax * canopy_trim`, then `if ( crowndamage > 1 ) then` ... `bl = elongf_leaf * bl * (1.0_r8 - crown_reduction)`, else `bl = elongf_leaf * bl`; `d2blmax_2pwr`: `blmax    = (p1*d**p2) / c2b`. `DamageMainMod`, `GetCrownReduction`: `crown_reduction = ED_val_history_damage_bin_edges(crowndamage)/100.0_r8`.
- **Suggested fix:** Add cases with `elongf_leaf` not 1 (0.5 is exact in binary), with `d2bl2` not 1, and with a crown-damage class above 1 if the fixture can set `ED_val_history_damage_bin_edges`. If it cannot, say so in the test and narrow Step 3 and the `Interfaces` to what is tested. `ED_val_history_damage_bin_edges` is declared `protected` in `EDParamsMod` (`real(r8),protected,allocatable,public :: ED_val_history_damage_bin_edges(:)`), so a test can set it only through the parameter reader, not by assignment.

### R2-F6. Step 2's floor test needs a value that only Step 3 defines and that no scaffold exposes

- **Where:** Task 3, `task-03-step-02.md`, "Leaf ends at the floor Step 3 defines"; `task-03-step-01.md`, "Add `dbh_from_bleaf` ... and `recruit_canopy_trim`"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** Step 2's floor test needs `moss_leaf_floor`, which Step 2 does not name and Step 1 does not scaffold, so at the test commit there is no constant for the test to `use`. The name and value are in `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.2, so a writer given that spec can hard-code 1e-11 kgC, but the test and Step 3 then hold two copies of one constant.
- **Evidence:** `task-03-step-03.md`: "`moss_leaf_floor` is a named constant of 1e-11 kgC". `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.2: "The draw stops at `moss_leaf_floor`, a named constant of 1e-11 kgC, below the 1e-10 kgC leaf + sapwood + fine-root termination threshold." Step 1 creates only `dbh_from_bleaf` and `recruit_canopy_trim`.
- **Suggested fix:** Have Step 1 scaffold `moss_leaf_floor` as a public constant (1e-11 kgC, `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.2) so the test can `use` it, or say in Step 2 that the test carries its own copy with `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.2 as its source. Task 6 also uses the constant (U1-F6).
- **Status:** partly resolved in `bae351feb` and `11c6cd364`: `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` now states the floor's name and value (§5.2), but `task-03-step-02.md` still says "Leaf ends at the floor Step 3 defines" and `task-03-step-01.md` still scaffolds no constant for the test to `use`.

### R2-F7. Moss height does fall in Task 3, on every deficit day, by that day's turnover as well as the draw

- **Where:** Task 3, `task-03-step-06.md`, "Moss height still never falls, because the downward step is Task 5's, so leaf lost to turnover is refilled before growth."
- **Severity:** significant
- **Check:** expected to change
- **Finding:** Step 3's deficit draw sets dbh from the new leaf in phase 1, "so height does not lag a day". The day's leaf-longevity turnover has already been taken from leaf by then, so on a deficit day dbh falls to the leaf left after both the turnover and the draw, and height is recomputed from dbh the same day. Only on days with a non-negative balance is turnover refilled before growth. `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` expects deficit days to become more frequent under the new SLA (§5.3, "Druel's SLA lowers GPP per gram of leaf (§5.6), which raises the count of NPP ≤ 0 days and of deficit days"), so Sam would see height falls in the nocomp tests and read them as a defect.
- **Evidence:** `main/EDMainMod.F90`, `ed_integrate_state_variables`: `call PRTMaintTurnover(currentCohort%prt,ft, currentCohort%canopy_layer,is_drought)` precedes `call currentCohort%prt%DailyPRT(phase=1)`, and after phase 3, `call h_allom(currentCohort%dbh,ft,currentCohort%height)`. `parteh/PRTAllometricCarbonMod.F90`: `dbh => this%bc_inout(ac_bc_inout_id_dbh)%rval`, so a phase-1 change to dbh is the cohort's dbh.
- **Suggested fix:** "Moss height falls only on deficit days, when the phase-1 draw resets dbh to the leaf left after that day's turnover and the draw; on other days leaf lost to turnover is refilled before growth and height does not fall, because the general downward step is Task 5's."
- **Note:** On a deficit day with zero storage, block III's `allocation_factor = max(0.0_r8,min(1.0_r8,(store_c+carbon_balance)/total_c_demand))` is 0, so no turnover is replaced before the draw.

### R2-F8. The expected change reaches beyond moss variables in the nocomp tests, and not every test that reads the moss file has moss in it

- **Where:** Task 3, `task-03-step-06.md`, "Expected to change: every moss test, in every moss variable; nothing else."
- **Severity:** minor
- **Check:** expected to change
- **Finding:** The `FatesMossParams` tests turn moss on and read the moss file but run on the bare and grass-only surface datasets, which carry no moss, so "every moss test" should be scoped to the tests with moss area. "No test without moss" lists tests expected to stay bit-for-bit, which the main plan's rule excludes from a verify step. The step names other PFTs' values but not the CTSM column fields on the tape (`TSOI`, `SOILLIQ`, `SOILICE`, `SOILPSI`), which change in the nocomp moss tests through moss LAI and height.
- **Evidence:** `cime_config/testdefs/testmods_dirs/clm/FatesNvp/user_nl_clm` adds `hist_fincl1 += 'TSOI'`, `'SOILLIQ'`, `'SOILICE'`, `'SOILPSI'`. `FatesALP2Bare/user_nl_clm` and `FatesALP2BareGrass/user_nl_clm` set `fsurdat` to the `_bare.nc` and `_grass.nc` datasets; only `FatesALP2BareGrassMoss` uses `..._grassmossPft4.nc`. `FatesMossParams/user_nl_clm`: `use_fates_moss = .true.` with the moss parameter file. The SLA change is the A7 decision in `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.6; the crown-area change is `fates_allom_d2ca_coefficient_min` and `_max` going from 0.0408 to 0.005 (`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.7). Main plan `execution-process.md`: "never the ones expected to be b4b".
- **Suggested fix:** "Expected to change: every test whose surface dataset has moss, in every moss variable; in the nocomp tests also the CTSM column fields and the grass PFT, through moss LAI and height; in the SP tests, the moss variables listed below." Delete "no test without moss".
- **Status:** partly resolved in `bae351feb`: "nothing else" is gone and the grass PFT is covered; "every moss test" is still not scoped to tests with moss area, "no test without moss" lists bit-for-bit tests, and the column fields are not named.

### R2-F9. Step 4 must edit the generator's existing slatop entry and rewrite comments the overlay makes false

- **Where:** Task 3, `task-03-step-04.md`, "add named inputs" and "Set the rest of the spec's parameter list ... `fates_leaf_slatop` = `fates_leaf_slamax` = 0.0084, `fates_recruit_seed_alloc_mature` 0.05"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** `MOSS_PFT_OVERRIDES` is a dict literal that already holds `"fates_leaf_slatop": 0.027`. If the implementer adds a second `"fates_leaf_slatop"` key elsewhere in the literal, Python keeps whichever comes last without an error. Several existing comments in the generator become false under the overlay and Step 4 does not say to rewrite them: the slatop entry's "are no-ops" paragraph; "Both seed_alloc (0.0) and seed_alloc_mature (0.25) are inherited from the grass copy and deliberately NOT overridden"; the `fates_allom_dbh_maxheight` paragraph, which says inheriting 20.0 "leaves moss height effectively unbounded under grass's power-law allometry" and that "moss recruits at 2 cm height, about 0.032 cm dbh"; and "Moss (~0.03 cm dbh) would never clear a 3.0 cm threshold". Under the overlay a 2 cm recruit has a dbh of 2 (`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.1, "dbh is mat height in centimeters").
- **Evidence:** `src/fates/tools/make_moss_params.py`, `MOSS_PFT_OVERRIDES`, with the quoted comments in it.
- **Suggested fix:** "Change the existing `fates_leaf_slatop` entry rather than adding another; add `fates_leaf_slamax` and the rest as new keys. Rewrite each comment the overlay makes untrue, including the slatop, `seed_alloc_mature`, `dbh_maxheight`, and repro-threshold comments."

### R2-F10. Step 4's list of stale `LeafBiophysicsMod` citations in the generator misses one

- **Where:** Task 3, `task-03-step-04.md`, "Fix the stale `LeafBiophysicsMod` line citations in its comments (`:2234`, `:2237`, `:1183-1190` ...)"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** The generator also cites "btran_on_ag_none (biogeophys/LeafBiophysicsMod.F90:176)", and at `aad460bd8` that line holds `btran_on_gs_none`, not `btran_on_ag_none`.
- **Evidence:** `biogeophys/LeafBiophysicsMod.F90` at `aad460bd8`: `integer, parameter,public :: btran_on_ag_none  = 0      ! do not apply btran to vcmax or jmax`, which is not on the cited line. `make_moss_params.py`: `# btran_on_ag_none (biogeophys/LeafBiophysicsMod.F90:176): do not`.
- **Suggested fix:** Include it, and see R2-F14 for anchoring all four to names instead of new line numbers.

### R2-F11. Step 0's temperature factor must include the 25-to-20 °C reference term, or the 1% check stops the task for no reason

- **Where:** Task 3, `task-03-step-00.md`, "by FATES's leaf maintenance-respiration temperature factor at 0 °C for the respiration model moss uses"
- **Severity:** minor
- **Check:** cited code
- **Finding:** Step 0 now names the Q10 term but not `fth_f`, the high-temperature inhibition factor that multiplies `ft1_f` in the C3 branch. Taking "the Arrhenius factor" as `ft1_f` alone gives 3.366e-6 gC gN⁻¹ s⁻¹, 15.9% above the 2.905e-6 in `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md`, which trips Step 0's 1% stop for no reason. `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` names the term ("the Arrhenius factor, with its high-temperature inhibition term, normalized to 25 °C", §5.6); the plan dropped it.
- **Evidence:** `biogeophys/LeafBiophysicsMod.F90`, `LeafLayerMaintenanceRespiration_Ryan_1991`: `lmr25top = lb_params%maintresp_leaf_ryan1991_baserate(ft) * (1.5_r8 ** ((25._r8 - 20._r8)/10._r8))`, then for C3 `lmr = lmr25 * ft1_f(veg_tempk, lmrha) * &` / `fth_f(veg_tempk, lmrhd, lmrse, lmrc)`, with `lmrha = 46390._r8`, `lmrhd = 150650._r8`, `lmrse = 490._r8`, `lmrc = 1.15912391_r8`; `rgas_J_K_mol` 8.3144598 and 273.15 K from `main/FatesConstantsMod.F90`. My arithmetic at 273.15 K: `ft1_f` 0.18037, `fth_f` 1.15842, √1.5 1.22474. All three give a factor of 0.25590 and 2.57e-3 ÷ 86,400 ÷ 0.04 ÷ 0.25590 = 2.906e-6, within 0.04% of 2.905e-6. Without `fth_f` the factor is 0.22091 and the baserate 3.366e-6. Inputs: 2.57e-3 and 0.04 from `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.6; 86,400 s d⁻¹.
- **Suggested fix:** "That factor is `1.5 ** ((25 − 20)/10) × ft1_f(tfrz, lmrha) × fth_f(tfrz, lmrhd, lmrse, lmrc)`, from `LeafLayerMaintenanceRespiration_Ryan_1991`'s C3 branch." Step 4 should also say whether the generator recomputes this factor or carries it as a constant with that source.
- **Status:** partly resolved in `bae351feb`: Step 0 now names the Q10 term, but not the high-temperature inhibition factor `fth_f`, and Step 4 still does not say whether the generator recomputes the factor or carries it as a constant.

### R2-F12. Step 3's FATES commit cannot run moss: its startup check rejects the moss file until Step 4's commit

- **Where:** Task 3, `task-03-step-03.md`, "**Startup check,** in `FatesCheckParams` ... Run the unit suites (all green), build, review, and commit FATES"; `task-03-step-04.md`
- **Severity:** minor
- **Check:** proposed code
- **Finding:** At Step 3's FATES commit the moss file still has leaf mode 5, `fates_alloc_store_priority_frac` 0.6, and `fates_trim_limit` 0.3, so the new check aborts every moss run at startup, and `dbh_from_bleaf` would `endrun` on leaf mode 5 if reached. The CTSM pointer does not move until Step 4, so CTSM history is unaffected, but the FATES branch gets a commit where moss cannot run, which a bisect over FATES would land on.
- **Evidence:** `fates_params_moss.json` moss column today: `fates_allom_lmode` 5, `fates_alloc_store_priority_frac` 0.6, `fates_trim_limit` 0.3.
- **Suggested fix:** Either commit the startup check with Step 4's parameters, or state in Step 3 that its FATES commit is deliberately not runnable for moss and say so in its commit message.

### R2-F13. `recruit_canopy_trim` gets no unit test, though a red-first one is cheap

- **Where:** Task 3, `task-03-step-02.md` (tests); `task-03-step-01.md`, "`recruit_canopy_trim` returning `init_recruit_trim`"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** The scaffold returns `init_recruit_trim` for every PFT, so a test asserting 1 for the moss column and `init_recruit_trim` for a vascular column would be red-first for moss and green-throughout for the vascular mirror. Without it, the only evidence for the recruit trim is Step 6's system-test reading ("0.5 gC of leaf"), which Sam reads by hand.
- **Evidence:** `task-03.md`, `Interfaces`: "A function `recruit_canopy_trim(ipft)` returning 1 for a non-vascular PFT and `init_recruit_trim` otherwise."
- **Suggested fix:** Add `test_MossRecruitTrim.pf` (or a case in an existing file) to Step 2 with the two assertions above.

### R2-F14. Task 3 cites line numbers throughout

- **Where:** Task 3, `task-03.md`, `task-03-step-00.md`, `task-03-step-04.md`
- **Severity:** minor
- **Check:** line numbers
- **Finding:** Each reference below, whether its claim holds at `aad460bd8`, and what to anchor it to instead:
  - `task-03.md`, "`PRTAllometricCarbonMod.F90:591-596`": holds. Anchor: in phase 1 of `DailyPRTAllometricCarbon`, block IV, `if( carbon_balance < 0.0_r8 ) then` ... `store_c_flux           = carbon_balance`.
  - `task-03.md`, "`EDPhysiologyMod.F90:2609-2617`": holds. Anchor: the `bleaf`, `bfineroot`, `bsap_allom`, and `bstore_allom` calls under `! calculate live pools` in `recruitment`.
  - `task-03.md`, "the `create_cohort` call at `:2796`": holds. Anchor: `call create_cohort(...)` in `recruitment`, the argument `init_recruit_trim, 0.0_r8,`.
  - `task-03.md`, "`NewRecruitTotalStoichiometry` at `parteh/PRTParamsFATESMod.F90:1359-1365`": holds. Anchor: the four allometry calls in `NewRecruitTotalStoichiometry`, starting at `call bleaf(dbh,ft,not_damaged,init_recruit_trim, 1.0_r8, c_leaf)`.
  - `task-03.md`, "`UpdateRecruitStoich` (`EDPhysiologyMod.F90:3412`)": holds. Anchor: `subroutine UpdateRecruitStoich(csite)`.
  - `task-03-step-00.md`, "the `leaf_c0` snapshot at `:470`": holds. Anchor: `leaf_c0(1:nleafage) = leaf_c(1:nleafage)` in section I.
  - `task-03-step-00.md`, "the turnover replacement (`:556-584`)": holds loosely; the block starts with the `if ( is_hydecid_dormant )` demand branch, before the cited first line. Anchor: section "III.  Prioritize some amount of carbon to replace leaf/root turnover".
  - `task-03-step-00.md`, "the storage draw (`:591-596`)": holds; anchor as above.
  - `task-03-step-00.md`, "`net_alloc` is updated from `leaf_c(1) − leaf_c0(1)` only (`:954-955`)": holds (`icd = 1`). Anchor: `this%variables(leaf_c_id)%net_alloc(icd) + (leaf_c(icd) - leaf_c0(icd))` at the end of `DailyPRTAllometricCarbon`.
  - `task-03-step-00.md`, "CTSM's default (`namelist_defaults_ctsm.xml:2706`)": holds in the CTSM checkout. Anchor: `<fates_leafresp_model           use_fates=".true.">ryan1991</fates_leafresp_model>`.
  - `task-03-step-00.md`, the Q10 term at "`LeafBiophysicsMod.F90:1939`": the claim holds, but the cited line is blank; the statement is on the next line. Anchor: `LeafLayerMaintenanceRespiration_Ryan_1991`, `lmr25top = lb_params%maintresp_leaf_ryan1991_baserate(ft) * (1.5_r8 ** ((25._r8 - 20._r8)/10._r8))`.
  - `task-03-step-00.md`, the Arrhenius factor at "`:1948-1950`": the claim holds, but the cited lines are a blank line, `if (lb_params%c3psn(ft) == c3_path_index) then`, and the comment under it; the product is on the two lines that follow. Anchor: the C3 branch's `lmr = lmr25 * ft1_f(veg_tempk, lmrha) * &` and `fth_f(veg_tempk, lmrhd, lmrse, lmrc)`.
  - `task-03-step-04.md`, "`:2234`, `:2237`, `:1183-1190` are now `:2226`, `:2229`, `:1171-1178`": the new numbers hold at `aad460bd8`, but the instruction writes fresh line numbers into a committed file, and Task 10 edits `LeafBiophysicsMod.F90`, which will shift them. Anchors: `gs0 = max(gsmin0,lb_params%stomatal_intercept(ft)*btran)` and the `else` branch `gs0 = max(gsmin0,lb_params%stomatal_intercept(ft))` in `LeafLayerBiophysicalRates`; the `if ( is_moss )` block that sets `gs = gs0` in `CiFunc`; and, for the citation R2-F10 adds, the `btran_on_ag_none` parameter declaration.
- **Evidence:** as listed, at `aad460bd8`.
- **Suggested fix:** Replace each reference with the anchor given, and have Step 4 replace the generator's line citations with routine names and quoted fragments, not new numbers.

No findings under check 4.

## Task 4: A closed-mat start test

### R3-F1. The testlist entry's categories omit `fates`, which every other moss test entry carries, and the plan gives no wallclock

- **Where:** Task 4, `task-04.md`, "in categories `fates_nvp` and `fates_nvp_long`"; `task-04-step-01.md`, "Write the testmod and the testlist entry as this task's summary and Interfaces say"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** The plan lists only `fates_nvp` and `fates_nvp_long`. Every moss entry in `testlist_clm.xml`, including the cold-start sibling this test is a variant of, is also in category `fates`, so an implementer following the plan would leave the closed-mat test out of the `fates` suite, unlike every other moss test. The plan also gives no wallclock and no `comment` option text; the `ctsm-system-tests` skill says to derive the wallclock from existing entries, and the obvious anchor is the sibling.
- **Evidence:** `cime_config/testdefs/testlist_clm.xml`, the entry `<test name="SMS_Ly2_D_Mmpi-serial" grid="1x1_ALP2" compset="I2000Clm60Fates" testmods="clm/FatesColdNoCompFixedBioGeo--clm/FatesNvp--clm/FatesALP2BareGrassMoss">` has `<machine name="derecho" compiler="intel" category="fates"/>`, `category="fates_nvp"`, `category="fates_nvp_long"`, and `<option name="wallclock">00:30:00</option>`. Every other entry naming `clm/FatesNvp` or `clm/FatesMossParams` also carries `category="fates"`.
- **Suggested fix:** Either add `fates` to the categories or say why the closed-mat test is kept out of it; say the wallclock is the sibling's 00:30:00 and that the `comment` option names the closed-mat start and why the entry exists (the only test that starts moss as a full mat).

### R3-F2. `FatesSetupParamBuild` checks that the modify script can run; it does not make it runnable

- **Where:** Task 4, `task-04.md`, "`include_user_mods` naming `../FatesSetupParamBuild`, which makes the modify script runnable"
- **Severity:** minor
- **Check:** cited code
- **Finding:** `FatesSetupParamBuild/shell_commands` only tests whether `modify_fates_paramfile.py --help` runs, directly or under `conda run -n ctsm_pylib`, and prints advice if it cannot. It does not reliably stop the case either: CIME concatenates the `shell_commands` of a testmod and of every testmod it includes into the case's single `shell_commands` and checks only that script's exit status, and on the no-conda path `main` returns rather than exits, so the including testmod's own commands still run. Its one remedial action, `conda activate ctsm_pylib`, runs inside a `$(...)` subshell and so cannot change the environment of the commands that follow; and the variable it sets in the other branch (`MODIFY_FATES_PARAMFILE`) is not used by `FatesColdPRT2/shell_commands`, which calls `$FATESDIR/tools/modify_fates_paramfile.py` directly. Including it is still right (it is the `FatesColdPRT2` pattern and gives a clear error), but an implementer who takes "makes it runnable" literally may route the modify call through that variable or rely on an activation that never happens.
- **Evidence:** `cime_config/testdefs/testmods_dirs/clm/FatesSetupParamBuild/shell_commands`, routine `main`: `$(conda activate ctsm_pylib)` and `MODIFY_FATES_PARAMFILE="$prefix $MODIFY_FATEST_PARAMFILE"`; its `README.md`: "make sure the user is setup to run the FATES modify param file script". `cime/CIME/user_mod_support.py`, `apply_user_mods`: "add commands from both shell_commands and xmlchange_cmnds to the same file (caseroot/shell_commands)", then `run_cmd_no_fail(shell_command_file, verbose=True)`; `FatesSetupParamBuild/shell_commands`, `main`: `output=$(fatal_error "Can NOT run $MODIFY_FATES_PARAMFILE")` followed by `return $error`. The variable set on the `conda run` path is also built from a misspelled name, `$MODIFY_FATEST_PARAMFILE`, so routing the modify call through it would call nothing.
- **Suggested fix:** "naming `../FatesSetupParamBuild`, which checks at case setup whether the modify script can run and prints advice if not, as `FatesColdPRT2` does; call `$FATESDIR/tools/modify_fates_paramfile.py` directly, as `FatesColdPRT2/shell_commands` does."

### R3-F3. The verify step states that no existing test changes, which the main plan's rule says a verify step should not list

- **Where:** Task 4, `task-04-step-03.md`, "No existing test changes."
- **Severity:** minor
- **Check:** expected to change
- **Finding:** Task 4 cannot change any existing answer, so the step needs only the new test's expected outcome. The sentence restates the bit-for-bit requirement, which the main plan's rule excludes from verify steps.
- **Evidence:** `docs/superpowers/plans/2026-08-19-moss-grass-pft/plan/execution-process.md`: "A task's verify step records only the tests expected to CHANGE, never the ones expected to be b4b".
- **Suggested fix:** Delete the sentence.

### R3-F4. The verify step does not say that the new test has no baseline

- **Where:** Task 4, `task-04-step-03.md`, "Expected: the new test runs to completion."
- **Severity:** minor
- **Check:** expected to change
- **Finding:** A newly registered test has no baseline under the previous tag, so a `--compare` run reports its baseline comparison as failed even when the run completes. The `ctsm-system-tests` skill asks that a change touching the test list prompt the person launching the suite about generating a complete new baseline. The step's expectation ("runs to completion") is right for the RUN phase but silent on the compare phase, which Sam would otherwise read as a failure.
- **Evidence:** `.claude/skills/ctsm-system-tests/SKILL.md`, "Baselines": "Whenever any test is added or changed, a complete new baseline is generated … something to prompt them about when a change has touched the test list".
- **Suggested fix:** Add: "The test has no baseline yet, so its comparison phase has nothing to compare against until a baseline is generated."
- **Note:** CIME's baseline comparison returns `"ERROR {} baseline directory '{}' does not exist"` as a failure (`cime/CIME/hist_utils.py`), so the BASELINE phase is reported FAIL.

### R3-F5. The 4 cm closed-mat height has no stated source

- **Where:** Task 4, `task-04.md`, "so −4 starts a 4 cm mat covering the whole moss patch"
- **Severity:** minor
- **Check:** sourced numbers
- **Finding:** The plan derives the mat's LAI (1.68, from 0.04 m × 5 kgC m⁻³ × 0.0084 m² gC⁻¹, which checks out) and shows it is below `LAI_lim`, but its citation does not lead to the 4 cm. `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.4, which it cites, says only that `initd` = −(height in cm) starts a closed mat of that height. The value and its attribution are in `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.9, as Claude's call, while the plan attributes the paragraph to Sam.
- **Evidence:** `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.4, "Cold start and the closed-mat start": "`initd = −(height in cm)` starts a closed mat of that height with leaf from the identity". `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.9: "The −4 cm start (Claude's call, 2026-12-14) is an LAI of 1.68 at Druel's SLA and ρ, below `LAI_lim`."
- **Suggested fix:** Cite `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.9 for the −4 cm start and attribute it as that file does ("Claude's call, 2026-12-14").
- **Status:** partly resolved in `bae351feb` and `11c6cd364`: `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` now sources the −4 cm start (§5.9), but `task-04.md` cites its §5.4, which gives only the mechanism, and its attribution to Sam can be read as covering −4.

### R3-F6. Line-number references in Task 4

- **Where:** Task 4, `task-04.md` and `task-04-step-00.md`
- **Severity:** minor
- **Check:** line numbers
- **Finding:** Each reference and whether its claim holds at `aad460bd8`:
  - `task-04.md`, "with leaf from the identity (`main/EDInitMod.F90:1337-1356`)": holds. Anchor to `init_cohorts`, the `else ! interpret as initial diameter and calculate density` branch of `if_init_dens` (`dbh = abs(EDPftvarcon_inst%initd(pft))`, `cohort_n = patch_in%area/c_area`), followed by `call bleaf(dbh, pft, crown_damage, canopy_trim, efleaf_coh, c_leaf)` with `canopy_trim = 1.0_r8`.
  - `task-04-step-00.md`, "the negative-density path at `EDInitMod.F90:1337-1356`": holds; same anchor.
- **Evidence:** `main/EDInitMod.F90` at `aad460bd8`, routine `init_cohorts`, as quoted above.
- **Suggested fix:** Replace both with the anchor given.

## Task 5: Height falls with leaf

### R3-F7. The on-target test cannot catch the mutation it names, because its leaf is exactly on target

- **Where:** Task 5, `task-05-step-01.md`, "`correctDbh_mossLeafOnTarget_unchanged`: green-throughout; its mutation removes the `calloc_abs_error` tolerance from the moss test."
- **Severity:** significant
- **Check:** proposed code
- **Finding:** With leaf set exactly on the target (as "on target" reads), `abs(leaf_c − target_leaf_c)` is 0. The mutated test `abs(...) > 0` is then still false, so the branch is not taken and dbh is unchanged under both the real code and the mutation. Even if rounding makes the difference one ulp, `dbh_from_bleaf` returns the starting dbh to rounding, so a toleranced assertion still passes. The setup is a fixed point of the mutated operation (the `designing-unit-test-cases` skill's "a setup the operation under test reproduces unchanged"). To pin the tolerance, leaf has to sit inside it but measurably off target.
- **Evidence:** `biogeochem/EDCohortDynamicsMod.F90`, `EvaluateAndCorrectDBH`: the non-woody test is `if( ( leaf_c - target_leaf_c ) > calloc_abs_error ) then`; `main/FatesConstantsMod.F90`: `calloc_abs_error = 1.0e-9_fates_r8`. With Task 3's `d2bl1` 5e-4 and `c2b` 2 (`task-03-step-02.md`), leaf per cm of dbh is 2.5e-4 kgC, so a leaf 0.5 × `calloc_abs_error` above target moves dbh by 0.5e-9 ÷ 2.5e-4 = 2e-6 cm under the mutation.
- **Suggested fix:** Rename to `correctDbh_mossLeafWithinTolerance_unchanged`; set leaf to the target plus half of `calloc_abs_error` (and, ideally, a second case at minus half), and assert `delta_dbh == 0` and dbh exactly unchanged, so the mutation shifts dbh by a detectable amount.

### R3-F8. The green-throughout tests' mutations target code that does not exist when the tests are committed, and the plan does not say who runs them or when

- **Where:** Task 5, `task-05-step-01.md`, "its mutation removes the `calloc_abs_error` tolerance from the moss test" and "its mutation makes the downward step apply to every non-woody PFT"; "commit the tests alone in FATES"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** Step 1's test writer commits before Step 2 writes the moss branch. The two named mutations (removing the moss test's tolerance; extending the downward step to all non-woody PFTs) both mutate Step 2's code, so the test writer cannot produce them at the test commit, and no later step assigns them. The plan's process says mutation checks are committed, shown red, and then reverted, but Step 2 says only "Run the unit suites, build, review, and commit", and an implementer may not touch tests or their evidence. As written, the green-throughout tests would land with no mutation evidence.
- **Evidence:** `execution-process.md` (this plan): "Mutation checks are committed, shown red, then `git revert`ed." `.claude/skills/writing-tests-before-the-implementer/SKILL.md`: "For every green-throughout assertion: break the thing under test, confirm that specific assertion fails"; the moss branch exists only after `task-05-step-02.md`.
- **Suggested fix:** Add a step after Step 2 in which the test writer (re-dispatched) or a reviewer commits each named mutation against the implemented branch, shows the named test red (for the grass mirror, an `endrun` from `dbh_from_bleaf`, which Task 3 makes stop on any leaf mode but 2, counts as red; the moss file's grass columns have `fates_allom_lmode` 5), and reverts it. Mutating the pre-change code at Step 1 instead does not work: today's non-woody branch reaches `ForceDBH`, whose leaf loop runs only `while( (bl-bt_leaf) > calloc_abs_error ...)`, so neither making the call-site test two-way nor removing its tolerance can move dbh down or move it by less than `calloc_abs_error`, and neither mutation would turn the grass mirror or the within-tolerance test red.

### R3-F9. `correctDbh_mossLeafAboveTarget_stepsUpExactly` is red-first; the code settles the conditional the plan leaves open

- **Where:** Task 5, `task-05-step-01.md`, "Red-first only if `ForceDBH`'s iteration misses that tolerance; otherwise green-throughout with a mutation that drops the moss branch's upward case."
- **Severity:** minor
- **Check:** cited code
- **Finding:** `ForceDBH`'s leaf loop stops as soon as the leaf gap is at most `calloc_abs_error`, an absolute 1e-9 kgC, so at the test's setup it leaves a relative error in dbh far above 1e-12. The test is red-first at the test commit, and the "otherwise" branch (with its mutation that depends on how Step 2 structures the branch) does not arise.
- **Evidence:** `biogeochem/FatesAllometryMod.F90`, `ForceDBH`: `do while( (bl-bt_leaf) > calloc_abs_error .and. dbt_leaf_dd>0.0_r8)` with `dd = step_frac*(bl-bt_leaf)/dbt_leaf_dd` and `step_frac0 = 0.9_r8`. On a linear leaf allometry each accepted step leaves 10% of the gap. At dbh 3 cm and Task 3's `d2bl1 ÷ c2b` = 2.5e-4 kgC cm⁻¹, the target is 7.5e-4 kgC and leaf at 130% is 9.75e-4 kgC; the gap of 2.25e-4 kgC falls below 1e-9 after six steps, at 2.25e-10 kgC, a relative error of about 2.3e-7.
- **Suggested fix:** "Red-first: `ForceDBH` stops at an absolute leaf gap of `calloc_abs_error`, about 2e-7 relative at this setup."

### R3-F10. The tests pin the step only at trim 1 and leaf elongation 1, so a step that ignores the cohort's trim or elongation would pass

- **Where:** Task 5, `task-05-step-01.md`, "build a moss cohort with the phase-3 test's factory" (the phase-3 setup sets `canopy_trim = 1.0_r8` and `efleaf_coh = 1.0_r8`); `task-05-step-02.md`, "set dbh with `dbh_from_bleaf` from `leaf_c`"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** `EvaluateAndCorrectDBH` computes the target with the cohort's `canopy_trim` and `efleaf_coh`, and Step 2 must pass the same two to `dbh_from_bleaf`. At trim 1 and elongation 1 (the identity elements), an implementation that passed literal 1s, or swapped `elongf_stem` for `elongf_leaf` as `ForceDBH`'s own loop does, gives the same answers. Task 3's `dbh_from_bleaf` test covers trim 0.8 for the routine itself but not this call site. Moss trim is pinned to 1 by Task 3's startup check, so this is a guard against future changes, not a current bug.
- **Evidence:** `EvaluateAndCorrectDBH`: `call bleaf(dbh,ipft,icrowndamage, canopy_trim, elongf_leaf, target_leaf_c)`; `ForceDBH`: `call bleaf(d_try,ipft,crowndamage,canopy_trim,elongf_stem,bt_leaf_try,dbt_leaf_dd_try)`; `test_MossPrtPhase3.pf`, `RunPhase3AndCheck`: `this%cohort%canopy_trim = 1.0_r8`, `this%cohort%efleaf_coh = 1.0_r8`.
- **Suggested fix:** Run the downward-step case at a cohort trim other than 1 (e.g., 0.8) as well, asserting dbh = `leaf ÷ (trim × d2bl1 ÷ c2b)`, or say in the test's description that trim and elongation are held at 1 on purpose and where else they are varied.

### R3-F11. Step 1 does not say to add the new `.pf` to `moss_overlay_test/CMakeLists.txt` or to delete the stale driver object

- **Where:** Task 5, `task-05.md`, "Test (FATES): `testing/tests/unit/moss_overlay_test/test_MossDbhCorrection.pf`"; `task-05-step-01.md`, "Run, confirm the new tests ran"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** This is a new `.pf` file in an existing test directory (Task 2 creates it and Task 3 adds to it). It must be added to that directory's `pfunit_sources`, and on an incremental build the suite driver object is stale, so the new file is compiled but never run while the run reports success. Step 1's "confirm the new tests ran" catches the symptom, but the Files list omits the `CMakeLists.txt` edit.
- **Evidence:** `.claude/skills/pfunit-tests/SKILL.md`: "New `.pf` file in an **existing** test directory, even added to `CMakeLists.txt` | **Silently dropped**"; `fates-harness.md`, "`--clean` does not clear a stale driver".
- **Suggested fix:** Add "Modify: `testing/tests/unit/moss_overlay_test/CMakeLists.txt` (`pfunit_sources`)" to the Files list, and in Step 1, "delete the suite's stale driver object before running, and check the executable's `(N tests)` count rose by five."
- **Note:** The "rose by five" count is Step 1's five named tests; it becomes six if R3-F7's optional second within-tolerance case is added as its own test.

### R3-F12. The premise behind the identity script's 1e-5 tolerance is false for the tests it will be run on

- **Where:** Task 5, `task-05-step-03.md`, "exits non-zero above a relative tolerance of 1e-5 (history is written in single precision)"
- **Severity:** significant
- **Check:** sourced numbers
- **Finding:** The nocomp moss tests write tape 1 in double precision: they compose `clm/Fates`, which sets `hist_ndens = 1`. So single-precision rounding is not what the tolerance has to absorb. What does limit agreement is that `EvaluateAndCorrectDBH` (as Step 2 specifies it) leaves leaf off its target by up to `calloc_abs_error` per plant, a relative error of 1e-9 kgC ÷ leaf per plant. That is 2e-6 for a 2 cm recruit and 1e-6 for the 4 cm closed mat, at Task 3's A of 0.005 m² and ρ of 5 kgC m⁻³. The bound scales with 1 ÷ leaf per plant, so 1e-5 covers it only for mats at least 0.4 cm tall: below that, leaf per plant is under 1e-4 kgC and the bound exceeds 1e-5.
- **Evidence:** `cime_config/testdefs/testmods_dirs/clm/Fates/user_nl_clm`: `hist_ndens = 1`; `bld/namelist_files/namelist_definition_ctsm.xml`, `hist_ndens`: "1=double precision"; chain `FatesColdNoCompFixedBioGeo` → `../FatesColdNoComp` → `../FatesCold` → `../Fates` (`include_user_mods` files). Leaf per plant: 0.02 m × 0.005 m² × 5 kgC m⁻³ = 5e-4 kgC; 0.04 m × 0.005 m² × 5 kgC m⁻³ = 1e-3 kgC. Leaf per plant at 0.4 cm: 0.004 m × 0.005 m² × 5 kgC m⁻³ = 1e-4 kgC, and 1e-9 ÷ 1e-4 = 1e-5 (Task 3's A and ρ, `task-03-step-04.md`).
- **Suggested fix:** "a relative tolerance of 1e-5, adjustable by a flag. The tape is double precision in the nocomp tests (`clm/Fates` sets `hist_ndens = 1`); the identity's own slack is that `EvaluateAndCorrectDBH` leaves leaf within `calloc_abs_error` of its target, a relative bound of 1e-9 kgC ÷ leaf per plant: 2e-6 for a 2 cm recruit at Task 3's parameters, and above 1e-5 only for mats under 0.4 cm."
- **Note:** `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` carries the same premise (§5.8, the identity-check bullet, sets the relative tolerance of 1 × 10⁻⁵ "because history is single precision"), so correcting `task-05-step-03.md` alone would leave the plan contradicting that spec; it needs the same correction.

### R3-F13. The identity script is told to detect conditions its stated inputs cannot reveal

- **Where:** Task 5, `task-05-step-03.md`, "It refuses inputs the identity does not cover, naming the reason: more than one non-vascular PFT, an SP run, or a record that is not a single day. It skips days with no moss crown area, flags days where any moss could be above `fates_allom_dbh_maxheight`"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** The script's inputs are the history files and the moss parameter file (`task-05.md`, Interfaces). Two of its required checks have no stated data source among them, so the implementer would have to invent one. (a) "any moss could be above `fates_allom_dbh_maxheight`": the only moss height on the tape is `FATES_MOSS_HEIGHT`, a crown-area-weighted mean, which can sit below the cap while a cohort is above it. A per-cohort or per-size-class field would be needed, e.g., moss in size classes at or above the cap in `FATES_NPLANT_SZPF` (dbh is mat height in cm, so the size bins are height bins), and no such field is on the `FatesNvp` tape. (b) "an SP run": nothing in the listed inputs records `use_fates_sp`.
- **Evidence:** `main/FatesHistoryInterfaceMod.F90`, the moss-height accumulation `ccohort%height * ccohort%c_area / m2_per_ha` normalized by `site_ca_moss` (a mean, not a maximum); `cime_config/testdefs/testmods_dirs/clm/FatesNvp/user_nl_clm` names no size-class field; `clm/Fates/user_nl_clm` sets `hist_empty_htapes = .true.`.
- **Suggested fix:** Name each criterion and its source. For example: flag a day when moss has nonzero `FATES_NPLANT_SZPF` in any size class whose upper edge is above `fates_allom_dbh_maxheight` (a class that can hold a cohort above the cap), and add that field to `FatesNvp` with `hist_fincl1 +=` in this task; detect SP from the case's `lnd_in` (an added argument) or require a flag. Or drop the over-cap flag, and say that any over-cap day shows up as a mismatch. With today's moss cap of 20 cm (`fates_params_moss.json`, `fates_allom_dbh_maxheight`) on a bin edge (`fates_history_sizeclass_bin_edges` 0, 5, 10, 15, 20, 30, ...) this is the same as "lower edge at or above the cap", but `task-13-step-01.md` revisits the cap, and a cap between edges would leave the class that straddles it unflagged under the lower-edge wording.

### R3-F14. "It should pass on every day" fails on any day a fire burns moss, until Task 9

- **Where:** Task 5, `task-05-step-05.md`, "Run `check_identity.py` on the closed-mat test and on the nocomp cold-start moss test: it should pass on every day. A failure means the identity has broken somewhere and is a stop."
- **Severity:** minor
- **Check:** expected to change
- **Finding:** SPITFIRE runs in these tests. Until Task 9, a fire removes a fraction of every surviving moss plant's leaf in `spawn_patches`, which runs after the day's `EvaluateAndCorrectDBH` and before history is written. On a fire day the tape therefore carries the burned leaf with the unburned height, the identity check fails for that record, and the next day's step restores it. Under Step 5's wording that is a stop, though it is expected behavior at this point in the plan. The plan's own evidence is that this has not happened yet: `task-09-step-00.md` says no ALP2 test has ever burned, citing main-plan Task 13 Step 3's 2026-09-07 findings (`FATES_BURNFRAC` zero on every day), and `task-09-step-04.md` expects no system test to burn. So the failure arises only if Tasks 3 to 5 bring the first burn, which the suggested fix makes a non-stop.
- **Evidence:** `main/EDMainMod.F90`, `ed_ecosystem_dynamics`: `call ed_integrate_state_variables(currentSite, bc_in, bc_out )` precedes `call spawn_patches(currentSite, bc_in)`; `biogeochem/EDPatchDynamicsMod.F90`, `spawn_patches`: `leaf_burn_frac = currentPatch%fuel%frac_burnt(fuel_classes%live_moss())` then `call PRTBurnLosses(nc%prt, leaf_organ, leaf_burn_frac)`; `clm/Fates/user_nl_clm`: `fates_spitfire_mode = 1`. `docs/superpowers/plans/2026-08-19-moss-grass-pft/plan/task-13.md`, Step 3 findings: "No fire occurred. `FATES_BURNFRAC` is zero on every day".
- **Suggested fix:** "It should pass on every day without moss burning (`FATES_FUEL_BURNT_BURNFRAC_FC` for the live-moss class is 0); on a day moss burns it fails for that day only, until Task 9 makes fire kill moss rather than defoliate it. A failure on any other day is a stop."

### R3-F15. The verify step omits the change in moss reproduction, the other direct effect of removing the refill

- **Where:** Task 5, `task-05-step-05.md`, "`FATES_MOSS_HEIGHT` now falls on days of leaf turnover and rises with growth."
- **Severity:** significant
- **Check:** expected to change
- **Finding:** Before Task 5, the day's leaf turnover leaves moss leaf below its target, and phase 2 refills it from the day's carbon before phase 3 splits the remainder 95/5. After Task 5 the target is stepped down to the leaf, phase 2 does nothing, and phase 3 splits the whole day's carbon. So on positive-NPP days, moss reproductive carbon, and the seed and recruitment chain it feeds (`FATES_SEEDS_IN_PF`, `FATES_SEED_BANK_PF`, `FATES_RECRUITMENT_PF`, and then `FATES_NPLANT_PF` and `FATES_CROWNAREA_PF`), rises, while leaf per plant grows by less each day. These fields are already on the `FatesNvp` tape, and the step names none of them.
- **Evidence:** `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.2, the "`fates_alloc_store_priority_frac` is 0" bullet: at 0, "steps 2 and 3 do nothing for moss, which has no storage and whose leaf target has already been stepped down to its leaf; so step 4 gets the whole day's NPP and splits it 95/5"; and the downward-step bullet: "After it, leaf equals its target, so phase 2 has nothing to refill"; `parteh/PRTAllometricCarbonMod.F90`, `DailyPRTAllometricCarbon` phase 2 refills leaf below target before phase 3; `FatesNvp/user_nl_clm` lists `FATES_SEEDS_IN_PF`, `FATES_RECRUITMENT_PF`, and `FATES_NPLANT_PF`.
- **Suggested fix:** Add: "Moss seed input (`FATES_SEEDS_IN_PF`) rises on days with positive moss NPP, because no carbon goes to refilling leaf before the 5% is taken; recruitment and moss plant number rise with it."
- **Note:** Phase 1's turnover replacement is `leaf_stor_priority*sum(turnover)`, zero at `fates_alloc_store_priority_frac` 0, so before Task 5 the refill is phase 2's `leaf_below_target`.

### R3-F16. The verify step says the SP moss tests do not change, which the main plan's rule says a verify step should not list

- **Where:** Task 5, `task-05-step-05.md`, "SP moss tests do not change."
- **Severity:** minor
- **Check:** expected to change
- **Finding:** The claim is true: SP runs call `bypass_dynamics` and never reach `ed_integrate_state_variables`, which holds the only call to `EvaluateAndCorrectDBH`. But it lists tests expected to stay bit-for-bit, which the main plan's rule excludes.
- **Evidence:** `main/EDMainMod.F90`, `ed_ecosystem_dynamics`: `if (hlm_use_ed_st3.eq.ifalse.and.hlm_use_sp.eq.ifalse) then` … `call ed_integrate_state_variables(...)` … `else` … `call bypass_dynamics(currentSite,bc_out)`; main plan `execution-process.md`: "never the ones expected to be b4b".
- **Suggested fix:** Delete the sentence.

### R3-F17. Line-number references in Task 5

- **Where:** Task 5, `task-05.md` and `task-05-step-00.md`
- **Severity:** minor
- **Check:** line numbers
- **Finding:** Each reference and whether its claim holds at `aad460bd8`:
  - `task-05.md`, "`EvaluateAndCorrectDBH` runs before `dbh_old` is saved (`main/EDMainMod.F90:594-598`)": holds. Anchor to `ed_integrate_state_variables`, `call EvaluateAndCorrectDBH(currentCohort,delta_dbh,delta_height)` followed by `dbh_old  = currentCohort%dbh`, with `currentCohort%ddbhdt    = (currentCohort%dbh-dbh_old)/hlm_freq_day` after phase 3.
  - `task-05.md`, "(`EvaluateAndCorrectDBH`, the non-woody branch at `:1317-1332`)": holds. Anchor to the `else` branch of `if( prt_params%woody(currentCohort%pft) == itrue)`, which calls `ForceDBH( ..., bl=leaf_c )` when `( leaf_c - target_leaf_c ) > calloc_abs_error`.
  - `task-05-step-00.md`, "(`FatesHistoryInterfaceMod.F90:3062-3068`, `:3114-3117`)": holds; the accumulation covers every non-vascular cohort in every canopy layer, new recruits included. Anchor to the block under "Crown-area weighted mean moss height" (`ccohort%height * ccohort%c_area / m2_per_ha` added to `ih_moss_height_si` when `prt_params%vascular(ft) == ifalse`) and the block under "Normalize crown-area weighted moss height" (division by `site_ca_moss`).
- **Evidence:** the quoted fragments, in `main/EDMainMod.F90`, `biogeochem/EDCohortDynamicsMod.F90`, and `main/FatesHistoryInterfaceMod.F90` at `aad460bd8`.
- **Suggested fix:** Replace each with the anchor given.

### U1-F2. The full-day test calls `PRTMaintTurnover`, which the unit-test library does not compile, so Task 5's test commit cannot build

- **Where:** Task 5, `task-05-step-01.md`, "`fullDay_mossTurnoverThenGrowth_splitHolds`: the day's order on one moss cohort on the identity: `PRTMaintTurnover`, then `EvaluateAndCorrectDBH`, then `DailyPRTAllometricCarbon` (phases 1–3)"; `task-05.md`, Files, "Test (FATES): `testing/tests/unit/moss_overlay_test/test_MossDbhCorrection.pf`"
- **Severity:** blocking
- **Check:** proposed code
- **Finding:** `PRTMaintTurnover` is in `parteh/PRTLossFluxesMod.F90`. The FATES unit-test library is built only from each directory's `CMakeLists.txt` list, and the list for `parteh/` does not include that file. `use PRTLossFluxesMod` in the `.pf` therefore fails to compile, and the compile failure takes the whole `moss_overlay` executable with it, Tasks 2 and 3's tests included. Task 5's Files list no build-list edit. This is the gap R4-F1 found in Task 6, now reached one task earlier.
- **Evidence:** `parteh/CMakeLists.txt` at `aad460bd8` lists only `PRTParametersMod.F90`, `PRTParamsFATESMod.F90`, `PRTGenericMod.F90`, `PRTAllometricCarbonMod.F90`, and `PRTAllometricCNPMod.F90`. `parteh/PRTLossFluxesMod.F90`: `subroutine PRTMaintTurnover(prt,ipft,icanlayer,is_drought)`. That module's `use` statements name only `PRTGenericMod`, `FatesConstantsMod`, `FatesGlobals`, `shr_log_mod`, and `PRTParametersMod`, all already in the library, so adding it to the list is enough.
- **Suggested fix:** Add "Modify (test infrastructure): `parteh/CMakeLists.txt`, add `PRTLossFluxesMod.F90` to the unit-test-only list" to `task-05.md`'s Files, and have Step 1 make that edit in the test commit, since it is test-side. Then Task 6 needs no build-list change for it (R4-F1).

### U1-F3. Built "with the phase-3 test's factory", the full-day cohort aborts in turnover and fails the mass check, so its red at the test commit is not evidence

- **Where:** Task 5, `task-05-step-01.md`, "build a moss cohort with the phase-3 test's factory" and "`CheckMassConservation` passes. Red-first"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** The phase-3 test never runs turnover, so it skips two set-up calls the full-day test needs. (a) `MaintTurnoverSimpleRetranslocation` reads `prt_params%organ_param_id(organ_id)` for every pool, and only `PRTDerivedParams` allocates that array. Neither the phase-3 test nor the shared test fixtures call it, so the read hits an unallocated allocatable, which the harness's `-check pointers` build aborts on. `PRTDerivedParams` allocates without a guard, so it must run once per executable (R1-F1, R1-F7). (b) The factory leaves `val0` and `turnover` at `un_initialized`. Without `ZeroRates()` before `PRTMaintTurnover`, turnover is added to that sentinel and `CheckMassConservation` stops the run. Both failures occur at the test commit, where the test is expected to be red, so the writer could record either one as the red evidence. Neither goes away when Step 2's downward step lands, and the implementer may not edit the test.
- **Evidence:** `parteh/PRTLossFluxesMod.F90`, `MaintTurnoverSimpleRetranslocation`: `if( prt_params%organ_param_id(organ_id) < 1 ) then`. `parteh/PRTParametersMod.F90`: `integer, allocatable :: organ_param_id(:)`. `parteh/PRTParamsFATESMod.F90`, `PRTDerivedParams`: `allocate(prt_params%organ_param_id(num_organ_types))`. No file in `testing/tests/fortran_shr/` or `testing/tests/unit/moss_prt_phase3_test/` calls `PRTDerivedParams` or `ZeroRates`. `parteh/PRTGenericMod.F90`: initialization sets `this%variables(i_var)%val0(:)      = un_initialized`; `ZeroRates` sets `val0(:) = val(:)` and `turnover(:) = 0.0_r8`; `CheckMassConservation` calls `endrun` when `abs(err) > calloc_abs_error`. The `pfunit-tests` skill's flag list for the harness includes `-check pointers`.
- **Suggested fix:** Add to the test: "call `PRTDerivedParams()` once per executable, in the shared fixture (R1-F1), and `prt%ZeroRates()` after setting the cohort's state and before `PRTMaintTurnover`. The red at the test commit is the reproduction assertion failing; an abort or a mass-check stop is not red."

### U1-F4. "Leaf the rest" does not say what leaf's gain is measured from, and measured from the start of the day it fails under any implementation

- **Where:** Task 5, `task-05-step-01.md`, "Reproduction gains `fates_recruit_seed_alloc_mature` × NPP and leaf the rest, to `calloc_abs_error`"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** `PRTMaintTurnover` takes the day's longevity turnover out of leaf before the split. With the downward step, leaf ends the day at start-of-day leaf − turnover + (1 − `fates_recruit_seed_alloc_mature`) × NPP. A writer who measures leaf's gain from the start of the day expects start-of-day leaf + 0.95 × NPP, which is off by the turnover, 1/550 of leaf, many times `calloc_abs_error` at any plausible leaf. That test is red at the test commit, as the plan expects, and stays red after Step 2, so the writer sees nothing wrong and the implementer cannot fix it. Separately, the plan does not say that the red margin is only the reproduction shortfall, `fates_recruit_seed_alloc_mature` × the turnover, which exceeds `calloc_abs_error` only above a minimum leaf.
- **Evidence:** `MaintTurnoverSimpleRetranslocation`: `base_turnover(leaf_organ) = years_per_day / leaf_long` and `prt%variables(i_var)%val(i_pos)      = prt%variables(i_var)%val(i_pos)      - turnover_mass`. `years_per_day` is 1 ÷ 365 (`main/FatesConstantsMod.F90`), and Task 3 sets the longevity to 550 ÷ 365 yr (`task-03-step-04.md`), so the daily fraction is 1/550. 0.95 is 1 − 0.05, `fates_recruit_seed_alloc_mature` (`task-03-step-04.md`). `calloc_abs_error = 1.0e-9_fates_r8` (`FatesConstantsMod`). My arithmetic: the red margin is 0.05 × leaf ÷ 550 ≈ 9.1e-5 × leaf, above 1e-9 kgC only for leaf above about 1.1e-5 kgC, a mat of about 0.044 cm at Task 3's `d2bl1 ÷ c2b` of 2.5e-4 kgC cm⁻¹ (`task-03-step-02.md`: `d2bl1` 5e-4, `c2b` 2). At the phase-3 test's 0.4 cm start (`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.9), leaf is 1e-4 kgC and the margin 9.1e-9 kgC, about nine times the tolerance.
- **Suggested fix:** "Measure from the leaf after `PRTMaintTurnover`: leaf ends at that value plus (1 − `fates_recruit_seed_alloc_mature`) × NPP, and reproduction at its start plus `fates_recruit_seed_alloc_mature` × NPP. The red at the test commit is the reproduction shortfall of `fates_recruit_seed_alloc_mature` × the day's turnover, so start from a mat of at least the phase-3 test's 0.4 cm, where that shortfall is about nine times `calloc_abs_error`."

## Task 6: Stress turnover (Eq. 3) and its counter `d_cum`

### R4-F1. The unit-test build does not compile `PRTLossFluxesMod`, so Task 6's `PRTMaintTurnover` tests cannot build

- **Where:** Task 6, `task-06-step-02.md`, "`maintTurnover_extraLeafTurnover_addsToLongevity`: on a moss cohort, after `ZeroRates()`, `PRTMaintTurnover` with an extra fraction of 0.01"; `task-06.md`, "Create: `biogeochem/FatesMossGrowthMod.F90` (and add it to that directory's source list)"
- **Severity:** blocking
- **Check:** proposed code
- **Finding:** Three of Step 2's tests call `PRTMaintTurnover`, which lives in `parteh/PRTLossFluxesMod.F90`. The FATES unit-test library is built only from the files listed in each directory's `CMakeLists.txt`, and `PRTLossFluxesMod.F90` is not in `parteh/CMakeLists.txt`. Nothing else in the library uses it either, so `use PRTLossFluxesMod` in the `.pf` fails to compile. That build failure takes the whole `moss_overlay` executable with it. The plan registers only `FatesMossGrowthMod.F90`. Task 5's full-day test is the first to call `PRTMaintTurnover`, so the build failure first appears at Task 5's test commit (U1-F2). If Task 5 adds `PRTLossFluxesMod.F90` to the build list, Task 6 inherits it; if not, Task 6 fails as described.
- **Evidence:** `parteh/CMakeLists.txt` at `aad460bd8` lists only `PRTParametersMod.F90`, `PRTParamsFATESMod.F90`, `PRTGenericMod.F90`, `PRTAllometricCarbonMod.F90`, and `PRTAllometricCNPMod.F90`, and has no header comment. The header "This file is required for unit testing, but is not used for production runs" is in `biogeochem/CMakeLists.txt`, not in `parteh/CMakeLists.txt`. `git grep PRTLossFluxesMod` shows that only `EDPatchDynamicsMod`, `EDPhysiologyMod`, `FatesLandUseChangeMod`, `EDMainMod`, and the legacy `functional_unit_testing` wrapper use it, and none of those is in any unit-test source list. Its own `use` statements need only `PRTGenericMod`, `FatesConstantsMod`, `FatesGlobals`, `shr_log_mod`, and `PRTParametersMod`, all of which are already in the library.
- **Suggested fix:** Add `PRTLossFluxesMod.F90` to `parteh/CMakeLists.txt` in Task 5's test commit (U1-F2); if that is not adopted, add it in Task 6 Step 1 as before. Either way, say the list is unit-test-only, and name `FatesMossGrowthMod.F90`'s entry in `biogeochem/CMakeLists.txt` in `task-06.md`'s Files.

### R4-F2. The plan never says where a cohort's daily Eq. 3 loss is held for `FATES_MOSS_STRESS_TURNOVER_PF`, and recomputing it at history time gives the wrong value

- **Where:** Task 6, `task-06-step-03.md`, "`FATES_MOSS_STRESS_TURNOVER_PF` reports `k_l × leaf` before the loss, per m² of land per second"; `task-06.md` Interfaces, which list `d_cum` as the only new cohort state
- **Severity:** blocking
- **Check:** proposed code
- **Finding:** The loss is computed in `EDMainMod`'s cohort loop, but history is filled later, in `update_history_dyn`. In between come recruitment, `terminate_cohorts`, `fuse_cohorts`, `spawn_patches` (which `Copy`s cohorts), and `canopy_structure`. At history time, leaf is the post-loss, post-growth value. The leaf turnover slot holds the sum of longevity and Eq. 3 (and later Eq. 4) losses, so the Eq. 3 share cannot be read from it directly; it could only be apportioned by recomputing both rates, which is inexact for a cohort fused that day. An implementer must therefore invent either a store for the pre-loss Eq. 3 loss or an apportionment rule, and the plan names neither. A per-cohort store also needs a value in `NanValues`, in `ZeroValues`, in `Copy`, and in fusion, none of which the plan lists. An implementer who instead recomputes `k_l × leaf` in the history routine reports post-loss leaf, which is wrong. One who adds a field only to `NanValues` traps under debug: cold start and restart both call `update_history_dyn` before any daily step, and both build cohorts with `NanValues` followed by `ZeroValues`.
- **Evidence:** `EDMainMod.F90`, `ed_ecosystem_dynamics`: `call ed_integrate_state_variables` comes before `call recruitment`, `call terminate_cohorts(currentSite, currentPatch, 1, 10, bc_in  )`, `call fuse_cohorts`, and `call spawn_patches`. `ed_update_site` then does `call canopy_structure`. CTSM `clmfates_interfaceMod.F90`, `dynamics_driv`, calls `ed_ecosystem_dynamics`, then `ed_update_site`, then `wrap_update_hlmfates_dyn`, then `fates_hist%update_history_dyn`. `update_history_dyn` is also called in `restart` and `init_coldstart` in the same file. `PRTLossFluxesMod.F90`, `MaintTurnoverSimpleRetranslocation`: `prt%variables(i_var)%turnover(i_pos) = prt%variables(i_var)%turnover(i_pos) + turnover_mass` is one slot for all leaf turnover. Cold start: `FatesCohortMod.F90`, `Init` (called from `Create`): `call this%NanValues()` followed by `call this%ZeroValues()`. Restart: `FatesRestartInterfaceMod.F90`, `create_patchcohort_structure`: `allocate(new_cohort)`, `call new_cohort%NanValues()`, `call new_cohort%ZeroValues()`, not through `Create`.
- **Suggested fix:** Add to Task 6's Interfaces and to Step 1 a per-plant cohort field, for example `moss_stress_turnover` (kgC per plant per day). Step 3 sets it in `EDMainMod` from `k_l` and leaf before `PRTMaintTurnover`. It goes in `NanValues` and `ZeroValues` (ZeroValues so the init-time history call reads 0), `Copy`, and `Dump`, and fusion takes its `n`-weighted mean. It needs no restart. History multiplies it by `n` per m² and divides by `sec_per_day`. Alternatively, state that history apportions `GetTurnover(leaf_organ, carbon12_element)` by the rates' shares, and say where those rates are held. Either way, say it in the plan.

### R4-F3. Copying the `canopy_layer_yesterday` restart template for a variable registered only under `hlm_use_moss` indexes `rvars` with an unset index in moss-off runs

- **Where:** Task 6, `task-06-step-00.md`, "Re-check the `d_cum` sites against the `canopy_layer_yesterday` template (… restart `:124`, `:826-828`, `:2321`, `:2731`, `:3393`, `:3747`)"; `task-06-step-03.md`, "the restart variable under `hlm_use_moss == itrue`"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** `canopy_layer_yesterday` is registered unconditionally. In both the write and read routines, its data is reached through an `associate` entry, `rio_canopy_layer_yesterday_co => this%rvars(ir_canopy_layer_yesterday_co)%r81d`, which is evaluated for every run. If `d_cum` follows that template but is registered only under `hlm_use_moss == itrue`, then `ir_d_cum_co` is never set in a moss-off run. The `associate` then evaluates `this%rvars(<unset>)`, which is out of bounds and aborts under `-check bounds` in every moss-off debug FATES test. The cohort write and read assignments must also sit inside `if (hlm_use_moss == itrue)`. The existing conditional moss restart variable uses a different pattern, which is the one to copy.
- **Evidence:** `main/FatesRestartInterfaceMod.F90`, in the routine that associates the write-side variables: `rio_canopy_layer_yesterday_co    => this%rvars(ir_canopy_layer_yesterday_co)%r81d`, with the same in the read routine. Module declaration `integer :: ir_canopy_layer_yesterday_co`, with no initializer. The moss pattern registers with `if (hlm_use_moss == itrue) then` / `call this%RegisterCohortVector(symbol_base='fates_moss_fines', ...)`, writes with `if (hlm_use_moss == itrue) then` / `this%rvars(ir_moss_litt+el)%r81d(io_idx_pa_dc) = litt%moss_fines(i)`, and reads with the same guard, reaching `rvars` directly and never through `associate`.
- **Suggested fix:** In Step 0 and Step 3, name `canopy_layer_yesterday` as the template for the cohort-type sites only (declaration, `NanValues`, `Copy`, `Dump`, fusion). For restart, name the `fates_moss_fines` pattern: `set_restart_var(... vtype=cohort_r8 ...)` inside `if (hlm_use_moss == itrue)`, and write and read through `this%rvars(ir_d_cum_co)%r81d(io_idx_co)` inside the same guard, with no `associate` entry. On read with moss off, `d_cum` keeps the 0 from `ZeroValues`.
- **Note:** Every variable registered conditionally in `FatesRestartInterfaceMod` at `aad460bd8` (the moss, hydraulics, SP-only, and non-SP fire ones) is reached through direct `this%rvars(ir_...)` indexing inside the same guard, never through an `associate` entry, which supports the suggested pattern.

### R4-F4. The fusion rule for `d_cum` has no test, although Review Focus 5 lists fusion as covered

- **Where:** Task 6, `task-06.md`, "A fused cohort takes the larger-biomass parent's `d_cum`"; `review-focus.md`, item 5, "`d_cum` must survive all three: copied on split, taken from the larger-biomass parent on fusion, restored on restart. *Task 6 Step 2: unit test of `Copy`; Task 6 Step 6: the nocomp `ERS_Ld731` moss test.*"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** Step 2 tests `Copy`, and Step 6's ERS test covers restart. Nothing tests the fusion rule. An ERS comparison is blind to which parent's value fusion keeps, since both runs fuse identically. A wrong choice, such as the smaller parent, a number-weighted mean, or `currentCohort`'s value regardless, passes every listed check.
- **Evidence:** `task-06-step-02.md` lists six tests, none of which calls fusion. `review-focus.md` item 5 names only the `Copy` test and the ERS test.
- **Suggested fix:** Put the rule in `FatesMossGrowthMod` as a pure function, for example `MossFusedDcum(n1, leaf1, d_cum1, n2, leaf2, d_cum2) result(d_cum)`, scaffolded to return 0. Call it from fusion before `WeightedFusePRTVartypes`. In Step 2, add red-first tests with the larger-biomass parent first and then second, so that a "keep `currentCohort`'s value" mutation is caught. Also test a case where the parent with more plants has less biomass, so that "keep the larger `n`" is caught, and state the tie rule.
- **Status:** resolved in `bae351feb`: the fusion rule is now the pure function `MossFusedDcum`, with red-first unit tests of both parent orders and of a stated tie rule; the "more plants but less biomass" case has no counterpart, since the function takes `n` × leaf rather than `n`.

### R4-F5. Step 2 labels as red-first several assertions that pass against the scaffold, so their mutation evidence is never asked for

- **Where:** Task 6, `task-06-step-02.md`, "`MossStressDays`: NPP of exactly 0 and of −1e-9 each add one day; any positive NPP resets to 0. Red-first." and "`MossStressTurnoverRate`: 0 at `d_cum` 0 and at `d0`; … 0 at `df` and at `df` + 100. Red-first."
- **Severity:** significant
- **Check:** proposed code
- **Finding:** Step 1 scaffolds both functions to return 0. The "positive NPP resets to 0" case and the four zero-rate cases (`d_cum` 0, `d0`, `df`, and `df` + 100) therefore pass at the test commit. They are green-throughout and each owes a mutation, but the plan calls the whole bullet red-first. Task 7's Step 2 gets this right: "All red-first except the zeros, which are green against the scaffold and owe a mutation". Also, if the "adds one day" cases start from `d_cum` 0, they cannot tell "add one" from "set to 1".
- **Evidence:** `task-06-step-01.md`: "Create `FatesMossGrowthMod` with the three functions returning 0". `MossStressDays` and `MossStressTurnoverRate` therefore return 0 for the reset case and the zero-rate cases.
- **Suggested fix:** Split the labels. The nonzero rate cases and the "adds one day" cases are red-first. The reset case and the four zero-rate cases are green-throughout and need mutations that reach them. For the reset, start from a nonzero `d_cum` and mutate the positive-NPP branch to keep `d_cum` unchanged; `npp <= 0` changed to `npp < 0` does not reach the reset assertion, since it changes only the NPP-exactly-0 case, which is red-first anyway. For the zeros at `d_cum` 0 and at `df` + 100, drop the clamp outside `[d0, df]`. Dropping the clamp does not reach the zeros at exactly `d0` and exactly `df`, because the linear ramps evaluate to exactly 0 there; give those two an endpoint mutation, for example `d_cum − d0 + 1` on the rise and `df − d_cum + 1` on the fall, or cut them. Start the "adds one day" cases from a nonzero `d_cum`, for example 7 to 8.

### R4-F6. Step 1 adds a new `.F90` and then builds in the reused verification case, which fails with error #7002 unless the case's file list is refreshed

- **Where:** Task 6, `task-06-step-01.md`, "Create `FatesMossGrowthMod` … Build, run the unit suites, commit FATES."; `global-constraints.md`, "Claude builds CTSM-FATES (`cd test-bld-adrianna-moss-grass-pft && qcmd -- ./case.build` …)"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** `FatesMossGrowthMod.F90` is the first new source file in this plan. Adding a file to an existing source directory does not touch the case's `Filepath`, and CIME derives `Srcfiles` from `Filepath`. The incremental build therefore never compiles the new module and fails with `error #7002: Error in opening the compiled module file` at the first `use FatesMossGrowthMod`. The implementer would have to diagnose this.
- **Evidence:** `ctsm-system-tests` skill, "Verifying a CTSM change without a suite": "If your change added a new `.F90` and you are reusing a build directory, refresh the cache first … `./case.build --clean lnd`, or `touch` the `Filepath` under the case's `bld/.../clm/obj/`."
- **Suggested fix:** In Step 1, before the build, run `./case.build --clean lnd` in `test-bld-adrianna-moss-grass-pft` (or touch its `Filepath`), because the step adds a new source file.

### R4-F7. Step 6 omits the namelist and field-list changes that every FATES test, moss or not, will show

- **Where:** Task 6, `task-06-step-06.md`, "SP moss tests gain the new namelist reals and history fields but not their values"
- **Severity:** significant
- **Check:** expected to change
- **Finding:** Following `fates_moss_vcmax_fwet_thresh`, the four reals get `use_fates=".true."` defaults and join `setup_logic_fates`'s `@list`. Every FATES test's `lnd_in` therefore gains four entries, giving an NLCOMP difference against baseline whether or not moss is on. Under the global history rule, the two history variables are registered unconditionally with `use_default='active'`. Every FATES test whose tape 1 is not emptied therefore gains two fields, a FIELDLIST difference. That includes every `FatesColdSatPhen` test, moss or not, since that testmod does not set `hist_empty_htapes`. Step 6 mentions only SP moss tests. Sam would read the other differences as unexplained.
- **Evidence:** `bld/CLMBuildNamelist.pm`, `setup_logic_fates`: `"fates_moss_max_burn_frac", "fates_moss_vcmax_fwet_thresh",` sits inside `if (&value_is_true( $nl_flags->{'use_fates'})  )`. `namelist_defaults_ctsm.xml`: `<fates_moss_vcmax_fwet_thresh use_fates=".true.">0.6</fates_moss_vcmax_fwet_thresh>`. `testmods_dirs/clm/FatesColdSatPhen/user_nl_clm` sets `hist_mfilt` and `hist_nhtfrq` but not `hist_empty_htapes`, while `clm/Fates/user_nl_clm` sets `hist_empty_htapes = .true.`. `testlist_clm.xml` has 19 entries naming `FatesColdSatPhen` (counted with `grep -c`). `global-constraints.md`: "registered unconditionally … with `use_default='active'`".
- **Suggested fix:** Add: "Every FATES test gains the four namelist reals in `lnd_in` (NLCOMP), and every FATES test whose tape 1 keeps default-active fields, such as all `FatesColdSatPhen` tests, moss or not, gains the two history fields (FIELDLIST). Values in shared fields change only in the nocomp moss tests and the closed-mat test."
- **Note:** `FatesColdSatPhen` includes only `../FatesColdBasic`, whose `shell_commands` sets `CLM_FORCE_COLDSTART` and `BFBFLAG` and no history settings, so no `hist_empty_htapes` reaches those tests. The new variables are registered regardless of `hlm_use_sp`, as `FATES_MOSS_HEIGHT` is.

### R4-F8. Step 6's "about 24%" is Eq. 3's share relative to the previous baseline, not the fall Sam will see in `FATES_MOSS_HEIGHT`, and the non-zero window is off by a day at each end

- **Where:** Task 6, `task-06-step-06.md`, "`FATES_MOSS_STRESS_TURNOVER_PF` is non-zero from day 20 to day 130 of each run of stress days; a stress run of 130 days or more removes about 24% of moss leaf (spec §5.3), visible as a late-winter fall in `FATES_MOSS_HEIGHT`"
- **Severity:** minor
- **Check:** expected to change
- **Finding:** The 24% is `1 − exp(−0.5 × 110 × 0.005)`, Eq. 3's integral alone, which the "Decline" section of `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` (§5.3) derives. Over the same stress run, the 550-day longevity turnover and Task 3's deficit draw also lower height. The absolute late-winter fall is therefore larger than 24%; about 24% is the extra fall compared with the Task 5 baseline. Also, by the plan's own definition of `k_l` (0 at `d0`, 0 at `df`), the rate is non-zero on days 21 to 129, not "from day 20 to day 130".
- **Evidence:** `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.3, the `k_l_max` bullet: "a stress run of 130 days or more integrates the ramp to `0.5 × 110 d × k_l_max`, a leaf loss of about 24% at 0.005". `task-06.md`: "`k_l(d_cum)`, which is 0 until `d0`, rises linearly to `k_l_max` at `dm`, falls linearly back to 0 at `df`". Task 3 Step 3 draws deficits from leaf.
- **Suggested fix:** "…is non-zero on days strictly between `d0` and `df` of each run of stress days. Over a run of 130 days or more, Eq. 3 removes about 24% of moss leaf beyond what the Task 5 baseline loses (`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.3). Check this by integrating `FATES_MOSS_STRESS_TURNOVER_PF` against leaf; `FATES_MOSS_HEIGHT` falls further, because longevity turnover and the deficit draw act too."

### R4-F9. The fusion rule departs from both a sentence in `docs/brainstorming/2026-11-11-moss-dbh-as-height-overlay.md` and the wording of `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md` without saying so

- **Where:** Task 6, `task-06.md`, "A fused cohort takes the larger-biomass parent's `d_cum`, reading each parent's `n` × leaf carbon"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** `docs/brainstorming/2026-11-11-moss-dbh-as-height-overlay.md` says "Fusion ignores `d_cum`, as in the design." In `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`, that sentence is one of the fusion *gates*: `d_cum` is not a fusion criterion. That design's actual rule is "the value of whichever parent has the larger total biomass (plants × biomass per plant)". The plan uses leaf carbon rather than total biomass, which for moss differs by the reproductive pool, and does not say what happens on a tie. An implementer who reads that sentence as "do nothing at fusion" would leave `currentCohort`'s value.
- **Evidence:** `docs/brainstorming/2026-11-11-moss-dbh-as-height-overlay.md`, "Recruitment, mortality and fusion": "Fusion ignores `d_cum`, as in the design." `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`, "Decline": "on fusion, the value of whichever parent has the larger total biomass (plants × biomass per plant)". The same design's "Moss cohorts fuse on height" bullets list the gates ("age, PFT, damage class, canopy layer and new versus established") and end with "Fusion ignores `d_cum`."
- **Suggested fix:** Add to `task-06.md` point 3: "`docs/brainstorming/2026-11-11-moss-dbh-as-height-overlay.md`'s 'Fusion ignores `d_cum`' means it is not a fusion gate. The value rule is the larger-biomass rule of `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`. Leaf carbon stands in for total biomass because…" (or use leaf + repro), plus a tie rule (for example, `currentCohort`'s value).
- **Status:** resolved in `bae351feb` and `11c6cd364`: the plan's spec, now `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md`, no longer says "Fusion ignores `d_cum`" and states the larger-biomass rule the plan uses (§5.3), `task-06.md` now states a tie rule, and the overview makes `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` govern where the wording of `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md` differs.

### R4-F10. Neither Step 1 nor Step 3 says which `d_cum` sites the scaffold adds, so the Copy test's red/green label is left to chance

- **Where:** Task 6, `task-06-step-01.md`, "add `d_cum` to the cohort with every site of Step 0 but leave it unused in `EDMainMod`"; `task-06-step-03.md`, "the fusion rule, the restart variable under `hlm_use_moss == itrue`"; `task-06-step-02.md`, "Red-first against the scaffold if `Copy` was scaffolded without the assignment; otherwise green-throughout"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** Step 0's sites include fusion and restart, which Step 1 says the scaffold adds and Step 3 says the implementation adds. The test writer then has to work out from the scaffold commit whether the `Copy` test is red-first. The plan should fix this, not leave it to whichever way Step 1 went.
- **Suggested fix:** In Step 1, add the declaration, `NanValues`, `ZeroValues`, and `Dump` (and the R4-F2 field, if adopted). In Step 3, add `Copy`, fusion, and restart, so that the `Copy` test is red-first by construction.

### R4-F11. The new `.pf` is added to an existing test directory, but no step registers it or warns about the stale pFUnit driver

- **Where:** Task 6, `task-06.md`, "Test: `testing/tests/unit/moss_overlay_test/test_MossStressTurnover.pf`"; `task-06-step-02.md`, "Run, confirm the new tests ran"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** `moss_overlay_test/` already exists (Task 2), so the new `.pf` must be added to that directory's `CMakeLists.txt` source list. Even then, an incremental rebuild leaves the generated driver object stale, and the run reports green without running the new tests. "Confirm the new tests ran" catches this only if the agent checks the executable's `(N tests)` count.
- **Evidence:** `pfunit-tests` skill: a new `.pf` file in an existing test directory, "even added to `CMakeLists.txt`", is "Silently dropped". `moss_prt_phase3_test/CMakeLists.txt` shows the registration shape, `set(pfunit_sources test_MossPrtPhase3.pf)`.
- **Suggested fix:** "Add `test_MossStressTurnover.pf` to `pfunit_sources` in `moss_overlay_test/CMakeLists.txt`, delete the stale driver object (see `pfunit-tests`), and confirm that the `moss_overlay` executable's `(N tests)` count rose by the number added."

### R4-F12. Step 4 changes namelist code but does not run `build-namelist_test.pl`

- **Where:** Task 6, `task-06-step-04.md`, "Build, review, and commit CTSM"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** Step 4 edits `CLMBuildNamelist.pm`, both namelist XML files, and `controlMod`. The main plan's namelist task ran `bld/unit_testers/build-namelist_test.pl`, and the `ctsm-system-tests` skill requires it for namelist changes. Step 4 omits it.
- **Evidence:** `docs/superpowers/plans/2026-08-19-moss-grass-pft/plan/task-01.md`, Step 7: "`cd bld/unit_testers && ./build-namelist_test.pl`". `ctsm-system-tests` skill: "A change that touches namelist code additionally runs `bld/unit_testers/build-namelist_test.pl`".
- **Suggested fix:** Add "run `bld/unit_testers/build-namelist_test.pl` and confirm no new failures" before the CTSM commit.

### R4-F13. `d0`, `dm`, and `df` are attributed to design lines that do not contain 20 or 60

- **Where:** Task 6, `task-06.md`, "(spec, "Decline"; companion design, design lines 48-59). `k_l_max` is 0.005 d⁻¹ (Sam, 2026-12-04), `d0` 20, `dm` 60, and `df` 130 days."
- **Severity:** minor
- **Check:** sourced numbers
- **Finding:** The three day counts trace through `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.3, which states 20, 60, and 130 days with Sam's attribution. The plan also cites "companion design, design lines 48-59" for them, and that section gives 130 and 110 but not 20 or 60.
- **Evidence:** `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`, "The proposal: follow Druel et al.": "`k_l` is 0 until `d0` = 20 d, rises linearly to `k_l_max` at `dm` = 60 d, and falls back to 0 at `df` = 130 d." `docs/other/druel2017_table2.md`: "$d_0$ (day) … 20", "$d_m$ (day) … 60", "$d_f$ (day) … 130".
- **Suggested fix:** Cite `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.3 alone for the day counts, or replace the companion-design citation with `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`'s "Stress turnover, Eq. 3 (p. 4696)" bullet under "The proposal: follow Druel et al."; R4-F14 covers the line-number half.
- **Status:** partly resolved in `bae351feb` and `11c6cd364`: `task-06.md` now cites `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.3, which states the three day counts; its companion-design citation still does not contain 20 or 60.

### R4-F14. Line-number references in Task 6

- **Where:** Task 6, `task-06.md`, `task-06-step-00.md`, `task-06-step-03.md`
- **Severity:** minor
- **Check:** line numbers
- **Finding:** Each reference, whether its claim holds at `aad460bd8`, and what to anchor it to:
  - `task-06.md`, "design lines 48-59": holds (the Decline bullets of `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`). Anchor: `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`, section "Decline: Eq. 3 and Eq. 4".
  - `task-06.md`, "`EDMainMod.F90:552-553`": holds. Anchor: `ed_integrate_state_variables`, `currentCohort%npp_acc       = currentCohort%gpp_acc - &`.
  - `task-06.md`, "turnover is at `:569`": holds. Anchor: `call PRTMaintTurnover(currentCohort%prt,ft, currentCohort%canopy_layer,is_drought)`.
  - `task-06.md`, "`EDCohortDynamicsMod.F90:825`": holds. Anchor: `fuse_cohorts`, `call currentCohort%prt%WeightedFusePRTVartypes(nextc%prt, &`.
  - `task-06.md`, "(`:784`)": holds. Anchor: `fuse_cohorts`, `if( currentCohort%isnew.eqv.nextc%isnew ) then`.
  - `task-06-step-00.md`, "declaration `:89`": holds. Anchor: `FatesCohortMod`, `real(r8) :: canopy_layer_yesterday`.
  - `task-06-step-00.md`, "`NanValues` `:366`": holds. Anchor: `NanValues`, `this%canopy_layer_yesterday  = nan`.
  - `task-06-step-00.md`, "`Copy` `:704`": holds. Anchor: `Copy`, `copyCohort%canopy_layer_yesterday  = this%canopy_layer_yesterday`.
  - `task-06-step-00.md`, "`Dump` `:1094`": holds. Anchor: `Dump`, `'cohort%canopy_layer_yesterday = '`.
  - `task-06-step-00.md`, "fusion `:956-957`": holds. Anchor: `fuse_cohorts`, comment `! recent canopy history`.
  - `task-06-step-00.md`, "restart `:124`, `:826-828`, `:2321`, `:2731`, `:3393`, `:3747`": all hold (the `ir_canopy_layer_yesterday_co` declaration, its `set_restart_var`, the two `associate` entries, the write, and the read). Anchor: `FatesRestartInterfaceMod`, `ir_canopy_layer_yesterday_co` and `'fates_canopy_layer_yesterday'`. See R4-F3 on why the `associate` entries are the wrong template here.
  - `task-06-step-00.md`, "(`EDMainMod.F90:569`)": holds. Anchor: as above.
  - `task-06-step-03.md`, "between `:553` and `:569`": holds. Anchor: "after `currentCohort%npp_acc_hold  = …` and before `call PRTMaintTurnover(…)`, inside `if_not_newlyrecovered`".
- **Suggested fix:** Replace each with the anchor given.

### U1-F5. `maintTurnover_extraAboveOne_stopsAtLeafFloor` expects leaf "exactly" at the floor, which the routine's own subtraction does not produce

- **Where:** Task 6, `task-06-step-02.md`, "an extra fraction of 2 leaves leaf at exactly `moss_leaf_floor`"; `task-06-step-03.md`, "the removal capped so that leaf keeps at least `moss_leaf_floor`"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** The routine removes turnover by subtraction from the pool. Capping the removal at `leaf − moss_leaf_floor` and subtracting it leaves `leaf − (leaf − floor)`, which in floating point differs from the floor by the rounding of `leaf − floor`, up to half a unit in the last place of the starting leaf. An assertion with no tolerance then fails under a correct implementation, unless Step 3 assigns the floor directly, which the plan does not ask for. The test is red-first, so the writer sees it fail at the test commit as expected and cannot tell.
- **Evidence:** `MaintTurnoverSimpleRetranslocation`: `turnover_mass = (1.0_r8 - retrans_frac) * base_turnover(organ_id) * prt%variables(i_var)%val(i_pos)`, then `prt%variables(i_var)%val(i_pos)      = prt%variables(i_var)%val(i_pos)      - turnover_mass`. In IEEE 754 binary64 (evaluated with Python floats), for a leaf of 7.5e-4 kgC (Task 5's 3 cm cohort at 2.5e-4 kgC cm⁻¹) and the floor of 1e-11 kgC (`task-03-step-03.md`), `leaf − (leaf − floor)` is 9.99999996e-12, not 1e-11; for 10,000 random leaves between 1e-5 and 1e-2 kgC, none gave the floor exactly.
- **Suggested fix:** Either "leaves leaf at `moss_leaf_floor` to an absolute tolerance of a few `spacing(leaf_start)`, the rounding of `leaf − (leaf − floor)`", or require Step 3 to set leaf to the floor by assignment and the turnover to the difference, and say so in both steps.

### U1-F6. Task 6 uses `moss_leaf_floor` in `PRTLossFluxesMod` and in its test, but Task 3 does not put it where either can reach

- **Where:** Task 6, `task-06.md`, Interfaces, "capped so that leaf keeps at least `moss_leaf_floor` (Task 3)"; `task-06-step-02.md`, "leaves leaf at exactly `moss_leaf_floor`"; `task-03-step-03.md`, "`moss_leaf_floor` is a named constant of 1e-11 kgC"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** Task 3 introduces the constant for the deficit draw in `PRTAllometricCarbonMod` without saying which module holds it or that it is public. That module and `FatesConstantsMod` are both private by default. Unless Task 3 made the constant public, neither `PRTLossFluxesMod` (Step 3) nor the test at Step 2's commit can `use` it, and Step 2's test commit comes before any Task 6 production edit except the scaffold, which does not mention it. No dependency cycle rules out either home: `PRTAllometricCarbonMod` does not use `PRTLossFluxesMod`.
- **Evidence:** `parteh/PRTAllometricCarbonMod.F90`: `private` after its `use` block, whose `use` statements name no `PRTLossFluxesMod`. `main/FatesConstantsMod.F90`: `private ! Modules are private by default`, with constants made public one by one, for example `real(fates_r8), parameter, public :: calloc_abs_error = 1.0e-9_fates_r8`. `task-06-step-01.md` scaffolds the three functions, `d_cum`, and the optional argument only.
- **Suggested fix:** Have Task 3 Step 1 (see R2-F6) declare `moss_leaf_floor` public, in `FatesConstantsMod` beside `calloc_abs_error` or in `PRTAllometricCarbonMod`, and have `task-06.md` name the module it is used from.

### U1-F7. Two of Task 6's spec citations point at sections that do not contain the claim

- **Where:** Task 6, `task-06.md`, point 3, "through a pure function so the rule has a unit test (spec §5.4)", and Interfaces, "capped so that leaf keeps at least `moss_leaf_floor` (Task 3) when the argument is present (spec §5.3)"; `self-review.md`, "§5.4: ... `d_cum` on fusion → Task 6's `MossFusedDcum`"
- **Severity:** minor
- **Check:** cited code
- **Finding:** `11c6cd364` mapped the section names of `docs/brainstorming/2026-11-11-moss-dbh-as-height-overlay.md` to the section numbers of `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` one for one ("Recruitment, mortality and fusion" to §5.4, "Decline" to §5.3), but `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` puts both claims elsewhere. Its §5.4 says nothing about `d_cum`; the fusion rule is in §5.3 and the pure-function test in §5.9. Its §5.3 does not mention the floor; the capped turnover is in §5.2 and §5.9.
- **Evidence:** `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.3, "Lifecycle": "on fusion, the value of the parent with the larger total biomass (plants × leaf per plant), read before the PARTEH pools are mixed". §5.9: "a test of the `d_cum` fusion rule, through a pure function that picks the larger-biomass parent's value". §5.2: "with the sum clamped so that leaf never falls below `moss_leaf_floor` (1e-11 kgC)". §5.9: "stops at `moss_leaf_floor` however large the fraction". §5.4's fusion bullet ("Fusion works unchanged except for one guard") concerns the crown-area inverse only.
- **Suggested fix:** "(`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.3 and §5.9)" for the pure function; "(`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.2)" for the cap; in `self-review.md`, move "`d_cum` on fusion → Task 6's `MossFusedDcum`" under §5.3.

## Task 7: Self-shading turnover (Eq. 4)

### R4-F15. Task 7 inherits no place to hold the Eq. 4 loss for `FATES_MOSS_SELFSHADE_TURNOVER_PF`, and `treelai` changes before history is written

- **Where:** Task 7, `task-07.md`, "**Files:** as Task 6's, for two more reals and two more history variables"; Interfaces, "History `FATES_MOSS_SELFSHADE_TURNOVER_PF` (kg m⁻² s⁻¹), kept separate from the longevity and Eq. 3 losses"
- **Severity:** blocking
- **Check:** proposed code
- **Finding:** Task 7's loss reads `treelai` at turnover time, but `canopy_summarization`, called from `wrap_update_hlmfates_dyn`, recomputes `treelai` from the new leaf before `update_history_dyn` runs. History-time recomputation of `MossSelfShadingTurnoverRate(treelai, …) × leaf` therefore uses a different LAI and a different leaf from those the loss used. The leaf turnover slot cannot separate Eq. 4 from longevity and Eq. 3. Task 6, as written, provides no per-cohort loss store (see R4-F2), so "as Task 6's" gives Task 7 nothing to extend. If Task 6 adopts a stored Eq. 3 flux, Task 7 needs a second field with the same `NanValues`/`ZeroValues`/`Copy`/fusion handling. "as Task 6's" also reads as if Task 7 touches the restart file, `PRTLossFluxesMod`, and fusion, which it does not otherwise need.
- **Evidence:** CTSM `clmfates_interfaceMod.F90`, `dynamics_driv`: `call this%wrap_update_hlmfates_dyn(...)` precedes `call fates_hist%update_history_dyn(...)`. `wrap_update_hlmfates_dyn` calls `canopy_summarization`, which in `EDCanopyStructureMod`'s `UpdateCohortLAI` does `call  tree_lai_sai(leaf_c, … currentCohort%treelai, treesai )`. `PRTLossFluxesMod.F90`, `MaintTurnoverSimpleRetranslocation`: one `turnover` slot per leaf position.
- **Suggested fix:** Replace "as Task 6's" with an explicit list: the two reals through FATES and CTSM, the two history variables, a per-plant cohort field for the day's Eq. 4 loss (set in `EDMainMod` from the `treelai` and leaf used, in `NanValues`, `ZeroValues`, `Copy`, `Dump`, and `n`-weighted in fusion, not restarted), `FatesMossGrowthMod`, and `test_MossSelfShading.pf`.

### R4-F16. Step 5 does not say which tests change or how

- **Where:** Task 7, `task-07-step-05.md`, "Expected: `FATES_MOSS_TREELAI_PF` is reported; `FATES_MOSS_SELFSHADE_TURNOVER_PF` is 0 wherever moss LAI stays at or below 2.4"
- **Severity:** significant
- **Check:** expected to change
- **Finding:** The task can change moss answers whenever a moss cohort's `treelai` exceeds `LAI_lim`, but Step 5 names no test as expected to change. It also omits the same namelist and field-list changes as Task 6 (R4-F7): two more `use_fates` reals in every FATES test's `lnd_in`, and two more default-active fields on every FATES test whose tape 1 keeps defaults.
- **Evidence:** `task-07-step-03.md` adds the rate to `PRTMaintTurnover`'s extra fraction for non-vascular cohorts. `task-07-step-03.md` also adds the two reals "through FATES and CTSM" as Task 6 does, which follows `fates_moss_vcmax_fwet_thresh`: `bld/CLMBuildNamelist.pm`, `setup_logic_fates`, lists `"fates_moss_max_burn_frac", "fates_moss_vcmax_fwet_thresh",` inside `if (&value_is_true( $nl_flags->{'use_fates'})  )`, and `namelist_defaults_ctsm.xml` has `<fates_moss_vcmax_fwet_thresh use_fates=".true.">0.6</fates_moss_vcmax_fwet_thresh>`, so every FATES test's `lnd_in` gains the new entries. `global-constraints.md` registers new history variables "unconditionally … with `use_default='active'`", and `testmods_dirs/clm/FatesColdSatPhen` (through `FatesColdBasic`) does not set `hist_empty_htapes`, so its tape 1 gains them.
- **Suggested fix:** "Expected to change: the nocomp moss tests and the closed-mat test, only from the day after moss `treelai` first exceeds 2.4; if it never does, their shared fields are unchanged. Every FATES test gains two namelist reals (NLCOMP), and every FATES test whose tape 1 keeps default-active fields, such as all `FatesColdSatPhen` tests, gains two history fields (FIELDLIST)."

### R4-F17. `FATES_MOSS_TREELAI_PF` reports the LAI that Eq. 4 reads the next day, not the one it read that day

- **Where:** Task 7, `task-07.md`, "`FATES_MOSS_TREELAI_PF` (m² m⁻², crown-area-weighted mean `treelai` of moss cohorts, the LAI Eq. 4 reads)"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** At history time, `treelai` is the end-of-day value just recomputed by `canopy_summarization`. Eq. 4 reads that value at the next day's turnover. On any given history record, `FATES_MOSS_SELFSHADE_TURNOVER_PF` is non-zero when the *previous* record's `FATES_MOSS_TREELAI_PF` exceeds `LAI_lim`. Task 11 compares the two on the same day and would see a one-day offset.
- **Evidence:** `task-07.md`'s own statement that "at turnover time [`treelai`] holds the previous day's end-of-day value", together with the call order in CTSM `clmfates_interfaceMod.F90`, `dynamics_driv`: `call this%wrap_update_hlmfates_dyn(...)`, which calls `canopy_summarization` and through it recomputes each cohort's `treelai` in `EDCanopyStructureMod`'s `UpdateCohortLAI`, precedes `call fates_hist%update_history_dyn(...)`.
- **Suggested fix:** Either record in the history field the `treelai` that Eq. 4 used (stored with the R4-F15 field), or reword the field to "end-of-day moss LAI, which Eq. 4 reads on the following day" and tell Task 11 to lag it by one record.

### R4-F18. The named mutation for the zero-rate tests cannot reach the assertion at exactly `lai_lim`

- **Where:** Task 7, `task-07-step-02.md`, "rate 0 at LAI 0, at 1.0, and at exactly 1.7 … the zeros, which are green against the scaffold and owe a mutation that drops the threshold test"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** With the threshold dropped, the rate at LAI 1.7 is `exp(0.05 × 0) − 1 = 0` exactly, so that assertion stays green under the named mutation. Only the LAI 0 and 1.0 cases redden. As specified, the at-threshold assertion has no evidence.
- **Evidence:** The arithmetic follows from the test's own `lai_lim` 1.7 and `l_coef` 0.05.
- **Suggested fix:** Give the at-threshold case its own mutation that reaches it, for example an offset threshold (`lai > lai_lim − δ`) combined with a wrong base (`exp(l_coef × lai) − 1`). Otherwise, state that it guards nothing a plausible mutation breaks and cut it.

### R4-F19. Task 7 inherits Task 6's missing test-registration and namelist-test steps

- **Where:** Task 7, `task-07.md`, "`test_MossSelfShading.pf`"; `task-07-step-02.md`, "Run, confirm, commit the tests alone in FATES"; `task-07-step-03.md`, "Unit suites, build, review, commit FATES, then CTSM"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** `test_MossSelfShading.pf` is another new file in the existing `moss_overlay_test/` directory. It must be added to that directory's `pfunit_sources`, and the stale-driver trap applies (as in R4-F11). Step 3 changes CTSM namelist code without running `bld/unit_testers/build-namelist_test.pl` (as in R4-F12). Step 1 builds the scaffold but runs no unit suite.
- **Evidence:** `pfunit-tests` skill, on a new `.pf` in an existing directory: "Silently dropped". `ctsm-system-tests` skill: "A change that touches namelist code additionally runs `bld/unit_testers/build-namelist_test.pl`".
- **Suggested fix:** In Step 2, add the `.pf` to `pfunit_sources`, delete the stale driver object, and check the executable's `(N tests)` count. In Step 3, run `build-namelist_test.pl` before the CTSM commit.

### R4-F20. Line-number references in Task 7

- **Where:** Task 7, `task-07.md`, `task-07-step-00.md`
- **Severity:** minor
- **Check:** line numbers
- **Finding:** Each reference, whether its claim holds, and what to anchor it to:
  - `task-07.md`, "`clmfates_interfaceMod.F90:1706`": holds (CTSM checkout). Anchor: `wrap_update_hlmfates_dyn`, `call canopy_summarization(this%fates(nc)%nsites, &`.
  - `task-07.md`, "`EDCanopyStructureMod.F90:1735-1737`": holds at `aad460bd8`. Anchor: `UpdateCohortLAI`, `call  tree_lai_sai(leaf_c, currentCohort%pft, currentCohort%c_area, currentCohort%n, …`.
  - `task-07-step-00.md`, "`FatesCohortMod.F90:662-664`": holds (the `tree_lai_sai` call in `Create` that sets `this%treelai`). Anchor: `Create`, `call tree_lai_sai(leaf_c, this%pft, this%c_area, this%n,`. The restart half of the same claim also holds (`FatesRestartInterfaceMod`, `ccohort%treelai = this%rvars(ir_treelai_co)%r81d(io_idx_co)`), and needs no line number.
- **Suggested fix:** Replace each with the anchor given.

No findings under checks 1 and 4.

## Task 8: Cap moss recruitment at the open area of the layer recruits enter

### R5-F1. The open-area-0 test case is a fixed point of the clamp, so the mutation the plan assigns it cannot turn it red

- **Where:** Task 8, `task-08-step-02.md`, "open area 0 and −0.01 give 0. The positive case is red-first; the zero cases owe a mutation that drops the clamp."
- **Severity:** significant
- **Check:** proposed code
- **Finding:** The plan gives both non-positive cases the same mutation evidence: drop the clamp and watch them fail. With the clamp dropped, `MossRecruitCap` returns `open_area ÷ carea_per_plant`, which is exactly 0 for an open area of 0. So the open-area-0 case passes against the scaffold, passes against the implementation, and passes with the clamp removed. It is green under every version of the code the plan names, and no mutation of the clamp (dropping it, or moving its boundary between `<` and `<=`) can make it fail. Only the −0.01 case pins the clamp. The `<=` in the interface ("0 when `open_area <= 0`") cannot be seen at 0 either, because both branches return 0 there. A test writer who follows the plan either reports mutation evidence it does not have or has to drop the case without being told to. The `writing-tests-before-the-implementer` skill says to cut a test for which no evidence can be produced, and the `designing-unit-test-cases` skill names this setup ("a setup the routine under test would rewrite with the same numbers it already holds").
- **Evidence:** `task-08.md`, Interfaces: "`pure function MossRecruitCap(open_area, carea_per_plant) result(n_max)` (`real(r8)`; 0 when `open_area <= 0`)"; `task-08-step-01.md`: "scaffold `MossRecruitCap` returning 0". Arithmetic: 0 ÷ 0.007 = 0, the value the clamp would return. 0.007 is the plan's own fixture value.
- **Suggested fix:** "open area −0.01 gives 0 (green-throughout; its mutation drops the clamp, so the function returns −0.01 ÷ 0.007). Do not add an open-area-0 case: it returns 0 with or without the clamp, so nothing can show it failing."
- **Note:** `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.9 asks the tests to cover "0 for no open area". The −0.01 case pins that for a non-positive open area, so the suggested fix is consistent with that spec if the test's description says that it is the case that covers "no open area" and why 0 itself cannot be pinned.

### R5-F2. The new `.pf` file has to be added to the existing `moss_overlay_test` build list, and the stale driver has to be cleared, but the plan does not say so

- **Where:** Task 8, `task-08.md`, Files: "`test_MossRecruitCap.pf`"; `task-08-step-02.md`, "Commit the tests alone in FATES."
- **Severity:** significant
- **Check:** proposed code
- **Finding:** Task 8 does not say which directory `test_MossRecruitCap.pf` goes in: `task-08.md`'s Files gives the bare file name, and `task-02.md`'s "which Tasks 3, 5, 6, 7, and 10 add `.pf` files to" leaves Task 8 out. Its natural home is `testing/tests/unit/moss_overlay_test/`, which Task 2 creates. Every FATES unit-test directory names its `.pf` files in its own `CMakeLists.txt` (`set(pfunit_sources ...)` passed to `add_pfunit_ctest`), so the new file is built only if it is added there. Task 8's file list leaves out that edit. Because the directory already has a built driver from Tasks 2 through 7, a `.pf` added to it is compiled but never called until the stale driver object is deleted (the `pfunit-tests` skill: "New `.pf` file in an **existing** test directory, even added to `CMakeLists.txt` | **Silently dropped**"). In that case the red-first positive case would appear to pass at the test commit.
- **Evidence:** `testing/tests/unit/moss_prt_phase3_test/CMakeLists.txt`: `set(pfunit_sources test_MossPrtPhase3.pf)` and `add_pfunit_ctest(MossPrtPhase3 TEST_SOURCES "${pfunit_sources}" ...)`. `testing/tests/unit/fire_equations_test/CMakeLists.txt` has the same form. `task-02.md` creates `moss_overlay_test/` "with `CMakeLists.txt`".
- **Suggested fix:** In `task-08.md`'s Files, replace `test_MossRecruitCap.pf` with `testing/tests/unit/moss_overlay_test/test_MossRecruitCap.pf`, and add "Modify: `testing/tests/unit/moss_overlay_test/CMakeLists.txt` (append `test_MossRecruitCap.pf` to `pfunit_sources`)". Add Task 8 to `task-02.md`'s list of tasks that add `.pf` files to `moss_overlay`. In Step 2, add: "delete the stale `moss_overlay` driver object before running, and confirm from the executable's `(N tests)` line that the count went up by the number of tests added."

### R5-F3. Nothing tests the layer selection, which is where the cap can actually go wrong

- **Where:** Task 8, `task-08-step-02.md`, "`MossRecruitCap`: open area 0.03 m² at 0.007 m² per plant gives 0.03 ÷ 0.007"; `task-08.md`, "Under full competition the cohorts counted include recruits created earlier in the same call"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** The only unit test covers `MossRecruitCap`, which is one division and a clamp. The task can go wrong elsewhere: summing only cohorts whose `canopy_layer` is `currentPatch%NCL_p`, counting other PFTs' cohorts and same-call recruits in that layer, taking the per-plant crown area at the recruit's dbh, and applying the cap only to a non-vascular PFT. No test covers any of these. Step 5's system tests cannot cover them either, because every moss system test is nocomp, so a moss patch only ever holds moss cohorts, and the full-competition sentence in the task header is never exercised. The integration also cannot be unit-tested in place today, because `recruitment` (`EDPhysiologyMod`) and `CanopyLayerArea` (`EDCanopyStructureMod`) are not in the unit-test library's source lists.
- **Evidence:** `biogeochem/CMakeLists.txt` (the "required for unit testing" list) holds `FatesLitterMod`, `FatesCohortMod`, `FatesAllometryMod`, `DamageMainMod`, `EDCohortDynamicsMod`, and `FatesPatchMod` only. `task-04.md` gives the closed-mat test as nocomp (`clm-FatesColdNoCompFixedBioGeo`). `recruitment` passes `currentPatch%NCL_p` as `clayer` to `create_cohort`.
- **Suggested fix:** Have Step 0 put the layer-sum logic, whichever version Step 0 picks, in a module that is in the unit-test library (for example a routine in `FatesMossGrowthMod` or a `FatesPatchMod` method that takes a patch and a layer index). Then have Step 2 test it with the patch factory: cohorts in two layers, a distinct crown area per cohort, and a non-moss cohort in the target layer, so that summing the wrong layer, skipping a PFT, or reading a cohort twice changes the result.
- **Note:** The suggested fix's first example is available: `task-06.md` creates `biogeochem/FatesMossGrowthMod.F90` "and add it to that directory's source list", which is the unit-test library list in `biogeochem/CMakeLists.txt`.

### R5-F4. `CanopyLayerArea` recomputes `c_area` for every cohort in the patch, not every cohort in the layer

- **Where:** Task 8, `task-08-step-00.md`, "it touches every cohort in the layer, which under full competition includes other PFTs' cohorts"
- **Severity:** minor
- **Check:** cited code
- **Finding:** The loop calls `carea_allom` on each cohort, which writes `currentCohort%c_area`, before it checks the layer, so every cohort in the patch is rewritten, whatever its layer. The decision Step 0 asks for is still the right question, but its scope is the whole patch.
- **Evidence:** `EDCanopyStructureMod.F90`, `CanopyLayerArea`: `call carea_allom(currentCohort%dbh,currentCohort%n,site_spread, & currentCohort%pft,currentCohort%crowndamage, currentCohort%c_area)` comes first, and `if (currentCohort%canopy_layer .eq. layer_index) then` follows it.
- **Suggested fix:** "it rewrites `c_area` for every cohort in the patch, in every layer, which under full competition includes other PFTs' cohorts".

### R5-F5. Step 0's alternative, summing without recomputing, reads crown areas that are a day out of date, and the plan does not weigh that

- **Where:** Task 8, `task-08.md`, Files: "or add a public routine beside it that sums layer crown area without recomputing `c_area`"; `task-08-step-00.md`, "If it could, the implementer adds a routine that only sums."
- **Severity:** minor
- **Check:** proposed code
- **Finding:** Step 0 decides only on whether calling `CanopyLayerArea` could change non-moss answers. The fallback it names, summing the stored `c_area`, reads values last written before today's growth and today's number changes. `canopy_spread` and `canopy_structure` in `ed_update_site` rewrite `c_area`, and so does `disturbance_rates` before `ed_integrate_state_variables`. `ed_integrate_state_variables` then updates `n` and `dbh` but does not update `c_area` for the cohorts it changes (with tree damage on, it writes `c_area` only for newly split damaged cohorts). So under the fallback the cap lags by one day of mortality (moss takes hydraulic-failure mortality, according to main-plan Task 13 Step 3) and, under full competition, by one day of other PFTs' growth. A third option, computing each cohort's `carea_allom` into a local without writing it back, gives current values with no side effect, and the plan does not offer it.
- **Evidence:** `EDMainMod.F90`, `ed_integrate_state_variables`: the only `c_area` references in its own body are reads (`* currentCohort%c_area / currentCohort%n`), while `currentCohort%n = max(0._r8,currentCohort%n + currentCohort%dndt * hlm_freq_day )` changes `n`. Its one callee that writes `c_area`, `GenerateDamageAndLitterFluxes` (`EDPhysiologyMod.F90`), writes it only for a newly split damaged cohort (`call carea_allom(ndcohort%dbh, ndcohort%n, csite%spread, &`) and leaves the donor's `c_area` unchanged after `ccohort%n = ccohort%n - num_trees_cd`. `EDPatchDynamicsMod.F90`, `disturbance_rates`: `call carea_allom(... currentCohort%c_area)`. `EDCanopyStructureMod.F90`, `canopy_spread`: `call carea_allom(currentCohort%dbh,currentCohort%n, &`. Call order in `ed_ecosystem_dynamics`: `call disturbance_rates`, `call ed_integrate_state_variables`, then `call recruitment`.
- **Suggested fix:** Add to Step 0: "A routine that sums stored `c_area` reads values from before today's growth and mortality. If calling `CanopyLayerArea` is ruled out, prefer a routine that calls `carea_allom` into a local for each cohort in the layer and does not write `c_area` back."

### R5-F6. "After `cohort_n` is formed at `:2693`" points inside the per-element loop and does not say whether prescribed recruitment is capped

- **Where:** Task 8, `task-08-step-03.md`, "Apply the cap after `cohort_n` is formed at `:2693` and before the creation threshold at `:2704`"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** The cited statement, `cohort_n = min(cohort_n, mass_avail/mass_demand)`, is inside `do_elem` and inside the `if_not_prescribed` branch. "After" it could mean inside the element loop, where the cap would be reapplied once per element (harmless, but it would also repeat the layer sum if that is placed there). It could also mean before `endif if_not_prescribed`, where the prescribed-recruitment branch (`cohort_n = currentPatch%area*EDPftvarcon_inst%prescribed_recruitment(ft) * hlm_freq_day`) would escape the cap. Placing the cap after `endif if_not_prescribed` caps both branches. The plan does not say which is intended.
- **Evidence:** `EDPhysiologyMod.F90`, `recruitment`: `do_elem: do el = 1, num_elements` ... `cohort_n = min(cohort_n, mass_avail/mass_demand)` ... `end do do_elem`, then `else` with the prescribed `cohort_n =` assignment, then `endif if_not_prescribed`, then `any_recruits: if (cohort_n > min_n_safemath) then`.
- **Suggested fix:** "Apply the cap once, between `endif if_not_prescribed` and `any_recruits: if (cohort_n > min_n_safemath) then`, so it limits both the seed-limited and the prescribed count, and so the seed-pool draw and `recruitment_rate`, which both use `cohort_n`, see the capped value."

### R5-F7. In the closed-mat test the open area is a rounding residue, which can be positive, so moss recruitment need not be exactly 0

- **Where:** Task 8, `task-08-step-05.md`, "in the closed-mat test, `FATES_RECRUITMENT_PF` for moss is 0 while moss crown area fills its patch"
- **Severity:** significant
- **Check:** expected to change
- **Finding:** The closed mat is built as `cohort_n = patch_in%area/c_area`, so the layer's crown area equals the patch area only to rounding. The patch area is at most the site area, 10⁴ m² (`EDTypesMod`: `area = 10000.0_r8`), so the rounding error is at most about 10⁻¹² m² (10⁴ × 10⁻¹⁶). The clamp catches only a negative residue. A positive one gives a cap of roughly 10⁻¹² ÷ 0.005 ≈ 2 × 10⁻¹⁰ plants, above `min_n_safemath` (10⁻¹²). That creates a recruit cohort and adds to `recruitment_rate`. The recruit survives the day: `terminate_cohorts` applies its `min_npm2` test only to cohorts that are not new, and `fuse_cohorts` fuses a cohort only with one whose `isnew` matches, so the recruit cannot merge into the mat. The next day's `ed_integrate_state_variables` clears `isnew`, and that day's level-2 `terminate_cohorts` removes it as below `min_npm2`. So `FATES_RECRUITMENT_PF` for moss may be tiny but nonzero every day rather than 0, and Sam would be checking against a 0 that the code does not guarantee. Whether this happens depends on the sign of the rounding.
- **Evidence:** `main/EDInitMod.F90`, the negative-initd branch: `cohort_n = patch_in%area/c_area`. `main/EDTypesMod.F90`: `area = 10000.0_r8`, `min_n_safemath = 1.0E-12_r8`, `min_npm2 = 1.0E-7_r8`. `EDPhysiologyMod.F90`, `recruitment`: `any_recruits: if (cohort_n > min_n_safemath)` and `currentSite%recruitment_rate(ft) = currentSite%recruitment_rate(ft) + cohort_n`. Footprint 0.005 m²: `task-03-step-04.md`, `MOSS_FOOTPRINT_M2 = 0.005`. Double-precision relative rounding is about 10⁻¹⁶ (IEEE 754 binary64). `EDCohortDynamicsMod.F90`, `terminate_cohorts`: `if_level_2: if (.not.currentCohort%isnew .and. level == 2) then` encloses `if  (currentCohort%n/currentPatch%area <= min_npm2 .or.`. `fuse_cohorts`: `if( currentCohort%isnew.eqv.nextc%isnew ) then`. `EDMainMod.F90`, `ed_integrate_state_variables`: `currentCohort%isnew = .false.`.
- **Suggested fix:** Either have Step 3 treat an open area below a stated precision as 0, for example `EDCanopyStructureMod`'s `co_area_target_precision`, made public or mirrored, and say so in the comment. Or change the expectation to "moss `FATES_RECRUITMENT_PF` is 0 or at rounding level (a recruit cohort of order 10⁻¹⁰ plants, removed by the next day's termination)".

### R5-F8. The verify step lists tests that do not change

- **Where:** Task 8, `task-08-step-05.md`, "in the cold-start nocomp moss test, recruitment continues while the patch is open. Non-moss answers do not change."
- **Severity:** significant
- **Check:** expected to change
- **Finding:** The cap binds only when it is smaller than the seed-limited count. In the cold-start tests the patch is far from closed, so `min` returns the uncapped count and those tests are expected to stay bit-for-bit; the main plan's rule excludes listing them. "Non-moss answers do not change" now contradicts the Global Constraints, which expect other PFTs in a test with moss to change through the shared soil column and canopy energy balance. The closed-mat test runs on the grass-and-moss surface dataset, so where the cap changes moss recruitment, and with it moss cover and leaf area, its grass may change too.
- **Evidence:** `global-constraints.md`: "Every test without moss stays bit-for-bit ... In a test with moss, other PFTs' answers may change through the shared soil column and the canopy energy balance, which is expected". The closed-mat test composes `clm/FatesALP2BareGrassMoss` (`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.9, the test name `...--clm-FatesALP2BareGrassMoss--clm-FatesMossClosedMat`), whose `user_nl_clm` sets the `..._grassmossPft4.nc` surface dataset. Main plan `execution-process.md`: the verify step records only the tests expected to change. `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.4: "A cold start gives moss a token cover of initial density × A, under 1% of the patch".
- **Suggested fix:** Delete the cold-start sentence. Replace "Non-moss answers do not change" with "In the closed-mat test, grass may change through the shared soil column on days the cap changes moss recruitment." Name the crown-area variable: "moss `FATES_CROWNAREA_PF` never exceeds `FATES_NOCOMP_PATCHAREA_PF`".

### R5-F9. Task 8 cites code and documents by line number

- **Where:** Task 8, `task-08.md`, `task-08-step-00.md`, `task-08-step-03.md`
- **Severity:** minor
- **Check:** line numbers
- **Finding:** Each reference, whether its claim holds, and what to anchor it to instead:
  - `task-08.md`, "companion design, design line 82": holds. Anchor: `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`'s bullet "**Recruitment is capped at the open area of the layer recruits enter.**" under "Recruitment, mortality and fusion".
  - `task-08.md`, "`EDPhysiologyMod.F90:2784-2786`": holds. Anchor: `recruitment`, `currentPatch%litter(el)%seed_germ(ft) - cohort_n / currentPatch%area *`.
  - `task-08.md`, "`FatesSoilBGCFluxMod.F90:806-819`": the claim holds, but the cited block shows only where decayed germinated seed goes (into the soil decomposition fluxes), not the rate. The rate is applied in `EDPhysiologyMod`'s `SeedDecay`: `litt%seed_germ_decay(pft) = litt%seed_germ(pft) * EDPftvarcon_inst%seed_decay_rate(pft)*years_per_day`, where `seed_decay_rate` is read from `fates_frag_seed_decay_rate` in `EDPftvarcon`. Anchor: `SeedDecay` for the rate, and `FatesSoilBGCFluxMod`'s "decaying seeds from the litter pool" loop (`litt%seed_decay(ipft) + litt%seed_germ_decay(ipft)`) for the destination.
  - `task-08.md`, Files, "at the count `:2693`", and `task-08-step-03.md`, "at `:2693`": holds. Anchor: `cohort_n = min(cohort_n, mass_avail/mass_demand)` (but see R5-F6 for placement).
  - `task-08-step-03.md`, "the creation threshold at `:2704`": holds. Anchor: `any_recruits: if (cohort_n > min_n_safemath) then`.
  - `task-08-step-00.md`, "`EDCanopyStructureMod.F90:1637-1665`": holds. Anchor: `subroutine CanopyLayerArea`.
  - `task-08-step-00.md`, "`:106`": holds. Anchor: `real(r8), parameter :: imperfect_fraction = 0._r8`.
  - `task-08-step-00.md`, "`:245-247`": holds. Anchor: `canopy_structure`'s demotion phase, `target_area = max(0._r8,arealayer - (1._r8-imperfect_fraction)*currentPatch%area)`.
- **Evidence:** FATES `aad460bd8`, the files and routines named above; `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`.
- **Suggested fix:** Replace each reference with its anchor above.

No findings under check 4.

## Task 9: Fire kills moss plants instead of defoliating them

### R5-F10. `CalculatePostFireMortality` cannot be reached from either FATES test harness until `SFMainMod` is added to the test library, and the plan does not anticipate that

- **Where:** Task 9, `task-09-step-00.md`, "Find whether the FATES fire unit tests (`fire_fuel_test`, `fire_equations_test`) or the cohort and patch factories can drive `CalculatePostFireMortality` ... If no route exists, stop and ask Sam"; `task-09.md`, Files: "tests per Step 0"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** At `aad460bd8`, the unit-test and functional-test builds link a `fates` library built from each directory's testing-only source list, and `fire/CMakeLists.txt` does not include `SFMainMod.F90`. So no existing test, unit or functional, can call `CalculatePostFireMortality`. `fire_equations_test`, `fire_fuel_test`, and the functional `fire/mortality` driver all call only `SFEquationsMod` and `FatesFuelMod` routines. Read literally, Step 0's question has the answer "no" and the plan says to stop. In fact a route exists for one more build-list edit: `SFMainMod`'s module dependencies are all in the test library except `FatesRxFireMod`, which depends only on `FatesConstantsMod`. Neither the edit nor the file is in Task 9's Files, and the edit is test-side infrastructure that belongs in the test commit, which Step 1 does not say. Adding `SFMainMod.F90` to the test library is not enough on its own. `CalculatePostFireMortality` is private to `SFMainMod`, whose only public routines are `DailyFireModel` and `UpdateFuelCharacteristics`, so a test cannot call it until it is made public, which is a production-code edit and so cannot go in the test commit. It also takes an `ed_site_type` and walks `currentSite%oldest_patch` through `%younger`, so the test has to link the factory-built patch into a site.
- **Evidence:** `fire/CMakeLists.txt` ("This file is required for unit testing, but is not used for production runs"): `SFParamsMod.F90`, `SFFireWeatherMod.F90`, `SFNesterovMod.F90`, `FatesFuelMod.F90`, `FatesFuelClassesMod.F90`, and `SFEquationsMod.F90`, with no `SFMainMod.F90` or `FatesRxFireMod.F90`. `SFMainMod.F90`'s `use` statements name `EDParamsMod`, `EDPftvarcon`, `EDTypesMod`, `FatesAllometryMod`, `FatesCohortMod`, `FatesConstantsMod`, `FatesFuelClassesMod`, `FatesGlobals`, `FatesInterfaceTypesMod`, `FatesLitterMod`, `FatesPatchMod`, `FatesRxFireMod`, `PRTGenericMod`, `PRTParametersMod`, `SFEquationsMod`, `SFParamsMod`, and `shr_log_mod`. `FatesRxFireMod.F90` uses only `FatesConstantsMod`. `testing/tests/functional/fire/mortality/FatesTestFireMortality.F90` uses `SFEquationsMod` only. `SFMainMod.F90`: `private`, `public :: DailyFireModel`, `public :: UpdateFuelCharacteristics`; `subroutine CalculatePostFireMortality(currentSite)` with `type(ed_site_type), intent(in), target :: currentSite` and `currentPatch => currentSite%oldest_patch`.
- **Suggested fix:** State the route in Step 0: "No test reaches `CalculatePostFireMortality` today. The route is a new unit-test directory (or a `.pf` in `moss_overlay_test`), adding `SFMainMod.F90` and `FatesRxFireMod.F90` to `fire/CMakeLists.txt`, making `CalculatePostFireMortality` public, and building a site that holds the factory-built patch. Stop only if `SFMainMod` will not build in the test library." Add `fire/CMakeLists.txt` to the Files. Add a scaffold step before Step 1 that makes `CalculatePostFireMortality` public and commits FATES, so the test commit builds. In Step 1, say the build-list edit lands in the test commit.

### R5-F11. Survivors keeping their leaf has no planned evidence at all

- **Where:** Task 9, `task-09.md`, Interfaces: "its leaf per plant is unchanged; `fire_litter_fluxes` ... sends all of the dead plants' leaf and reproductive carbon to `burn_flux_to_atm`"; `task-09-step-04.md`, "The unit tests are the evidence."
- **Severity:** significant
- **Check:** proposed code
- **Finding:** Task 9 makes two edits. Step 1's tests cover only the first: `fire_mort` and `fraction_crown_burned` set in `CalculatePostFireMortality`. The second edit, `leaf_burn_frac = 0` for a non-vascular survivor in `spawn_patches`, is tested by nothing: `EDPatchDynamicsMod` is not in the unit-test library, and Step 4 says no system test burns. So Step 4's "the unit tests are the evidence" covers one of the two edits. (The routing of the dead plants' leaf and reproduction to `burn_flux_to_atm` is unchanged `fire_litter_fluxes` code driven by `fraction_crown_burned`, which Step 1 pins at 1, so that behavior does have evidence.) The plan's own rule makes this a stop rather than a gap to leave: a capability the task is scoped to deliver cannot be verified.
- **Evidence:** `EDPatchDynamicsMod.F90`, `spawn_patches`: `if (prt_params%vascular(currentCohort%pft) == ifalse) then` / `leaf_burn_frac = currentPatch%fuel%frac_burnt(fuel_classes%live_moss())`. `fire_litter_fluxes`: `donatable_mass = num_dead_trees * (leaf_m+repro_m) * & (1.0_r8-currentCohort%fraction_crown_burned)` into `new_litt%moss_fines` for a non-vascular PFT, and `burned_mass = num_dead_trees * (leaf_m+repro_m) * currentCohort%fraction_crown_burned`. `biogeochem/CMakeLists.txt` (testing list) has no `EDPatchDynamicsMod.F90`.
- **Suggested fix:** Make Step 0 also find a route for the survivor's leaf-burn fraction, or ask Sam how it is to be verified. One route: pull the survivor's leaf-burn-fraction choice out into a small pure function in a test-library module (woody flag, vascular flag, `fraction_crown_burned`, and the live-grass and live-moss `frac_burnt` in; `leaf_burn_frac` out), called from `spawn_patches` and unit-tested. Another is a system test that forces fire on a moss patch. Either way, Step 4 should name what evidences each of the two edits.

### R5-F12. "No ALP2 test has ever burned" rests on one pre-overlay run, but SPITFIRE is on in these tests, so "no system test changes answers" is not established

- **Where:** Task 9, `task-09-step-00.md`, "No ALP2 test has ever burned ([the 2026-09-07 findings in main-plan Task 13's Step 3] ...), so system tests cannot show this rule"; `task-09-step-04.md`, "Expected: no system test changes answers, because none burns."
- **Severity:** significant
- **Check:** expected to change
- **Finding:** The cited finding reports one suite run, in which `FATES_BURNFRAC` was zero every day and live-moss effective moisture was at or above extinction on 100% of days. That run predates the overlay. Moss then held a recruit-sized cover peaking at 0.024% of its patch, and the closed-mat test did not exist. The moss tests do run SPITFIRE: `FatesColdNoCompFixedBioGeo` includes `FatesColdNoComp`, which includes `FatesCold`, which includes `Fates`, which sets `fates_spitfire_mode = 1`. Under Tasks 3 and 4 the closed-mat test has a full moss mat, so live-moss fuel loading is far larger than in the cited run. Whether any test now burns has not been checked. If one does, Task 9 changes its moss answers, and the step's expectation would be wrong with no instruction for that case.
- **Evidence:** `docs/superpowers/plans/2026-08-19-moss-grass-pft/plan/task-13.md`, "Established 2026-09-07": "**No fire occurred.** `FATES_BURNFRAC` is zero on every day, so every burn-side diagnostic in this run is structurally zero" and "Moss crown area peaks at 1.2e-4 m2 m-2, 0.024% of the patch it owns". `cime_config/testdefs/testmods_dirs/clm/Fates/user_nl_clm`: `fates_spitfire_mode = 1`. The `include_user_mods` chain is as stated above.
- **Suggested fix:** Step 0: "The only recorded check (2026-09-07, one pre-overlay run) found no fire." Step 4: "Expected: answers change only in a test whose `FATES_BURNFRAC` is nonzero on some day. Check `FATES_BURNFRAC` in every moss test, the closed-mat test first. Where it is nonzero, moss plant number falls on burn days, moss leaf per plant does not, and moss fire mortality is nonzero. Where it is zero everywhere, no answers change."
- **Note:** `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` states the same claim as fact (§5.5, "No ALP2 test has ever burned, so system tests cannot show this rule"), so the suggested Step 0 and Step 4 wording would leave the plan contradicting that spec; it needs the same qualification.

### R5-F13. The test does not require a distinct fraction burnt per fuel class, so a moss branch that reads the live-grass class passes if the test sets every class to 0.3

- **Where:** Task 9, `task-09-step-01.md`, "a moss cohort in a patch with `fire == 1` and a live-moss fraction burnt of 0.3 gets `fire_mort` 0.3"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** The most likely wrong implementation is `frac_burnt(fuel_classes%live_grass())`, copied from the grass line that sits next to the moss line in `spawn_patches`. A test that sets only the live-moss class catches that wrong code, because the fixture leaves every other class at 0 and the wrong read then gives 0, not 0.3. A test that sets every class at once (`frac_burnt(:) = 0.3`) does not catch it, and Step 1 does not rule that out. The plan should require a distinct fraction burnt for each fuel class, at least live grass ≠ live moss, as the `designing-unit-test-cases` skill asks ("One distinct marker per slot"). Otherwise only the mirror test's "apply the moss branch to grass" mutation is guarded against, and the wrong-class read is not.
- **Evidence:** `EDPatchDynamicsMod.F90`, `spawn_patches`: `leaf_burn_frac = currentPatch%fuel%frac_burnt(fuel_classes%live_moss())` immediately followed by `else` / `leaf_burn_frac = currentPatch%fuel%frac_burnt(fuel_classes%live_grass())`. `fire/FatesFuelMod.F90`, `Init`: `this%frac_burnt(1:num_fuel_classes) = 0.0_r8`, called by `FatesPatchMod`'s `Create` (`call this%fuel%Init()`), which `FatesFactoryMod`'s patch factory calls (`call patch%Create(`).
- **Suggested fix:** "Set every fuel class's `frac_burnt` to a distinct value, with live moss 0.3 and live grass different from it, so that a moss branch reading the wrong class fails."

### R5-F14. After Task 9, a FATES comment and a sentence in `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md` still say the live-moss burn cap reaches `leaf_burn_frac`

- **Where:** Task 9, `task-09.md`, Files; `task-09-step-03.md`, "Amend main spec §6, which describes non-woody burning as defoliation without mortality, for moss."
- **Severity:** minor
- **Check:** proposed code
- **Finding:** After Task 9, the capped and mineral-scaled live-moss `frac_burnt` becomes moss `fire_mort`, and moss `leaf_burn_frac` is 0. Two texts state the old behavior, and Task 9 touches neither. The comment in `CalculateFuelBurnt` explains `hlm_moss_max_burn_frac` in terms of `leaf_burn_frac`. `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md` §6's separate bullet on the burn-fraction cap ends with the cohort-level combustion inheriting the cap through `leaf_burn_frac`. Step 3's description of §6 points at the defoliation bullet only.
- **Evidence:** `fire/FatesFuelMod.F90`, `CalculateFuelBurnt`: "so a cap dialed in during tuning is not the fraction that finally reaches leaf_burn_frac." `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md` §6: "Because moss cohort `leaf_burn_frac` is keyed off the live-moss class's `frac_burnt`, the cohort-level combustion inherits this limit automatically."
- **Suggested fix:** Add `fire/FatesFuelMod.F90` (the `CalculateFuelBurnt` comment: the cap now reaches moss `fire_mort`) to Task 9's Files. In Step 3, amend both §6 bullets, the defoliation one and the burn-fraction-cap one.

### R5-F15. Task 9 cites code and documents by line number

- **Where:** Task 9, `task-09.md`
- **Severity:** minor
- **Check:** line numbers
- **Finding:** Each reference, whether its claim holds, and what to anchor it to instead:
  - "companion design, design line 86": holds. Anchor: `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`'s bullet "**Fire kills moss plants in proportion to the live moss it consumes (Sam, 2026-11-11).**"
  - "`fire/SFMainMod.F90:610-632` computes it for woody PFTs only": holds. Anchor: `CalculatePostFireMortality`, the block `if (prt_params%woody(currentCohort%pft) == itrue) then` ... `currentCohort%fire_mort = TotalFireMortality(...)`.
  - "`biogeochem/EDPatchDynamicsMod.F90:1104-1105`": holds. Anchor: `spawn_patches`, `leaf_burn_frac = currentPatch%fuel%frac_burnt(fuel_classes%live_moss())`.
  - "`fire/FatesFuelMod.F90:512`": holds. Anchor: `CalculateFuelBurnt`, `this%frac_burnt(i) = this%frac_burnt(i)*(1.0_r8 - SF_val_miner_total)`.
  - Interfaces, "`fire_litter_fluxes` (`EDPatchDynamicsMod.F90:2323-2348`)": holds. Anchor: `fire_litter_fluxes`, from `num_dead_trees = (currentCohort%fire_mort  * &` to `site_mass%burn_flux_to_atm(dtype_ifire) = site_mass%burn_flux_to_atm(dtype_ifire) + burned_mass`.
- **Evidence:** FATES `aad460bd8`, the files and routines named above; `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`.
- **Suggested fix:** Replace each reference with its anchor above.

No findings under checks 1, 4.

## Task 10: Druel's conductance for moss water loss

### R6-F1. `LeafLayerPhotosynthesis` has no moss branch, and the cited ":1595" is inside the Ci iteration loop, where a call never runs after the converged iteration

- **Where:** Task 10, `task-10.md`, "the moss branch of `LeafLayerPhotosynthesis` after the solve, about `:1595`"; `task-10-step-03.md`, "call it in the moss branch after the solve as this task's summary says"
- **Severity:** significant
- **Check:** cited code
- **Finding:** The plan says there is a moss branch in `LeafLayerPhotosynthesis` to put the call in. There is none: the routine's banner says it "does not itself branch on is_moss", and the only moss branches are in `CiFunc` and `CiBisection`. The cited location is a blank line inside `iter_loop`, just before `end do iter_loop`. Every exit from that loop goes through `exit iter_loop` before reaching it, so a call placed there runs only on non-final iterations. The next `CiFunc` call then overwrites `gs` with `gs0`, and the term is lost. Nothing in Step 2 would catch that (see R6-F3). The plan also never says how the term combines with the intercept. `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md`'s B2 decision is the intercept term plus the photosynthesis-driven term (§5.6), which means `gs = gs + term`, since `gs` already equals `gs0` on the moss path at that point.
- **Evidence:** `biogeophys/LeafBiophysicsMod.F90`, `LeafLayerPhotosynthesis`, banner: "This routine does not itself branch on is_moss; it forwards it and fwet_moss_tot to CiFunc and CiBisection". The loop ends with `call CiBisection(...)`, `loop_continue = .false.`, `exit iter_loop`, `end if`, a blank line, `end do iter_loop`, followed by the `c13disc = 4.4_r8 + ...` block. The Newton branch exits with `if (abs(fval) <= ci_tol ) then ... exit iter_loop`. `CiFunc` sets `gs = gs0` for moss on every call. `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.6, the B2 bullet: "Moss conductance becomes the intercept term above plus `g = 1.6 × agross × can_press ÷ (ci − co2_cpoint) × fvpd`".
- **Suggested fix:** In `task-10.md` and Step 3, say that Step 3 adds a new `if (is_moss)` block to `LeafLayerPhotosynthesis` after `end do iter_loop` and before the `c13disc` assignment, setting `gs = gs + MossDruelConductance(agross, ci, co2_cpoint, can_press, max(0._r8, veg_esat - can_vpress) * 1.e-3_r8, lb_params%<a1 member>, lb_params%<b1 member>)`. Say that the routine's banner must be updated, since it will then branch on `is_moss`.
- **Note:** The `is_moss` branches in `LeafBiophysicsMod.F90` at `aad460bd8` are only the two in `CiFunc` and the one in `CiBisection` (the `ci_l` fallback). In `LeafLayerPhotosynthesis`, the blank line before `end do iter_loop` is reached only on the path that continues the loop.

### R6-F2. "Two `hlm_moss_*` reals, copied to `lb_params` as `moss_co2_film_min` is" contradicts the pattern it names: `moss_co2_film_min` has no `hlm_*` variable

- **Where:** Task 10, `task-10.md`, "`main/FatesInterfaceMod.F90`, `main/FatesInterfaceTypesMod.F90` (two `hlm_moss_*` reals, copied to `lb_params` as `moss_co2_film_min` is)"; `task-10-step-03.md`, "add the two reals, their unset checks, and their copy to `lb_params`"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** `moss_co2_film_min` is never an `hlm_*` variable, and nothing copies it. `set_fates_ctrlparms` writes the host's value straight into `lb_params%moss_co2_film_min`, flushes it to unset there, and checks it there. `FatesInterfaceTypesMod` does not declare it, and says so. The plan asks for two things that cannot both hold. Following the words "two `hlm_moss_*` reals … copied" means declaring `hlm_moss_*` in `FatesInterfaceTypesMod` and then copying them into `lb_params` at some point the plan does not name. No such copy step exists anywhere for the implementer to copy. Following "as `moss_co2_film_min` is" means no `FatesInterfaceTypesMod` change at all. Two implementers would produce different code, and the first would have to invent where the copy happens. Task 6's FATES pattern, `hlm_moss_*` in `FatesInterfaceTypesMod`, is the wrong template here, because `LeafBiophysicsMod` cannot use-associate `FatesInterfaceTypesMod`. Its standalone build forbids that, which is why the existing scalar lives on `lb_params`.
- **Evidence:** `main/FatesInterfaceMod.F90`, `set_fates_ctrlparms`, in the flush block: "! On lb_params, not FatesInterfaceTypesMod, so that LeafBiophysicsMod stays / ! buildable standalone" and `lb_params%moss_co2_film_min = unset_double`. In the tag dispatch: `case ('moss_co2_film_min')` / `lb_params%moss_co2_film_min = rval`. In the check block, under `if (hlm_use_moss == itrue)`: `if( abs(lb_params%moss_co2_film_min-unset_double)<1e-10 )`. `main/FatesInterfaceTypesMod.F90`: "Note: the host setting that floors the moss water-film factor is NOT here." `biogeophys/LeafBiophysicsMod.F90`, the `moss_co2_film_min` member comment: "It lives here, rather than being read from FatesInterfaceTypesMod as hlm_moss_co2_film_min … A use-association on FatesInterfaceTypesMod would break that build."
- **Suggested fix:** Replace the parenthetical with: "two new `lb_params` members (for example `moss_cond_vpd_a1` and `moss_cond_vpd_b1`), set directly by `set_fates_ctrlparms` under tags `moss_cond_vpd_a1` and `moss_cond_vpd_b1`, flushed to `unset_double` beside `lb_params%moss_co2_film_min` and checked beside it under `hlm_use_moss == itrue`, exactly as `moss_co2_film_min` is; no change to `FatesInterfaceTypesMod`." Drop `FatesInterfaceTypesMod.F90` from the Files list. In Step 3, change "their copy to `lb_params`" to match.

### R6-F3. Nothing tests the call site, and the call-site VPD clamp is the only thing that keeps the function from dividing by zero

- **Where:** Task 10, `task-10-step-02.md` (all four cases are of the function alone); `task-10.md`, "VPD is `max(0, veg_esat − can_vpress)` in kPa"; `task-10-step-04.md`, "`0 < a1 < 1` (so `x < 1` at any VPD ≥ 0)"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** Step 2 tests only the pure function. Everything that wires it in is untested: the call placed after the loop (R6-F1), `gs0` plus the term rather than the term alone, the Pa-to-kPa conversion, the moss-only gating, and the VPD clamp. The clamp matters. The function's own `fvpd` clamp, `max(0, x ÷ (1 − x))`, handles `x ≤ 0` but not `x ≥ 1`. The range check gives `x < 1` only for VPD ≥ 0, and negative VPD is reachable, because `can_vpress` is the host's unclamped canopy-air vapor pressure. Given a negative VPD, `x = a₁ − b₁ × VPD` exceeds `a₁`. At the defaults, `x` is exactly 1, a division by zero, at VPD = −(1 − 0.85) ÷ 0.41 ≈ −0.366 kPa. At more negative VPD, `x` exceeds 1 and `x ÷ (1 − x)` is negative, so the clamp returns 0 for strongly supersaturated air instead of the low-VPD maximum. Between that VPD and 0, `fvpd` exceeds its VPD-0 value and grows without bound as VPD nears the singularity. A call site that omits `max(0, ·)` or the `1e-3` passes every Step 2 test. So does one that replaces `gs` with the term, or that sits inside the loop. The system-test verify step cannot catch it either: it expects "roughly 500 s m⁻¹ ÷ btran and below", and the intercept alone delivers that.
- **Evidence:** `FatesPlantRespPhotosynthMod.F90`, `FatesPlantRespPhotosynthDrive`, passes `bc_in(s)%esat_tv_pa(ifp)` as `veg_esat` and `bc_in(s)%eair_pa(ifp)` as `can_vpress`. CTSM `clmfates_interfaceMod.F90`, `wrap_photosynthesis`: `this%fates(nc)%bc_in(s)%eair_pa(ifp) = eair(p)`. `CanopyFluxesMod.F90` passes `eah(begp:endp)`, computed as `eah(p) = forc_pbot(c) * qaf(p) / 0.622_r8` with no cap at `svpts(p)`. For comparison, CTSM's own `vpd(p) = max((svpts(p) - eah(p)), 50._r8) * 0.001_r8` clamps it. Defaults a₁ = 0.85 and b₁ = 0.41 are from `task-10-step-04.md`. There is precedent for setting `lb_params` in a unit test: `testing/tests/unit/moss_fwet_test/test_MossFwet.pf` has `use LeafBiophysicsMod, only : lb_params` and sets `lb_params%moss_co2_film_min`. `LeafBiophysicsMod.F90` is in the unit-test library (`biogeophys/CMakeLists.txt`).
- **Suggested fix:** Two changes. (a) Take raw VPD in kPa into `MossDruelConductance` and clamp it at 0 inside, `x = a1 - b1*max(0._r8, vpd_kpa)`, so that the function is safe for any input. Add a Step 2 case at negative VPD, for example −1 kPa, expecting the VPD-0 value. It is red against the scaffold, and the mutation that removes the clamp turns it into a division-by-zero trap or a 0. (b) Add a test of `LeafLayerPhotosynthesis` itself: `is_moss` true, with light and known `veg_esat`, `can_vpress`, and `gs0`, asserting `gs = gs0 + MossDruelConductance(...)` evaluated with the returned `agross` and `ci`. Add its mirror with `is_moss` false, asserting `gs` is unchanged. Or, if Sam prefers not to build that fixture, state in Step 6 a check that separates the term from the intercept, for example that moss conductance exceeds the intercept times btran in daytime.
- **Note:** `eah(p) = forc_pbot(c) * qaf(p) / 0.622_r8` in `CanopyFluxesMod.F90` is not capped at `svpts(p)`. `FatesPlantRespPhotosynthDrive` passes `bc_in(s)%eair_pa(ifp)` to `LeafLayerPhotosynthesis` without `GetConstrainedVPress`.

### R6-F4. The returned `agross` and `ci` come from different Ci values, so the denominator can be zero or negative while `agross` is positive, and Step 2 tests only the equality case

- **Where:** Task 10, `task-10.md`, "`ci − co2_cpoint` can be 0 or negative. In both cases the term is 0"; `task-10-step-02.md`, "with `ci` equal to `co2_cpoint`, and with `agross` 0, `g = 0` with no trap; the first is green against the scaffold, owing a mutation that removes the guard"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** The plan treats a non-positive `ci − co2_cpoint` as an edge case. It is reachable with `agross > 0`. `LeafLayerPhotosynthesis` returns `agross` evaluated at the input of the last `CiFunc` call, but `ci` is that call's prediction. On convergence the two differ by up to `ci_tol`, 0.5 Pa. So `agross` can be positive while the returned `ci` is at or below `co2_cpoint`, and an unguarded quotient is then negative, which makes `gs` negative or tiny. The guard therefore has to be `ci - co2_cpoint <= 0`. Step 2 pins only equality. A guard written `== 0._r8`, or `abs(ci - co2_cpoint) < nearzero`, passes all four cases. The second case, `agross` 0, has no track label and no mutation. With the `ci` and `co2_cpoint` of the other cases, it returns 0 by plain arithmetic, so no plausible mutation can redden it. `agross` is also 0 with `ci` above `co2_cpoint` when the moss wetness scaler is 0, but that case returns 0 by plain arithmetic, so it pins nothing. The zero-`agross` case that exercises the guard is `ci` at `co2_cpoint`. There, both C3 rates clamp their numerators, so the quotient is 0 ÷ 0. The plan also leaves open which Ci the term reads. Wet moss sits near the compensation point, so a 0.5 Pa mismatch is a large share of the denominator. Neither question is settled anywhere.
- **Evidence:** `LeafBiophysicsMod.F90`, `LeafLayerPhotosynthesis`: `call CiFunc(ci0, ...)` returns `agross` at `ci0`, then `ci = ci0 - fval` and `if (abs(fval) <= ci_tol ) then ... exit iter_loop`. In `CiBisection`, `agross` comes from `CiFunc(ci_b, ...)` and `ci = ci_b - fval_b`. `FatesPlantRespPhotosynthMod.F90`: `real(r8), parameter :: ci_tol = 0.5_r8`. `AgrossRubiscoC3`: `ac = vcmax * max(ci-co2_cpoint, 0._r8) / ...`, and likewise `aj = je * max(ci-co2_cpoint, 0._r8) / ...` in `AgrossRuBPC3`. `LeafLayerBiophysicalRates`: `vcmax = vcmax * moss_wetness_scaler`. `FatesPatchMod.F90`, `MossWetnessScaler = min(1.0_r8, this%fwet_moss_liq/hlm_moss_vcmax_fwet_thresh)`, which is 0 when `fwet_moss_liq` is 0. `CiFunc`, C3 branch: `agross = min(ac,aj)`. For "wet moss sits near the compensation point": `MossCO2FilmFactor`'s comment says "Where the factor is small, net uptake is driven toward zero and gross assimilation settles back toward leaf maintenance respiration."
- **Suggested fix:** In Step 2, replace the `agross`-0 case with two cases. First, `ci` below `co2_cpoint` with `agross` 4, expecting `g = 0`: green against the scaffold, owing the mutation `<= 0` → `== 0`. Second, `agross` 0 at `ci` equal to `co2_cpoint`, expecting `g = 0` with no trap: green, owing the mutation that removes the guard. Label every case. In `task-10.md` item 2, name the Ci the term reads: either the returned `ci`, accepting the up-to-`ci_tol` mismatch, or the Ci at which `agross` was evaluated, which needs a new output or local. Then Task 13's revisit of "how the conductance term evaluates Ci" starts from a stated choice.

### R6-F5. The VPD-1 kPa case sits where `fvpd` is 1, so a mutation of the VPD term can pass both nonzero cases

- **Where:** Task 10, `task-10-step-02.md`, "at VPD 1 kPa, `g = 1.6 × 4 × 90000 ÷ 26 × (0.5 ÷ 0.5)`"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** At a₁ 0.8, b₁ 0.3, and VPD 1 kPa, `fvpd` is 0.5 ÷ 0.5 = 1, the multiplicative identity. The only other nonzero case is at VPD 0. Both 0 and 1 are fixed points of any power of VPD, so a mutation such as `x = a1 - b1*vpd_kpa**2` passes both nonzero cases. It also passes the VPD-3 case, which the `fvpd` clamp sends to 0 either way. The functional form of the VPD response is therefore never pinned. This is the "scale factor of one" shape in the `designing-unit-test-cases` skill.
- **Evidence:** Arithmetic from the step's own values: x = 0.8 − 0.3 × 1 = 0.5 and fvpd = 0.5 ÷ (1 − 0.5) = 1. At VPD 3, x = 0.8 − 0.9 < 0 under either form.
- **Suggested fix:** Move the case to a VPD that is neither 0 nor 1, and below a₁ ÷ b₁ ≈ 2.67 kPa. For example, at 2 kPa, x = 0.2 and fvpd = 0.25. Or keep VPD 1 and change a₁ to a value where `fvpd` ≠ 1.

### R6-F6. Step 6 says moss carbon is unchanged to first order, but moss transpiration dries soil layer 1, which the moss wetness proxy reads; the same water reaches grass in the mixed tests

- **Where:** Task 10, `task-10-step-06.md`, "Moss carbon is unchanged to first order, because the term does not feed back on the carbon solve; any change in moss carbon comes through canopy temperature"; "Expected to change in every moss test, SP included: moss transpiration, latent heat, canopy temperature, and soil layer 1 water"
- **Severity:** significant
- **Check:** expected to change
- **Finding:** Moss roots are all in soil layer 1, so the new transpiration lowers layer-1 water. The step says so itself. Both moss wetness proxies take the wetter of layer-1 saturation and the canopy store. The liquid proxy sets the wetness scaler on moss Vcmax and leaf respiration, and the total proxy sets the CO₂ water-film factor. Whenever the canopy store is the drier ingredient, lower layer-1 water lowers both proxies. The lower liquid proxy lowers moss Vcmax and leaf respiration below the scaler's threshold. The lower total proxy raises the CO₂ water-film factor, which is 1 for bone-dry moss and falls as moss wets, so CO₂ supply rises. These are first-order routes to moss GPP and NPP, and, outside SP, to leaf carbon and height. They do not go through canopy temperature, and they push in opposite directions, so the sign of the change is not fixed. `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.6 draws the same link ("After this design, moss transpiration falls as the moss itself dries only through the wetness scaler on Vcmax"). The step also omits grass. In the `FatesALP2BareGrassMoss` tests, nocomp and SP, grass and moss patches share one soil column, so grass btran, transpiration, and GPP change too. It also omits the wetness diagnostics already on the `FatesNvp` tape, the `FATES_MOSS_FWET_*` fields and `FATES_MOSS_WETNESS_SCALER`, which should move with soil layer 1.
- **Evidence:** `biogeochem/FatesPatchMod.F90`, `UpdateMossFwetLiq`: `this%fwet_moss_soil_liq = MossSoilSaturation(h2o_liqvol_top, watsat_top)` and `this%fwet_moss_liq = max(this%fwet_moss_soil_liq, this%fwet_moss_canopy_liq)`. `UpdateMossFwetTot`: `this%fwet_moss_tot = max(this%fwet_moss_soil_tot, this%fwet_moss_canopy_tot)`. `MossWetnessScaler = min(1.0_r8, this%fwet_moss_liq/hlm_moss_vcmax_fwet_thresh)`. `LeafBiophysicsMod.F90`, `CiFunc`: `co2_film_factor = MossCO2FilmFactor(fwet_moss_tot)`. `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.6, "Water supply stays as it is": "Moss keeps `fates_allom_fnrt_prof_mode` 5, all roots in soil layer 1". Test list: `cime_config/testdefs/testlist_clm.xml` has `FatesALP2BareGrassMoss` entries under both `I2000Clm60FatesSpRsGs` and `I2000Clm60Fates`. `LeafBiophysicsMod.F90`, `MossCO2FilmFactor` header: "Returns a fraction in (0,1]: 1 for bone-dry moss, falling steeply as the moss wets."
- **Suggested fix:** Replace the moss-carbon sentence with: "Moss carbon changes through the soil-layer-1 ingredient of the wetness proxies. As moss transpiration dries layer 1, `FATES_MOSS_FWET_SOIL_LIQ` and `FATES_MOSS_FWET_SOIL_TOT` fall, and so do `FATES_MOSS_FWET_LIQ` and `FATES_MOSS_FWET_TOT` on days the canopy ingredient does not dominate. That lowers the wetness scaler below its threshold and raises the CO₂ film factor, so moss GPP and NPP may change in either direction. Canopy temperature is a further route. In the GrassMoss tests, grass btran, transpiration, and GPP change through the shared soil."
- **Note:** `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` repeats the claim Step 6 makes, in §5.6's "Consequence" bullet ("Moss carbon changes only through canopy temperature, to first order."), so that spec needs the same correction. That bullet already says other PFTs in the same test may change, which agrees with this finding's point about grass.

### R6-F7. The intercept also reaches the carbon solve through `CiMinMax`'s bisection bracket, and makes a `CiBisection` comment false

- **Where:** Task 10, `task-10-step-00.md`, "Confirm that for moss the Ci residual uses only the film conductance …, so `gs` set after the solve cannot feed back on carbon"; `task-10.md`, "it sets water loss and does not feed back on carbon"
- **Severity:** minor
- **Check:** cited code
- **Finding:** The claim is true of the post-solve term. It is not true of the intercept, which this task also raises from 0 to 83,000. `CiMinMax` sizes the bisection bracket's high-Ci end from `gs0`. With the intercept at 0, `gs0` is the `gsmin0` floor, and the bracket's resistance term `1.6/gs0` is large enough to enclose moss's film-limited resistance in all but extreme cases. At 83,000 × btran that term shrinks by about five orders of magnitude, so whenever the Newton loop falls through to bisection, the first bracket will usually miss the root of wet, film-limited moss. Bisection then takes the moss-aware wide fallback. That changes the converged Ci and `agross` by up to the solver tolerance, and it makes the existing comment's premise false: the comment says the bracket stays under the high end "only because a moss PFT's zeroed stomatal parameters leave the stomatal term large". It does not abort, since the fallback bound encloses the root for any inputs. Step 0 does not check this, and Step 3 does not update the comment.
- **Evidence:** `LeafBiophysicsMod.F90`, `CiMinMax`: `rmax = 1.25_r8*(h2o_co2_bl_diffuse_ratio/gb + h2o_co2_stoma_diffuse_ratio/gs0)`. `CiBisection` calls `CiMinMax(..., gb,gs0,ci_l,ci_h)`, and its comment reads: "it stays under the high end only because a moss PFT's zeroed stomatal parameters leave the stomatal term large." `LeafLayerBiophysicalRates`: `gs0 = max(gsmin0,lb_params%stomatal_intercept(ft)*btran)`. `gsmin0 = 101325.0_r8/(rgas_J_K_kmol * 293.15 )*umol_per_kmol/rsmax0`, about 0.2 µmol m⁻² s⁻¹ (the comment above `gsmin0` in `LeafBiophysicsMod.F90`: "101325.0_r8/(8314.4598 * 293.15 )*1.e9/2.e8  ~ 0.2 [umol/m2/s]"). The ratio 83,000 ÷ 0.2 ≈ 4 × 10⁵ gives the "about five orders of magnitude".
- **Suggested fix:** In Step 0, add: confirm that `gs0` enters the moss carbon solve only through `CiMinMax`'s `rmax`, and that `CiBisection`'s moss fallback still encloses the root. In Step 3, update the `CiBisection` comment. In Step 6, say that moss carbon may also differ at solver-tolerance level wherever bisection runs.
- **Note:** `CiMinMax` is called only from `CiBisection`. On the moss path, `gs0` reaches the carbon solve only through that call's `rmax`, because `CiFunc`'s moss branch only copies it to `gs`. 83,000 ÷ 0.2 ≈ 4 × 10⁵, from the plan's intercept and the "~ 0.2 [umol/m2/s]" comment on `gsmin0`.

### R6-F8. Step 6 omits the `lnd_in` change in every FATES test

- **Where:** Task 10, `task-10-step-06.md`, "Expected to change in every moss test, SP included"
- **Severity:** minor
- **Check:** expected to change
- **Finding:** Following Task 6's pattern, `fates_moss_cond_vpd_a1` and `_b1` get `use_fates=".true."` defaults and join `setup_logic_fates`'s list. Every FATES test's `lnd_in` therefore gains two entries, moss or not, which shows as a namelist-comparison difference against baseline. Step 6 mentions only moss tests.
- **Evidence:** `bld/CLMBuildNamelist.pm`, `setup_logic_fates`: the list containing `"fates_moss_max_burn_frac", "fates_moss_vcmax_fwet_thresh",` sits inside `if (&value_is_true( $nl_flags->{'use_fates'})  )`. `namelist_defaults_ctsm.xml`: `<fates_moss_vcmax_fwet_thresh use_fates=".true.">0.6</fates_moss_vcmax_fwet_thresh>`.
- **Suggested fix:** Add: "Every FATES test gains the two namelist reals in `lnd_in` (namelist comparison); values change only in the tests above."

### R6-F9. Step 4 changes namelist code but does not run `build-namelist_test.pl`

- **Where:** Task 10, `task-10-step-04.md`, "Plumb the two reals with defaults 0.85 and 0.41 … Build, review, commit CTSM"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** Step 4 edits `CLMBuildNamelist.pm`, both namelist XML files, and `controlMod`. The `ctsm-system-tests` skill requires `bld/unit_testers/build-namelist_test.pl` for any change to namelist code, and the main plan's namelist task ran it. Task 6's Step 4, which this step follows, omits it too.
- **Evidence:** `ctsm-system-tests` skill: "A change that touches namelist code additionally runs `bld/unit_testers/build-namelist_test.pl`". `docs/superpowers/plans/2026-08-19-moss-grass-pft/plan/task-01.md`, Step 7: "`cd bld/unit_testers && ./build-namelist_test.pl` — no new failures".
- **Suggested fix:** Add "run `bld/unit_testers/build-namelist_test.pl` and confirm no new failures" before the CTSM commit.
- **Note:** No page of the overlay plan, and neither the main plan's `execution-process.md` nor its `global-constraints.md`, requires `build-namelist_test.pl`.

### R6-F10. Text that the intercept change makes false, and that no step updates

- **Where:** Task 10, `task-10-step-03.md`, "set the intercept in `make_moss_params.py` and regenerate"; `task-10-step-05.md`, "Amend main spec §5, which says moss has no stomatal solve and a floor conductance"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** Three statements become false when moss's intercept goes from 0 to 83,000, and the plan updates none of them. (a) The generator comment above `"fates_leaf_stomatal_intercept": 0.0` says the value is zeroed "so any stray use shows up as zero" and that "At zero it simply loses to the gsmin0 floor". (b) `CiFunc`'s moss comment says `gs0` is floored "even when the stomatal intercept parameter is zero, as it is for moss". (c) `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md` says the floored conductance is "real but inert". That claim is in §3, the rooting-profile bullet's amendment note, and not in §5. Step 5 attributes the floor-conductance text to §5, where it does not appear, and does not amend §3. Under the plan's rule, the task whose change makes text in `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md` untrue amends it.
- **Evidence:** `src/fates/tools/make_moss_params.py`, comment above `"fates_leaf_stomatal_intercept": 0.0`: "At zero it simply loses to the gsmin0 floor … All three are zeroed so any stray use shows up as zero rather than as a plausible number." `LeafBiophysicsMod.F90`, `CiFunc`, moss branch: "which LeafLayerBiophysicalRates floors at gsmin0 … even when the stomatal intercept parameter is zero, as it is for moss." `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md`, §3, "A shallow rooting profile with ZERO root carbon" bullet, amendment: "Moss's floored stomatal conductance is real but inert: its demand is order 1e-7 mm per timestep". §5's moss bullet says only "no stomatal solve; CO₂ diffuses through the leaf boundary layer".
- **Suggested fix:** In Step 3, add: rewrite the generator's intercept comment to give the value's source (`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.6, B1, Druel's g₀) and drop "zeroed"; update the `CiFunc` moss comment. In Step 5, amend `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md` §3's "real but inert" note as well as §5 and §8, and describe §5's current text accurately.
- **Note:** The generator comment is the same at `aad460bd8` and in the working tree. `docs/superpowers/specs/2026-08-19-moss-grass-pft-design.md`'s §5 moss bullet says "no stomatal solve; CO₂ diffuses through the leaf boundary layer", and no section other than §3 mentions the floored conductance.

### R6-F11. The scaffold does not make `MossDruelConductance` public, and Step 2 does not register the new `.pf`

- **Where:** Task 10, `task-10-step-01.md`, "scaffold `MossDruelConductance` returning 0 and the two `lb_params` members"; `task-10-step-02.md`, "Commit the tests alone in FATES"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** `LeafBiophysicsMod` is `private` by default and lists each public routine. Unless the scaffold adds `public :: MossDruelConductance`, Step 2's test cannot call it. The Interfaces line does not say "public", although Task 3's does ("new public `dbh_from_bleaf`"). Step 2 adds `test_MossConductance.pf` to an existing directory, `moss_overlay_test`, created in Task 2. That needs an entry in the directory's `pfunit_sources`. It also needs the stale-driver handling the `pfunit-tests` skill describes, because a new `.pf` in an existing test directory is silently dropped on an incremental rebuild. Unlike Task 6's Step 2, the step does not say to run the tests and confirm they ran.
- **Evidence:** `LeafBiophysicsMod.F90` module header: `private`, followed by `public :: LeafLayerPhotosynthesis`, …, `public :: MossCO2FilmFactor`. The `pfunit-tests` skill table: "New `.pf` file in an **existing** test directory, even added to `CMakeLists.txt` | **Silently dropped**". `task-06-step-02.md`: "Run, confirm the new tests ran, and commit the tests alone in FATES."
- **Suggested fix:** Step 1: "scaffold `MossDruelConductance` as a public pure function returning 0". Step 2: "add `test_MossConductance.pf` to `moss_overlay_test/CMakeLists.txt`'s `pfunit_sources`; run, confirm from the `moss_overlay` executable's test count that the new tests ran, and commit the tests alone in FATES."

### R6-F12. Line-number references in Task 10's pages

- **Where:** Task 10, `task-10.md` and `task-10-step-00.md`
- **Severity:** minor
- **Check:** line numbers
- **Finding:** Every line-number reference in Task 10's pages, with whether its claim holds and what to anchor it to instead:
  - `task-10.md`, "multiplied by btran as today (`LeafBiophysicsMod.F90:2226`)": holds. Anchor: `LeafLayerBiophysicalRates`, `gs0 = max(gsmin0,lb_params%stomatal_intercept(ft)*btran)`.
  - `task-10.md`, "early return when there is no light (`:1534-1541`)": holds. Anchor: `LeafLayerPhotosynthesis`, `if (par_abs < nearzero ) then` … `gs = gs0` … `return`.
  - `task-10.md`, "after the solve, about `:1595`": the claim is false. See R6-F1. Anchor: after `end do iter_loop` in `LeafLayerPhotosynthesis`, before `c13disc = 4.4_r8 + ...`.
  - `task-10-step-00.md`, "uses only the film conductance (`LeafBiophysicsMod.F90:1192-1211`)": holds. Anchor: `CiFunc`, the second `if ( is_moss ) then` block, `fval = ci - (can_co2_ppress - anet * can_press * h2o_co2_bl_diffuse_ratio / (gb * co2_film_factor))`.
  - `task-10-step-00.md`, "through `gstoma` (`FatesPlantRespPhotosynthMod.F90:878`": holds. Anchor: `FatesPlantRespPhotosynthDrive`, `gstoma = gstoma + area_frac*(gstoma_ll / vmol_cf)`.
  - `task-10-step-00.md`, "`:896`": holds. Anchor: `FatesPlantRespPhotosynthDrive`, `rs_z(iv,ft,cl)= 1._r8/gstoma`.
  - `task-10-step-00.md`, "(`FatesInterfaceMod.F90:1594-1596`": holds. Anchor: `set_fates_ctrlparms`, flush block, `lb_params%moss_co2_film_min = unset_double`.
  - `task-10-step-00.md`, "`:2326`": holds. Anchor: `set_fates_ctrlparms`, `case ('moss_co2_film_min')`.
- **Evidence:** FATES `aad460bd8`, the files and routines named above.
- **Suggested fix:** Replace each reference with the anchor given.
- **Note:** All eight references in `task-10.md` and `task-10-step-00.md` are listed. Each anchor matches the code at `aad460bd8`. The `CiFunc` `fval` fragment is split by an `&` continuation in the source.

No findings under check 4.

## Task 11: Does Eq. 4 ever act?

### R7-F3. Task 11 cannot compute Eq. 4's share of moss leaf loss: no consumed variable carries the longevity turnover of the moss PFT

- **Where:** Task 11, `task-11-step-01.md`, "the Eq. 4 loss as a share of all moss leaf loss (longevity, Eq. 3, and Eq. 4)"; `task-11.md`, "Consumes: Tasks 6 and 7's history variables; `FATES_NPP_PF`, `FATES_LEAFC_PF`, `FATES_CROWNAREA_PF`, `FATES_MOSS_HEIGHT`"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** The share needs the moss PFT's daily longevity turnover. Tasks 6 and 7 add only `FATES_MOSS_DCUM_PF`, `FATES_MOSS_STRESS_TURNOVER_PF`, `FATES_MOSS_SELFSHADE_TURNOVER_PF`, and `FATES_MOSS_TREELAI_PF`. FATES at `aad460bd8` has no per-PFT leaf turnover output: the only leaf-turnover variables are `FATES_LEAFCTURN_CANOPY_SZ` and `FATES_LEAFCTURN_USTORY_SZ`, which are by size class and sum over PFTs, so in the closed-mat test, whose fsurdat (`FatesALP2BareGrassMoss`) carries grass as well as moss, they cannot isolate moss. The script author would have to invent either a new history variable (outside Task 11's files, which are a diagnostics directory only) or an estimate from `FATES_LEAFC_PF` and the parameter file's longevity.
- **Evidence:** `main/FatesHistoryInterfaceMod.F90` at `aad460bd8`: the only registered leaf-turnover variables are `FATES_LEAFCTURN_CANOPY_SZ` and `FATES_LEAFCTURN_USTORY_SZ`, both on a size-class dimension only; no registered name containing `TURN`, `LOSS`, or `SENES` is per PFT (the per-PFT carbon-flux variables are `FATES_NPP_PF`, `FATES_GPP_PF`, `FATES_RECRUITMENT_CFLUX_PF`, and the `FATES_MORTALITY_*_CFLUX_PF` family). Tasks 6 and 7 Interfaces in `task-06.md` and `task-07.md`.
- **Suggested fix:** Either have Task 6 (or 7) also register a per-PFT moss longevity-turnover flux, appended to `FatesNvp`, and list it in Task 11's Consumes; or state in `task-11-step-01.md` that the daily longevity loss is estimated as `FATES_LEAFC_PF` ÷ (365 × the moss value of `fates_turnover_leaf_canopy`, which the parameter file stores in years), matching FATES's own `base_turnover(leaf_organ)` = `years_per_day / leaf_long` in `MaintTurnoverSimpleRetranslocation` (`parteh/PRTLossFluxesMod.F90`, with `years_per_day = 1.0_fates_r8/365.00_fates_r8` in `main/FatesConstantsMod.F90`), and say that it is an estimate.

### R7-F4. The NPP the script reports must be per m² of moss crown area to be read against the 200 gC m⁻² yr⁻¹ threshold, and the plan does not say so

- **Where:** Task 11, `task-11.md`, "Eq. 4 needs an annual-mean NPP near 200 gC m⁻² yr⁻¹ to act on the mean"; `task-11-step-01.md`, "annual moss NPP"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** The 200 gC m⁻² yr⁻¹ threshold is NPP per m² of mat: it comes from the steady state 0.95 × NPP = L ÷ τ, with L the leaf per m² of mat that gives `LAI_lim`. `FATES_NPP_PF` is per m² of land area. In the closed-mat test moss covers only its nocomp patch, so annual `FATES_NPP_PF` understates per-mat NPP by the moss cover fraction, and a Task 13 reading it against 200 would conclude Eq. 4 is further from acting than it is.
- **Evidence:** `main/FatesHistoryInterfaceMod.F90` at `aad460bd8`, `FATES_NPP_PF`: `long='total PFT-level NPP in kg carbon per m2 land area per second'`; `FATES_CROWNAREA_PF`: `long='total PFT-level crown area per m2 land area'`. The threshold's basis: `docs/brainstorming/2026-11-12-moss-dbh-as-height-overlay-review.md`, finding 2, "leaf mass per m² of mat settles where 0.95 × NPP = L ÷ τ", and its row giving 200 gC m⁻² yr⁻¹ at the 550.6 d residence. Check of the threshold: `LAI_lim` 2.4 ÷ SLA 0.0084 m² gC⁻¹ (`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.6) = 286 gC m⁻²; 286 ÷ (0.95 × 550 ÷ 365 yr) = 200 gC m⁻² yr⁻¹.
- **Suggested fix:** In `task-11-step-01.md`, say that annual moss NPP is reported per m² of moss crown area, as the daily `FATES_NPP_PF ÷ FATES_CROWNAREA_PF` for the moss PFT summed over the year (skipping days with no moss crown area), and that this is the figure compared with the 200 gC m⁻² yr⁻¹ of `task-11.md`.
- **Note:** 2.4 ÷ 0.0084 m² gC⁻¹ = 285.7 gC m⁻²; 285.7 ÷ (0.95 × 550 ÷ 365) = 199.6 gC m⁻² yr⁻¹. Finding 2 of `docs/brainstorming/2026-11-12-moss-dbh-as-height-overlay-review.md` states the steady state per m² of mat and its confidence note says the literature NPP is per m² of ground, which supports the basis claimed.

### R7-F5. Step 1 leaves the script's environment and the source of its 2.4 unstated

- **Where:** Task 11, `task-11-step-01.md`, "the distribution of `FATES_MOSS_TREELAI_PF` against 2.4"; `task-11.md`, "Create `diagnostics/YYYY-MM-DD-moss-eq4-check/` (dated when written) with a script and README"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** Task 5 Step 3 says `check_identity.py` is "run under `ctsm_pylib`"; Task 11 names no environment, so its implementer must ask or guess, and the project forbids creating one. The 2.4 is `fates_moss_selfshade_lai_lim`, a namelist value (Task 7); a script that hard-codes it silently compares against the wrong limit if the run overrides it.
- **Evidence:** `task-05-step-03.md`, "Write `check_identity.py`, run under `ctsm_pylib`"; `task-07.md`, "Namelist reals `fates_moss_selfshade_lai_lim` and `fates_moss_selfshade_coef`".
- **Suggested fix:** State that the script runs under `ctsm_pylib`, and that it takes `LAI_lim` from the case's `lnd_in` (or as an argument defaulting to the namelist default) rather than as a literal.

No findings under checks 1, 3, 4, and 5.

## Task 12: Guards at the sites that read dbh

### R7-F6. Grazing does not read dbh, and for a non-woody PFT such as moss reads no size at all

- **Where:** Task 12, `task-12.md`, "The sites that read dbh, such as size-senescence mortality, the regeneration-model tests on `fates_allom_dbh_maxheight`, the reproduction threshold, and grazing"
- **Severity:** significant
- **Check:** cited code
- **Finding:** `FatesGrazing` takes height, not dbh, and reads it only for woody PFTs; for a non-woody PFT it applies `PRTHerbivoryLosses` at the land-use grazing rate times the PFT's palatability, with no size dependence. So it cannot "read mat height as a tree diameter" under any parameter change. What a nonzero rate would do to moss is remove leaf, a real process, not a size misreading. Seeding Step 0 and the guard spec with grazing as a dbh site invites a guard that switches grazing off for moss, which is a behaviour decision, not a dbh guard. `docs/brainstorming/2026-11-12-moss-dbh-as-height-overlay-review.md`, on which `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §7 draws, says this correctly ("reads height, not dbh, and scales by it only for woody PFTs"); the summary in `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §7 and this task dropped the qualification.
- **Evidence:** `biogeochem/FatesLandUseChangeMod.F90` at `aad460bd8`, `FatesGrazing(prt, ft, land_use_label, height)`: `grazing_rate = landuse_grazing_rate(land_use_label) * EDPftvarcon_inst%landuse_grazing_palatability(ft)`, then `if (prt_params%woody(ft) == itrue) then call CrownDepth(height,ft,crown_depth) ...`, then `call PRTHerbivoryLosses(prt, leaf_organ, grazing_rate)`. `docs/brainstorming/2026-11-12-moss-dbh-as-height-overlay-review.md`, finding 7, "Grazing: reads height, not dbh, and scales by it only for woody PFTs; every grazing rate is 0". `parameter_files/fates_params_moss.json`: `fates_woody` is 0 for the moss PFT (the last column), so `FatesGrazing`'s `if (prt_params%woody(ft) == itrue)` branch is skipped for moss; the branch keys on `woody`, not `vascular`.
- **Suggested fix:** Drop grazing from the list of dbh-reading sites in `task-12.md`, or name it separately as a site that reads no size for moss and is safe only because its rates are 0, and leave to Step 1 whether that needs anything.

### R7-F7. Step 0 does not say which code to search, or that the overlay's own moss branches are not guard sites; one of its three search targets is unnamed

- **Where:** Task 12, `task-12-step-00.md`, "the ~15-25 size-reading sites the companion design lists (design line 103), the callers the 2026-11-12 review did not re-walk, and the sites named in this task's summary"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** Task 12 runs after Tasks 2 to 11, which add moss-only code that sets moss dbh from leaf on purpose and reads it back (`dbh_from_bleaf` and its calls in phase 1 of `DailyPRTAllometricCarbon` and in `EvaluateAndCorrectDBH`, where Task 5 Step 2 then sets height with `h_allom`). The plan's code citations are to `aad460bd8`, so a subagent may search that commit and miss everything the overlay added, or search the branch tip and propose guards on the overlay's own moss branches, which must read dbh. Separately, "the callers the 2026-11-12 review did not re-walk" is a set that `docs/brainstorming/2026-11-12-moss-dbh-as-height-overlay-review.md` names only as "the roughly 25 allometry callers of 2026-11-10 review finding 5", which a subagent has to find.
- **Evidence:** `task-03.md` and `task-05.md` Interfaces (`dbh_from_bleaf`, its use in phase 1 and in `EvaluateAndCorrectDBH`); `docs/brainstorming/2026-11-12-moss-dbh-as-height-overlay-review.md`, finding 7, "Not re-walked: the roughly 25 allometry callers of 2026-11-10 review finding 5".
- **Suggested fix:** Say the search is of the FATES branch tip after Task 11, that the moss-only branches this plan added (each testing `prt_params%vascular == ifalse`) are excluded from guarding, and name the second target as "the allometry callers of 2026-11-10 review finding 5 (`docs/brainstorming/2026-11-10-moss-leaf-repro-allocation-review.md`), which `docs/brainstorming/2026-11-12-moss-dbh-as-height-overlay-review.md` did not re-walk".

### R7-F8. Step 3 asks each sub-task for a "verify step" without relaying what it must contain

- **Where:** Task 12, `task-12-step-03.md`, "Write `task-12a.md` onward from the approved spec, each with its own tests and verify step"
- **Severity:** minor
- **Check:** expected to change
- **Finding:** The main plan's rule is that a verify step records only the tests expected to change and what the change should look like, never the ones expected to stay bit-for-bit. Guard sub-tasks are designed not to change answers (Step 1: "it must not, for any PFT, at the parameters in force"), which is exactly the case where a writer is tempted to list every test that stays bit-for-bit. Step 3 does not pass the rule on, and does not say what a sub-task whose guard can change nothing should say instead.
- **Evidence:** `docs/superpowers/plans/2026-08-19-moss-grass-pft/plan/execution-process.md`, "A task's verify step records only the tests expected to CHANGE, never the ones expected to be b4b"; `task-12-step-01.md` as quoted.
- **Suggested fix:** In `task-12-step-03.md`: "each sub-task that can change answers has a verify step naming the tests expected to change and what the change looks like, per the main plan's rule; a sub-task whose guards Step 1 found cannot change any answer says so in one line instead of listing tests".
- **Note:** `execution-process.md` already inherits "the main plan's standing verification rule", which is why this is minor.

### R7-F9. Line-number references in Task 12

- **Where:** Task 12, `task-12-step-00.md`
- **Severity:** minor
- **Check:** line numbers
- **Finding:** Two references:
  - "design line 103": the claim holds (the line of that number in `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md` is the "15–25 places" bullet). Anchor instead to `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`'s bullet "Most of the work is outside PARTEH", quoting "On the order of 15–25 places read moss size from dbh or a leaf target".
  - "returns sites with file:line": not a reference but an instruction to produce line numbers, which would then flow into the guard spec and into sub-tasks 12a onward. Ask instead for each site as file, routine, and a short quoted code fragment.
- **Evidence:** `docs/brainstorming/2026-11-10-moss-leaf-repro-allocation.md`, the bullet quoted above.
- **Suggested fix:** As in each item above.

No findings under check 4.

## Task 13: Parameterization

### R7-F10. Step 8's expected change is both too broad and incomplete: it misses a namelist difference on every FATES test, and says nothing of what the change looks like

- **Where:** Task 13, `task-13-step-08.md`, "Sam's review: every moss test changes answers if any value moved"
- **Severity:** significant
- **Check:** expected to change
- **Finding:**
  - **Missing: every FATES test, not only moss tests, gets a new `lnd_in` if a₁, b₁, or `k_l_max` moves.** Tasks 6 and 10 plumb their namelist reals "as `fates_moss_vcmax_fwet_thresh` is", and that variable's default is added for every run with `use_fates`, whatever `use_fates_moss` is. A changed default therefore changes every FATES test's `lnd_in`, which the baseline namelist comparison reports, while those tests' answers stay bit-for-bit.
  - **Too broad: which moss tests change depends on which value moved.** ρ, the longevity, and `k_l_max` do not reach the SP moss tests (`docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` says ρ is unused under SP; Task 6 Step 6 says SP moss tests do not change with Eq. 3); A, N:C, clumping, a₁, and b₁ do. `fates_allom_dbh_maxheight` and `fates_recruit_seed_dbh_repro_threshold` change nothing as long as they stay non-binding, which is what Step 1 requires of them. The `FatesMossParams` tests read the moss file against a non-moss fsurdat, so no moss-column value reaches them.
  - **Missing: what the change should look like,** e.g. at a new ρ, moss height for a given leaf per m² of mat scales as 1 ÷ ρ, the closed-mat test's starting LAI changes (see R7-F13), and `check_identity.py` still passes with ρ read from the regenerated file; at a new A, moss plant number scales as 1 ÷ A in every moss test, SP included; at a new longevity, the nocomp moss tests' leaf turnover and `FATES_MOSS_HEIGHT` change.
- **Evidence:** `bld/CLMBuildNamelist.pm`, `setup_logic_fates`: inside `if (&value_is_true( $nl_flags->{'use_fates'}) )`, the list passed to `add_default` includes `"fates_moss_max_burn_frac", "fates_moss_vcmax_fwet_thresh"`; `bld/namelist_files/namelist_defaults_ctsm.xml`, `<fates_moss_vcmax_fwet_thresh use_fates=".true.">0.6</fates_moss_vcmax_fwet_thresh>`. `task-06-step-04.md` and `task-10-step-04.md` ("Plumb ... as `fates_moss_vcmax_fwet_thresh` is"). `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.1, the "FATES-SP needs no code" bullet: "with ρ unused". `task-06-step-06.md`, "SP moss tests gain the new namelist reals and history fields but not their values". `cime_config/testdefs/testmods_dirs/clm/FatesMossParams/user_nl_clm`, "this one exists only to run the 8-litterclass parameter file against a non-moss fsurdat".
- **Suggested fix:** Replace the sentence with a per-parameter statement: for each value that moved, which tests change (nocomp moss tests and the closed-mat test; SP moss tests only for A, N:C, clumping, a₁, and b₁) and what the change looks like; plus "if a₁, b₁, or `k_l_max` moved, every FATES test's namelist differs from baseline, with answers unchanged outside the moss tests".

### R7-F11. Task 13's file list omits the comments and namelist descriptions that state the values it revisits, so they go stale

- **Where:** Task 13, `task-13.md`, "**Files (FATES):** `tools/make_moss_params.py` and the regenerated moss file. Namelist defaults in CTSM for a₁, b₁, or `k_l_max` if they move"; "Each step records its sources in the generator's comments"
- **Severity:** significant
- **Check:** proposed code
- **Finding:** Earlier tasks put text about these values outside the generator, which Task 13 does not list:
  - Task 10 puts a code comment at a₁ and b₁ in `LeafBiophysicsMod.F90` saying that b₁ = 0.41 contradicts Druel et al.'s text and "that Task 1 asked them about it". Once Step 5 settles a₁ and b₁ with the reply, that comment is stale.
  - Task 10's namelist definitions "say b₁ is under question (Task 1)", and Task 6's say "that the default `k_l_max` follows Druel's supplement and code rather than Table 2's 0.05". Both are in `namelist_definition_ctsm.xml`, not the defaults file, and both become false if Steps 5 and 6 resolve or move those values.
  - a₁, b₁, and `k_l_max` live on the CTSM namelist, so "records its sources in the generator's comments" has nowhere to put their sources.
- **Evidence:** `task-10.md`, item 3, "At a₁ and b₁, a comment that b₁ = 0.41 contradicts Druel et al.'s text ... and that Task 1 asked them about it"; `task-10-step-04.md`, "descriptions give units and say b₁ is under question (Task 1)"; `task-06-step-04.md`, "that the default `k_l_max` follows Druel's supplement and code rather than Table 2's 0.05".
- **Suggested fix:** Add to the file list `biogeophys/LeafBiophysicsMod.F90` (the a₁ and b₁ comment) and `bld/namelist_files/namelist_definition_ctsm.xml` (the a₁, b₁, and `k_l_max` descriptions), and say that sources for namelist values are recorded in those descriptions rather than the generator.

### R7-F12. Step 4 cannot set leaf N:C alone with the generator as it stands: its override writes the same value to every organ

- **Where:** Task 13, `task-13-step-04.md`, "Find a realistic moss leaf N:C (0.04 today, a grass value). The generator recomputes the baserate from it (Task 3), so only N:C is set by hand"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** Leaf N:C is the leaf row of `fates_stoich_nitr`, dimensioned organ × PFT, with four organ rows (`fates_alloc_organ_name`: leaf, fine root, sapwood, structure). The generator applies every entry of `MOSS_PFT_OVERRIDES` with `_set_last_element`, which sets the moss element of every row, so overriding `fates_stoich_nitr` with the leaf value also sets fine-root, sapwood, and structure N:C to it (today moss's column is 0.04, 0.024, 1e-08, and 0.0047, inherited from grass). The step does not say whether that is acceptable for moss's zero pools or whether the generator needs a per-organ override.
- **Evidence:** `tools/make_moss_params.py` (FATES working tree, which differs from `aad460bd8` only in comments): `for key, value in MOSS_PFT_OVERRIDES.items(): ... _set_last_element(params[key]["data"], value)`, and `_set_last_element` "Recursively set the last element along the innermost axis of a (possibly nested) list to value". `parameter_files/fates_params_moss.json`, `fates_stoich_nitr`, moss column of each organ row. `parameter_files/fates_params_moss.json`, `fates_alloc_organ_name` = `['leaf', 'fine root', 'sapwood', 'structure']` and the moss column of `fates_stoich_nitr`. Task 3 Step 4 derives the baserate from "the column's leaf N:C", so the leaf value must be set in the column.
- **Suggested fix:** Say that Step 4 extends the generator to override only the leaf row of `fates_stoich_nitr` (or explicitly accepts setting every organ's N:C to the leaf value, and why that is harmless at zero pools).

### R7-F13. Step 1's list of what depends on ρ omits the closed-mat test, whose 4 cm start crosses `LAI_lim` at a ρ only 43% above Druel's

- **Where:** Task 13, `task-13-step-01.md`, "the live-mat carbon density, and what depends on it"
- **Severity:** minor
- **Check:** proposed code
- **Finding:** Task 4's closed-mat test starts moss as a 4 cm mat and justifies that height by its LAI being below `LAI_lim` at Druel's ρ. LAI per crown area is height × ρ × SLA, so the starting LAI scales with ρ, and every later task's expected changes are read from that test. Step 1 lists `fates_fire_FBD`, `fates_allom_dbh_maxheight`, and the repro threshold as dependents of ρ, but not the closed-mat start.
- **Evidence:** `task-04.md`, "At Druel's SLA and ρ that mat has an LAI of 1.68, below Eq. 4's `LAI_lim` of 2.4". `docs/superpowers/specs/2026-12-14-moss-dbh-as-height-overlay-design.md` §5.1: "LAI per crown area = leaf × SLA ÷ A = height × ρ × SLA". Arithmetic: 0.04 m × 5000 gC m⁻³ × 0.0084 m² gC⁻¹ = 1.68; the start reaches `LAI_lim` when ρ = 2.4 ÷ (0.04 m × 0.0084 m² gC⁻¹) ≈ 7140 gC m⁻³, i.e. about 7.1 kgC m⁻³.
- **Suggested fix:** Add to Step 1: "If ρ moves, recheck the closed-mat test's starting height (Task 4's `FatesMossClosedMat` sets −4): at the new ρ and SLA the start should stay below `LAI_lim` unless a start above it is wanted."

No findings under checks 1, 4, and 5.
