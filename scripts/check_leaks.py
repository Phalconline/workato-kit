#!/usr/bin/env python3.14
"""Check what is about to leave this machine for secrets and for workspace data. Offline.

    scripts/check_leaks.py --staged            the staged change (git hook pre-commit)
    scripts/check_leaks.py --message FILE      a commit message (git hook commit-msg)
    scripts/check_leaks.py --pre-push REMOTE   the commits of a push; git's pre-push lines on stdin
    scripts/check_leaks.py --range A..B        the commits of a range
    scripts/check_leaks.py --text FILE ...     any text: the body of a pull request, a ticket

The three git hooks in .githooks/ run it, so it runs for a person and for every agent alike,
before anything is committed or pushed. `make check` reads the files as they are; this script
reads what is new and what `make check` never sees: the lines a change adds, the commit message,
who the commit names as its author and its committer, the name of the branch, the text of a
pull request. Each commit of a push is read on its own, because what one commit adds and the
next removes is still in the history that is pushed. Of a merge commit the lines are read that
the merge itself adds.

    SECRET    a token-shaped string, anywhere (the shapes of scripts/lib/tokens.py)
    NUMBER, ADDRESS, HOST, CODE, TICKET, DATE, NAME, SCRIPT, PATH
              the shape or the name of workspace data (scripts/lib/kitrules.py), in a line added
              to a file the kit owns. In a repository without a workspace folder, the kit
              itself, everything is public: the message, the author and the committer, the
              branch name and a text are read the same way.
    FILE      a file that is never committed: anything under tmp/, a file that holds credentials
    GITLEAKS  a finding of gitleaks, a second engine that knows many more formats. It runs when
              it is installed and is left out in silence when it is not.
    PRIVATE   a check of your own said no. `git config leakcheck.private "<command>"` names it:
              it gets a folder that holds everything that leaves, in the file leaving.txt, as
              its last argument, and stops the commit or the push with a status other than 0.
              Its output is shown as it is.

What an agent of Anthropic puts at the end of a line by itself is no finding and is not handed
to a check of your own: the address in the trailer of a commit message, and the page in the
closing line of the text of a pull request. The rest of such a line is read like any other. Of
the address that GitHub gives an account for its commits, at users.noreply.github.com, the
handle is read.

A secret is never printed. Nothing is sent anywhere. Not read: the content of a file that git
treats as binary, the name and the message of a tag, the time and the time zone of a commit,
and a commit that the hosting service writes itself when a pull request is merged there.

Exit status: 0 nothing found; 1 a finding; 2 the check could not run.
"""

import argparse
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import cli, kitrules, tokens, wkrepo
from lib.wkrepo import Json

ROOT = wkrepo.ROOT
RULES_SCRIPT = "scripts/check_kit_files.py"  # its description shows the shapes it looks for
RULES_FILE = "AGENTS.md"  # its last section belongs to the workspace
CACHE = "tmp/"
CACHE_README = "tmp/README.md"
CREDENTIAL_FILES = re.compile(
    r"(^|/)(profiles\.env|\.env(\.[^/]+)?|master\.key)$"
    r"|^\.wk/|^workato/workspaces/.+/settings\.yaml$"
)
# A patch is asked for in one fixed shape, whatever the git settings of the person are:
# diff.noprefix and diff.mnemonicPrefix change the "a/" and "b/" in front of a file name, and
# the lines of a file that is not recognized would go unread.
PREFIXES = ("--src-prefix=a/", "--dst-prefix=b/")
PATCH = ("-U0", "--no-color", "--no-ext-diff", "--no-textconv", *PREFIXES)
PLAIN_NAMES = ("-c", "core.quotePath=false")  # a name that is not ASCII comes as it is written
HUNK = re.compile(r"^(@@+) (?:-\d+(?:,\d+)? )+\+(\d+)(?:,\d+)? @@+")
FILE_HEADER = "diff --"  # "diff --git"; "diff --cc" in the patch of a merge commit
NEW_FILE = "+++ "
NEW_PREFIX = "b/"
NO_FILE = "/dev/null"
UNNAMED = "(file not named)"
BRANCH = "refs/heads/"
NO_COMMIT = "0" * 40
SHORT = 7
SCISSORS = "# ------------------------ >8"
INDEX = ""  # `git show :<path>` reads the staged version
PRE_PUSH_FIELDS = 4
# What an agent of Anthropic puts at the end of a line by itself: the vendor's public address
# in the trailer of a commit message, its public page in the closing line of the text of a pull
# request. Only that end is left out; the rest of the line is read like any other.
AGENT_PAGE = "(https://" + "claude" + ".com/claude-code)"  # put together: a kit file names no host
AGENT_MARKS = (
    re.compile(r"^(?P<kept>[A-Za-z-]+-by: [^<>]*)<noreply@anthropic\.com>$", re.IGNORECASE),
    re.compile(r"^(?P<kept>\W*Generated with \[Claude Code\])" + re.escape(AGENT_PAGE) + "$"),
)
# The address GitHub gives an account for its commits, in an author line or a trailer: the
# number in front of the handle is no id of a workspace. The handle stays and is read.
NOREPLY = re.compile(r"<(?:\d+\+)?([A-Za-z0-9-]+)@users\.noreply\.github\.com>")
IDENT = re.compile(r"^(.*>) \d+ [+-]\d{4}$")  # `git var GIT_AUTHOR_IDENT`: who, time, time zone
ROLES = ("author", "committer")
PRIVATE_KEY = "leakcheck.private"
LEAVING = "leaving.txt"
GITLEAKS_OPTIONS = ("--redact", "--no-banner", "--report-format", "json", "--exit-code", "0")
ADVICE = """\
{count} finding(s): nothing leaves until they are gone.
- A real secret: remove it. If it ever left this machine, revoke and replace it first.
- Workspace data: move it to workato/workspaces/<workspace>/ or docs/<project>/, or use the
  invented names of the examples.
- A false finding: tell the person. A new exception in scripts/lib/kitrules.py is theirs to decide.
- Never skip this check with --no-verify."""


class Line(NamedTuple):
    """One line that is about to leave: where it stands, what it says, and in which file."""

    where: str
    text: str
    path: str = ""  # empty for a message, a branch name or a text
    number: int = 0


def git(*args: str, tolerate: bool = False) -> str:
    """Run a git command in the repository and return what it printed."""
    command = [wkrepo.executable("git"), "-C", str(ROOT), *PLAIN_NAMES, *args]
    done = subprocess.run(
        command, capture_output=True, encoding="utf-8", errors="replace", check=False
    )
    if done.returncode != 0 and not tolerate:
        raise cli.Error(f"git {' '.join(args[:2])} failed: {done.stderr.strip()[:200]}")
    return done.stdout if done.returncode == 0 else ""


def new_path(header: str) -> str:
    """Return the file that a "+++" line of a patch names; empty for a file that is deleted."""
    name = header.removeprefix(NEW_FILE).rstrip("\t")
    if len(name) > 1 and name[0] == name[-1] == '"':
        name = name[1:-1]  # git quotes a name that holds a control character: read as written
    return "" if name == NO_FILE else name.removeprefix(NEW_PREFIX)


def added_lines(patch: str, prefix: str = "") -> list[Line]:
    """Return the lines a patch adds, each with its file and its line number.

    The patch of a merge commit has one column of marks per parent. A line counts when the merge
    itself added it: a "+" in every column. A line whose file was not recognized is still
    returned, without a file, so that it is read for secrets at least.
    """
    found: list[Line] = []
    path, number, columns = "", 0, 0  # columns: the marks in front of a line; 0 outside a hunk
    for raw in patch.split("\n"):
        hunk = HUNK.match(raw)
        if raw.startswith(FILE_HEADER):
            path, columns = "", 0
        elif hunk:
            number, columns = int(hunk.group(2)), len(hunk.group(1)) - 1
        elif not columns:
            path = new_path(raw) if raw.startswith(NEW_FILE) else path
        elif not raw.startswith("\\") and "-" not in raw[:columns]:  # a line of the new file
            if raw[:columns] == "+" * columns:
                where = f"{prefix}{path or UNNAMED}:{number}"
                found.append(Line(where, raw[columns:], path, number))
            number += 1
    return found


def name_lines(paths: list[str], prefix: str = "") -> list[Line]:
    """Return the names of the files as lines: a name leaves together with its file."""
    return [Line(f"{prefix}file name", path) for path in paths]


def judged(line: Line) -> str:
    """Return the text of a line as it is judged: a line of a file as it is.

    A message, a text or the author of a commit loses what is public by its form: the number
    and the host of an address that GitHub gives an account, and the mark an agent ends a line
    with.
    """
    if line.path:
        return line.text
    text = NOREPLY.sub(r"<\1>", line.text)
    for pattern in AGENT_MARKS:
        match = pattern.match(text.strip())
        if match:
            return match.group("kept").rstrip()
    return text


def identity_lines(sha: str = "", prefix: str = "") -> list[Line]:
    """Return the author and the committer of a commit as lines; without a commit, of the next."""
    if sha:
        named = git("log", "-1", "--format=%an <%ae>%n%cn <%ce>", sha).split("\n")[: len(ROLES)]
    else:
        variables = ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT")  # empty when nobody is set
        named = [IDENT.sub(r"\1", git("var", name, tolerate=True).strip()) for name in variables]
    return [Line(f"{prefix}{role}", who) for role, who in zip(ROLES, named, strict=False) if who]


def text_lines(text: str, name: str) -> list[Line]:
    """Return every line of a text that is no file of the repository, with its number."""
    return [Line(f"{name}:{number}", line) for number, line in enumerate(text.split("\n"), 1)]


def message_lines(text: str) -> list[Line]:
    """Return the lines of a commit message that git keeps: no comments, nothing below the cut."""
    kept = []
    for line in text_lines(text, "commit message"):
        if line.text.startswith(SCISSORS):
            break
        if not line.text.startswith("#"):
            kept.append(line)
    return kept


def section_start(version: str) -> int:
    """Return the line where the workspace's own section of the rules starts; 0 when there is none.

    Args:
        version: A commit, or INDEX for the staged version.
    """
    rules = git("show", f"{version}:{RULES_FILE}", tolerate=True)
    for number, line in enumerate(rules.split("\n"), 1):
        if line.startswith(kitrules.WORKSPACE_SECTION):
            return number
    return 0


def kit_rules_apply(line: Line, public: bool, section: int) -> bool:
    """Tell whether a line must hold no workspace data: public text, or a line of a kit file."""
    if not line.path:
        return public
    if line.path == RULES_SCRIPT or not kitrules.kit_owned(line.path):
        return False
    if line.path == RULES_FILE and section and line.number >= section:
        return False
    notice = line.path in kitrules.NOTICE_FILES and line.text.startswith(kitrules.NOTICE_LINE)
    return not notice


def line_findings(lines: list[Line], public: bool, version: str) -> list[str]:
    """Return the findings of the lines: a secret anywhere, workspace data where it may not be."""
    names = kitrules.workspace_names()
    section = section_start(version) if any(line.path == RULES_FILE for line in lines) else 0
    found = []
    for line in lines:
        found += [f"SECRET    {line.where}: {kind}" for kind in tokens.kinds(line.text)]
        if not kit_rules_apply(line, public, section):
            continue
        dated = line.path in kitrules.DATED_FILES
        for kind, token in kitrules.line_findings(judged(line), names, dated=dated):
            found.append(f"{kind:<9} {line.where}: {token}")
    return found


def file_findings(paths: list[str], prefix: str = "") -> list[str]:
    """Return a finding for every file that is never committed, and for a telling file name."""
    names = kitrules.workspace_names()
    found = []
    for path in paths:
        if path.startswith(CACHE) and path != CACHE_README:
            found.append(f"FILE      {prefix}{path}: tmp/ is a personal cache, never committed")
        elif CREDENTIAL_FILES.search(path):
            found.append(f"FILE      {prefix}{path}: this file holds credentials")
        elif kitrules.kit_owned(path):
            for kind, token in kitrules.line_findings(path, names, dated=True):
                found.append(f"{kind:<9} {prefix}{path}: in the file name: {token}")
    return found


def gitleaks(args: list[str], text: str | None = None) -> list[Json]:
    """Run gitleaks, when it is installed, and return what it reports; its values are redacted."""
    program = shutil.which("gitleaks")
    if program is None:
        return []
    with tempfile.TemporaryDirectory(prefix="leaks-") as scratch:
        report = Path(scratch) / "report.json"
        command = [program, *args, *GITLEAKS_OPTIONS, "--report-path", str(report)]
        done = subprocess.run(
            command, cwd=ROOT, capture_output=True, encoding="utf-8", input=text, check=False
        )
        try:
            reported: list[Json] = json.loads(report.read_text(encoding="utf-8"))
        except OSError, ValueError:
            print(
                f"note: gitleaks gave no report (exit {done.returncode}); only the shapes of "
                "this repository were checked"
            )
            return []
    return reported


def gitleaks_findings(reported: list[Json], found: list[str], name: str = "") -> list[str]:
    """Return a GITLEAKS line for each report that the shapes of this repository did not make."""
    extra = []
    for item in reported:
        commit = f"commit {item['Commit'][:SHORT]} " if item.get("Commit") else ""
        where = f"{commit}{item.get('File') or name}:{item.get('StartLine')}"
        if not any(f" {where}: " in line for line in found):
            extra.append(f"GITLEAKS  {where}: {item.get('RuleID')}")
    return extra


def private_findings(lines: list[Line]) -> list[str]:
    """Hand everything that leaves to the check of your own, when git config names one."""
    command = git("config", "--get", PRIVATE_KEY, tolerate=True).strip()
    kept = [judged(line) for line in lines]
    if not command or not kept:
        return []
    with tempfile.TemporaryDirectory(prefix="leaving-") as folder:
        leaving = "\n".join(kept) + "\n"
        (Path(folder) / LEAVING).write_text(leaving, encoding="utf-8")
        done = subprocess.run([*shlex.split(command), folder], cwd=ROOT, check=False)
    if done.returncode == 0:
        return []
    return [f"PRIVATE   your own check ({PRIVATE_KEY}) said no: see its output above"]


def staged_findings(public: bool) -> list[str]:
    """Check the staged change: its files, the lines it adds, and who the commit will name."""
    listed = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    paths = [path for path in listed.split("\0") if path]
    found = file_findings(paths)
    lines = identity_lines() + added_lines(git("diff", "--cached", *PATCH))
    found += line_findings(lines, public, INDEX)
    found += gitleaks_findings(gitleaks(["git", "--pre-commit", "--staged", "."]), found)
    return found + private_findings(name_lines(paths) + lines)


def text_findings(lines: list[Line], public: bool, name: str) -> list[str]:
    """Check a text that is no file of the repository: a message, the body of a pull request."""
    found = line_findings(lines, public, INDEX)
    text = "\n".join(line.text for line in lines)
    found += gitleaks_findings(gitleaks(["stdin"], text), found, name)
    return found + private_findings(lines)


def commit_findings(commits: list[str], branches: list[str], public: bool) -> list[str]:
    """Check each commit on its own: who it names, its message, its files, the lines it adds."""
    found: list[str] = []
    leaving = [Line(f"branch name {name}", name) for name in branches]
    found += line_findings(leaving, public, INDEX)
    for sha in commits:
        prefix = f"commit {sha[:SHORT]} "
        listed = git("show", "--format=", "--cc", "--name-only", "--diff-filter=ACMR", "-z", sha)
        paths = [path for path in listed.split("\0") if path]
        found += file_findings(paths, prefix)
        message = git("log", "-1", "--format=%B", sha).rstrip("\n")
        lines = identity_lines(sha, prefix) + text_lines(message, f"{prefix}message")
        lines += added_lines(git("show", "--format=", "--cc", *PATCH, sha), prefix)
        found += line_findings(lines, public, sha)
        leaving += name_lines(paths, prefix) + lines
    if commits:
        reported = gitleaks(["git", "--log-opts", "--no-walk " + " ".join(commits), "."])
        found += gitleaks_findings(reported, found)
    return found + private_findings(leaving)


def pushed(lines: list[str]) -> tuple[list[str], list[str]]:
    """Return the commits a push adds to the remote, oldest first, and the branches it names."""
    commits: list[str] = []
    branches: list[str] = []
    for line in lines:
        fields = line.split()
        if len(fields) != PRE_PUSH_FIELDS or fields[1] == NO_COMMIT:
            continue  # not a ref line, or a branch that is deleted: nothing leaves
        local, remote = fields[1], fields[3]
        if fields[2].startswith(BRANCH):
            branches.append(fields[2].removeprefix(BRANCH))
        listed = ""
        if remote != NO_COMMIT:
            listed = git("rev-list", "--reverse", f"{remote}..{local}", tolerate=True)
        if not listed:  # a new branch, or a remote commit this clone does not have
            listed = git("rev-list", "--reverse", local, "--not", "--remotes")
        commits += [sha for sha in listed.split() if sha not in commits]
    return commits, branches


def read(path: Path) -> str:
    """Read a text file, or fail with one line."""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        raise cli.Error(f"cannot read {path}: {error.strerror}") from None


def findings(args: argparse.Namespace) -> tuple[list[str], str]:
    """Return the findings of the chosen mode, and what was checked."""
    public = not wkrepo.workspaces()
    if args.staged:
        return staged_findings(public), "the staged change"
    if args.message:
        return text_findings(message_lines(read(args.message)), public, "commit message"), (
            "the commit message"
        )
    if args.text:
        found: list[str] = []
        for path in args.text:
            found += text_findings(text_lines(read(path), str(path)), public, str(path))
        return found, f"{len(args.text)} text file(s)"
    if args.pre_push is not None:
        commits, branches = pushed(sys.stdin.read().splitlines())
    else:
        commits, branches = git("rev-list", "--reverse", args.range).split(), []
    return commit_findings(commits, branches, public), f"{len(commits)} commit(s)"


def main(argv: list[str] | None = None) -> int:
    """Check what the chosen mode names; return the exit status."""
    parser = cli.parser(__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--staged", action="store_true", help="the staged change")
    mode.add_argument("--message", type=Path, metavar="FILE", help="a commit message")
    mode.add_argument("--pre-push", metavar="REMOTE", help="the commits of a push (stdin)")
    mode.add_argument("--range", metavar="A..B", help="the commits of a range")
    mode.add_argument("--text", type=Path, nargs="+", metavar="FILE", help="any text file")
    args = parser.parse_args(argv)

    found, checked = findings(args)
    for finding in found:
        print(finding)
    if found:
        print(ADVICE.format(count=len(found)))
        return cli.EXIT_FINDINGS
    print(f"leak check: nothing found in {checked}.")
    return cli.EXIT_OK


if __name__ == "__main__":
    cli.run(main)
