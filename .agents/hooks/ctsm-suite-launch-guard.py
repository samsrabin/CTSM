#!/usr/bin/env python3
"""PreToolUse guard: ask before a Bash command launches a CTSM system test suite.

A suite may submit hundreds of jobs to a shared queue, billed to the allocation
of whoever launched it, and run for hours on a schedule that person owns. That
decision belongs to a human, so this hook turns a suite launch into a permission
prompt rather than letting it through on an allow rule.

Reads the PreToolUse payload on stdin; prints an "ask" decision when the command
launches a suite, and nothing otherwise (which leaves normal permission handling
in place). See .claude/skills/ctsm-system-tests/SKILL.md.
"""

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


def drop_literal_heredocs(command):
    """Remove the bodies of quoted heredocs that go to a command that does not run them.

    Such a body is text - a commit message written as "$(cat <<'EOF' ... EOF)", or a file
    written with cat - and reading it as commands would ask about every line of it that
    starts with a launcher, or about any mention of one if it holds an odd apostrophe.
    A body given to a wrapper (a shell, python, ssh, ...) is kept, as is one whose command
    is piped on.
    """

    def replace(match):
        before = match.group("line").split("<<")[0]
        words = re.split(r"[\s;&|()`$\"']+", before)
        if "|" in match.group("rest") or any(os.path.basename(word) in WRAPPERS for word in words):
            return match.group(0)
        return match.group("line")

    return QUOTED_HEREDOC.sub(replace, command)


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


def embedded_commands(words, runs_strings):
    """Yield the words of one simple command that may hold a launch of their own.

    That is a word with shell syntax in it that mentions a launcher, and is either a
    quoted "$(...)" or backticks, which the shell runs wherever they are, or any such
    string at all when runs_strings says that something in the whole command (a shell,
    python, ssh, ...) may run one: `bash -c '...'`, or `echo '...' | bash`. A read-only
    command's arguments are followed only for command substitution. shlex has already
    removed the quotes, so single-quoted text is followed too, which can only add a
    prompt.
    """
    read_only = is_read_only(command_words(strip_redirections(words)))
    for word in words:
        if not mentions_launcher(word):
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
    command = drop_literal_heredocs(command.replace("\\\n", ""))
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
        for embedded in embedded_commands(words, runs_strings):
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

    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "ask",
                    "permissionDecisionReason": REASON.format(what=what),
                }
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
