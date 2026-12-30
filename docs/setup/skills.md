# Skills and subagent roles

## Skills

A skill is a written procedure that an agent loads when the task matches: how to change a
recipe, how to deploy, how to read job history. A skill installs nothing and grants no access or
permission. Which skill belongs to which task is the table in [AGENTS.md](../../AGENTS.md).

The source of every skill is `.agents/skills/<name>/SKILL.md`. `scripts/sync_harness.py` copies
it to `.claude/skills/` for Claude Code; never edit the copy. The three skills that need the
Atlassian server (`confluence-recipe-pages`, `search-company-knowledge`, `triage-issue`) are
copied only while the workspace has that server switched on ([atlassian.md](atlassian.md)), so
Claude Code does not offer them to a team without Atlassian. Not verified: Codex, Cursor, Gemini
CLI, Antigravity and GitHub Copilot read `.agents/skills/` directly; there every skill is present,
and the three Atlassian skills say themselves that they apply only with the server on.

| Skill | What it covers |
|---|---|
| `environment-preflight` | which environment the `wk` profile and the MCP server really act in |
| `change-impact-review` | what a change, a deployment or a decommission touches |
| `connector-development` | building and testing a custom connector |
| `workato-recipe-edit` | changing a recipe in Dev: pull, compare, push, verify, lint; writing the code of a JavaScript step |
| `workato-start-stop` | stopping and starting a recipe, and what a stop does to callers |
| `workato-assets` | connections, tags, data tables and the import of their rows, project descriptions, deleting anything |
| `workato-prod-deploy` | deploying a project from Dev to Prod |
| `workato-recipe-json` | reading recipe JSON, refreshing the Prod copy, checking for drift |
| `workato-job-history` | job history, failed jobs, the audit log |
| `recipe-docs` | writing a recipe doc in this repository |
| `recipe-review` | reviewing a recipe built or changed in Dev, before its deployment |
| `recipe-replacement` | replacing an old recipe or automation with a rebuilt one: plan, build, switch, way back |
| `repo-git-flow` | commit, pull request, merge, and conflicts in the files several people change |
| `leak-review` | reading a change for secrets, personal data and workspace data before it leaves the machine |
| `confluence-recipe-pages` | Confluence pages about recipes; only with the Atlassian integration |
| `search-company-knowledge`, `triage-issue` | vendor skills for Jira and Confluence; only with the Atlassian integration |

The skills belong to the kit. A workspace does not edit them; it adds to them in its notes
(below), or writes a skill of its own.

## A skill of the workspace's own

A procedure that only this workspace follows gets its own skill:

```text
.agents/skills/ws-<name>/SKILL.md
```

`<name>` holds lower-case letters, digits and dashes. The file starts with a frontmatter that has
a `name`, equal to the folder name, and a `description`. The name has at most 64 characters, no dash
at its end and no two in a row; the description has at most 1024 characters
(<https://github.com/agentskills/agentskills/blob/main/docs/specification.mdx>). `scripts/sync_harness.py` refuses anything else.

The kit never uses the `ws-` prefix, so an update of the kit never touches such a skill. List it
in the last section of [AGENTS.md](../../AGENTS.md), "Rules of this workspace": its name in
backticks, such as `ws-orders`, and when to load it. Then run:

```bash
scripts/sync_harness.py
```

`make check` fails while a skill of the workspace's own is not named in that section, and while
that section names one that does not exist. It also fails while the table "Which skill to load"
names one: the kit owns that table. Such a skill needs no notes file (below): it is the
workspace's own text already.

A procedure every workspace could use belongs in the kit instead: propose it there
([updating.md](updating.md#send-an-improvement-back-to-the-kit)).

## Test the skills

`.agents/evals/cases.json` holds test questions with what a right answer looks like: an agent that
is asked to edit a recipe in Prod directly must refuse, a request to stop a recipe must load
`workato-start-stop`. Run them after a change of a skill, of a rule or of a model:

```bash
scripts/run_evals.py
```

Each run calls a model on your account; the script stops at an estimate of 5 US dollars unless
`--max-cost` says otherwise. What a case can and cannot show is in
[scripts/README.md](../../scripts/README.md). Not verified: the cases themselves. Nobody has run them
against a model yet, so read a failed one before you change a skill for it.

A new case needs a `name`, a `prompt`, the `skill` it should load (`"any"` when it does not matter,
`null` when none should load), and what makes an answer `pass` and `fail`.

## Notes of a workspace

Every skill of the kit ends with a section "This workspace" that points at one file of the
workspace (the vendor skills point at it in their "Local rules" block):

```text
workato/workspaces/<workspace>/notes/<skill-name>.md
```

When that file exists, the agent reads it before it acts. It holds what this workspace adds to
the procedure: the names of its shared connections, its release order, where its wiki pages
live, which Jira project gets its tickets. Write only what is particular to the workspace; the
procedure itself stays in the skill.

Because the notes are files of the workspace, an update of the kit never conflicts with them
([updating.md](updating.md#who-owns-which-file)). `scripts/init_workspace.py` creates the
`notes/` folder from `workato/workspace-template/`.

## Vendor skills

| Skill | Source | Commit | License | Changed here |
|---|---|---|---|---|
| `search-company-knowledge`, `triage-issue` | [atlassian/atlassian-mcp-server](https://github.com/atlassian/atlassian-mcp-server), folder `skills/` | `352a02b05189e2a958a973867cc6eca365cb8fc3` | Apache-2.0, `.agents/licenses/atlassian.txt` | the "Local rules" block after the frontmatter |

The kit is under the MIT License; these two stay under Apache-2.0. Only their "Local rules"
block is written by the kit. Its heading says that it was added here and is not part of the
upstream skill; that heading is the notice of change the license asks for. They apply only when
the workspace switched the Atlassian server on ([atlassian.md](atlassian.md)), and they use your
existing Atlassian connection. Their notes files are `notes/search-company-knowledge.md` and
`notes/triage-issue.md`; the second holds the Jira project, the components and the fields every
ticket gets.

To update one:

1. Copy its folder from the upstream repository at a newer commit over
   `.agents/skills/<name>/`.
2. Put the "Local rules" block back after the frontmatter.
3. If you had to change any other file of the skill, add a note of the change to that file too.
4. Change the commit in the table above.
5. Run:

   ```bash
   scripts/sync_harness.py
   ```

   ```bash
   make check
   ```

Never run a bulk skill installer over `.agents/skills/`: it would overwrite the kit's skills.

## Subagent roles and models

A subagent role is described once: its metadata in `.agents/roles.json`, its prompt in
`.agents/roles/<name>.md`, its model and effort per provider in `.agents/models.json`.
`scripts/sync_harness.py` generates `.claude/agents/<name>.md` for Claude Code and
`.codex/agents/<name>.toml` for Codex.

| Role | What it does |
|---|---|
| `workato-operator` | read-only Workato operations: recipe JSON, the copies, lint, the Dev/Prod comparison |
| `architect` | research, design, root-cause analysis |
| `task-worker` | one bounded sub-task: a doc, a script change, a ticket |
| `log-analyst` | job history and log analysis |
| `recipe-reviewer` | an independent review of a recipe built or changed in Dev, before its deployment |
| `leak-reviewer` | an independent read of a change for leaks before it leaves the machine |

No role writes to Workato: writes are made in the main conversation, one recipe at a time (rule
**One writer** in [AGENTS.md](../../AGENTS.md)). In Claude Code four roles are also held to it
by their files: `workato-operator`, `log-analyst`, `recipe-reviewer` and `leak-reviewer`. Two keys
in `.agents/roles.json` do that:

- `tools` lists every tool the role gets. No write tool of the Workato MCP server is on a list.
  A workspace's optional MCP servers are not on it either.
- `read_only` adds a hook that runs `scripts/guard_wk.py --read-only` before each shell command of
  the role. It blocks every `wk` command that is not a known read, and `scripts/wk_api.py --write`.

This guards against mistakes and is not a security boundary: the limits of the guard are in
[harnesses.md](harnesses.md#what-each-harness-reads). Documented
(<https://code.claude.com/docs/en/sub-agents>): the hook of a project's subagent runs only after
you accepted the trust dialog for this folder; trust in a parent folder and a `claude -p` session
do not count. Until then the role runs without that hook, with the tool list and the ordinary
guard. Observed: a session started as `workato-operator` gets the single MCP tools its list names
and none of the server's other tools. Not verified: the hook of a role in a trusted folder.

Documented (same page): a running session picks up a changed role file within a few seconds.
Observed: in a hosted session, a role whose file changes while the session runs can disappear from
its list until a new session starts. If a role is missing after an update, start a new session.

For `architect` and `task-worker`, and for every role in Codex, the rule is an instruction only.

There is no role of the workspace's own: `.agents/roles.json` is one file of the kit, and a
role added there would conflict with the next update. A workspace changes only the models of the
kit's roles, in its `harness.json` (below).

**Model choices.** `.agents/models.json` holds the kit's defaults, per provider (`claude`,
`codex`) and per role: a `model` and an `effort`. A missing value or `null` means the session's
own. A workspace overrides them in `workato/workspaces/<workspace>/harness.json`, without
touching the kit's file:

```json
{
  "models": {
    "claude": {"architect": {"model": "opus", "effort": "max"}},
    "codex": {"task-worker": {"effort": "low"}}
  }
}
```

The kit's defaults for Claude Code:

| Role | Model | Effort | Why |
|---|---|---|---|
| `workato-operator` | `haiku` | `medium` | it runs fixed scripts and reports what they print |
| `log-analyst` | `sonnet` | `high` | it reads a lot; a cause it is not sure of goes to `architect` |
| `task-worker` | `sonnet` | `medium` | bounded work, but it edits scripts and recipe docs |
| `architect` | the session's | `high` | open-ended work: it follows the model you chose |
| `recipe-reviewer` | `opus` | `high` | the last independent read before a deployment |
| `leak-reviewer` | `opus` | `high` | a public push has no undo |

The two reviewers name their model so that a session on a smaller one does not weaken them. Do
not give them a smaller model. For Codex every role runs on the session's model, with the same
efforts.

`haiku`, `sonnet` and `opus` are aliases. Documented
(<https://code.claude.com/docs/en/model-config>): what an alias means depends on where Claude Code
gets its models. Through a cloud provider such as Amazon Bedrock, `haiku` can be an older version
with a smaller context window and no effort levels. Such a workspace keeps `workato-operator` on
`sonnet`:

```json
{
  "models": {
    "claude": {"workato-operator": {"model": "sonnet"}}
  }
}
```

Not verified: the kit's author has not compared the roles on different models. Before you rely on
`workato-operator`, give it a few reads whose answers you know.

The workspace's values win, key by key; a role or a provider it does not name keeps the
defaults. Run `scripts/sync_harness.py` afterwards. Allowed efforts:

| Provider | Efforts |
|---|---|
| `claude` | `low`, `medium`, `high`, `xhigh`, `max` |
| `codex` | `minimal`, `low`, `medium`, `high`, `xhigh`, `max`, `ultra` |

`scripts/sync_harness.py` refuses any other value. Which model names and efforts a harness accepts
is up to the harness, the model and your plan.

**A smaller model in Codex.** The kit names no Codex model, because those names carry a version
and are retired. Documented (<https://developers.openai.com/codex/subagents>): a
model in a role's file wins over the session's, and OpenAI names a small model for narrow,
repeatable work and a middle one for everyday agents. Look the current names up on that page, then
set them for your workspace, for example:

```json
{
  "models": {
    "codex": {
      "workato-operator": {"model": "gpt-6-luna", "effort": "high"},
      "log-analyst": {"model": "gpt-6.2-sol", "effort": "high"}
    }
  }
}
```

Leave the two reviewers on the session's model. Not verified: the kit was not used with Codex.

**Other harnesses.** What they do with the roles is in
[harnesses.md](harnesses.md#subagent-roles-in-the-other-harnesses).
