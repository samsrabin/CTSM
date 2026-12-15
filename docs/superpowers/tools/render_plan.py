#!/usr/bin/env python3
"""Render a plan directory's plan/*.md into one self-contained <plan directory name>.html beside it.

Run from anywhere, giving the plan directory, in the env built from
conda_env_render_plan.yml:

    conda run -n plan_render python docs/superpowers/tools/render_plan.py docs/superpowers/plans/<plan>

A plan directory holds plan/*.md and render_plan.toml, which names the plan's
front and back sections, its spec, and the repository and branch the page links
to; see load_config() for the keys.

Each plan/*.md file becomes one collapsible section. A task's status (done,
in progress, or to do) is worked out from its ticked checkboxes, counting its
own and those of the task files nested under it (task-NNx.md nests under
task-NN.md, when that file exists). A task whose first paragraph opens with
"**Dropped" is dropped instead: so are the tasks nested under it, and none of
their boxes count towards anything.
A task's steps may each have a file of their own, task-NN[x]-step-MM[y].md,
nested under task-NN[x].md (which must exist) in file-name order. A step's
boxes count towards its task's status like a sub-task's do, but the page's
done/in-progress/to-do tally counts tasks only.
Mentions of "Task N" in body text link to that task's section, and "Task N
Step M" to that step's section when it has one. Inside a step file, a bare
"Step M" links to that task's step M. The output is deterministic: no
timestamps, and a fixed section order.
"""

import html
import importlib.metadata
import re
import sys
import tomllib
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
# This script lives at docs/superpowers/tools/ in the repository.
REPO_ROOT = HERE.parents[2]
REQUIREMENTS = HERE / "requirements.txt"
CONFIG_NAME = "render_plan.toml"

# Everything below down to REPO_TREE_URL is set by configure() from the plan
# directory given on the command line.
PLAN_ROOT = PLAN_DIR = OUTPUT = None
# Sections rendered before and after the task files, in this order. The task
# files in between are plan/task-*.md, sorted by name.
FRONT = BACK = None

# Distributions this script imports; each must be pinned in requirements.txt.
IMPORTED_DISTRIBUTIONS = ["markdown-it-py", "mdit-py-plugins"]

# Task files sort by name, so the task number is zero-padded and a sub-task
# letter follows it: task-05.md < task-05a.md < task-06.md.
TASK_FILE_RE = re.compile(r"task-(\d{2})([a-z]?)")
# A step of task-NN[x].md: the step number is zero-padded so that a task's
# step files sort in step order: task-05-step-03a.md < task-05-step-10.md.
STEP_FILE_RE = re.compile(r"task-(\d{2})([a-z]?)-step-(\d{2})([a-z]?)")

# Repo-relative link targets in the plan point at files in this repo, as do
# the page's links to the plan's own source files.
REPO_BLOB_URL = REPO_TREE_URL = None
# The plan directory, relative to the repository root.
PLAN_REPO_PATH = None
# The spec, relative to the repository root.
SPEC_FILE = None

DONE, IN_PROGRESS, TODO, DROPPED = "done", "in-progress", "todo", "dropped"
STATUS_LABEL = {DONE: "Done", IN_PROGRESS: "In progress", TODO: "To do", DROPPED: "Dropped"}


def fail(msg):
    sys.exit(f"render_plan.py: error: {msg}")


CONFIG_KEYS = {
    "front": "list of plan/<name>.md sections rendered before the tasks, in order",
    "back": "list of plan/<name>.md sections rendered after the tasks, in order",
    "spec": "the spec's path relative to the repository root",
    "repo_url": "the repository's URL, such as https://github.com/<owner>/<repo>",
    "branch": "the branch the page's links point at",
}


def load_config(plan_root):
    """The plan directory's render_plan.toml, as a dict with exactly the keys in CONFIG_KEYS."""
    path = plan_root / CONFIG_NAME
    if not path.is_file():
        fail(f"{path} not found; it must set: " + "; ".join(f"{k} ({v})" for k, v in CONFIG_KEYS.items()))
    with path.open("rb") as f:
        try:
            config = tomllib.load(f)
        except tomllib.TOMLDecodeError as err:
            fail(f"{path}: {err}")
    missing = sorted(set(CONFIG_KEYS) - set(config))
    unknown = sorted(set(config) - set(CONFIG_KEYS))
    if missing or unknown:
        fail(f"{path}: missing keys {missing}, unknown keys {unknown}; the keys are: " + ", ".join(CONFIG_KEYS))
    for key in ("front", "back"):
        if not (isinstance(config[key], list) and all(isinstance(n, str) for n in config[key])):
            fail(f"{path}: {key} must be a list of section names")
    for key in ("spec", "repo_url", "branch"):
        if not isinstance(config[key], str):
            fail(f"{path}: {key} must be a string")
    return config


def configure(plan_root):
    """Set the module's per-plan values from plan_root, which must lie inside the repository.

    Every link to the plan's own files assumes the plan directory's
    repository-relative path, so a plan outside the repository is refused.
    """
    global PLAN_ROOT, PLAN_DIR, OUTPUT, FRONT, BACK, REPO_BLOB_URL, REPO_TREE_URL, PLAN_REPO_PATH, SPEC_FILE
    PLAN_ROOT = plan_root.resolve()
    if not PLAN_ROOT.is_relative_to(REPO_ROOT):
        fail(f"{PLAN_ROOT} is not inside the repository at {REPO_ROOT}, so links to the plan's files would be wrong")
    if not (PLAN_ROOT / "plan").is_dir():
        fail(f"{PLAN_ROOT / 'plan'} is not a directory")
    config = load_config(PLAN_ROOT)
    PLAN_DIR = PLAN_ROOT / "plan"
    OUTPUT = PLAN_ROOT / f"{PLAN_ROOT.name}.html"
    FRONT, BACK = config["front"], config["back"]
    repo_url = config["repo_url"].rstrip("/")
    REPO_BLOB_URL = f"{repo_url}/blob/{config['branch']}/"
    REPO_TREE_URL = f"{repo_url}/tree/{config['branch']}/"
    PLAN_REPO_PATH = PLAN_ROOT.relative_to(REPO_ROOT).as_posix()
    SPEC_FILE = config["spec"]


def check_versions():
    """Exit unless every package pinned in requirements.txt is installed at exactly that version,
    and every package this script imports is pinned there.

    A local env that drifts from CI's would render different HTML, and every
    PR would then get a churn commit.
    """
    problems = []
    pinned = set()
    for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.\-]+)==(\S+)", line)
        if not match:
            fail(f"{REQUIREMENTS.name}: expected an exact 'name==version' pin, got {line!r}")
        name, wanted = match.groups()
        pinned.add(normalize_dist_name(name))
        try:
            have = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            problems.append(f"  {name}: not installed (requirements.txt pins {wanted})")
            continue
        if have != wanted:
            problems.append(f"  {name}: installed {have}, requirements.txt pins {wanted}")
    for name in IMPORTED_DISTRIBUTIONS:
        if normalize_dist_name(name) not in pinned:
            problems.append(f"  {name}: imported by render_plan.py but not pinned in requirements.txt")
    if problems:
        fail(
            "installed packages and requirements.txt disagree:\n"
            + "\n".join(problems)
            + "\nPin any unpinned package in requirements.txt, then rebuild the env from conda_env_render_plan.yml."
        )


def normalize_dist_name(name):
    return re.sub(r"[-_.]+", "-", name).lower()


check_versions()

# Imported only after the version check, so a mismatched env fails with the
# message above rather than with whatever the wrong version happens to raise.
from markdown_it import MarkdownIt  # noqa: E402
from markdown_it.token import Token  # noqa: E402
from mdit_py_plugins.tasklists import tasklists_plugin  # noqa: E402


def make_markdown():
    """CommonMark (the rules GitHub uses for these files) plus tables, strikethrough, and task lists.

    Raw HTML is off, so the plan's literal placeholders such as <checkout> are
    escaped rather than swallowed as tags.
    """
    md = MarkdownIt("commonmark", {"html": False}).enable(["table", "strikethrough"])
    md.use(tasklists_plugin)
    # Runs before the plugin, so it sees each list item's text as written.
    md.core.ruler.before("github-tasklists", "box_whitespace_guard", box_whitespace_guard)

    def link_open(self, tokens, idx, options, env):
        href = tokens[idx].attrGet("href")
        if href and is_repo_relative(href):
            path = href[2:] if href.startswith("./") else href.lstrip("/")
            tokens[idx].attrSet("href", REPO_BLOB_URL + path)
        return self.renderToken(tokens, idx, options, env)

    md.add_render_rule("link_open", link_open)
    return md


def is_repo_relative(href):
    has_scheme = re.match(r"[A-Za-z][A-Za-z0-9+.\-]*:", href)
    return not (has_scheme or href.startswith("#") or href.startswith("//"))


def github_slug(text):
    """Slug the way GitHub does for heading anchors: lowercase, drop punctuation, spaces to hyphens."""
    kept = "".join(
        ch
        for ch in text.lower()
        if ch in " -" or unicodedata.category(ch)[0] in "LMN" or unicodedata.category(ch) == "Pc"
    )
    return kept.replace(" ", "-")


class Section:
    def __init__(self, name, is_task):
        self.name = name
        self.is_task = is_task
        self.children = []
        self.level = 0
        self.slug = ""
        self.title_text = ""
        self.title_html = ""
        self.tokens = []
        self.env = {}
        self.ticked = 0
        self.total = 0
        self.dropped = False
        # For a step file: its task's file name and its step's key ("3a").
        self.task_name = None
        self.step_key = None

    def counts(self):
        """(ticked, total) for this task: its own boxes plus all its children's, none if it is dropped."""
        if self.dropped:
            return 0, 0
        ticked, total = self.ticked, self.total
        for child in self.children:
            child_ticked, child_total = child.counts()
            ticked += child_ticked
            total += child_total
        return ticked, total

    def status(self):
        if self.dropped:
            return DROPPED
        ticked, total = self.counts()
        if ticked == 0:
            return TODO
        if ticked == total:
            return DONE
        return IN_PROGRESS


# A list item's text that opens with a box followed by whitespace. markdown-it
# strips whitespace from the end of the text, so whitespace here always has
# more text after it.
BOX_THEN_WHITESPACE_RE = re.compile(r"\[[ xX]\](\s)")


def box_whitespace_guard(state):
    """Exit if a list item's text opens with a box followed by whitespace other than an ordinary space.

    This renderer counts a box, as the tasklists plugin builds a checkbox, only
    when an ordinary space follows it: "- [x] text". GitHub also counts a box
    followed by some other whitespace, such as a tab or a no-break space, so
    those would show as boxes on GitHub but go uncounted here. A box followed
    by a line break, with the item's text on the next line, is not a box on
    GitHub, but it is refused too, so that every box is written one way.

    Items GitHub treats as plain text pass: a bare box ("- [x]", including
    one with only trailing whitespace) and a box with text right after it
    ("- [x]foo"). Only list-item text is checked, so boxes in code blocks are
    ignored.
    """
    tokens = state.tokens
    for i in range(len(tokens) - 2):
        if not (
            tokens[i].type == "list_item_open"
            and tokens[i + 1].type == "paragraph_open"
            and tokens[i + 2].type == "inline"
        ):
            continue
        match = BOX_THEN_WHITESPACE_RE.match(tokens[i + 2].content)
        if not match or match.group(1) == " ":
            continue
        ch = match.group(1)
        why = "other whitespace is refused because GitHub may count it as a box where this renderer can't"
        if ch == "\n":
            what = "a line break"
            why = "GitHub does not count a box followed by a line break, but it is refused so every box is written one way"
        elif ch == "\t":
            what = "a tab"
        else:
            what = f"U+{ord(ch):04X} ({unicodedata.name(ch, 'whitespace')})"
        fail(
            f"{state.env['path'].name}:{tokens[i].map[0] + 1}: list item starts with a box followed by {what}. "
            f"This renderer requires an ordinary space after a box; {why}. "
            "Write the box as '- [ ] ' or '- [x] ' with a space after it and the text on the same line."
        )


def count_boxes(tokens, path):
    """Count task-list boxes in the token stream and mark ticked items for muted styling.

    Working from tokens rather than the raw text means a "- [x]" inside a code
    block is not counted. box_whitespace_guard has already refused every box
    the plugin would mark as a task without building a checkbox.
    """
    ticked = total = 0
    for i, tok in enumerate(tokens):
        classes = (tok.attrGet("class") or "").split()
        if tok.type != "list_item_open" or "task-list-item" not in classes:
            continue
        box = tokens[i + 2].children[0].content
        if "task-list-item-checkbox" not in box:
            fail(f"{path.name}:{tok.map[0] + 1}: internal error: task item without a checkbox")
        total += 1
        if 'checked="checked"' in box:
            ticked += 1
            tok.attrSet("class", " ".join(classes + ["checked"]))
    return ticked, total


# The paragraph that marks a task dropped: "**Dropped.** why", "**Dropped (who, when).** why".
DROPPED_RE = re.compile(r"\*\*Dropped\b")


def find_dropped_marker(tokens, path):
    """Whether the paragraph right after the heading marks the task dropped.

    The same marker anywhere else is refused rather than ignored, since a
    task marked dropped in its second paragraph would otherwise still show,
    and count, as live.
    """
    marked = False
    for i, tok in enumerate(tokens):
        if tok.type != "inline" or tokens[i - 1].type != "paragraph_open" or not DROPPED_RE.match(tok.content):
            continue
        if i != 4:
            fail(
                f"{path.name}:{tokens[i - 1].map[0] + 1}: a '**Dropped' paragraph marks a task dropped only as "
                "the first paragraph after the file's heading. Move it there, or reword it so it does not open "
                "with '**Dropped'."
            )
        marked = True
    return marked


def load_section(md, section, path):
    env = {"path": path}
    tokens = md.parse(path.read_text(encoding="utf-8"), env)
    if not tokens or tokens[0].type != "heading_open":
        fail(f"{path.name}: must start with a heading")
    section.level = int(tokens[0].tag[1])
    inline = tokens[1].children
    section.title_text = "".join(t.content for t in inline if t.type in ("text", "code_inline"))
    section.title_html = md.renderer.renderInline(inline, md.options, env)
    section.ticked, section.total = count_boxes(tokens, path)
    dropped = find_dropped_marker(tokens, path)
    if dropped and not section.is_task:
        fail(f"{path.name}: only a task can be marked dropped")
    section.dropped = dropped
    # The body is everything after the first heading, which goes in the summary.
    section.tokens = tokens[3:]
    section.env = env


# "Task 18" or "Task 5c" as a whole word, not followed by a range ("Task 5a-5c"),
# optionally followed by " Step 3" or " Step 3a", with or without a possessive
# between ("Task 5's Step 3", "Task 5's own Step 3"), so that a step named
# after another task is never read as a bare one; or a bare "Step 3a", which
# only a step file's text links. A step range names no single step, so
# "Task 5 Step 3-4" links as "Task 5" alone and a bare "Step 3-4" not at all.
# "Tasks 1-3" and "Steps 3 and 4" never match, because "Tasks" is not "Task "
# and "Steps" is not "Step ".
NOT_A_RANGE = r"(?!\w)(?!\s*[-\u2013\u2014]\s*\d)"
REF_RE = re.compile(
    rf"(?<![\w-])Task (?P<task>\d+[a-z]?){NOT_A_RANGE}"
    rf"(?:['\u2019]s(?: own)?)?(?: Step (?P<step>\d+[a-z]?){NOT_A_RANGE})?"
    rf"|(?<![\w-])Step (?P<bare>\d+[a-z]?){NOT_A_RANGE}"
)
# A "Step M" opening a text token, read as part of a "Task N" that ended an
# earlier one, with only markup between them: a line break, emphasis, or the
# end of a link ("Task 2\nStep 1", "Task 2 **Step 1**", "[Task 2](...) Step 1").
LEADING_STEP_RE = re.compile(rf"(?:['\u2019]s(?: own)?)?\s*(?P<ref>Step (?P<step>\d+[a-z]?){NOT_A_RANGE})")
# Tokens that may sit between such a "Task N" and its "Step M".
BETWEEN_TASK_AND_STEP = {"softbreak", "strong_open", "strong_close", "em_open", "em_close", "link_open", "link_close"}


def trailing_task(text):
    """The task a "Task N" closing text names, with no step after it, or None."""
    last = None
    for match in REF_RE.finditer(text):
        last = match
    if last is None or last["task"] is None or last["step"] or text[last.end() :].strip():
        return None
    return ref_key(last["task"])


def task_key(name):
    """'task-05a' -> '5a', the way the plan's text names that task."""
    digits, letter = re.fullmatch(r"task-(\d{2})([a-z]?)", name).groups()
    return str(int(digits)) + letter


def step_task_name(name):
    """'task-05a-step-03b' -> 'task-05a', the file name of the step's task."""
    return STEP_FILE_RE.fullmatch(name).expand(r"task-\1\2")


def ref_key(number):
    """'05a' or '5a' -> '5a', matching task_key and Section.step_key."""
    digits, letter = re.fullmatch(r"(\d+)([a-z]?)", number).groups()
    return str(int(digits)) + letter


def link_task_refs(tokens, task_slugs, step_slugs, section):
    """Turn task and step mentions in section's body text into links to their sections; return how many.

    "Task N Step M" links whole to the step when it has a section, and
    otherwise "Task N" alone links to the task, as it would with no step
    after it. In a step file only, a bare "Step M" links to its own task's
    step M, unless that is the step the file holds. Only plain text outside
    links is touched, so mentions in code spans, code blocks, and existing
    links stay as they are, as does a mention of a task or step with no
    section.
    """
    own_task = task_key(section.task_name) if section.step_key else None
    count = 0
    for tok in tokens:
        if tok.type != "inline" or not tok.children:
            continue
        new_children, link_depth = [], 0
        # The task a "Task N" closing an earlier text token named, while only
        # BETWEEN_TASK_AND_STEP markup separates it from the next text token.
        dangling_task = None
        for child in tok.children:
            if child.type == "link_open":
                link_depth += 1
            elif child.type == "link_close":
                link_depth -= 1
            if child.type == "text" and link_depth > 0:
                # An existing link's text is left alone, but a "Task N" closing
                # it still claims a "Step M" right after the link.
                dangling_task = trailing_task(child.content)
                new_children.append(child)
                continue
            if child.type != "text":
                if child.type not in BETWEEN_TASK_AND_STEP:
                    dangling_task = None
                new_children.append(child)
                continue
            text, pos = child.content, 0
            refs = []
            if dangling_task is not None:
                lead = LEADING_STEP_RE.match(text)
                if lead:
                    refs.append((lead.start("ref"), lead.end(), step_slugs.get((dangling_task, ref_key(lead["step"])))))
                    pos = lead.end()
            dangling_task = trailing_task(text[pos:])
            for match in REF_RE.finditer(text, pos):
                if match["task"] is not None:
                    task = ref_key(match["task"])
                    step_slug = step_slugs.get((task, ref_key(match["step"]))) if match["step"] else None
                    if step_slug:
                        refs.append((match.start(), match.end(), step_slug))
                    else:
                        refs.append((match.start(), match.start("task") + len(match["task"]), task_slugs.get(task)))
                elif own_task is not None:
                    step = ref_key(match["bare"])
                    if step != section.step_key:
                        refs.append((match.start(), match.end(), step_slugs.get((own_task, step))))
            pos = 0
            for start, end, slug in refs:
                if slug is None:
                    continue
                if start > pos:
                    new_children.append(Token("text", "", 0, content=text[pos:start]))
                link = Token("link_open", "a", 1)
                link.attrSet("href", f"#{slug}")
                link.attrSet("class", "task-ref")
                new_children += [link, Token("text", "", 0, content=text[start:end]), Token("link_close", "a", -1)]
                pos = end
                count += 1
            if pos == 0:
                new_children.append(child)
            elif pos < len(text):
                new_children.append(Token("text", "", 0, content=text[pos:]))
        tok.children = new_children
    return count


def collect_sections(md):
    on_disk = {p.stem for p in PLAN_DIR.glob("*.md")}
    task_files = sorted(n for n in on_disk if n.startswith("task-"))
    task_names = [n for n in task_files if TASK_FILE_RE.fullmatch(n)]
    step_names = [n for n in task_files if STEP_FILE_RE.fullmatch(n)]
    misnamed = [n for n in task_files if n not in task_names and n not in step_names]
    if misnamed:
        fail(
            "task files must be named task-NN.md or task-NNx.md (two digits, optional lowercase letter), "
            "and step files task-NN[x]-step-MM.md or task-NN[x]-step-MMy.md (two digits, optional lowercase "
            "letter), so that they sort in order: " + ", ".join(f"plan/{n}.md" for n in misnamed)
        )
    orphans = [f"plan/{n}.md needs plan/{step_task_name(n)}.md" for n in step_names if step_task_name(n) not in task_names]
    if orphans:
        fail("step files must sit beside their task's file:\n  " + "\n  ".join(orphans))
    listed = FRONT + task_files + BACK
    missing = [n for n in FRONT + BACK if n not in on_disk]
    unlisted = sorted(on_disk - set(listed))
    if missing or unlisted:
        msgs = [f"plan/{n}.md is listed but missing" for n in missing]
        msgs += [f"plan/{n}.md is not listed in FRONT or BACK and is not a task-*.md" for n in unlisted]
        fail("\n  ".join(["plan/ does not match the section lists in render_plan.py:"] + msgs))

    front = [Section(n, is_task=False) for n in FRONT]
    tasks = [Section(n, is_task=True) for n in task_names]
    steps = [Section(n, is_task=True) for n in step_names]
    back = [Section(n, is_task=False) for n in BACK]
    for section in front + tasks + steps + back:
        load_section(md, section, PLAN_DIR / f"{section.name}.md")

    # Nest each sub-task (task-NNx) under its task (task-NN) when that file
    # exists, whatever the two files' heading levels.
    by_name = {task.name: task for task in tasks}
    top_tasks = []
    for task in tasks:
        number, letter = TASK_FILE_RE.fullmatch(task.name).groups()
        parent = by_name.get(f"task-{number}") if letter else None
        (parent.children if parent else top_tasks).append(task)
        # A dropped task's sub-tasks go with it.
        if parent and parent.dropped:
            task.dropped = True

    # Nest each step under its task or sub-task, after the sub-tasks have
    # taken their parents' dropped state, so a step does too.
    for step in steps:
        step.task_name = step_task_name(step.name)
        step.step_key = ref_key(STEP_FILE_RE.fullmatch(step.name).expand(r"\3\4"))
        parent = by_name[step.task_name]
        parent.children.append(step)
        if parent.dropped:
            step.dropped = True
    # A task's steps and sub-tasks render in file-name order, which puts its
    # steps before its sub-tasks: task-05-step-01.md < task-05a.md.
    for task in tasks:
        task.children.sort(key=lambda child: child.name)

    # De-duplicate as GitHub's slugger does: bump the base slug's counter until
    # the suffixed id is unused, then reserve that id too. Steps come last, so
    # adding step files never changes another section's id.
    occurrences = {}
    for section in front + tasks + back + steps:
        base = slug = github_slug(section.title_text)
        while slug in occurrences:
            occurrences[base] += 1
            slug = f"{base}-{occurrences[base]}"
        occurrences[slug] = 0
        section.slug = slug

    task_slugs = {task_key(task.name): task.slug for task in tasks}
    step_slugs = {(task_key(step.task_name), step.step_key): step.slug for step in steps}
    n_task_refs = sum(
        link_task_refs(section.tokens, task_slugs, step_slugs, section) for section in front + tasks + back + steps
    )
    return front, top_tasks, tasks, steps, back, n_task_refs


def esc(text):
    return html.escape(text, quote=True)


def pill(status):
    return f'<span class="pill {status}"><span class="icon" aria-hidden="true"></span>{STATUS_LABEL[status]}</span>'


def meter(ticked, total, cls):
    pct = 100 * ticked / total if total else 0
    label = f"{ticked} of {total} steps ticked"
    return (
        f'<span class="meter {cls}" role="img" aria-label="{label}" title="{label} ({pct:.0f}%)">'
        f'<span class="fill" style="width:{pct:.2f}%"></span></span>'
    )


def render_section(md, section):
    attrs = f'class="sec" id="{esc(section.slug)}"'
    parts = ['<span class="chev" aria-hidden="true"></span>']
    if section.is_task:
        status = section.status()
        ticked, total = section.counts()
        attrs += f' data-status="{status}"'
        if status == IN_PROGRESS:
            attrs += " open"
        parts.append(pill(status))
    tag = f"h{section.level}"
    parts.append(f'<{tag} class="sec-title">{section.title_html}</{tag}>')
    if section.is_task and status != DROPPED:
        parts.append(f'<span class="count">{ticked}/{total}</span>')
        parts.append(meter(ticked, total, "mini"))
    body = md.renderer.render(section.tokens, md.options, section.env)
    children = "".join(render_section(md, child) for child in section.children)
    source_path = f"{PLAN_DIR.name}/{section.name}.md"
    source_url = f"{REPO_BLOB_URL}{PLAN_REPO_PATH}/{source_path}"
    source = f'<p class="source"><a href="{esc(source_url)}">{source_path}</a></p>\n'
    return (
        f"<details {attrs}>\n<summary>{''.join(parts)}</summary>\n"
        f'<div class="sec-body">\n{source}{body}{children}</div>\n</details>\n'
    )


def status_icon(status):
    """The status shape alone, with the status as its accessible name and tooltip."""
    label = STATUS_LABEL[status]
    return f'<span class="icon {status}" role="img" aria-label="{label}" title="{label}"></span>'


def render_toc_entry(section):
    href = f"#{esc(section.slug)}"
    title = f'<span class="toc-title">{section.title_html}</span>'
    if not section.is_task:
        return f'<li class="toc-plain"><a class="toc-link" href="{href}">{title}</a></li>\n'
    ticked, total = section.counts()
    status = section.status()
    nested = ""
    if section.children:
        nested = "<ul>\n" + "".join(render_toc_entry(c) for c in section.children) + "</ul>\n"
    count = "" if status == DROPPED else f'<span class="count">{ticked}/{total}</span>'
    return (
        f'<li class="{status}"><a class="toc-link" href="{href}">{status_icon(status)}{title}'
        f"{count}</a>\n{nested}</li>\n"
    )


CSS = """
:root {
  color-scheme: light;
  --page: #f9f9f9;
  --surface: #ffffff;
  --ink: #191919;
  --ink-2: #666666;
  --hairline: rgba(11,11,11,0.10);
  --grid: #e7e7e7;
  --code-bg: #efefef;
  --link: #1b64be;
  --meter-fill: #257de0;
  --meter-track: #cce3fd;
  --done: #0aac23;
  --in-progress: #257de0;
  --todo: #666666;
}
@media (prefers-color-scheme: dark) {
  :root {
    color-scheme: dark;
    --page: #0b0b0b;
    --surface: #191919;
    --ink: #efefef;
    --ink-2: #9c9c9c;
    --hairline: rgba(255,255,255,0.10);
    --grid: #303030;
    --code-bg: #262626;
    --link: #6aabf1;
    --meter-fill: #338ced;
    --meter-track: #0e3d7e;
    --done: #0aac23;
    --in-progress: #338ced;
    --todo: #9c9c9c;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--page); color: var(--ink);
  font: 15px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif;
}
.layout { display: grid; grid-template-columns: 340px minmax(0, 1fr); min-height: 100vh; }
.side {
  position: sticky; top: 0; height: 100vh; overflow-y: auto; padding: 20px 16px;
  background: var(--surface); border-right: 1px solid var(--hairline);
}
main { max-width: 1100px; min-width: 0; padding: 20px 28px 64px; }
@media (max-width: 900px) {
  .layout { display: block; }
  .side { position: static; height: auto; border-right: none; border-bottom: 1px solid var(--hairline); }
  main { padding: 16px; }
}
a { color: var(--link); }
a.task-ref { text-decoration: none; border-bottom: 1px dotted var(--link); }
code, pre { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.9em; }
code { background: var(--code-bg); border-radius: 4px; padding: 0.1em 0.3em; overflow-wrap: anywhere; }
pre { background: var(--code-bg); border-radius: 6px; padding: 10px 12px; overflow-x: auto; }
pre code { background: none; padding: 0; font-size: 1em; overflow-wrap: normal; }
blockquote { margin: 0.8em 0; padding: 0 1em; border-left: 3px solid var(--grid); color: var(--ink-2); }
table { display: block; overflow-x: auto; border-collapse: collapse; margin: 0.8em 0; }
th, td { border: 1px solid var(--grid); padding: 4px 8px; vertical-align: top; }
th { text-align: left; }

header.page { margin-bottom: 16px; }
.page-title { font-size: 1.15em; line-height: 1.3; font-weight: 600; margin: 0 0 8px; }
.tally { color: var(--ink-2); margin: 0 0 8px; }
.tally strong { color: var(--ink); font-weight: 600; }
.overall { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.buttons { margin-top: 12px; display: flex; gap: 8px; }
button {
  font: inherit; font-size: 0.9em; color: var(--ink); background: var(--surface);
  border: 1px solid var(--hairline); border-radius: 6px; padding: 3px 10px; cursor: pointer;
}

.meter { display: inline-block; position: relative; border-radius: 999px; background: var(--meter-track); overflow: hidden; }
.meter .fill { position: absolute; inset: 0 auto 0 0; background: var(--meter-fill); border-radius: 999px; }
.meter.big { width: min(420px, 100%); height: 8px; }
.meter.mini { width: 64px; height: 4px; flex: none; }
.count { color: var(--ink-2); font-variant-numeric: tabular-nums; font-size: 0.9em; }

.pill {
  display: inline-flex; align-items: center; gap: 5px; flex: none;
  font-size: 12px; line-height: 1; padding: 3px 8px; border-radius: 999px;
  border: 1px solid var(--hairline); color: var(--ink); background: var(--surface); white-space: nowrap;
}
.icon { display: inline-block; width: 9px; height: 9px; border-radius: 50%; flex: none; }
.pill.done .icon, .icon.done { background: var(--done); }
.pill.in-progress .icon, .icon.in-progress { border: 2px solid var(--in-progress); background: linear-gradient(90deg, var(--in-progress) 50%, transparent 50%); }
.pill.todo .icon, .icon.todo { border: 2px solid var(--todo); }
.pill.dropped .icon, .icon.dropped { border: 2px solid var(--todo); background: linear-gradient(135deg, transparent 40%, var(--todo) 40%, var(--todo) 60%, transparent 60%); }

nav.toc ul { list-style: none; margin: 0; padding: 0; }
nav.toc ul ul { padding-left: 16px; }
nav.toc .toc-heading { font-weight: 600; margin: 0 0 6px; }
a.toc-link {
  display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 8px; align-items: baseline;
  padding: 3px 6px; border-radius: 6px; color: var(--ink); text-decoration: none; font-size: 0.9em;
}
.toc-plain a.toc-link { grid-template-columns: minmax(0, 1fr); }
a.toc-link:hover { background: var(--code-bg); }
a.toc-link > .icon { align-self: start; margin-top: 6px; }
nav.toc li.done > a.toc-link .toc-title { color: var(--ink-2); }
nav.toc li.dropped > a.toc-link .toc-title, details.sec[data-status="dropped"] > summary .sec-title { color: var(--ink-2); text-decoration: line-through; }

details.sec { background: var(--surface); border: 1px solid var(--hairline); border-radius: 8px; margin: 10px 0; }
details.sec details.sec { margin: 10px 0; }
details.sec > summary {
  list-style: none; cursor: pointer; display: flex; align-items: center; gap: 10px;
  flex-wrap: wrap; padding: 8px 14px;
}
details.sec > summary::-webkit-details-marker { display: none; }
details.sec:target > summary { outline: 2px solid var(--link); outline-offset: -2px; border-radius: 8px; }
.chev { width: 0; height: 0; border-style: solid; border-width: 5px 0 5px 7px; border-color: transparent transparent transparent var(--ink-2); transition: transform 0.1s; flex: none; }
details.sec[open] > summary .chev { transform: rotate(90deg); }
.sec-title { font-size: 1.05em; font-weight: 600; margin: 0; flex: 1 1 320px; }
.sec-body { padding: 0 18px 10px 18px; border-top: 1px solid var(--hairline); }
.source { margin: 8px 0 0; color: var(--ink-2); font-size: 12px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.source a { color: inherit; }
.source-links { margin: 10px 0 0; font-size: 0.9em; color: var(--ink-2); }

ul.contains-task-list { padding-left: 1.6em; }
li.task-list-item { list-style: none; }
.task-list-item-checkbox { margin: 0 0.4em 0 -1.4em; vertical-align: middle; }
li.task-list-item.checked { color: var(--ink-2); }
li.task-list-item:not(.checked) { color: var(--ink); }
"""

JS = """
function openHash() {
  var el = document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if (!el) return;
  for (var d = el.closest('details'); d; d = d.parentElement.closest('details')) d.open = true;
  el.scrollIntoView();
}
function setAll(open) { document.querySelectorAll('details.sec').forEach(function (d) { d.open = open; }); }
document.getElementById('expand-all').onclick = function () { setAll(true); };
document.getElementById('collapse-all').onclick = function () { setAll(false); };
document.addEventListener('click', function (e) {
  var a = e.target.closest('a[href^="#"]');
  if (a && a.getAttribute('href') === location.hash) openHash();
});
window.addEventListener('hashchange', openHash);
openHash();
"""


def render_page(md, front, top_tasks, tasks, steps, back):
    title = front[0]
    n = {s: sum(1 for t in tasks if t.status() == s) for s in (DONE, IN_PROGRESS, TODO, DROPPED)}
    # Own boxes only, over every live task and step file, so each box is counted once.
    ticked = sum(t.ticked for t in tasks + steps if not t.dropped)
    total = sum(t.total for t in tasks + steps if not t.dropped)
    tally = (
        f'<strong>{n[DONE]}</strong> done · <strong>{n[IN_PROGRESS]}</strong> in progress · '
        f'<strong>{n[TODO]}</strong> to do'
    )
    if n[DROPPED]:
        tally += f' · <strong>{n[DROPPED]}</strong> dropped'
    sources_url = f"{REPO_TREE_URL}{PLAN_REPO_PATH}/{PLAN_DIR.name}"
    spec_url = f"{REPO_BLOB_URL}{SPEC_FILE}"
    toc = "".join(render_toc_entry(s) for s in front + top_tasks + back)
    sections = "".join(render_section(md, s) for s in front + top_tasks + back)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title.title_text)}</title>
<style>{CSS}</style>
</head>
<body>
<div class="layout">
<aside class="side">
<header class="page">
<p class="page-title">{title.title_html}</p>
<p class="tally">{tally}</p>
<div class="overall">{meter(ticked, total, "big")}<span class="count">{ticked} of {total} steps ticked</span></div>
<p class="source-links"><a href="{esc(sources_url)}">Plan sources</a> · <a href="{esc(spec_url)}">Spec</a></p>
<div class="buttons"><button type="button" id="expand-all">Expand all</button><button type="button" id="collapse-all">Collapse all</button></div>
</header>
<nav class="toc" aria-label="Contents">
<p class="toc-heading">Contents</p>
<ul>
{toc}</ul>
</nav>
</aside>
<main>
{sections}</main>
</div>
<script>{JS}</script>
</body>
</html>
"""


def main():
    if len(sys.argv) != 2:
        fail("usage: render_plan.py <plan directory>")
    configure(Path(sys.argv[1]))
    md = make_markdown()
    front, top_tasks, tasks, steps, back, n_task_refs = collect_sections(md)
    OUTPUT.write_text(render_page(md, front, top_tasks, tasks, steps, back), encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT} ({n_task_refs} task cross-references linked)")


if __name__ == "__main__":
    main()
