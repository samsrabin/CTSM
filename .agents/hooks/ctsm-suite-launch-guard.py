#!/usr/bin/env python3
"""PreToolUse guard: ask before a Bash command launches a CTSM system test suite.

A suite may submit hundreds of jobs to a shared queue, billed to the allocation
of whoever launched it, and run for hours on a schedule that person owns. That
decision belongs to a human, so this hook turns a suite launch into a permission
prompt rather than letting it through on an allow rule.

Reads the PreToolUse payload on stdin; prints an "ask" decision when the command
launches a suite ("deny" when the call comes from a subagent), and nothing otherwise (which leaves normal permission handling
in place). See .claude/skills/ctsm-system-tests/SKILL.md.
"""

import ast
import json
import os
import re
import shlex
import sys

# Launchers that run a whole suite. create_test is conditional - see below.
SUITE_LAUNCHERS = {"run_sys_tests", "run_sys_tests.py"}
CREATE_TEST = {"create_test", "create_test.py"}

# Words that run a command of their own: the one that follows them, perhaps after
# options, or one given to them as a string (`bash -c`, `python -c`, `ssh host`).
WRAPPERS = {
    "qcmd",
    "nohup",
    "time",
    "env",
    "sudo",
    "su",
    "timeout",
    "nice",
    "xargs",
    "find",
    "watch",
    "srun",
    "mpirun",
    "mpiexec",
    "ssh",
    "exec",
    "eval",
    "command",
    "bash",
    "sh",
    "zsh",
    "python",
    "python3",
    "conda",
    "mamba",
    "ipython",
    "pypy3",
    "perl",
    "ruby",
    "node",
    "Rscript",
    "julia",
}

# Commands that only read or search what they are given: a launcher's name among
# their arguments is a file or a pattern, not something they run.
READ_ONLY = {
    "cat",
    "less",
    "more",
    "head",
    "tail",
    "ls",
    "stat",
    "file",
    "wc",
    "grep",
    "egrep",
    "fgrep",
    "rg",
    "diff",
    "cmp",
    "which",
    "type",
    "readlink",
    "realpath",
    "basename",
    "dirname",
}

# A Python interpreter: python, python3, python3.11, ...
PYTHON = re.compile(r"^python[0-9.]*$")

# Words that make a heredoc body shell code even when a Python interpreter is also named.
SHELLS = {"bash", "sh", "zsh", "eval", "exec"}

# Python code that names a launcher passes only if it stays inside what plain text
# handling needs (see python_may_launch). These modules cannot run a command except
# through os's runner functions, which are checked by name.
PYTHON_SAFE_MODULES = {
    "re",
    "pathlib",
    "textwrap",
    "json",
    "io",
    "os",
    "sys",
    "string",
    "difflib",
    "glob",
    "fnmatch",
    "collections",
    "itertools",
    "functools",
    "datetime",
    "math",
    "typing",
    "dataclasses",
}
PYTHON_RUNNER_OS_FUNCTION = re.compile(r"^(?:system|popen[0-9]*|exec[lv]p?e?|spawn[lv]p?e?|posix_spawnp?|fork(?:pty)?)$")
# Names that run code given as a string or reach objects by a computed name, so that
# nothing else in the code shows what they run. sys.modules counts too.
PYTHON_REFLECTIVE_NAMES = {
    "eval",
    "exec",
    "compile",
    "__import__",
    "getattr",
    "setattr",
    "vars",
    "globals",
    "locals",
    "breakpoint",
    "modules",
}
# Dunder names are reflective too, apart from these.
PYTHON_SAFE_DUNDERS = {"__name__", "__file__", "__doc__"}

# Python's single-letter options that take no argument, and those that take one.
PYTHON_FLAGS = set("bBdEhiIOPqsSuvVx")
PYTHON_FLAGS_WITH_ARGUMENT = set("WX")

# Commands that, at the start of a simple command, run a script file, or one read from
# stdin when given no argument.
SCRIPT_RUNNERS = {"bash", "sh", "zsh", "source", "."}
# Commands that run the command given in their arguments, so that a script run through
# them may appear in any later word.
PASS_THROUGH_WRAPPERS = {
    "qcmd",
    "nohup",
    "time",
    "env",
    "sudo",
    "timeout",
    "nice",
    "srun",
    "mpirun",
    "mpiexec",
    "exec",
    "command",
    "xargs",
    "watch",
}

# Openers of command and process substitution, whose output the shell may run.
SUBSTITUTION_OPENERS = ("$(", "<(", ">(")

# Words that can come before the command itself.
SHELL_KEYWORDS = {"if", "then", "else", "elif", "while", "until", "do", "!", "time"}

# Characters of shell operators. The tokenizer returns a run of them as one token, and
# returns a newline as an operator too, since it separates commands.
OPERATOR_CHARS = ";&|()<>`\n"

# Operator tokens that redirect, and so take the next word as their target.
REDIRECTION = re.compile(r"^(?:[<>]+[&|]?|&>>?)$")
TRAILING_REDIRECTION = re.compile(r"(?:[<>]+[&|]?|&>>?)$")

# A heredoc whose delimiter is quoted (<<'EOF') passes its body on as literal text. As in
# bash, the body ends only at a line that is exactly the delimiter, after tabs for <<-.
QUOTED_HEREDOC = re.compile(
    r"^(?P<line>[^\n]*?<<(?P<dash>-)?[ \t]*(?P<quote>['\"])(?P<delimiter>\w+)(?P=quote)(?P<rest>[^\n]*))\n"
    r"(?P<body>.*?)^(?(dash)\t*)(?P=delimiter)$",
    re.DOTALL | re.MULTILINE,
)
# One whose delimiter is not quoted, whose body the shell expands and so is read as shell.
UNQUOTED_HEREDOC = re.compile(
    r"^(?P<line>[^\n]*?<<(?P<dash>-)?[ \t]*(?P<delimiter>\w+)(?P<rest>[^\n]*))\n"
    r"(?P<body>.*?)^(?(dash)\t*)(?P=delimiter)$",
    re.DOTALL | re.MULTILINE,
)

# A word containing any of these may be a command of its own, e.g. the string given to
# `bash -c` or a quoted "$(...)".
EMBEDDED_COMMAND_CHARS = set(OPERATOR_CHARS) | {" ", "\t"}

# How far to follow commands inside commands before asking anyway.
MAX_DEPTH = 5

# create_test accepts any unambiguous prefix of an option (argparse's default);
# "--xml-c" would be ambiguous with --xml-compiler.
XML_CATEGORY = "--xml-category"
XML_CATEGORY_SHORTEST = "--xml-ca"

# A launcher given only a help flag prints its usage and exits: both run_sys_tests and
# create_test parse their arguments before doing anything else.
HELP_FLAGS = {"-h", "--help"}

REASON = (
    "This looks like a CTSM system test suite launch ({what}). A suite can submit "
    "hundreds of jobs to the shared queue, billed to the allocation of whoever "
    "launches it, and run for hours - so it is the human's call, not the "
    "assistant's. Assistant-side verification stops at the case build and the "
    "pFUnit unit tests. Approve only if you meant to launch this yourself."
)

# A subagent gets a deny rather than a prompt: its prompt waits in the main session until
# someone answers, which can hang an unattended subagent indefinitely, and a deny's reason
# reaches the subagent itself.
SUBAGENT_REASON = (
    "This looks like a CTSM system test suite launch ({what}). Suite launches are the "
    "human's call, never a subagent's: if you meant to launch one, stop and report that "
    "it needs launching. If you were only writing text that names the launcher into a "
    "file, use the Edit or Write tool, or `cat > file <<'EOF'` (whose body this hook treats "
    "as text unless the same command then runs a script). "
    "Read such files with the Read tool or with cat, grep, head, or tail. Do "
    "not put the launcher's name in any other Bash command, including python or sed edits."
)


PYTHON_LAUNCH = "Python code that names a launcher and may run commands"


def is_reflective(name):
    """True if a Python name may run code given as a string or reach an object by a computed name."""
    is_dunder = name.startswith("__") and name.endswith("__")
    return name in PYTHON_REFLECTIVE_NAMES or (is_dunder and name not in PYTHON_SAFE_DUNDERS)


def python_may_launch(code):
    """Whether Python code may launch a suite (True) or is plainly text handling (False).

    Python is not shell, so a launcher named in a string literal - text being written to a
    file, say - launches nothing. But the ways Python can run a command are too many to
    list, so code that names a launcher counts as text handling only if it parses and
    stays inside an allowlist: it imports only PYTHON_SAFE_MODULES, with no star or
    relative import; it uses no os runner function (by any receiver, so that aliases such
    as `import os as o` are caught); and it uses no reflective name, which could hide what
    it runs. Whether something then runs what the code prints is for the caller to judge.
    """
    if not mentions_launcher(code):
        return False
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError):
        return True
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(alias.name.split(".")[0] not in PYTHON_SAFE_MODULES for alias in node.names):
                return True
        elif isinstance(node, ast.ImportFrom):
            if node.level or (node.module or "").split(".")[0] not in PYTHON_SAFE_MODULES:
                return True
            for alias in node.names:
                if alias.name == "*" or PYTHON_RUNNER_OS_FUNCTION.match(alias.name) or is_reflective(alias.name):
                    return True
        elif isinstance(node, ast.Attribute):
            if PYTHON_RUNNER_OS_FUNCTION.match(node.attr) or is_reflective(node.attr):
                return True
        elif isinstance(node, ast.Name):
            if is_reflective(node.id):
                return True
    return False


def python_program(args):
    """Where Python takes its program from, given the words after the interpreter.

    Return ("code", code) for -c, in any of its forms (`-c CODE`, `-cCODE`, `-uc CODE`),
    with code None if it is missing; ("stdin", None) if Python reads its program from
    stdin; or None for a script, -m, or an option this does not know.
    """
    index = 0
    while index < len(args):
        word = args[index]
        if word == "-":
            return ("stdin", None)
        if word == "--":
            rest = args[index + 1 :]
            return ("stdin", None) if not rest or rest[0] == "-" else None
        if not word.startswith("-") or word.startswith("--"):
            return None
        letters = word[1:]
        for position, letter in enumerate(letters):
            if letter == "c":
                attached = letters[position + 1 :]
                if attached:
                    return ("code", attached)
                return ("code", args[index + 1] if index + 1 < len(args) else None)
            if letter in PYTHON_FLAGS_WITH_ARGUMENT:
                # The argument is the rest of this word, or else the next word.
                if position == len(letters) - 1:
                    index += 1
                break
            if letter not in PYTHON_FLAGS:
                return None
        index += 1
    return ("stdin", None)


def reads_program_from_stdin(words):
    """True if a command made of these words runs Python on a program it reads from stdin.

    Not when a shell is also named, which makes stdin shell code, or xargs, which reads
    stdin itself; and not when Python is given a script, -m, or -c, which makes stdin that
    program's input.
    """
    names = [os.path.basename(word) for word in words]
    if any(name in SHELLS or name == "xargs" for name in names):
        return False
    for index, name in enumerate(names):
        if PYTHON.match(name):
            return python_program(words[index + 1 :]) == ("stdin", None)
    return False


def runs_code(word):
    """True if word names a command that may run code or a file given to it."""
    name = os.path.basename(word)
    return name in WRAPPERS or name == "source" or bool(PYTHON.match(name))


class Frame:
    """A level of nesting in shell text: the top level, a group, or a substitution."""

    def __init__(self, kind, opened_at, command_start):
        self.kind = kind  # "top", "group", "substitution", or "`"
        self.opened_at = opened_at  # where its opener starts
        self.command_start = command_start  # where its current command starts
        self.quote = None  # the quote character open in it, if any

    def is_substitution(self):
        return self.kind in ("substitution", "`")


def open_frames(text):
    """Scan shell text and return the frames still open at its end, outermost first.

    This follows quotes, backslash escapes, command and process substitution, backticks,
    and parenthesized groups, and notes where each frame's current command starts: after
    its last command separator outside quotes.
    """
    frames = [Frame("top", 0, 0)]
    index = 0
    while index < len(text):
        frame = frames[-1]
        char = text[index]
        pair = text[index : index + 2]
        step = 1
        if frame.quote == "'":
            if char == "'":
                frame.quote = None
        elif char == "\\":
            step = 2
        elif frame.quote == '"':
            if char == '"':
                frame.quote = None
            elif pair == "$(":
                frames.append(Frame("substitution", index, index + 2))
                step = 2
            elif char == "`":
                frames.append(Frame("`", index, index + 1))
        elif char in "'\"":
            frame.quote = char
        elif pair in SUBSTITUTION_OPENERS:
            frames.append(Frame("substitution", index, index + 2))
            step = 2
        elif char == "`":
            if frame.kind == "`":
                frames.pop()
            else:
                frames.append(Frame("`", index, index + 1))
        elif char == "(":
            frames.append(Frame("group", index, index + 1))
        elif char == ")":
            if frame.kind in ("substitution", "group"):
                frames.pop()
        elif pair in ("&&", "||"):
            frame.command_start = index + 2
            step = 2
        elif char in ";&|\n":
            frame.command_start = index + 1
        index += step
    return frames


def heredoc_command(line):
    """Read the line a heredoc starts on, up to its <<.

    Return the words of the command the heredoc goes to, and, if that command sits inside
    a command or process substitution ("$(...)", "<(...)", or backticks), the words of the
    commands that enclose it, or else None.
    """
    before = line.split("<<")[0]
    frames = open_frames(before)

    def words_of(text):
        return [word for word in re.split(r"[\s$\"'<>]+", text) if word]

    # The heredoc's own command is found by a split that ignores quotes, so that it also
    # finds the Python in `sh -c 'cd x; python3 -' <<'EOF'`.
    innermost = before[frames[-1].command_start :]
    words = words_of(re.split(r"&&|\|\||[;&|(`]", innermost)[-1])
    if not any(frame.is_substitution() for frame in frames):
        return words, None
    enclosing = []
    for outer, inner in zip(frames, frames[1:]):
        enclosing += words_of(before[outer.command_start : inner.opened_at])
    return words, enclosing


def runs_a_script(word, after_wrapper):
    """True if word, as a command or (after_wrapper) as one given to a wrapper, runs a script.

    That is a path starting with `./` or ending in `.sh`, or a shell or `source`, with or
    without arguments: given none, it runs the script on its stdin. After a wrapper, `.`
    is too likely to be a directory to count.
    """
    if word.startswith("./") or word.endswith(".sh"):
        return True
    name = os.path.basename(word)
    return name in SCRIPT_RUNNERS and not (after_wrapper and name == ".")


def runs_a_script_after(command, mark):
    """True if a simple command after the one holding mark runs a script file.

    That is one that starts with a word for which runs_a_script holds, or a wrapper such as
    `nohup` or `qcmd` followed anywhere by one. Commands that only run another program,
    such as `python3 render.py` after a plan file is written, do not count.
    """
    try:
        tokens = tokenize(command)
    except ValueError:
        return True
    start = next(index for index, token in enumerate(tokens) if mark in token)
    for words in list(simple_commands(tokens[start:]))[1:]:
        words = command_words(strip_redirections(words))
        if not words:
            continue
        if runs_a_script(words[0], after_wrapper=False):
            return True
        if os.path.basename(words[0]) in PASS_THROUGH_WRAPPERS and any(runs_a_script(word, after_wrapper=True) for word in words[1:]):
            return True
    return False


def handle_heredocs(command):
    """Judge heredoc bodies, and remove those of quoted heredocs that are text.

    Return the command without those bodies, and the launch a body makes, or None.

    A quoted body that goes to a command that does not run it is text - a commit message
    written as "$(cat <<'EOF' ... EOF)", or a file written with cat - and reading it as
    commands would ask about every line of it that starts with a launcher, or about any
    mention of one if it holds an odd apostrophe. So is a body that Python reads as its
    program and that python_may_launch finds to be text handling. Such bodies are removed,
    but one that names a launcher is a launch if a later command in the same call runs a
    script, which may be the file just written. Inside a command or process substitution,
    whose output may itself be run, a body that names a launcher is a launch if its own
    command or one enclosing the substitution can run code. A quoted body given to another
    command that runs
    code (a shell, ssh, ...) is kept to be read as shell, as is one whose command is piped
    on. An unquoted body is always kept, and is also judged by python_may_launch when
    Python reads it as its program.
    """
    what = None
    pieces = []
    position = 0
    mark_at = None
    for match in QUOTED_HEREDOC.finditer(command):
        pieces.append(command[position : match.start()])
        position = match.end()
        body = match.group("body")
        words, before_substitution = heredoc_command(match.group("line"))
        keep = False
        if "|" in match.group("rest"):
            keep = True
        elif before_substitution is not None and any(runs_code(word) for word in words + before_substitution):
            if mentions_launcher(body):
                what = what or "text naming a launcher, inside a substitution whose output may be run"
        elif reads_program_from_stdin(words):
            if python_may_launch(body):
                what = what or PYTHON_LAUNCH
        elif any(runs_code(word) for word in words):
            keep = True
        if keep:
            pieces.append(match.group(0))
            continue
        if mark_at is None and mentions_launcher(body):
            mark_at = len("".join(pieces)) + match.start("rest") - match.start()
        pieces.append(match.group("line"))
    pieces.append(command[position:])
    result = "".join(pieces)

    if mark_at is not None:
        mark = "\0text-naming-a-launcher\0"
        if runs_a_script_after(result[:mark_at] + " " + mark + " " + result[mark_at:], mark):
            what = what or "text naming a launcher, followed by a command that runs a script"

    for match in UNQUOTED_HEREDOC.finditer(result):
        words, _ = heredoc_command(match.group("line"))
        if reads_program_from_stdin(words) and python_may_launch(match.group("body")):
            what = what or PYTHON_LAUNCH

    return result, what


def python_code_argument(words):
    """Return the code given to `python -c` in these command words, or None."""
    for index, word in enumerate(words):
        if PYTHON.match(os.path.basename(word)):
            program = python_program(words[index + 1 :])
            return program[1] if program and program[0] == "code" else None
    return None


def tokenize(command):
    """Split command into words and operator tokens.

    Unlike shlex.split, this splits `;`, `&`, `|`, parentheses, backticks, and
    redirections off the words they touch, and keeps newlines as separators. Comments
    are not stripped: a `#` inside a word does not start one in the shell, and reading
    a real comment as words can only add commands to check.
    """
    lexer = shlex.shlex(command, posix=True, punctuation_chars=OPERATOR_CHARS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    return list(lexer)


def is_operator(token):
    return token != "" and all(char in OPERATOR_CHARS for char in token)


def simple_commands(tokens):
    """Split a token list on shell separators into simple commands.

    Redirections stay in the command for strip_redirections. A token that is both,
    such as `;>`, ends one command and starts the next with its redirection.
    """
    current = []
    for token in tokens:
        if is_operator(token) and REDIRECTION.match(token):
            current.append(token)
        elif is_operator(token) or token in ("{", "}"):
            if current:
                yield current
            current = []
            trailing = TRAILING_REDIRECTION.search(token)
            if trailing:
                current.append(trailing.group())
        else:
            current.append(token)
    if current:
        yield current


def strip_redirections(words):
    """Drop each redirection: its operator, its target, and a file descriptor before it."""
    kept = []
    is_target = False
    for word in words:
        if is_target:
            is_target = False
        elif is_operator(word) and REDIRECTION.match(word):
            if kept and kept[-1].isdigit():
                kept.pop()
            is_target = True
        else:
            kept.append(word)
    return kept


def command_words(words):
    """Drop shell keywords and VAR=value assignments in front of the command."""
    index = 0
    while index < len(words):
        word = words[index]
        is_assignment = "=" in word and not word.startswith("-") and "/" not in word.split("=")[0]
        if word not in SHELL_KEYWORDS and not is_assignment:
            break
        index += 1
    return words[index:]


def is_read_only(words):
    return bool(words) and os.path.basename(words[0]) in READ_ONLY


def mentions_launcher(text):
    return "run_sys_tests" in text or ("create_test" in text and XML_CATEGORY_SHORTEST in text)


def names_xml_category(arg):
    """True if arg is --xml-category, or a prefix of it that argparse would accept."""
    option = arg.split("=", 1)[0]
    return len(option) >= len(XML_CATEGORY_SHORTEST) and XML_CATEGORY.startswith(option)


def only_asks_for_help(args):
    """True if args (redirections already removed) are a lone help flag."""
    return len(args) == 1 and args[0] in HELP_FLAGS


def launch_in(words):
    """Name the suite launch in one simple command (redirections removed), or None."""
    words = command_words(words)
    if not words or is_read_only(words):
        return None
    # A launcher anywhere counts, so that wrappers such as `qcmd -A <PROJECT> --`,
    # `timeout 600`, `xargs`, and `find -exec` need no list of their options.
    for index, word in enumerate(words):
        name = os.path.basename(word)
        if index > 0 and words[index - 1] == "-m":
            # `python -m ctsm.run_sys_tests` names the target as a module.
            name = word.split(".")[-1]
        args = words[index + 1 :]
        if name in SUITE_LAUNCHERS and not only_asks_for_help(args):
            return name
        # A single named test is ordinary work; a category is a suite.
        if name in CREATE_TEST and any(names_xml_category(arg) for arg in args):
            return "create_test --xml-category"
    return None


def embedded_commands(words, runs_strings, python_code=None):
    """Yield the words of one simple command that may hold a launch of their own.

    That is a word with shell syntax in it that mentions a launcher, and is either a
    quoted "$(...)" or backticks, which the shell runs wherever they are, or any such
    string at all when runs_strings says that something in the whole command (a shell,
    python, ssh, ...) may run one: `bash -c '...'`, or `echo '...' | bash`. A read-only
    command's arguments are followed only for command substitution. shlex has already
    removed the quotes, so single-quoted text is followed too, which can only add a
    prompt. The code given to `python -c` (python_code) has been judged as Python already.
    """
    read_only = is_read_only(command_words(strip_redirections(words)))
    for word in words:
        if not mentions_launcher(word) or word == python_code:
            continue
        if not any(char in EMBEDDED_COMMAND_CHARS for char in word):
            continue
        if "$(" in word or "`" in word or (runs_strings and not read_only):
            yield word


def what_it_launches(command, depth=0):
    """Name the suite launch this command performs, or None."""
    if depth > MAX_DEPTH:
        return "a command nested too deeply to check"
    # Join continued lines, as the shell does.
    command, what = handle_heredocs(command.replace("\\\n", ""))
    if what is not None:
        return what
    try:
        tokens = tokenize(command)
    except ValueError:
        # Unbalanced quotes - fall back to a substring check rather than
        # letting a malformed command slip past the guard.
        if "run_sys_tests" in command:
            return "run_sys_tests"
        if "create_test" in command and XML_CATEGORY_SHORTEST in command:
            return "create_test --xml-category"
        return None

    runs_strings = any(os.path.basename(token) in WRAPPERS for token in tokens)
    for words in simple_commands(tokens):
        python_code = None
        stripped = command_words(strip_redirections(words))
        code = python_code_argument(stripped)
        if code is not None:
            if python_may_launch(code):
                return PYTHON_LAUNCH
            # The code is still read as shell if a substitution in it may be one the shell
            # runs before Python starts (shlex has lost whether it was single-quoted), or if
            # the same text appears again in the command, where something else may run it.
            if "$(" not in code and "`" not in code and words.count(code) == 1:
                python_code = code
        for embedded in embedded_commands(words, runs_strings, python_code):
            what = what_it_launches(embedded, depth + 1)
            if what is not None:
                return what
        what = launch_in(strip_redirections(words))
        if what is not None:
            return what
    return None


def main():
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0

    command = (payload.get("tool_input") or {}).get("command")
    if not isinstance(command, str) or not command.strip():
        return 0

    try:
        what = what_it_launches(command)
    except Exception:
        # A hook that crashes lets the command run. Fail closed only where a launch is
        # possible, so that a bug hit by ordinary commands does not block every one of them.
        if not mentions_launcher(command):
            return 0
        what = "a command this hook could not check"
    if what is None:
        return 0

    # agent_id is present only inside a subagent; agent_type alone also appears when the
    # main session runs with --agent.
    if payload.get("agent_id"):
        decision, reason = "deny", SUBAGENT_REASON
    else:
        decision, reason = "ask", REASON

    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": decision,
                    "permissionDecisionReason": reason.format(what=what),
                }
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
