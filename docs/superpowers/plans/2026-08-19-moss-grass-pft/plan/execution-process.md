## Process (custom orchestration loop — REQUIRED)

The main session is the **orchestrator**. For each task, in order:

1. **Step 0 (subagents, not the orchestrator; Sam, 2026-12-16):** a Step 0 agent, on Opus, re-reads the task and the spec sections it cites; explores the relevant code as needed; verifies the task's assumptions still hold against the current state of the branch; checks the task's "Produces" interfaces are still what subsequent tasks expect (forward compatibility); does whatever else the task's Step 0 asks; and writes up its findings and the questions it would put to Sam (each task's Step 0 lists known open questions — raise only what is genuinely unresolved). A reviewer subagent then checks that write-up against the code, the spec, and the task, a review-reviewer subagent judges each finding, and the Step 0 agent revises; the loop repeats until the reviewer has no findings, with the orchestrator ruling only where the reviewer and the review-reviewer disagree. Only then does the orchestrator bring Sam the questions and record the result where the task's Step 0 says. The orchestrator does not do Step 0's investigation itself; where a task's Step 0 calls for an action rather than an investigation, such as giving Sam something or stopping to wait, the orchestrator takes that action once the loop is done. On a compute node (`PBS_JOBID` set), Step 0's work may be split among several Step 0 agents running in parallel where its parts are independent, with at most N − 1 subagents of any kind running at once, N being the job's processor count (`Resource_List.ncpus` in `qstat -f $PBS_JOBID`; `nproc` follows `OMP_NUM_THREADS` and can under-report). Off a compute node, only one subagent of any kind runs at a time (Sam, 2026-12-18).
2. **Dispatch an implementer subagent** with the task text plus any Step 0 resolutions. The implementer implements and commits in FATES before any review (Sam, 2026-12-15).
3. **Re-dispatch the test-writing agent for the mutation evidence** of the task's green-throughout tests whose mutations act on the implementer's code: against that commit, it commits each mutation, shows the named assertion red, and `git revert`s it. A revert's message must not name the reverted commit's hash, since that commit is on the same unmerged branch and its hash goes stale at any rebase: run `git revert --no-commit`, then commit with git's headline, `Revert "<mutation headline>"`, and no "This reverts commit" line (Sam, 2026-12-16). A mutation that fails to redden its test is a test defect and goes back to the test writer, not to a reviewer. **Only then dispatch a spec-compliance reviewer subagent** (checks the diff against the spec and the task's requirements) and a **code-review subagent** (correctness, conventions, conservation), so the reviewers see the mutation evidence (Sam, 2026-12-15). The code reviewer also runs `python3 docs/superpowers/tools/find_reflows.py <base> HEAD` in each repository the task has committed in, where `<base>` is that repository's last commit before the task (from `src/fates`, the script is `../../docs/superpowers/tools/find_reflows.py`), so that every commit of the task, fix-round commits included, is covered, and reports each hit as a finding (Sam, 2026-12-17).
4. **Dispatch a review-reviewer subagent for each review that has findings (Sam, 2026-12-15).** The orchestrator does not evaluate reviewer findings itself. A fresh subagent, not the reviewer, receives the review, the diff, and the task text, and judges each finding: whether it is true, whether it matters for the task, and whether its proposed fix is right. It limits itself strictly to the contents of that review: it raises no findings of its own and reviews no part of the diff that no finding concerns. It returns agree or disagree for each finding, with the reason for each disagreement. Findings it agrees with go to the implementer as the reviewer wrote them. The orchestrator makes a decision only where the review-reviewer disagrees with the reviewer, and puts that decision to Sam instead when it is Sam's to make. Re-dispatch the implementer with the resulting findings; each fix round lands as new commits, not amends, and the test-writing agent re-runs any mutation whose target code the fix changed (Sam, 2026-12-15), except that a fix that only rewords a commit message is done by amending (or, for an earlier commit, rewording) that commit (Sam, 2026-12-16); then review again; every review round that has findings gets its own review-reviewer. A finding the orchestrator has overruled is settled: if a later review raises it again, it is not re-dispatched (Sam, 2026-12-15). Repeat until a review comes back with no findings other than settled ones.
5. **Commit in CTSM** (the `src/fates` pointer, `fxtag`, and ticks with the task's CTSM work) only after reviewer comments are accounted for (see Git choreography); the FATES commits come before review, in steps 2 to 4 (Sam, 2026-12-15).
6. **Present the commit to Sam for review**, including which system tests are relevant
   and the expected outcome of each. **Running those CTSM-FATES tests is part of Sam's
   review** — Sam may run them or skip them. Do not start the next task until Sam
   approves.
   Immediately before presenting it, record in the task's step that Sam runs for review the short hashes of the last commit before the task started and of the last commit carrying the task's work, in both CTSM and FATES, so Sam can diff the task as a range; the commit that records them is excluded. For a task with no FATES commits, say so and give the FATES pointer instead (Sam, 2026-12-18).

### Standing verification rule (every task)

Testing and diagnostics land WITH the capability they verify, not at the end. **Division
of labor:**

- **Claude (required, every Fortran-touching task):** (a) verify CTSM-FATES **builds**:
  from the top of the checkout, `cd test-bld-adrianna-moss-grass-pft && qcmd -- ./case.build` (the `test-bld-adrianna-moss-grass-pft/`
  case will exist on the implementation machine; if it is missing, ask Sam rather than
  creating one); on a compute node (`PBS_JOBID` set, as in an interactive PBS job), run `./case.build` directly, without `qcmd`, whenever a build is needed and without asking first (Sam, 2026-12-15); (b) run the FATES functional/unit tests covering the touched code.
  **Always invoke the functional tests as
  `MPLBACKEND=Agg python run_functional_tests.py --save-figs -t <suite>`.** Without
  `MPLBACKEND=Agg` the run ends at an unconditional `plt.show()`
  (`testing/run_functional_tests.py:264`, outside any `--save-figs` guard) and blocks on X
  windows, which reads as a hang; `--save-figs` then writes the figures to
  `<run-dir>/plots/<test>/` (default run-dir `_run`) where they can actually be inspected.
  `run_unit_tests.py` needs neither flag. **The `-t` is not optional either:** the suite is
  selected only by `-t/--test-list`, there is no positional argument, and its default is
  `all` — so omitting it runs every functional suite rather than the one intended.
  **Run them in the `ctsm_pylib` conda env** (Sam, 2026-08-21).
  FATES's
  `testing/environment.yml` names a `fates_testing` env; ignore it. **Never create or
  modify a conda env, and if `ctsm_pylib` fails to run the tests, STOP and tell Sam rather
  than troubleshooting it** — no installing, no swapping interpreters, no working around a
  missing module.
  Claude performs **no other testing** — nothing that runs CTSM-FATES.
- **Sam (and Sam alone; may choose to skip):** all testing that actually RUNS
  CTSM-FATES — the ALP2 baseline b4b comparisons, the moss smoke + exact-restart tests,
  and science-sanity runs. **These happen as part of Sam's post-commit review (loop
  step 6), not as a pre-commit gate.** Wherever a task's verification step names such
  a test, read it as: Claude names which tests are relevant and states what outcome to
  expect from each, and presents that with the commit; Sam decides whether to run them
  during review, and approval proceeds on Sam's say-so either way. Claude does **not**
  write `run_sys_tests` invocations, `--generate`/`--compare` flags, or baseline tags —
  Sam owns how the tests are launched and how baselines are named.
- The b4b intent stands throughout: `use_fates_moss` off must remain bit-for-bit; the ALP2
  baselines (Task 0) are the instrument whenever Sam chooses to run them.
- **A task's verify step records only the tests expected to CHANGE, never the ones
  expected to be b4b (Sam, 2026-09-02).** The b4b requirement is a Global Constraint
  below and does not need restating per task, so enumerating the tests it covers is
  noise. Name what should move and what it should look like. (Tasks before 10b still
  carry b4b listings in their verify steps; they are settled text and were left alone.)

### Git choreography

Work spans two repositories:

- **CTSM branch:** `adrianna-moss-grass-pft` (already exists; spec committed there).
- **FATES branch:** create `adrianna-moss-grass-pft` in `src/fates/`, branched from
  `e027a4030` (the commit pinned by `ctsm5.4.028`). Push over **SSH** to Sam's fork:
  remote `git@github.com:samsrabin/fates.git`. (The `.gitmodules` `url` entries stay in
  their existing `https://` form for downstream consumers; only the push transport is
  SSH.)

Per task that touches FATES: commit in `src/fates/` first, then commit in CTSM (including
the submodule pointer bump and the matching `.gitmodules` `fxtag` — see below; the first
FATES-touching task also updates the `url` to `samsrabin/fates`). A task lands as many FATES
commits as its steps need: scaffold, tests, implementation, each mutation and its revert, and each fix round, each doing one thing. Its CTSM commits carry the step ticks and, per the rules below, move the pointer once FATES is settled. No commit, in either repo, carries work from two tasks.

**The `.gitmodules` `fxtag` must never lag the submodule pointer (Sam, 2026-08-25).**
CTSM records the FATES hash in two independent places — the `src/fates` gitlink and
`[submodule "fates"] fxtag` in `.gitmodules` — and `git commit` updates only the gitlink.
So: every CTSM commit that moves the FATES pointer must edit that `fxtag` in the **same**
commit, and, conversely, every commit that edits that `fxtag` must move the pointer to
match. The same applies to any other submodule whose pointer a commit moves. Verify
before committing — these two must print the same hash:

```
git ls-tree HEAD src/fates
git config -f .gitmodules submodule.fates.fxtag
```

**Which CTSM commits move the FATES pointer (Sam, 2026-12-15).** A CTSM commit that carries a task's work, such as the commit that ticks a step whose work includes FATES commits, moves the `src/fates` pointer and its `fxtag` to the FATES branch head whenever FATES has moved since the last CTSM commit, so that CTSM's history and the submodule agree about where the work stands. A CTSM commit that changes only plan or spec files, outside a task's work, never moves the pointer. Never record a FATES head that is mid-step, such as a mutation commit not yet reverted or a commit from a subagent still at work: wait until FATES is settled.

**A change to a plan's rules gets its own commit (Sam, 2026-12-15).** A change to a plan's Process section or Global Constraints, with its re-rendered page, is committed alone: never in the same commit as a task's work, a ticked box, a correction to a task's text, a spec amendment, or a pointer move. When other plan files have uncommitted edits, render the page for that commit from their committed text, then restore the edits and render again.

**Check that the FATES head is not detached before committing in `src/fates` (Sam, 2026-12-16).** `git -C src/fates symbolic-ref -q HEAD` must name the FATES branch; if it prints nothing, the head is detached, so check out the branch before committing, or the commit lands on no branch.

**Every commit that changes the plan carries the re-rendered plan page (Sam, 2026-12-14).** `docs/superpowers/plans/2026-08-19-moss-grass-pft/2026-08-19-moss-grass-pft.html` is generated from the files in `plan/` and tracked in git, so it goes stale as soon as any of them changes, a ticked box included. Before any commit that touches a file in `plan/`, `render_plan.toml`, or `docs/superpowers/tools/render_plan.py`, re-render from the repository root with `conda run -n plan_render python docs/superpowers/tools/render_plan.py docs/superpowers/plans/2026-08-19-moss-grass-pft` and stage the page in the same commit; where `conda run` fails, as it does in Claude Code's sandbox, run the same script with the `plan_render` env's own interpreter, `bin/python` under the prefix that `conda env list` shows for it. A commit that touches none of those files leaves the page alone. If the renderer refuses the plan, its error names the file and the rule it breaks: fix the plan text, never commit with a stale page.

**Never run `git checkout`, `git restore`, `git stash` or `git clean` against a tracked
file (Sam, 2026-09-02).** This loop routinely leaves work uncommitted on purpose — the
CTSM-side plan and spec edits wait for Sam, and a task's FATES commits sit unsquashed —
so a working tree that looks dirty is the normal state, not a mess to tidy. A Task 10b
implementer reverted the plan file with `git checkout --` to undo one bad edit of its own
and destroyed four rounds of accumulated uncommitted work with it; it happened to be
reconstructible from that agent's transcript, and would not have been from a fresh one.
To undo your own edit, edit it back. This binds implementer subagents as well as the
orchestrator, and belongs in every dispatch.

**CTSM history was rewritten on 2026-08-25** to repair exactly that drift: an interactive
rebase replaced every CTSM commit after `5a350acf4`, and the pre-rewrite branch is
preserved as `adrianna-moss-grass-pft-badgitmodules`. Commits at or before `5a350acf4` are
unchanged and shared by both branches; the later SHAs recorded in this plan were updated to
the rewritten ones. **FATES was not rebased** — every FATES SHA in this plan and the spec is
still valid, as are the NVP-branch and fork SHAs.

### Test-naming constraint: `ERS`/`ERP` need `STOP_N` >= 3

**`ERS` and `ERP` tests have a minimum `STOP_N` of 3, whatever the `STOP_OPTION` is**
(Sam, 2026-08-25). CIME rejects anything shorter during test setup. So a two-unit restart
test has to be respelled in a finer unit: `ERS_Ly2` becomes `ERS_Ld731` (what Task 5 uses
after Sam's fix in `ac7f14249`; `Ld730` would do as well). Applies whenever a task adds a
restart test. `SMS` is unaffected — `SMS_Ly2` is fine.
