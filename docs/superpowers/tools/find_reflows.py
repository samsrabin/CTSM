#!/usr/bin/env python3
"""Report reflowed lines in a git change.

A reflow is an old line break that is gone from the new text although
the words on both sides of it are unchanged and still adjacent, and the
old line it starts survives word for word. Requiring that whole line to
survive keeps a rewritten sentence, which may keep a few of its old
words side by side, from being reported. Adding a break is not reported,
and neither is a reflow in which every line was also edited. Leading
indentation and comment markers (#, !, //) are ignored, so moved comment
prefixes do not count as words.

Usage: find_reflows.py [REV_OLD [REV_NEW]] [-- PATH...]
  With no revisions: compares HEAD with the working tree (staged and
  unstaged). With one revision REV: compares REV~1 with REV.
Submodule pointers are skipped; run the tool inside a submodule to
check its files.
Exits 1 if anything is reported.
"""
import difflib
import os
import re
import subprocess
import sys

PREFIX = re.compile(r"^\s*(?:#+|!+|//+)?\s*")


def git(*args):
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE, universal_newlines=True).stdout


def tokens(text):
    """Words, each with its 1-based line number and whether a line break precedes it."""
    out = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        body = PREFIX.sub("", line, count=1)
        for k, word in enumerate(body.split()):
            out.append((word, lineno, k == 0))
    return out


def reflows(old_text, new_text):
    """(old line, new line) for each removed break."""
    old, new = tokens(old_text), tokens(new_text)
    matcher = difflib.SequenceMatcher(None, [w for w, _, _ in old], [w for w, _, _ in new], autojunk=False)
    # Map each old word to its matching new word, if any.
    to_new = {}
    for i1, j1, size in matcher.get_matching_blocks():
        for k in range(size):
            to_new[i1 + k] = j1 + k
    # Old lines whose words all survive, in order and contiguously.
    by_line = {}
    for i, (_, lineno, _) in enumerate(old):
        by_line.setdefault(lineno, []).append(i)
    intact = set()
    for lineno, idx in by_line.items():
        if all(i in to_new for i in idx) and all(to_new[b] == to_new[a] + 1 for a, b in zip(idx, idx[1:])):
            intact.add(lineno)
    # A break is reflowed if the words on both sides of it survive, are
    # still adjacent, the line it starts is intact, and the break is gone.
    found = []
    for i in range(1, len(old)):
        _, old_line, old_break = old[i]
        if not old_break or old_line not in intact:
            continue
        if i in to_new and (i - 1) in to_new and to_new[i] == to_new[i - 1] + 1:
            _, new_line, new_break = new[to_new[i]]
            if not new_break:
                found.append((old_line, new_line))
    return found


def main(argv):
    paths = []
    if "--" in argv:
        cut = argv.index("--")
        argv, paths = argv[:cut], argv[cut + 1 :]
    if not argv:
        old_rev, new_rev = "HEAD", None
    elif len(argv) == 1:
        old_rev, new_rev = argv[0] + "~1", argv[0]
    else:
        old_rev, new_rev = argv[0], argv[1]
    top = git("rev-parse", "--show-toplevel").strip()
    diff_args = ["diff", "--name-only", "--diff-filter=M", "--ignore-submodules", old_rev] + ([new_rev] if new_rev else []) + ["--", *paths]
    status = 0
    for path in git(*diff_args).split():
        old_text = git("show", old_rev + ":" + path)
        if new_rev:
            new_text = git("show", new_rev + ":" + path)
        else:
            with open(os.path.join(top, path), encoding="utf-8") as f:
                new_text = f.read()
        for old_line, new_line in reflows(old_text, new_text):
            print("%s: break before old line %d removed (new line %d)" % (path, old_line, new_line))
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
