#!/usr/bin/env python3.14
"""Check that the files the kit owns hold nothing of a workspace.

    scripts/check_kit_files.py

The kit is public; a repository built from it is private. The ids, addresses, hosts and names of
a workspace belong in workato/workspaces/<workspace>/ and in docs/<project>/. They must never
enter a file the kit owns (scripts, tests, skills, rules, setup docs), because such a file can
travel back to the kit with a contribution. This check runs in the kit and in every repository
built from it.

A finding in a kit-owned file is:
- NUMBER: a number of five or more digits, the shape of a Workato id;
- ADDRESS: an e-mail address outside the example domains;
- HOST: a web address whose host is not on the list of public hosts in this script, or the
  address of a webhook or of an API endpoint at Workato;
- CODE: a bracket code such as [XY] other than the ones the examples use;
- TICKET: the key of a ticket, such as XY-12, other than the ones the examples use;
- DATE: a date before 2030 (examples use 2030; CHANGELOG.md is exempt);
- SCRIPT: text in a non-Latin script;
- PATH: the home directory of a person;
- NAME: a name the registry of this repository holds: a wk profile, the name of a Workato
  workspace, a company domain, and a project name or a maintainer of two or more words;
- LINK: a symbolic link, which can make a tracked file out of any file.

A shape cannot catch every name: a one-word project name, a connection or a recipe name passes.
Read a change to a kit-owned file before you send it anywhere.

Not checked, because a workspace owns them: workato/workspaces/<workspace>/, docs/<project>/,
docs/recipe-index.md, docs/conventions/decisions.md, docs/knowledge/workspace/, the last section
of AGENTS.md ("Rules of this workspace"), the workspace's own scripts, tests, skills and CI
workflows (scripts/ws_*.py, scripts/lib/ws_*.py, tests/test_ws_*.py, .agents/skills/ws-*/,
.github/workflows/ws-*), and the generated harness files. The two vendor skills are checked by
their publisher, not here. The copyright line of LICENSE is not checked either: it names the
copyright holder of the kit.

A real exception is added to the lists in this script, in a commit that says why.

Exit status: 0 nothing found; 1 at least one finding.
"""

import re
import sys
from collections.abc import Iterator
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import cli, kitrules, wkrepo

ROOT = wkrepo.ROOT
kit_owned = kitrules.kit_owned
line_findings = kitrules.line_findings
workspace_names = kitrules.workspace_names
WORKSPACE_SECTION = kitrules.WORKSPACE_SECTION
DATED_FILES = kitrules.DATED_FILES
NOTICE_FILES = kitrules.NOTICE_FILES
NOTICE_LINE = kitrules.NOTICE_LINE


def candidate_files() -> list[str]:
    """Return every file git tracks or would track, relative to the repository root."""
    return wkrepo.tracked_files()


def file_findings(relative: str, names: list[re.Pattern[str]] | None = None) -> Iterator[str]:
    """Yield one report line per finding in a kit-owned file; a binary file yields nothing."""
    for kind, token in line_findings(relative, names, dated=True):
        yield f"{relative}: {kind} in the file name: {token}"
    if (ROOT / relative).is_symlink():
        yield f"{relative}: LINK a symbolic link"
        return
    try:
        text = (ROOT / relative).read_text(encoding="utf-8")
    except UnicodeDecodeError, OSError:
        return
    if relative == "AGENTS.md":
        text = text.split(WORKSPACE_SECTION, 1)[0]
    for number, line in enumerate(text.split("\n"), 1):
        if relative in NOTICE_FILES and line.startswith(NOTICE_LINE):
            continue
        for kind, token in line_findings(line, names, dated=relative in DATED_FILES):
            yield f"{relative}:{number}: {kind} {token}"


def main(argv: list[str] | None = None) -> int:
    """Check every kit-owned file; return the exit status."""
    cli.parser(__doc__).parse_args(argv)
    this_script = Path(__file__).resolve()
    owned = [
        relative
        for relative in candidate_files()
        if kit_owned(relative) and (ROOT / relative).resolve() != this_script
    ]
    found = 0
    names = workspace_names()
    for relative in owned:
        for line in file_findings(relative, names):
            print(line)
            found += 1
    print(f"checked {len(owned)} kit-owned files, {found} finding(s)")
    if found:
        print("Move workspace data to workato/workspaces/<workspace>/ or docs/<project>/.")
    return cli.EXIT_FINDINGS if found else cli.EXIT_OK


if __name__ == "__main__":
    cli.run(main)
