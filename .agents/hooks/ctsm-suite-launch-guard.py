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

# What lets Python code run a command: modules, os functions, and builtins that run
# code given as a string.
PYTHON_RUNNER_MODULES = {
    "subprocess",
    "pty",
    "pexpect",
    "sh",
    "plumbum",
    "multiprocessing",
    "asyncio",
    "ctypes",
    "importlib",
    "runpy",
    "commands",
    "popen2",
    "fabric",
    "invoke",
    "paramiko",
}
PYTHON_RUNNER_OS_FUNCTION = re.compile(r"^(?:system|popen[0-9]*|exec[lv]p?e?|spawn[lv]p?e?|posix_spawnp?|fork(?:pty)?)$")
PYTHON_RUNNER_BUILTINS = {"eval", "exec", "compile", "__import__"}

# Words that can come before the command itself.
SHELL_KEYWORDS = {"if", "then", "else", "elif", "while", "until", "do", "!", "time"}

# Characters of shell operators. The tokenizer returns a run of them as one token, and
# returns a newline as an operator too, since it separates commands.
OPERATOR_CHARS = ";&|()<>`\n"

# Operator tokens that redirect, and so take the next word as their target.
REDIRECTION = re.compile(r"^(?:[<>]+[&|]?|&>>?)$")
TRAILING_REDIRECTION = re.compile(r"(?:[<>]+[&|]?|&>>?)$")

# A heredoc whose delimiter is quoted (<<'EOF') passes its body on as literal text.
QUOTED_HEREDOC = re.compile(
    r"^(?P<line>[^\n]*?<<-?[ \t]*(?P<quote>['\"])(?P<delimiter>\w+)(?P=quote)(?P<rest>[^\n]*))\n"
    r"(?P<body>.*?)^[ \t]*(?P=delimiter)[ \t]*$",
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
    "file, use the Edit or Write tool, or `cat > file <<'EOF'` (whose body this hook does "
    "not read). Read such files with the Read tool or with cat, grep, head, or tail. Do "
    "not put the launcher's name in any other Bash command, including python or sed edits."
)


def python_may_launch(code):
    """Whether Python code may launch a suite: True, False, or None if it does not parse.

    Python is not shell, so a launcher named in a string literal - text being written to a
    file, say - launches nothing. The code may launch one only if it mentions a launcher
    and can run a command at all: it imports a module that runs commands, calls an os
    function that does, or runs code given as a string.
    """
    if not mentions_launcher(code):
        return False
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError):
        return None
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(alias.name.split(".")[0] in PYTHON_RUNNER_MODULES for alias in node.names):
                return True
        elif isinstance(node, ast.ImportFrom):
            module = (node.module or "").split(".")[0]
            if module in PYTHON_RUNNER_MODULES:
                return True
            if module == "os" and any(PYTHON_RUNNER_OS_FUNCTION.match(alias.name) for alias in node.names):
                return True
        elif isinstance(node, ast.Attribute):
            if PYTHON_RUNNER_OS_FUNCTION.match(node.attr):
                return True
        elif isinstance(node, ast.Name):
            if node.id in PYTHON_RUNNER_BUILTINS:
                return True
    return False


def runs_as_python(words):
    """True if a command made of these words runs Python code given to it, not shell."""
    names = [os.path.basename(word) for word in words]
    return any(PYTHON.match(name) for name in names) and not any(name in SHELLS for name in names)


def handle_literal_heredocs(command):
    """Remove the bodies of quoted heredocs that need no reading as shell commands.

    Return the command without them, and whether a Python body among them may launch a
    suite.

    A body that goes to a command that does not run it is text - a commit message written
    as "$(cat <<'EOF' ... EOF)", or a file written with cat - and reading it as commands
    would ask about every line of it that starts with a launcher, or about any mention of
    one if it holds an odd apostrophe. A body given to Python is judged as Python by
    python_may_launch and then removed, unless it does not parse, in which case it is read
    as shell as before. A body given to another wrapper (a shell, ssh, ...) is kept, as is
    one whose command is piped on.
    """
    python_launch = False

    def replace(match):
        nonlocal python_launch
        if "|" in match.group("rest"):
            return match.group(0)
        before = match.group("line").split("<<")[0]
        # Only the command the heredoc goes to, not those before it on the line.
        segment = re.split(r"&&|\|\||[;&|(`]", before)[-1]
        words = [word for word in re.split(r"[\s$\"']+", segment) if word]
        if runs_as_python(words):
            verdict = python_may_launch(match.group("body"))
            if verdict is None:
                return match.group(0)
            python_launch = python_launch or verdict
            return match.group("line")
        if any(os.path.basename(word) in WRAPPERS for word in words):
            return match.group(0)
        return match.group("line")

    return QUOTED_HEREDOC.sub(replace, command), python_launch


def python_code_argument(words):
    """Return the index of the code given to `python -c` in these command words, or None."""
    for index, word in enumerate(words[:-1]):
        if PYTHON.match(os.path.basename(word)):
            for option_index in range(index + 1, len(words) - 1):
                if words[option_index] == "-c":
                    return option_index + 1
                if not words[option_index].startswith("-"):
                    return None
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
    command, python_launch = handle_literal_heredocs(command.replace("\\\n", ""))
    if python_launch:
        return "Python code that can run commands and names a launcher"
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
        code_index = python_code_argument(stripped)
        if code_index is not None:
            verdict = python_may_launch(stripped[code_index])
            if verdict:
                return "Python code that can run commands and names a launcher"
            if verdict is False:
                python_code = stripped[code_index]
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

    what = what_it_launches(command)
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
