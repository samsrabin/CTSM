"""Tests for render_plan.py's step files: task-NN[x]-step-MM[y].md nested under task-NN[x].md.

Each test renders a small plan in a temporary directory inside the
repository (configure() refuses a plan outside it) by running
render_plan.py as a subprocess, then checks the HTML it wrote or the error
it exited with. Run from this directory, in the plan_render env:

    python -m unittest test_render_plan -v
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
RENDER_PLAN = HERE / "render_plan.py"

TOML = 'front = ["overview"]\nback = []\nspec = "spec.md"\n'

T1 = "### Task 1: One\n"
S1 = "#### Step 1: first\n\n- [x] **Step 1: first.** body\n"
S2A = "#### Step 2a: second\n\n- [ ] **Step 2a: second.** body\n"
TASK_1_FILES = {"task-01": T1, "task-01-step-01": S1, "task-01-step-02a": S2A}


def render(files):
    """Render a plan made of plan/<name>.md for each item of files; return (return code, HTML, stderr).

    plan/overview.md defaults to a bare heading. The HTML is empty when the
    renderer wrote none.
    """
    files = {"overview": "# Plan\n", **files}
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        root = Path(tmp)
        (root / "plan").mkdir()
        (root / "render_plan.toml").write_text(TOML, encoding="utf-8")
        for name, text in files.items():
            (root / "plan" / f"{name}.md").write_text(text, encoding="utf-8")
        proc = subprocess.run([sys.executable, str(RENDER_PLAN), str(root)], capture_output=True, text=True)
        output = root / f"{root.name}.html"
        html = output.read_text(encoding="utf-8") if output.exists() else ""
    return proc.returncode, html, proc.stderr


class StepFileTests(unittest.TestCase):
    def render_ok(self, files):
        code, html, stderr = render(files)
        self.assertEqual(code, 0, stderr)
        return html

    def assert_nested(self, html, parent_id, child_id):
        """The child's section opens inside the parent's: after it, with no section closing in between."""
        parent = html.index(f'id="{parent_id}"')
        child = html.index(f'id="{child_id}"')
        self.assertLess(parent, child)
        self.assertNotIn("</details>", html[parent:child])

    def test_step_nests_under_task(self):
        html = self.render_ok(TASK_1_FILES)
        self.assert_nested(html, "task-1-one", "step-1-first")

    def test_task_status_from_steps(self):
        html = self.render_ok(TASK_1_FILES)
        self.assertIn('id="task-1-one" data-status="in-progress"', html)
        self.assertIn('id="step-1-first" data-status="done"', html)
        self.assertIn('id="step-2a-second" data-status="todo"', html)

    def test_tally_counts_tasks_not_steps(self):
        html = self.render_ok(TASK_1_FILES)
        self.assertIn("<strong>0</strong> done · <strong>1</strong> in progress · <strong>0</strong> to do", html)
        self.assertIn("1 of 2 steps ticked", html)

    def test_step_order_by_file_name(self):
        html = self.render_ok(
            {
                "task-01": T1,
                "task-01-step-10": "#### Step 10: ten\n\n- [ ] **Step 10: ten.**\n",
                "task-01-step-03a": "#### Step 3a: three\n\n- [ ] **Step 3a: three.**\n",
            }
        )
        self.assertLess(html.index('id="step-3a-three"'), html.index('id="step-10-ten"'))

    def test_step_under_subtask(self):
        html = self.render_ok({"task-01": T1, "task-01a": "### Task 1a: Sub\n", "task-01a-step-01": S1})
        self.assert_nested(html, "task-1a-sub", "step-1-first")

    def test_dropped_task_drops_steps(self):
        html = self.render_ok({"task-03": "### Task 3: Three\n\n**Dropped.** why\n", "task-03-step-01": S1})
        self.assertIn('id="step-1-first" data-status="dropped"', html)

    def test_orphan_step_fails(self):
        code, _, stderr = render({"task-02-step-01": S1})
        self.assertNotEqual(code, 0)
        self.assertIn("task-02-step-01.md", stderr)
        # The error names the task file the step needs, not just the step.
        self.assertIn("task-02.md", stderr)

    def test_malformed_step_name_fails(self):
        code, _, stderr = render({"task-01": T1, "task-01-step-1": S1})
        self.assertNotEqual(code, 0)
        self.assertIn("task-01-step-1.md", stderr)

    def test_task_step_ref_links_to_step(self):
        html = self.render_ok({"overview": "# Plan\n\nSee Task 1 Step 2a.\n", **TASK_1_FILES})
        self.assertIn('<a href="#step-2a-second" class="task-ref">Task 1 Step 2a</a>', html)

    def test_task_step_ref_without_step_links_to_task(self):
        html = self.render_ok({"overview": "# Plan\n\nSee Task 1 Step 9.\n", **TASK_1_FILES})
        self.assertIn('<a href="#task-1-one" class="task-ref">Task 1</a> Step 9.', html)

    def test_bare_step_ref_inside_own_step_file(self):
        html = self.render_ok(
            {
                "task-01": T1,
                "task-01-step-01": S1 + "\nAfter Step 2a.\n",
                "task-01-step-02a": S2A,
                "task-02": "### Task 2: Two\n\nNot Step 2a.\n",
            }
        )
        self.assertIn('After <a href="#step-2a-second" class="task-ref">Step 2a</a>.', html)
        self.assertIn("Not Step 2a.", html)

    def test_bare_step_ref_not_self_linked(self):
        html = self.render_ok(TASK_1_FILES)
        # The contents sidebar's entry is the only link to the step.
        self.assertEqual(html.count('href="#step-1-first"'), 1)

    def test_bare_step_after_other_task_ref_not_relinked(self):
        html = self.render_ok(
            {
                "task-01": T1,
                "task-01-step-01": S1,
                "task-01-step-02a": S2A + "\nSee Task 2 Step 1.\n",
                "task-02": "### Task 2: Two\n",
            }
        )
        self.assertIn('<a href="#task-2-two" class="task-ref">Task 2</a> Step 1.', html)

    def test_possessive_task_step_ref_not_relinked_to_own_task(self):
        # "Task 2's Step 2a" names Task 2's step, which does not exist: not Task 1's Step 2a.
        html = self.render_ok(
            {
                "task-01": T1,
                "task-01-step-01": S1 + "\nSee Task 2's Step 2a, Task 2's own Step 2a, and Task 2's\nStep 2a.\n",
                "task-01-step-02a": S2A,
                "task-02": "### Task 2: Two\n",
            }
        )
        self.assertIn(
            '<a href="#task-2-two" class="task-ref">Task 2</a>\'s Step 2a, '
            '<a href="#task-2-two" class="task-ref">Task 2</a>\'s own Step 2a, and '
            '<a href="#task-2-two" class="task-ref">Task 2</a>\'s\nStep 2a.',
            html,
        )

    def test_possessive_task_step_ref_links_to_that_tasks_step(self):
        html = self.render_ok(
            {
                "overview": "# Plan\n\nSee Task 1's Step 2a.\n",
                **TASK_1_FILES,
            }
        )
        self.assertIn('<a href="#step-2a-second" class="task-ref">Task 1\'s Step 2a</a>', html)

    def test_wrapped_task_step_ref_not_relinked_to_own_task(self):
        # "Task 2" ends one source line and "Step 1" starts the next: still Task 2's step, not Task 1's.
        html = self.render_ok(
            {
                "task-01": T1,
                "task-01-step-01": S1,
                "task-01-step-02a": S2A + "\nSee Task 2\nStep 1 there.\n",
                "task-02": "### Task 2: Two\n",
            }
        )
        self.assertIn('<a href="#task-2-two" class="task-ref">Task 2</a>\nStep 1 there.', html)

    def test_steps_render_before_subtasks(self):
        # File-name order: task-01-step-01.md sorts before task-01a.md.
        html = self.render_ok({"task-01": T1, "task-01a": "### Task 1a: Sub\n", "task-01-step-01": S1})
        self.assertLess(html.index('id="step-1-first"'), html.index('id="task-1a-sub"'))

    def test_bold_step_after_other_task_ref_not_relinked(self):
        html = self.render_ok(
            {
                "task-01": T1,
                "task-01-step-01": S1 + "\nSee Task 2 **Step 2a**.\n",
                "task-01-step-02a": S2A,
                "task-02": "### Task 2: Two\n",
            }
        )
        self.assertIn('<a href="#task-2-two" class="task-ref">Task 2</a> <strong>Step 2a</strong>.', html)

    def test_step_after_linked_task_ref_not_relinked(self):
        html = self.render_ok(
            {
                "task-01": T1,
                "task-01-step-01": S1 + "\nSee [Task 2](#elsewhere)\nStep 2a.\n",
                "task-01-step-02a": S2A,
            }
        )
        self.assertIn('<a href="#elsewhere">Task 2</a>\nStep 2a.', html)

    def test_wrapped_task_step_ref_links_to_step(self):
        # "Task 1" ends one source line and "Step 2a" starts the next: Task 1's Step 2a.
        html = self.render_ok({"overview": "# Plan\n\nSee Task 1\nStep 2a.\n", **TASK_1_FILES})
        self.assertIn(
            '<a href="#task-1-one" class="task-ref">Task 1</a>\n<a href="#step-2a-second" class="task-ref">Step 2a</a>.',
            html,
        )

    def test_step_under_dropped_task_subtask_is_dropped(self):
        # The step's own task (1a) is live in its file; it is dropped only through Task 1.
        html = self.render_ok(
            {
                "task-01": "### Task 1: One\n\n**Dropped.** why\n",
                "task-01a": "### Task 1a: Sub\n",
                "task-01a-step-01": S1,
            }
        )
        self.assertIn('id="step-1-first" data-status="dropped"', html)

    def test_task_step_range_links_task_only(self):
        # A step range names no single step, so only "Task 1" links, as "Task 1a-1c" links nothing.
        html = self.render_ok({"overview": "# Plan\n\nSee Task 1 Step 1–2a and Task 1 Step 1-2a.\n", **TASK_1_FILES})
        self.assertIn(
            'See <a href="#task-1-one" class="task-ref">Task 1</a> Step 1–2a and '
            '<a href="#task-1-one" class="task-ref">Task 1</a> Step 1-2a.',
            html,
        )

    def test_bare_step_range_not_linked(self):
        html = self.render_ok(
            {
                "task-01": T1,
                "task-01-step-01": S1 + "\nSee Step 1–2a, and Task 1\nStep 1-2a.\n",
                "task-01-step-02a": S2A,
            }
        )
        self.assertIn('See Step 1–2a, and <a href="#task-1-one" class="task-ref">Task 1</a>\nStep 1-2a.', html)

    def test_plain_task_refs(self):
        # How "Task N" mentions link in a plan with no step files.
        html = self.render_ok(
            {
                "overview": "# Plan\n\nSee Task 1, Task 1a-1c, Tasks 1 and 2, `Task 1`, and [Task 1](#x).\n",
                "task-01": T1,
                "task-01a": "### Task 1a: Sub\n",
            }
        )
        self.assertIn(
            'See <a href="#task-1-one" class="task-ref">Task 1</a>, Task 1a-1c, Tasks 1 and 2, '
            '<code>Task 1</code>, and <a href="#x">Task 1</a>.',
            html,
        )

    def test_section_source_links_are_relative(self):
        html = self.render_ok({"task-01": T1})
        self.assertIn('<a href="plan/task-01.md">', html)

    def test_spec_and_sources_links_are_relative(self):
        # The fixture plan sits at docs/superpowers/tools/<tmp>/; its spec is spec.md at the repository root.
        html = self.render_ok({"task-01": T1})
        self.assertIn('<a href="plan">Plan sources</a>', html)
        self.assertIn('<a href="../../../../spec.md">Spec</a>', html)

    def test_repo_relative_links_are_relative_to_the_page(self):
        html = self.render_ok(
            {
                "overview": "# Plan\n\n[a](docs/superpowers/tools/render_plan.py) "
                "[b](./docs/superpowers/tools/render_plan.py#L5) [c](/docs/superpowers) "
                "[d](https://example.invalid/x) [e](#task-1-one)\n",
                "task-01": T1,
            }
        )
        self.assertIn(
            '<a href="../render_plan.py">a</a> <a href="../render_plan.py#L5">b</a> <a href="../..">c</a> '
            '<a href="https://example.invalid/x">d</a> <a href="#task-1-one">e</a>',
            html,
        )

    def test_step_slug_collision_links_to_right_task(self):
        html = self.render_ok(
            {
                "overview": "# Plan\n\nSee Task 2 Step 1.\n",
                "task-01": T1,
                "task-01-step-01": S1,
                "task-02": "### Task 2: Two\n",
                "task-02-step-01": S1,
            }
        )
        self.assertIn('<a href="#step-1-first-1" class="task-ref">Task 2 Step 1</a>', html)


if __name__ == "__main__":
    unittest.main()
