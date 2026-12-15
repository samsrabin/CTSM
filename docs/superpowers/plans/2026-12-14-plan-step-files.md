# Plan Step Files Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give each step of a plan task its own file and its own nested, status-bearing section in the rendered plan page, and convert Task 12 of the moss-grass-PFT plan to it.

**Architecture:** `render_plan.py` learns a second file pattern, `task-NN[x]-step-MM[y].md`, nested under its task exactly as `task-NNx.md` sub-tasks already are, and learns to link "Task N Step M" and, inside a task's own step files, bare "Step M". Task 12's twelve checkbox items then move, byte for byte, into one file each.

**Tech Stack:** Python 3.13, markdown-it-py and mdit-py-plugins (pinned in `docs/superpowers/tools/requirements.txt`), stdlib `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-14-plan-step-files-design.md`

## Global Constraints

- Run Python through the existing `plan_render` conda env: `conda run -n plan_render python …`. Never create, modify, or install into any environment; if `plan_render` fails to run, STOP and report rather than working around it.
- No whitespace-only changes: before each commit, `git diff --numstat` and `git diff -w --numstat` must report identical counts for every file.
- Markdown you write is not hard-wrapped: one line per paragraph or list item. Text moved from `task-12.md` keeps its existing wrapping byte for byte.
- Commit to the current branch (`daily-wetness-proxy`); never push. Commit bodies at most 200 words, wrapped at 72 columns, ending with the session's attribution trailer. Stage files by name.
- The tasks run strictly in order (see each task's ordering note).

## Review Focus

- Two tasks whose steps share a title (e.g., both have "Step 1: first"): slugs must stay unique and "Task 2 Step 1" must reach Task 2's step, not Task 1's. Tested in Task 1 (`test_step_slug_collision_links_to_right_task`).
- "Task N Step M" where Task N has no step M: links "Task N" to the task exactly as today, leaving " Step M" as plain text. Tested in Task 1 (`test_task_step_ref_without_step_links_to_task`).
- A step file's own bold lead ("**Step 3a: …**") must not link to the section it sits in. Tested in Task 1 (`test_bare_step_ref_not_self_linked`).
- "Task 2 Step 1" written inside one of Task 1's step files must not have its " Step 1" relinked to Task 1's step. Tested in Task 1 (`test_bare_step_after_other_task_ref_not_relinked`).
- A step file with no task file, or a misnamed one (`task-01-step-1.md`): a clear error naming the file, not a silently top-level section. Tested in Task 1 (`test_orphan_step_fails`, `test_malformed_step_name_fails`).

---

### Task 1: Renderer support for step files

**Ordering (load-bearing):** Step 1 must run before any edit to `render_plan.py`; it records the baseline that Step 6 compares against, and once the renderer changes the baseline cannot be recovered. This whole task must land before Task 2: Task 2's step files are refused by the current renderer, and Task 2 adds step files to the moss plan, after which the byte-identical check in Step 6 is no longer possible.

**Files:**
- Modify: `docs/superpowers/tools/render_plan.py`
- Create: `docs/superpowers/tools/test_render_plan.py`

**Interfaces:**
- Produces: step files named to `STEP_FILE_RE = re.compile(r"task-(\d{2})([a-z]?)-step-(\d{2})([a-z]?)")`, nested under the section whose name is `task-NN[x]`; each step file starts with a heading (Task 2 uses `####`). A step section has a status pill, count, and meter, like a task.

- [x] **Step 1: Record the baseline.** From the repository root: `conda run -n plan_render python docs/superpowers/tools/render_plan.py docs/superpowers/plans/2026-08-19-moss-grass-pft`, then copy `docs/superpowers/plans/2026-08-19-moss-grass-pft/2026-08-19-moss-grass-pft.html` to `$TMPDIR/plan-baseline.html` and keep the printed "N task cross-references linked" line. Expected: the command succeeds. If it fails, STOP and report.

- [x] **Step 2: Write the failing tests** in `docs/superpowers/tools/test_render_plan.py`, as `unittest.TestCase` methods. A helper `render(files: dict[str, str]) -> tuple[int, str, str]` writes the given `plan/<name>.md` files plus `plan/overview.md` (`# Plan\n`, unless `files` supplies it) and a `render_plan.toml` (`front = ["overview"]`, `back = []`, any `spec`, `repo_url = "https://example.invalid/r"`, `branch = "b"`) into a `tempfile.TemporaryDirectory(dir=<tools directory>)`, which keeps it inside the repository as `configure()` requires; runs `[sys.executable, <render_plan.py>, <dir>]` with `subprocess.run`; and returns the return code, the output HTML (empty if none), and stderr. Fixtures: `T1 = "### Task 1: One\n"`, `S1 = "#### Step 1: first\n\n- [x] **Step 1: first.** body\n"`, `S2A = "#### Step 2a: second\n\n- [ ] **Step 2a: second.** body\n"`. Tests and their assertions:
  - `test_step_nests_under_task`: files `task-01`, `task-01-step-01` (S1), `task-01-step-02a` (S2A). With `t = html.index('id="task-1-one"')` and `s = html.index('id="step-1-first"')`: `t < s` and `"</details>" not in html[t:s]`.
  - `test_task_status_from_steps`: same files. `'id="task-1-one" data-status="in-progress"'`, `'id="step-1-first" data-status="done"'`, `'id="step-2a-second" data-status="todo"'` all in `html`.
  - `test_tally_counts_tasks_not_steps`: same files. `"<strong>0</strong> done · <strong>1</strong> in progress · <strong>0</strong> to do"` and `"1 of 2 steps ticked"` in `html`.
  - `test_step_order_by_file_name`: `task-01`, `task-01-step-10` (heading `#### Step 10: ten`), `task-01-step-03a` (heading `#### Step 3a: three`). `html.index('id="step-3a-three"') < html.index('id="step-10-ten"')`.
  - `test_step_under_subtask`: `task-01`, `task-01a` (`### Task 1a: Sub\n`), `task-01a-step-01` (S1). Same nesting assertion as the first test, with `id="task-1a-sub"`.
  - `test_dropped_task_drops_steps`: `task-03` (`### Task 3: Three\n\n**Dropped.** why\n`), `task-03-step-01` (S1). `'id="step-1-first" data-status="dropped"'` in `html`.
  - `test_orphan_step_fails`: only `task-02-step-01` (S1). Return code nonzero; `"task-02-step-01.md"` in stderr.
  - `test_malformed_step_name_fails`: `task-01`, `task-01-step-1` (S1). Return code nonzero; `"task-01-step-1.md"` in stderr.
  - `test_task_step_ref_links_to_step`: `overview` = `# Plan\n\nSee Task 1 Step 2a.\n`, plus the three Task 1 files. `'<a href="#step-2a-second" class="task-ref">Task 1 Step 2a</a>'` in `html`.
  - `test_task_step_ref_without_step_links_to_task`: `overview` = `# Plan\n\nSee Task 1 Step 9.\n`, plus the three Task 1 files. `'<a href="#task-1-one" class="task-ref">Task 1</a> Step 9.'` in `html`.
  - `test_bare_step_ref_inside_own_step_file`: `task-01`, `task-01-step-01` = S1 + `"\nAfter Step 2a.\n"`, `task-01-step-02a` (S2A), and `task-02` = `### Task 2: Two\n\nNot Step 2a.\n`. `'After <a href="#step-2a-second" class="task-ref">Step 2a</a>.'` in `html`; `"Not Step 2a."` in `html`.
  - `test_bare_step_ref_not_self_linked`: the three Task 1 files. `'href="#step-1-first"'` not in `html` apart from the contents sidebar's entry: `html.count('href="#step-1-first"') == 1`.
  - `test_bare_step_after_other_task_ref_not_relinked`: `task-01`, `task-01-step-01` (S1), `task-01-step-02a` = S2A + `"\nSee Task 2 Step 1.\n"`, `task-02` (`### Task 2: Two\n`). `'<a href="#task-2-two" class="task-ref">Task 2</a> Step 1.'` in `html`.
  - `test_step_slug_collision_links_to_right_task`: `task-01`, `task-01-step-01` (S1), `task-02` (`### Task 2: Two\n`), `task-02-step-01` (S1), `overview` = `# Plan\n\nSee Task 2 Step 1.\n`. `'<a href="#step-1-first-1" class="task-ref">Task 2 Step 1</a>'` in `html`.

- [x] **Step 3: Run the tests and see them fail.** `cd docs/superpowers/tools && conda run -n plan_render python -m unittest test_render_plan -v`. Expected: every test fails or errors (the renderer refuses the step file names). A test that passes here is testing nothing; fix the test before going on.

- [x] **Step 4: Implement in `render_plan.py`.**
  - `collect_sections`: a `task-*` name matching `STEP_FILE_RE` is a step; one matching neither regex is misnamed (update that error message to name both patterns). Steps are `Section(name, is_task=True)` but are not in the returned `tasks` list; return them as a separate `steps` list. Nest steps after sub-tasks are nested, so a step under a dropped sub-task inherits its final `dropped`. A step whose `task-NN[x]` file does not exist fails, naming the step file.
  - Slugs: assign step slugs in the same de-duplication pass, after every existing section (front, tasks, back, then steps), so no existing slug changes.
  - `render_page`: the done/in-progress/to-do tally counts `tasks` only; the overall ticked/total sums own boxes over live tasks and live steps.
  - Links: one pass, one regex with two alternatives: "Task N" optionally followed by " Step M" (with the existing guards), and, only while linking a step file's tokens, a bare "Step M" not preceded by a word character. "Task N Step M" links the whole phrase to the step when that step exists, otherwise links "Task N" alone as today and consumes " Step M" as plain text. A bare "Step M" resolves against the step file's own task and is not linked when it names the section it is in.
  - Module docstring: describe the step-file pattern beside the sub-task pattern.

- [x] **Step 5: Run the tests and see them pass.** Same command as Step 3. Expected: all pass.

- [x] **Step 6: Check the moss plan renders byte-identically.** Re-run the Step 1 render command, then `cmp $TMPDIR/plan-baseline.html docs/superpowers/plans/2026-08-19-moss-grass-pft/2026-08-19-moss-grass-pft.html`. Expected: no output, and the same cross-reference count as Step 1. **A difference is a stop:** report it with the diff; do not adjust the baseline or the comparison.

- [x] **Step 7: Commit** `render_plan.py` and `test_render_plan.py`, ticking this task's boxes in this plan in the same commit.

### Task 2: Split Task 12 into step files

**Ordering (load-bearing):** runs only after Task 1 has landed; see Task 1's ordering note.

**Files:**
- Create: twelve files in `docs/superpowers/plans/2026-08-19-moss-grass-pft/plan/`, below.
- Modify: `docs/superpowers/plans/2026-08-19-moss-grass-pft/plan/task-12.md`
- Modify (path references): `docs/superpowers/plans/2026-10-26-moss-litter-only-wetness.md:48`, `docs/superpowers/plans/2026-09-08-moss-top-layer-roots.md:19` and `:735`, `docs/superpowers/briefs/2026-09-08-moss-top-layer-roots-and-dormancy.md:5`, `docs/superpowers/briefs/2026-09-08-moss-extinction-diagnosis.md:5`, `diagnostics/2026-09-08-moss-extinction-diagnosis/README.md:10`

**Interfaces:**
- Consumes: Task 1's step-file pattern and its `####` step heading.

- [x] **Step 1: Create the step files.** Each file is its heading line, a blank line, then that step's checkbox item copied byte for byte from `task-12.md`: from its `- [` line up to, not including, the next item's `- [` line (the last item runs to end of file). `task-12.md` becomes its heading line alone (`### Task 12: Moss science — diagnosis, parametrization and tuning` and a newline). Files and headings:

  | File | Heading |
  |---|---|
  | `task-12-step-03a.md` | `#### Step 3a: give moss photosynthesis a sub-daily wetness signal` |
  | `task-12-step-03e.md` | `#### Step 3e: diagnose why moss goes extinct` |
  | `task-12-step-03f.md` | `#### Step 3f: put moss's rooting profile in the top soil layer, and switch off moss's hydraulic-failure mortality` |
  | `task-12-step-03g.md` | `#### Step 3g: make the moss proxies' canopy ingredient the filled fraction of canopy storage` |
  | `task-12-step-03h.md` | ``#### Step 3h: decide what wets `moss_fines` litter on a patch with no moss foliage`` |
  | `task-12-step-04.md` | `#### Step 4: settle moss allometry as one fit` |
  | `task-12-step-06.md` | `#### Step 6: settle the moss fuel-bed bulk density, and the two other moss fire fuel parameters copied with it` |
  | `task-12-step-07.md` | `#### Step 7: find, in the literature, the wetness at which a moss mat stops carrying fire` |
  | `task-12-step-08.md` | `#### Step 8: check that moss actually visits its productive wetness window` |
  | `task-12-step-09.md` | `#### Step 9: tune the four moss fuel-moisture coefficients` |
  | `task-12-step-10.md` | `#### Step 10: finish range validation of the moss namelist scalars` |
  | `task-12-step-11.md` | `#### Step 11: make moss moisture visible in the fuel functional test` |

- [x] **Step 2: Check the move is byte for byte.** From the plan's `plan/` directory: `python3 -c 'import pathlib,subprocess; p=pathlib.Path("."); parts=[p.joinpath("task-12.md").read_text(), "\n"]+["".join(f.read_text().splitlines(keepends=True)[2:]) for f in sorted(p.glob("task-12-step-*.md"))]; old=subprocess.run(["git","show","HEAD:./task-12.md"],capture_output=True,text=True,check=True).stdout; print("identical" if "".join(parts)==old else "DIFFERENT")'`. Expected: `identical`. **`DIFFERENT` is a stop:** report it; do not edit the original text to make it match.

- [x] **Step 3: Repoint the six path references** listed under Files from `plan/task-12.md` to the step file each one names: Step 3h → `task-12-step-03h.md`; Step 3f (both lines of the top-layer-roots plan, and the top-layer-roots brief) → `task-12-step-03f.md`; Step 3e (the extinction brief and the diagnosis README) → `task-12-step-03e.md`. Change only the path.

- [x] **Step 4: Render and check.** Run the Task 1 Step 1 render command. Expected: success; in the HTML, `id="task-12-moss-science--diagnosis-parametrization-and-tuning" data-status="in-progress"` with twelve nested step sections; steps 3e, 3f, 3g, and 3h `data-status="done"`, the other eight `todo`; Task 12's count reads `4/12`; the overall "N of M steps ticked" equals Task 1 Step 1's baseline; and a link `<a href="#step-8-check-that-moss-actually-visits-its-productive-wetness-window" class="task-ref">Task 12 Step 8</a>` appears (Task 13 cites that step). Any mismatch is a stop: report it.

- [x] **Step 5: Commit** the step files, `task-12.md`, and the six repointed files, ticking this task's boxes in this plan in the same commit.
