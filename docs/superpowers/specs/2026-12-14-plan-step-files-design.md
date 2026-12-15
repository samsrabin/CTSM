# Plan step files: one file per step, nested under its task

## Intent

Task 12 of the moss-grass-PFT plan is one 392-line file holding twelve steps (3a, 3e–3h, 4, and 6–11), each a long checkbox item. In the rendered plan page they show as one undifferentiated list, so a reader cannot collapse, navigate to, or see the status of a single step. Each step should become its own section, nested under Task 12, with its own status.

## Goals

- Each of Task 12's steps lives in its own file and renders as its own collapsible section under Task 12, with its own status pill and progress meter, and its own entry in the contents sidebar.
- Every existing name for a step ("Task 12 Step 8") stays correct, in plan text, specs, briefs, diagnostics, `verify_moss_history.py`, and commit messages.

## Non-goals

- Splitting any other task now. The convention is general, but only Task 12 is converted.
- Breaking a step's internal parts (e.g., Step 4(d), Step 9(a)) into their own sections or checkboxes.
- Rewording, renumbering, or reordering any step.

## Approaches

- **(a) Step files keep their step names (chosen, Sam, 2026-12-14).** Files named `task-12-step-03a.md` and so on; the renderer learns a second nesting pattern. No existing reference changes. Costs a second convention in the renderer.
- **(b) Steps become Task 12a, 12b, … like Task 10b.** The renderer works unchanged, but about 95 references would need rewriting, commit messages cannot be, and the new letters would clash with existing step names such as "Step 3e".

## Design

- **File name:** `task-NN-step-MMx.md` (task number two digits, optional task letter; step number two digits, optional step letter), so `task-12-step-03a.md`, `task-12-step-04.md`, …, `task-12-step-11.md`. Files sort in step order. A step file nests under the task file with the same `task-NN[x]` stem; a step file without one is an error.
- **File contents:** a heading one level below the task's (`####` under `### Task 12`), reading `Step 3a: <title>`, then the step's existing checkbox item moved byte for byte, box, bold lead, and indentation included. The heading's title is the bold lead's descriptive phrase, with its parentheticals (such as "(formerly 3b)" and attributions) and status suffixes (such as "— COMPLETE (2026-09-08)") dropped, so the heading stays short and the bold lead keeps its dates and attributions. The box stays in the step so ticking works as it does now.
- **Parent file:** `task-12.md` keeps only its heading. Its status comes from its step files, as a task's already does from its sub-task files.
- **Status and dropping:** a step file is a section with its own boxes, counted into its task's totals; a dropped task drops its steps. Same rules as sub-task files. The page's done/in-progress/to-do tally counts tasks and sub-tasks only, not steps; the overall "N of M steps ticked" counts every box once, step files' included.
- **Links:** "Task N Step M" in body text links to that step's section when it has one, and to the task otherwise. Inside a task's own step files, a bare "Step M" (not preceded by "Task K ") links to that task's step. Nothing else changes in how links are made.
- **References to the file path:** the handful of references to `plan/task-12.md` that name a specific step (in the 2026-09-08 top-layer-roots plan and brief, the 2026-10-26 litter-only-wetness plan, the 2026-09-08 extinction brief, and the extinction-diagnosis README) are repointed to that step's file, as the per-task split did for task references.
- **Renderer documentation:** the module docstring describes the step-file pattern alongside the sub-task pattern.

## Calls left to the builder

- Exact slug and anchor scheme for step sections, provided it does not collide with existing task slugs.
- Error wording for a malformed or orphaned step file.
