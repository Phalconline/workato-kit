#!/usr/bin/env python3.14
"""Say when the main checkout of this repository is behind `origin/main`. Offline; no Workato.

    scripts/check_checkout.py           exit 1 when the main checkout is behind
    scripts/check_checkout.py --hook    the same text for a session-start hook; always exit 0

A session that the Claude desktop app runs in a worktree reads the skills, the subagents,
`.claude/settings.json` with its hooks, and `.mcp.json` from the main checkout: the folder that
holds `.git/`. Only `CLAUDE.md`, and `AGENTS.md` through it, come from the worktree (Claude Code
docs, "Run parallel sessions with worktrees": https://code.claude.com/docs/en/worktrees). Nothing
moves the main checkout after a merge, so one that stays on an old commit gives every such
session old skills and none of the new ones, and shows a person old files.

This script compares the main checkout with `origin/main` as git last fetched it. It fetches
nothing and changes nothing; it can be run from the main checkout or from any worktree.

Exit status: 0 up to date, nothing to compare, or --hook; 1 the main checkout is behind;
2 git could not be read.
"""

import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import cli, wkrepo

ROOT = wkrepo.ROOT
MAIN = "origin/main"
HARNESS_PATHS = (".claude", ".mcp.json")  # what a desktop session loads from the main checkout
GIT_DIR = ".git"


def git(folder: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """Run one read-only git command in a folder."""
    command = [wkrepo.executable("git"), "-C", str(folder), *args]
    return subprocess.run(command, capture_output=True, text=True, check=False)


def main_checkout() -> Path | None:
    """Return the folder that holds `.git/`, from wherever this runs; None in a bare repository."""
    done = git(ROOT, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if done.returncode != 0:
        raise cli.Error(f"git could not read the repository at {ROOT}")
    common = Path(done.stdout.strip())
    return common.parent if common.name == GIT_DIR else None


def findings(folder: Path) -> list[str]:
    """Return what to say about a main checkout that is behind `origin/main`; nothing if not."""
    behind = git(folder, "rev-list", "--count", f"HEAD..{MAIN}")
    count = behind.stdout.strip()
    if behind.returncode != 0 or count == "0":
        return []  # no origin/main to compare with (a fresh CI clone), or up to date
    head = git(folder, "log", "-1", "--format=%h of %cs", "HEAD").stdout.strip()
    branch = git(folder, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    lines = [
        f"The main checkout {folder} is on {branch} at {head}, {count} commit(s) behind {MAIN}."
    ]
    if git(folder, "diff", "--quiet", "HEAD", MAIN, "--", *HARNESS_PATHS).returncode == 1:
        lines.append(
            "Its skills, subagents, settings or MCP servers differ from main, and the Claude "
            "desktop app reads them from that folder, not from the worktree of a session."
        )
    clean = not git(folder, "status", "--porcelain", "--untracked-files=no").stdout.strip()
    if branch == "main" and clean:
        lines.append(
            f"Bring it up to date: git -C {shlex.quote(str(folder))} merge --ff-only {MAIN}"
        )
    else:
        lines.append("It is not a clean checkout of main: tell the person, do not move it.")
    return lines


def main(argv: list[str] | None = None) -> int:
    """Report a main checkout that is behind; return the exit status."""
    parser = cli.parser(__doc__)
    parser.add_argument(
        "--hook", action="store_true", help="for a session-start hook: always exit 0"
    )
    args = parser.parse_args(argv)
    try:
        folder = main_checkout()
        lines = findings(folder) if folder else []
    except cli.Error:
        if args.hook:  # a hook never fails a session over a check it could not make
            return cli.EXIT_OK
        raise
    for line in lines:
        print(line)
    if args.hook:
        return cli.EXIT_OK
    if lines:
        return cli.EXIT_FINDINGS
    print(f"The main checkout is up to date with {MAIN}.")
    return cli.EXIT_OK


if __name__ == "__main__":
    cli.run(main)
