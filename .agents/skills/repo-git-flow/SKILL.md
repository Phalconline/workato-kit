---
name: repo-git-flow
description: Commit, push, open, update and merge a pull request in this repository. Use when asked to commit, push a branch, open a pull request, bring main into a branch, resolve merge conflicts, squash and merge, or delete a branch. Covers what a request covers, what goes into one commit, the checks before it, how to resolve conflicts in the files that several people or sessions change, and when a merge may be done.
---

# Commit, pull request, merge

Commit and push when a person asks. Merge when a person asks for that merge. How the team
protects `main`, names its branches and reviews a change is its own choice: read the notes file
(below) and the last section of `AGENTS.md`. Where neither says anything, work on a branch and
open a pull request; the kit's CI runs `make check` on every pull request and on `main`
(`.github/workflows/check.yml`).

Merging an update of the kit is another procedure: `docs/setup/updating.md`.

## Three different pushes

"Push" means three things in this repository: a `git push`, a recipe saved in Workato Dev, and a
deployment to Prod. Say which one happened, every time: "pushed the branch", "saved the recipe in
Dev", "deployed to Prod". When a request says only "push" and more than one could be meant, ask.

## What a request covers

- "Commit": a commit and nothing else. "Commit and open a pull request": push the branch and
  open it. "Squash and merge", "delete the branch": do exactly that, yourself. A sentence such
  as "create the pull request, squash and merge, delete the branch" asks for all three; it is
  not a report that they are done.
- If the git host refuses (no sign-in, a missing grant for the organization), say so at once
  with the one step the person has to take. Do not hand the whole job back.
- Never merge a pull request nobody asked you to merge, and never force-push a branch that is
  not yours.

## Branch

- One topic per branch, cut from `main`.
- Uncommitted work of another person or session in the same folder is not yours: leave it out
  of the commit and say that it is there.

## Before the commit

- The files of one task go together: the docs, the doc-sync stamps and, after anything changed
  in Prod, the refreshed Prod copy (rule **Keep the Prod copy true** of `AGENTS.md`).
- A project that the task created in Dev, or deployed for the first time, is in the registry: a
  person ran `scripts/init_workspace.py` again (`docs/setup/maintaining.md`). A run of
  `scripts/sync_recipes.py` over a whole environment names a project the registry does not list.
- Run what matches the files you changed (`AGENTS.md`, "Before you finish"). A fresh clone or
  worktree has no `.venv/`: run `make dev` once, or say that only CI ran Ruff and mypy.
- Read the change first:

  ```bash
  git status
  ```

  ```bash
  git diff --stat
  ```

  Nothing from `tmp/`, no secret, no table data, no personal data (rules **No secrets and no
  table data in the repository** and **Real people stay out**), and nothing of the workspace in
  a file the kit owns (rule **Kit files hold no workspace data**).
- The git hooks read the commit, its message and the push for leaks (rule **The leak check
  stays on**). A hook that refuses is not skipped with `--no-verify`: fix the text or tell the
  person. Before a push to a public repository, load `leak-review`.

## Commit and pull request text

- The subject says what is true now, the recipe or the area first: "New order: the invoice is
  created before the notice is posted".
- The body of the pull request: what changed in Workato (Dev or Prod, each deployment), what
  changed in the repository, and what is still open.
- No hook reads the title and the body of a pull request. Write them to a file under `tmp/`,
  run `scripts/check_leaks.py --text <file>`, and open the pull request from that file.
- Give the person the link to the pull request.

## Bringing `main` in

Several people or sessions change the same few files, so a branch that lived for some hours can
conflict. Fetch, then merge `origin/main` into the branch. Rebase only when a person asks for
it: a rebased branch that was already pushed needs `git push --force-with-lease`
(`git push --help`).

If the fetch fails, `origin/main` is as old as the last fetch that worked, and so is everything
compared with it or cut from it. Say so at once, with the one step the person has to take (a key
that is not loaded, a sign-in that ran out), and do not go on as if `origin/main` were current.

| File | How to resolve |
|---|---|
| `workato/workspaces/<workspace>/inventory/doc-sync.json` | one line per asset: keep the side with the later stamp; write no new stamp for something you did not compare |
| `workato/workspaces/<workspace>/projects/` | never merge by hand: take the side of `main`, then run `scripts/sync_recipes.py prod` |
| `docs/recipe-index.md`, `inventory/recipes-index.json` | take the side of `main`, then rebuild them with `scripts/build_index.py` (`recipe-docs`) |
| a generated harness file (`.agents/generated-files.json` lists them) | take the side of `main`, then a person runs `scripts/sync_harness.py`, or approves the run |
| a changelog or another list both sides added to | keep the entries of both sides, in order of time; then read your own entry again, because the other side can have made a sentence of it untrue |
| a doc both sides edited | merge by meaning; when the two disagree about a recipe, read the live recipe |
| a file the kit owns | `docs/setup/updating.md`, "Resolve a conflict" |

Then run the checks again, and:

```bash
scripts/sync_recipes.py prod --check
```

## Merge

Only when asked. With the GitHub CLI, one command merges, squashes and deletes the branch
(`gh pr merge --help`):

```bash
gh pr merge <number> --squash --delete-branch
```

Then fetch, and say which commit `main` is on now. When a check still runs or a review is open,
say so and ask; do not force the merge and do not wait in silence.

Then bring the main checkout to that commit. The main checkout is the folder that holds `.git/`;
a session in a worktree works somewhere else. A person reads the files there, and the Claude
desktop app loads the skills, the subagents, the settings with the guard hook and the MCP
servers from it for every session it runs in a worktree (`CLAUDE.md`). Nothing else moves it:

```bash
scripts/check_checkout.py
```

It says whether the main checkout is behind `origin/main` and prints the command that updates
it. Run that command when the main checkout is a clean checkout of `main`; otherwise say what
state it is in and leave it.

## This workspace

If `workato/workspaces/<workspace>/notes/repo-git-flow.md` exists, read it before you act: it
holds what this workspace adds to this procedure, such as its branch names, who reviews, and
whether `main` takes a direct push.
