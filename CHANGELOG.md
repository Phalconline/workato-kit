# Changelog

What changed in the kit, newest first. A workspace repository reads this file after it merges a
kit update ([docs/setup/updating.md](docs/setup/updating.md)).

A release has a version number and a git tag, `v` and the number. A change that no release holds
yet stands above the newest release, under "Unreleased".

Each entry lists what changed. When a merge needs a manual step in a workspace repository (a new
registry key, a renamed file, a changed command), the entry has a section "What a workspace
repository must do" with the exact steps. An entry without that section needs only the usual
steps after every merge:

```bash
scripts/sync_harness.py
```

```bash
make check
```

## 0.1.1

### 2026-12-30: a wider guard, a way back, test cases and behavior tests

- **The guard blocks more.** `scripts/guard_wk.py` now also stops `wk workspace properties list`,
  the `wk` commands that make a new key or token, `wk mcp connect --auth token`, and an update or a
  deletion of a recipe with the Prod profile, through `wk` or `scripts/wk_api.py`. It checks a shell
  tool named `Shell` like one named `Bash`. A recipe that has to go from Prod is deleted by a person
  in the Workato UI.
- **A way back.** `workato-recipe-edit` has "Undo a push" and `workato-prod-deploy` has "Undo a
  deployment".
- **Test cases in a review.** `recipe-review` lists the Workato test cases of a recipe and offers
  to run them; a run still needs a person's word. It also looks for calls made once per item
  where the connector has a batch action.
- **Action names in the lint, optional.** With rules files in
  `workato/workspaces/<workspace>/lint-rules/`, `scripts/lint_recipes.py` warns about an action name
  the connector does not have (`docs/setup/workato.md`, "Check connector action names").
- **Behavior tests.** `scripts/run_evals.py` asks an agent the questions of
  `.agents/evals/cases.json` and grades the answers. Each run calls a model on your account; nothing
  starts it on its own.
- **Limits for skills.** `scripts/sync_harness.py` refuses a skill whose name or description breaks
  the Agent Skills specification.
- **Update requests.** `.github/dependabot.yml` asks for a monthly pull request for the pinned
  actions, Ruff and mypy.

#### What a workspace repository must do

- If you allowed one of the newly blocked commands for an agent, a person runs it from now on.
- If `scripts/sync_harness.py` refuses a skill of your own (`ws-<name>`), shorten its name or its
  description as the message says.
- Dependabot works in your repository too. Close its pull requests for these files: the updates
  arrive with the kit (`docs/setup/updating.md`).
- Optional: the template's README has a new row for `lint-rules/`. Copy it into the README of your
  workspace folder when you use that folder.

### 2026-12-30: smaller models for two subagents, and roles that can only read

- **Models in Claude Code.** `workato-operator` runs on `haiku` and `log-analyst` on `sonnet`.
  `recipe-reviewer` and `leak-reviewer` are fixed to `opus`, so a session on a smaller model no
  longer weakens them. `docs/setup/skills.md` has the reasons, and what to set when `haiku` is an
  older version at your cloud provider. A choice in `harness.json` still wins.
- **Four roles hold no Workato write tool in Claude Code:** the two above and the two reviewers.
  `.agents/roles.json` has two new keys, `tools` and `read_only`, and `scripts/guard_wk.py` has
  `--read-only`, which lets `wk` run only its read commands.
- **Jobs and logs belong to `log-analyst` alone.** `workato-operator` no longer reads them.

### 2026-12-30: shorter skill and rule texts, and roles in the other harnesses

- **`workato-assets` is shorter.** Rows of a data table from outside a recipe, the description of
  a project, and blueprints moved to files in its `references/` folder.
- **Three rules of `AGENTS.md` are shorter:** **Sensitive data stays out of job history**, **Sync
  the docs around a recipe** and **Keep the Prod copy true**. They ask for the same as before; the
  detail is in `docs/conventions/data-masking.md`, `recipe-docs` and `workato-prod-deploy`.
- **`.agents/agents.json` is now `.agents/roles.json`,** because Antigravity CLI reads the old name
  as its own list of agents.
- **Subagent roles outside Claude Code.** `docs/setup/harnesses.md` says what each harness does with
  them, `docs/setup/skills.md` has an example of smaller models in Codex, and the efforts `max` and
  `ultra` are accepted for Codex.

#### What a workspace repository must do

If a script or a branch of yours names `.agents/agents.json`, change it to `.agents/roles.json`.

### 2026-12-30: newer versions of Ruff and mypy

- **The development tools** that `make dev` installs have newer pinned versions in `pyproject.toml`.

#### What a workspace repository must do

Install the new versions once per clone, before `make check`:

```bash
make dev
```

## 0.1.0

The first tagged release. It holds everything on `main` up to this point. Each entry below has the
date it reached `main`, because a workspace repository could merge it from that day on.

### 2026-12-29: the code of a JavaScript step, and more platform notes

- **A style for JavaScript steps.** The new page `docs/conventions/javascript.md` says when a step
  needs code at all, how the code is laid out so that `exports.main` reads like a summary, how
  names, inputs, outputs, comments and errors are written, how a step is tested on your machine
  and compared with the code it replaces, and what Workato gives the code. It has an example
  before and after.
- **A new rule.** `AGENTS.md` has **A code step can be read**; its reason is in
  `docs/conventions/rationale.md`. `workato-recipe-edit` and `recipe-review` apply it. A step that
  works is brought to the style when its code changes next, not before.
- **Long lists live in a data table.** The same page has the pattern: a search step looks the
  value up, the code gives the verdict. `workato-assets` has the import of many rows from one CSV
  file, and `workato-prod-deploy` says that rows do not travel with a deployment on their own and
  that a table gets its rows in Prod before the recipe that reads it.
- **The name of a property that holds a secret** contains `secret`, `password` or `key`, so that
  the project properties page hides its value (`docs/conventions/data-masking.md`).
- **New observations** in `docs/knowledge/workato/recipe-builder-traps.md`: the fields of a code
  step are stored twice, a text filter of a data table is looser than code, an empty table is no
  error, and a test case runs for real where nothing is mocked, with the calls that run one. Also:
  a description loses text in angle brackets, what a skipped block does, two starts that fail
  although the recipe looks right, what `wk recipes validate` does not check, how a repeated job is
  repeated, and that a property cannot be deleted through the API.
- **Names across environments.** A connection renamed in Prod only, and a renamed folder, change
  what the next deployment creates: `docs/setup/maintaining.md` has the procedure, and
  `workato-prod-deploy` the check before a deployment.
- **The description of a project** has its call in `workato-assets`, with the present name that
  has to go along. `workato-job-history` says what a job record can leave out.

An older recipe needs no change. If your developers already have a JavaScript standard, keep it
and record that in `docs/conventions/decisions.md`.

### 2026-12-17: a leak check before every commit and every push

- **Git hooks read what leaves.** `make check` and CI read the files as they are, and CI reads a
  commit after it was pushed. The new `scripts/check_leaks.py` reads what is about to leave and
  what no file holds: the lines a change adds, the commit message, who the commit names as its
  author, the name of the branch, each commit of a push on its own, and any text it is given.
  Three git hooks in `.githooks/` run it: `pre-commit`, `commit-msg` and `pre-push`. `make dev`
  switches them on, and `scripts/doctor.py` fails while they are off.
- **One set of rules.** The shapes of a secret moved to `scripts/lib/tokens.py` and the rules for
  kit-owned files to `scripts/lib/kitrules.py`. `check_secrets.py`, `check_kit_files.py` and
  `check_leaks.py` read the same lists, so the hooks and `make check` agree on what a finding is.
- **A second engine and a check of your own.** `gitleaks` is used when it is installed and left
  out in silence when it is not. `git config leakcheck.private "<command>"` names a check of your
  own that gets everything that leaves and can stop a commit or a push.
- **A reader for what no pattern sees.** The new skill `leak-review` says when a change needs a
  second reader, how to read as an outsider, and what a finding looks like. The new subagent
  role `leak-reviewer` does that read; it only reads, on the session's model with effort `high`.
- **A new rule.** `AGENTS.md` has **The leak check stays on**: never skip a hook with
  `--no-verify`, and check the text of a pull request before it is posted. Its reason is in
  `docs/conventions/rationale.md`.

#### What a workspace repository must do

After the usual steps, switch the hooks on once per clone, and tell everyone who has a clone:

```bash
git config core.hooksPath .githooks
```

`make dev` does the same when no hooks folder is set. `scripts/doctor.py` fails until git runs
the check. If you already use `core.hooksPath` for hooks of your own, keep yours and call the
three hooks of `.githooks/` from them: `make dev` leaves your setting alone, and
`scripts/doctor.py` accepts hooks that call ours.

In a workspace repository the check looks for secrets everywhere, and for workspace data only
in the lines a change adds to a kit-owned file; your messages, branch names and project docs
may name your workspace as before. The notes file `notes/leak-review.md` is new and optional.
If you override models in `harness.json`, the new role `leak-reviewer` can be named there too.

### 2026-12-16: the main checkout, and a project the registry does not list

- **The main checkout is checked.** A session that the Claude desktop app runs in a worktree
  loads the settings with the guard hook, the skills, the subagents and the MCP servers from
  the main checkout, the folder that holds `.git/`, and nothing updates that folder after a
  merge. One that stays on an old commit gives every such session old skills and none of the new
  ones, without a warning. The new `scripts/check_checkout.py` says when the main checkout is
  behind `origin/main` and prints the command that updates it. `scripts/doctor.py` runs it,
  `repo-git-flow` runs it after every merge, and `CLAUDE.md` and `docs/setup/harnesses.md` say
  why.
- **A project the registry does not list is named.** A project created in Dev, or deployed for
  the first time, is invisible to the scripts until a person runs `scripts/init_workspace.py`
  again, and nothing said so. A run of `scripts/sync_recipes.py` over a whole environment now
  names each project that the registry does not list. One that `init_workspace.py` would
  register counts as a difference with `--check`; a project that exists only in Prod is named
  and not counted.
- **A failed fetch.** `repo-git-flow` says what a failed fetch means: `origin/main` is as old as
  the last fetch that worked, and the person is told at once.

#### What a workspace repository must do

After the usual steps, run the new check once, from any checkout:

```bash
scripts/check_checkout.py
```

If it says that the main checkout is behind, update it with the command it prints.

`scripts/sync_recipes.py prod --check` can now exit 1 where it exited 0: when a project was
deployed and `scripts/init_workspace.py` was not run again. Run it again
(`docs/setup/maintaining.md`, "The first deployment of a project").

### 2026-12-14: recipe review, replacing a recipe, git, and how to report

- **A review before a deployment.** The new skill `recipe-review` is a read-only checklist
  against the raw JSON of a recipe: does it do what was asked, does it act on the right records,
  do failures show, is the stored form what was meant, does it follow the rules. The new
  subagent role `recipe-reviewer` uses it; it runs on the session's model with effort `high`.
- **Replacing an old recipe.** The new skill `recipe-replacement` covers the whole way from an
  old recipe, or an automation in another system, to a rebuilt one: taking stock, the plan and
  its decisions, the build in Dev, the person's own to-do list, the switch by recipe state, the
  way back, and keeping the old side stopped.
- **Git.** The new skill `repo-git-flow` says what "commit", "open a pull request" and "merge"
  each cover, what goes into one commit, and how to resolve a conflict in the files that
  several people or sessions change: the doc-sync stamps, the Prod copy, the recipe index and
  the generated harness files.
- **Reports.** `AGENTS.md` has five new rules under "Reports": **Answer first**, **Name and
  link**, **Say which push**, **Verified or assumed** and **Whose action**. Their reasons are in
  `docs/conventions/rationale.md`.
- **A deployment is compared as a whole.** `workato-prod-deploy` said "for the whole project, or
  only for the recipes you changed". The deployment call takes the whole project, so the skill
  now compares the whole project and names a recipe that someone else is still building.
- **Connections.** `workato-assets` gains "Check that a connection works", a check that only
  reads, and "The record of a connection": the account behind it, the day its key runs out, and
  where its secret is kept.
- **Job history.** `workato-job-history` gains reading a job from its link, how much to read,
  what to check before naming a cause, and the shape of the answer.
- **Confluence.** `confluence-recipe-pages` gains "Editing a page, and drafts".
- **New observations** in `docs/knowledge/workato/recipe-builder-traps.md`: a code step drops
  data keys its schema does not list, the hint of a function parameter is stored three times,
  the address of a webhook trigger differs per environment, the API does not show which account
  a connection uses, a second HTTP connection is another connector, and what a repeated job
  does.

#### What a workspace repository must do

Nothing beyond the usual steps after a merge. Three notes files are new and optional:
`notes/recipe-review.md`, `notes/recipe-replacement.md` and `notes/repo-git-flow.md`. The last
one is the place for your branch names, who reviews, and whether `main` takes a direct push. If
you override models in `harness.json`, the new role `recipe-reviewer` can be named there too.

### 2026-11-22: a skill of the workspace's own

- **A skill of the workspace's own passes `make check`.** Such a skill failed two tests of
  `tests/test_repository.py`, even when it was added as `docs/setup/skills.md` says. One test
  wanted every skill in the kit's table "Which skill to load". The other wanted the notes line
  in every skill. Now a `ws-<name>` skill must be named, in backticks, in the last section of
  `AGENTS.md`, "Rules of this workspace", and only the kit's skills need the notes line.
- **The checks around it.** `make check` also fails when that section names a `ws-<name>` skill
  that has no folder, when the kit's table names a skill of the workspace's own, and when
  `AGENTS.md` has lost the heading "Rules of this workspace".
- **A skill folder without its file.** For a folder in `.agents/skills/` that holds no
  `SKILL.md`, or one that is not UTF-8 text, `scripts/sync_harness.py` now stops with one line
  that names the folder, instead of a traceback.

#### What a workspace repository must do

Only if you listed a skill of your own in the table "Which skill to load" to get past the old
check: name it in the last section of `AGENTS.md`, "Rules of this workspace", in backticks, and
take your line out of the table. `make check` fails until both are done.

### 2026-11-22: after the first version

What a workspace learned in its first weeks on these rules, brought back to the kit.

- **Docs in step with Workato.** New rule **Sync the docs around a recipe** and new script
  `scripts/doc_sync.py`: `plan` lists a recipe, what it calls, its connections and tables and
  what shares them, each with its doc and whether the doc is stale; `stamp` records in
  `inventory/doc-sync.json` that a doc was compared with the live asset; `status` audits every
  recipe doc. Claude Code may run `plan` and `status` without asking, never `stamp`.
- **Step numbers are checked.** New script `scripts/check_step_numbers.py`, part of
  `make check`: it fails on "step 12" in a recipe doc and on a numbered list that does not count
  from 1 in a row.
- **The Jobs view.** New rule **A recipe has a Jobs view** and new page
  `docs/conventions/job-view.md`: a recipe gets a job report (the columns of its Jobs tab) with
  its first push, reviewed after every edit. New lint check `JOB_VIEW` for a project that lists
  it under `lint_checks`: `JOB_VIEW_MISSING`, `JOB_VIEW_STALE` and `JOB_VIEW_MASKED`.
- **Data masking.** New rule **Sensitive data stays out of job history** and new page
  `docs/conventions/data-masking.md`: a credential is masked in every step it passes through and
  never sent where a mask does not reach; personal data of people outside the organization is
  masked by default, unless the recipe doc says why it stays readable. New lint finding
  `UNMASKED_CREDENTIAL`, a warning, for a step that carries a credential by name and has no
  mask. The recipe doc template gains a "Masked steps" line.
- **Descriptions and comments describe the recipe as it is.** The rule **A description
  describes** now also keeps comparisons with an older version or a replaced system out of
  descriptions and comments. New registry key `lint_prose_patterns` and lint finding
  `PROSE_PATTERN` for the words a workspace does not want there.
- **Rows of a data table.** `scripts/wk_api.py --data-tables` calls the record API of data
  tables on the `data-tables` host of the profile's data center: a query reads, and creating,
  changing or deleting a record needs `--write`. No permission rule lets it run without asking.
- **Tables in the recipe index.** `scripts/build_index.py` now lists every table that a data
  table step or a lookup table step names by its id, as `data table <id>` or `lookup table <id>`,
  not only the tables the registry names. The "Used by" list of a lookup table therefore fills
  without an entry in the registry.
- **Skills.** `workato-recipe-edit`: the doc sync plan before an edit and the stamp after it, the
  job report, and no reliance on the `version` that `wk recipes get` shows. `recipe-docs`: the
  doc sync procedure. `workato-assets`: tags as part of a build where the workspace's rules say
  so, the record API, and what a column change keeps. `workato-prod-deploy`: what was observed at
  deployments (recipes restarted, a recipe left stopped, the second connection slot of one
  connector left empty) and the comparison of the run state afterwards.
  `confluence-recipe-pages`: a published page follows Prod, for every change that reaches Prod.
- **Roles.** `architect`: a plan for a new recipe, or for a change to the steps of one, names
  the columns of its Jobs tab.
- **Checks outside a git clone.** `check_data.py`, `check_secrets.py` and `check_kit_files.py`
  read the files git knows. In a folder that is no git clone, an unpacked archive for example,
  they now stop with one line that says so, instead of a traceback.
- **Platform notes.** Uploading a webhook trigger and a job report as raw JSON
  (`recipe-builder-traps.md`); switching from a webhook recipe to its replacement by recipe state
  (`platform-notes-queueing.md`).

#### What a workspace repository must do

After the merge, besides the usual two steps:

1. `scripts/sync_harness.py` adds three allow rules to `.claude/settings.json`:
   `Bash(scripts/check_step_numbers.py *)`, `Bash(scripts/doc_sync.py plan *)` and
   `Bash(scripts/doc_sync.py status *)`. Read the lines it prints before you commit.
2. `make check` now fails on a step number in a recipe doc. List the findings and rewrite each
   one to say what the step does:

   ```bash
   scripts/check_step_numbers.py
   ```

3. Rebuild the recipe index and the lookup-table descriptions, because `tables` of an index
   entry gains the tables found by their steps:

   ```bash
   scripts/sync_recipes.py dev
   ```

   ```bash
   scripts/build_index.py
   ```

   ```bash
   scripts/sync_lookup_tables.py
   ```

4. The stamps start empty, so the first `scripts/doc_sync.py status` lists every recipe doc as
   never synced. Do not stamp them in bulk: a stamp says a doc was compared. Compare and stamp
   the docs around each recipe as you work on it, as the new rule says.
5. `scripts/lint_recipes.py` may now warn `UNMASKED_CREDENTIAL` on recipes you already have.
   A warning does not fail the run. Read each one: mask the step (the recipe must be stopped
   for that, so it needs a request), or note in the recipe doc why the name is no credential.
6. Optional, in the registry: add `JOB_VIEW` to `lint_checks` of a project once its recipes have
   job reports, and list under `lint_prose_patterns` the words you do not want in descriptions
   and comments (`docs/conventions/registry.md`).

### 2026-11-19: first version

The first version of the kit. It holds:

- **Rules for agents:** `AGENTS.md`, with named rules and an empty last section, "Rules of this
  workspace", for the rules of a workspace. `CLAUDE.md`, `GEMINI.md` and
  `.github/copilot-instructions.md` point at it.
- **Skills** in `.agents/skills/`: environment preflight, change impact review, connector
  development, recipe edit, start and stop, assets, Prod deployment, recipe JSON, job history and
  recipe docs. For the optional Atlassian integration: Confluence recipe pages and two pinned
  vendor skills under Apache-2.0. Each skill of the kit ends by pointing at the notes file of the
  workspace for that skill.
- **Subagent roles** in `.agents/roles/`: `architect`, `log-analyst`, `task-worker` and
  `workato-operator`, with default models in `.agents/models.json`.
- **Harness configuration** for Claude Code, Codex, Cursor, Gemini CLI, Antigravity CLI and
  GitHub Copilot, generated by `scripts/sync_harness.py` from `.agents/` and the workspace
  (`registry.json` and `harness.json`). `.agents/generated-files.json` lists the generated files;
  the script deletes no other file. The guard hook of Codex (`.codex/hooks.json`) and the ignore
  files `.cursorignore` and `.geminiignore` are written by hand.
- **Permissions of Claude Code:** read-only `wk` commands and most of the kit's scripts, none
  of which changes Workato, run without asking; in Manual mode every Workato write asks, unless
  you saved an approval for it. The deny list covers the package commands of `wk`, the token
  commands, and reading the credential files of `wk`, the `.env` files of the root and the
  secrets of a connector project.
- **Eighteen scripts** in `scripts/`, standard library only:
  - offline checks: `check.py` (what `make check` runs), `check_data.py`, `check_links.py`,
    `check_secrets.py`, `check_kit_files.py`;
  - setup: `init_workspace.py` (creates the workspace folder and the registry from two `wk`
    profiles, and adds what is new when run again), `doctor.py`, `sync_harness.py`;
  - Workato reads: `sync_recipes.py`, `lint_recipes.py`, `prod_drift.py`,
    `prod_jobs_report.py`, `sync_lookup_tables.py`;
  - local copies and docs: `link_prod_ids.py`, `render_recipe.py`, `build_index.py`;
  - `wk_api.py` for one API call that `wk` does not cover, with the token kept inside the process;
  - `guard_wk.py`, the hook that blocks six groups of commands: the package commands of `wk`
    (`pull`, `diff`, `clone`, `push`); every shell use of `wk auth token` and
    `wk mcp auth-header`; commands that name the token file `profiles.env`; `wk ... -o` with a
    file outside `tmp/`; `wk --verbose`; and `xargs wk` fed from standard input.
- **Tests** in `tests/`, one module per script, offline.
- **Docs:** setup for a new workspace and for a person joining one, kit updates, life after setup
  (`docs/setup/maintaining.md`), Workato and `wk`, the harnesses, the skills, the tools and the
  optional Atlassian integration; conventions (Python, the recipe doc template, the registry,
  the reasons behind each rule, an empty decision log); platform notes on Workato.
- **The workspace template** in `workato/workspace-template/`, copied by `init_workspace.py`:
  a README, `harness.json` and `notes/`.
- **Names a workspace owns**, which the kit never uses: `scripts/ws_*.py`,
  `scripts/lib/ws_*.py`, `tests/test_ws_*.py`, `.agents/skills/ws-<name>/` and
  `.github/workflows/ws-*.yml`.
- **CI:** `.github/workflows/check.yml` runs `make dev check`.
- **License:** the MIT License, in `LICENSE`. The two vendor skills stay under Apache-2.0.
