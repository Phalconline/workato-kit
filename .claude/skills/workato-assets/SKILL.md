---
name: workato-assets
description: Rules for Workato assets other than recipe logic. Use before creating, updating, disconnecting or deleting a connection, tag, data table, lookup table, blueprint or any other Workato asset, before deleting a recipe, and when asked whether a connection works or which account is behind it. Covers dependency checks, shared connections, which connections a recipe may bind, how to check a connection, the record of a connection, tags and tables.
---

# Connections, tags, tables, deletions

`<dev-profile>` and `<prod-profile>` below are `environments.dev.profile` and
`environments.prod.profile` of `workato/workspaces/<workspace>/registry.json`, for example
`acme-dev` and `acme-prod`. Every write here is made from the main conversation (rule **One
writer** of `AGENTS.md`), and in Dev unless the request names a write in Prod.

## Nothing destructive in silence

Delete an asset or disconnect a connection only when the request says so in words (rule
**Nothing destructive in silence**). Before you do, check for dependents and say what is being
destroyed and what depends on it.

- A recipe: find its callers. Observed for recipes called through the callable-recipes trigger:
  the titles of their jobs carry `Calling recipe ID=<n>` (`job_list`; see `workato-job-history`).
  Not verified for recipe functions. Add the static candidates from `change-impact-review`.
- A connection or a data table: list the recipes bound to it (below).

## Connections

**Which connection a recipe may bind** is rule **Connections stay in reach of a deployment**: a
connection of the recipe's own project, or of the project the registry marks
`"shared_connections": true`. Observed: a deployment leaves the Prod slot of any other connection
empty. The builder may offer other connections too: choose by project, not by name.

**Shared connections** live in the project marked `shared_connections`, for example `Common`
with its folder `[CM] Connections`. A recipe selects one with
`recipe_builder_select_connections`. A change to a shared connection reaches every project that
uses it: check its folder and its bound recipes, and name those dependents when you report the
change. Which shared connections the workspace has, and what each is for, is in its notes file
(below).

**Where to read them.** The connections of each managed project in Prod, with their exact names,
are in `workato/workspaces/<workspace>/projects/<slug>/index.json`. A recipe's bindings are the
`config` list of its JSON: one entry per connection slot, with its `account_id`. Search the
recipe JSON of the project (`projects/<slug>/` for Prod, `tmp/wk/dev/<slug>/` for Dev) for the
connection id to find the recipes bound to it.

```bash
wk -p <dev-profile> connections list --folder <folder id> -j
```

**A new connection.** When a recipe needs a connection its project does not have yet, create an
empty one in a folder of that project (or of the shared project):

```bash
wk -p <dev-profile> connections create --name "<name>" --provider <provider> --folder <folder id>
```

A connection that exists in both environments is renamed in both, with no deployment in between:
the next deployment looks for it by its Dev name (observed:
`docs/knowledge/workato/recipe-builder-traps.md`).

Apart from creating, `wk` can rename a connection (`wk connections update <id> --name`),
disconnect it and delete it; it cannot set the authentication. Disconnecting and deleting fall
under **Nothing destructive in silence**.
Then say what a person must set in the Workato UI: connector, authentication type, base URL,
which credential and with which rights. Never type the credential yourself and never read one
from a property or another connection (rule **Secrets**).

**Before any connection update**, read the connection and list the recipes bound to it: the
change reaches all of them. Afterwards read it again. Its `success` status does not prove a
working connection: a misconfigured authentication type can still report success, and a changed
credential may leave `updated_at` and the audit log untouched (observed:
`docs/knowledge/workato/recipe-builder-traps.md`). Prove it with a real call: the next job that
runs on its own, or a run a person asked for (rule **No jobs on your own**).

**One HTTP connection per recipe.** Observed: a second HTTP connection in one recipe sits in
the slot of another connector, *HTTP (secondary)*; a plain HTTP connection bound there is
accepted, and the recipe then cannot start. Reach the second system through a recipe function
on its own connection.

### Check that a connection works

A check reads. It never disconnects, reconnects or edits a connection.

1. Read the connection: its status, and when it was last authorized.

   ```bash
   wk -p <dev-profile> connections get <connection id> -j
   ```

2. Who authorized it, and when: the audit log (`workato-job-history`). Observed: the API does
   not show the account a connection is signed in as; the Workato UI shows it under the
   connection's name.
3. The proof is a step that went through the connection after that time. Find the recipes
   bound to it (above) and read their newest jobs.
4. No such job yet: say "authorized, not proven", name the bound recipe whose run would prove
   it with the least effect (one that only reads), and ask before any run (rule **No jobs on
   your own**).

Put the answer in the first line: works, does not work, or not proven. Describe what a person
did in the UI as that person's action, so that an entry of the audit log does not read as your
change (rule **Whose action**).

### The record of a connection

A connection that nobody can account for breaks without warning: its key runs out, or the
person whose account it was signed in with leaves. When a connection is created, authorized
again or gets a new key, write down in the same task, where the workspace keeps this record
(its notes file names the place):

- the account or the API client behind it, and the rights it needs;
- the day its key or token runs out, when it has one;
- where the secret is kept: the name of the entry in the team's password manager, never the
  value (rule **Secrets**).

A connection is best signed in as a service account or an API client, not as a person: one
under a person's own account stops working when that account is closed. Say so when you
find one. For a key that runs out, propose a reminder some days before.

## Tags

The platform facts about tags, with their sources, are in
`docs/knowledge/workato/platform-notes-tags.md`.

- Write tags with `wk tags create`, `update`, `delete`, `apply` and `remove`. Observed: a tag can
  be added to a running recipe without a stop.
- Names, colors and descriptions follow the workspace's own convention, in its notes file.
- Tags are workspace-wide (documented). Before deleting or renaming a tag, list what carries it
  and name those assets in the same message as the change.
- Read the tags again after a change instead of trusting the command's result. Observed: `apply`
  reports success for a handle that does not exist, and `wk recipes list`, `wk recipes get` and
  the MCP server do not show an asset's tags. Read them through the API, the same way for
  `/connections`:

```bash
scripts/wk_api.py dev GET /recipes -q folder_id=<folder id> -q 'includes[]=tags'
```

- Say what changed.

### Tags as part of a build

Assigning a tag is a write to Workato, so by default it needs a request (rule **Change only what
was asked**). A workspace that wants its tags kept current says so in the last section of
`AGENTS.md`, "Rules of this workspace", and writes its tag convention into its notes file
(below). Where it does:

- When you create a recipe, or a change alters what decides its tags (the process it serves, a
  step that deletes, a system it now writes to), pick its tags by the convention and apply them
  in the same task, then read the assignments back and say so.
- When no existing tag fits, create one by the convention's own tests rather than stretching an
  existing tag, and add it to the convention in the same task.
- Tags you assign in Dev reach Prod only with a deployment that includes tags; otherwise they are
  assigned in Prod after the deployment that brings the recipe there (`workato-prod-deploy`).
- The API tags recipes and connections only, so a person tags a data table in the Workato UI. Name
  each new table in your report, with its environment and the tag it needs.

## The description of a project

A project can carry a short description that everyone sees in Workato. One sentence is enough:
what the project does and the main systems it covers, with no dates, ids, names of people or
state of a rollout. Setting it is a write, so it needs a request (rule **Change only what was
asked**).

The call takes the name as a required field and sets it (documented:
<https://docs.workato.com/en/workato-api/folders.html>, "Update a project"). Read the project
first and send its present name, or you rename it:

```bash
scripts/wk_api.py dev GET /projects
```

```bash
scripts/wk_api.py dev PUT /projects/<project id> --write \
  --json '{"name": "<present name>", "description": "<one sentence>"}'
```

Read the project again afterwards. Not verified: that a deployment carries the description to
Prod.

## Data tables and lookup tables

- Before changing a data table's columns, truncating or deleting it, or writing or deleting its
  rows outside a recipe, list the recipes that read or write it and say what is destroyed or
  changed. `scripts/doc_sync.py plan data_table:<id>` (or `lookup_table:<id>`) lists the Dev
  recipes whose steps name the table, and `tables` of the recipe index names it for the
  documented recipes. Neither finds a table that a step names by a datapill, or a lookup table
  that a formula reads by name: search the recipe JSON for the table's id and name too.
- Rows can contain personal data. Never quote a row in chat or in a file beyond what the task
  needs.
- After a column change, read the table again with `data_table_get`. Observed: a column added
  through the API (`PUT /data_tables/<id>`, which takes the whole schema) keeps the rows when
  every existing column is sent with its `field_id`, and a deployment then brings the new column
  to Prod and leaves the rows of the Prod table alone.
- Rows from outside a recipe go through the record API of data tables, which lives on a host of
  its own (documented: <https://docs.workato.com/workato-api/data-tables.html>).
  `scripts/wk_api.py` reaches it with `--data-tables`; the table is named by the UUID the API
  shows for it, not by the numeric id a recipe step holds. A query only reads:

```bash
scripts/wk_api.py dev POST /tables/<uuid>/query --data-tables --json '{"limit": 5}'
```

  Creating, changing or deleting a row needs `--write` and a request that asks for that change.
  Read the rows back afterwards, and keep them out of the repository and out of chat.
- **Many rows go in as one CSV file** (documented, same page, "Record import APIs"), when the
  request asks for that write. The file stays below `tmp/`. First ask for an upload link:

```bash
scripts/wk_api.py dev POST /tables/<uuid>/records/import/file/upload_link --data-tables --write \
  --json '{"file_format": {"format": "csv", "has_header": true, "delimiter": "comma", "quote": "double", "encoding": "utf-8"}}'
```

  Upload the file to the address of the answer. That address works without a credential: use it
  at once and write it down nowhere.

```bash
curl -X POST -H 'Content-Type: text/csv' --data-binary @tmp/<topic>/rows.csv '<url of the answer>'
```

  Start the import, one entry in `fields` per column. The mode `assert_table_empty` refuses a
  table that has rows and `append` adds to them; `truncate_table` deletes every row first, so it
  needs the request to say so (rule **Nothing destructive in silence**).

```bash
scripts/wk_api.py dev POST /tables/<uuid>/records/import/start --data-tables --write \
  --json '{"filename": "rows.csv", "mode": "assert_table_empty", "fields": [{"field_name": "<column>", "file_column_label": "<header>"}]}'
```

  The import runs on its own. Read `records_import_status` until `status` is `completed` or
  `failed`, and compare `processed_records` with the rows of your file, the header not counted:

```bash
scripts/wk_api.py dev GET /data_tables/<uuid>
```
- Keep the state of one project in a data table inside that project; a lookup table serves data
  that several projects share.
- A long list that a code step decides by lives in a data table too, not in the code
  (`docs/conventions/javascript.md`, "A long list lives in a data table"). Its rows do not travel
  with a deployment on their own (`workato-prod-deploy`, "What does not travel").
- Each lookup table is described in `workato/workspaces/<workspace>/lookup-tables/` (purpose,
  fields, and a "Used by" list), refreshed by `scripts/sync_lookup_tables.py`. "Used by" lists
  the documented recipes whose index entry names the table: the index records a lookup table
  where a lookup table step holds its id, or where the registry names it under `tables` and the
  recipe holds its id anywhere. An empty list reads "The recipe index names no documented recipe
  for this table." and proves nothing: a formula can read a table by name, and a recipe without
  a doc is not in the index. Never copy table rows into the repository (rule **No secrets and no
  table data in the repository**).

## Blueprints

For a workspace that uses the blueprint tools of the Workato MCP server:

- For an existing blueprint, `blueprint_pull` before applying edits.
- Not verified: `blueprint_push` overwrites without a conflict check. Check the saved state in a
  separate session before pushing; if it changed, reload and reapply the edits.
- Not verified: `blueprint_read` alone reads only the session's local copy. After pushing, pull
  the saved blueprint and verify it with `blueprint_read`.
- Report what changed.

## This workspace

If `workato/workspaces/<workspace>/notes/workato-assets.md` exists, read it before you act: it
holds what this workspace adds to this procedure.
