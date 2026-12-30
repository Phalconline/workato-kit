---
name: workato-prod-deploy
description: Deploy a Workato project from Dev to Prod. Use when a person asks to deploy, release or move a change to Prod, and before any action that would change a Prod recipe. Covers the checks before a deployment, the deployment call, what does not travel with it, and the follow-up in Prod and in the repository.
---

# Deploy a project to Prod

A change reaches Prod only through a Workato deployment of the Dev project (**Prod changes only
by deployment**). A direct edit of a Prod recipe bypasses the deployment record, races with a
deployment that may already be pending, and is overwritten by the next one.

Deploy only when a person asks for that deployment (**Change only what was asked**). Without such
a request, name the recipes you changed in Dev and the follow-up Prod will need, and wait.

Deployments go from Dev to Prod. A workspace with the Environments feature also has a Test
environment (documented: <https://docs.workato.com/en/features/environments.html>); the
repository does not use it: never deploy to it.

Deploy from the main conversation, never from a subagent (**One writer**). The Prod copy in
`workato/workspaces/<workspace>/projects/` is refreshed with single-recipe GETs, never with the
package flow (**No package commands**).

The commands below use the registry: `scripts/wk_api.py dev|prod` and `scripts/sync_recipes.py`
pick the `wk` profile of that environment themselves. A `wk` command names the profile by hand:
`environments.dev.profile` or `environments.prod.profile` of the registry (for example
`acme-dev`, `acme-prod`).

## Before

When the deployment touches a shared asset (a connection of the project marked
`shared_connections`, a lookup table, a project property) or several projects, load
`change-impact-review` first.

**Was the project deployed before?** A project without a `prod` half in the registry was never
deployed, or was deployed after the last run of `scripts/init_workspace.py`. It has no Prod copy
and no drift check yet: `scripts/sync_recipes.py prod --check`
passes over it, and `scripts/prod_drift.py <slug>` refuses it with "is not synced in both Dev and
Prod". Lint it by name instead (`scripts/lint_recipes.py <slug>`), and read the follow-up of a
first deployment under "After".

**Is the Prod copy true?** A deployment overwrites the Prod logic of every recipe it carries.

```bash
scripts/sync_recipes.py prod --check
```

If it reports a difference, refresh the copy and read the diff next to the deployments since the
last sync, as **Keep the Prod copy true** says:

```bash
scripts/sync_recipes.py prod
git diff workato/workspaces/<workspace>/projects/
scripts/wk_api.py dev GET /deployments -q project_id=<dev project id>
```

A difference that no deployment explains is a direct Prod edit: stop and port it to Dev first, or
get a person's word to drop it.

**What will this deployment change?** The deployment call takes the whole project (below), so
compare the whole project, not only the recipes you changed:

```bash
scripts/prod_drift.py <project slug>
```

Every difference must be one this task made, or one the person already knows about. A recipe
that someone else is still building would reach Prod unfinished: name it, say who changed it and
when, and wait for a person's word. The versions of a recipe give the author and the time
(observed: `docs/knowledge/workato/recipe-builder-traps.md`, "History and audit"):

```bash
scripts/wk_api.py dev GET /recipes/<dev recipe id>/versions
```

To read the differences of some recipes only:

```bash
scripts/prod_drift.py --recipe <dev recipe id> [<dev recipe id> ...]
```

That narrows what you read. It does not narrow the deployment.

The script lists differences in code, step comments, name, description and connection bindings, and the
project properties that are missing, blank or different in Prod (values are never printed).

| Finding | Meaning |
|---|---|
| `MISSING` | no Prod recipe with that folder and name: new, renamed or moved (not proof of new) |
| `PROD_ONLY` | a Prod recipe without a Dev counterpart; a deployment neither deletes nor moves it |
| `BINDING` | a connection slot the deployment cannot fill (see "What does not travel") |
| `COMMENT` | a step comment differs; people write them, so never overwrite one by accident |

For a reviewed rename or move pass `--pair DEV_ID:PROD_ID`. Exit `1` means differences to read;
exit `2` means the comparison could not be made. Never take a failed check for a clean one.

**Is a deployment already pending?**

```bash
scripts/wk_api.py dev GET /deployments -q project_id=<dev project id>
```

Not verified: that a pending deployment cannot be cancelled through the API and does not run on
its own. If an admin of the workspace switched on review and approval of deployments (Settings,
Deployments), the deployment follows that flow; its API endpoints are a private beta
(documented: <https://docs.workato.com/features/environments/deployment.html>).

**Are the changed recipes verified and linted?** That is part of `workato-recipe-edit`.

**Order.** Deploy the project marked `shared_connections` in the registry before a project that
uses its connections. A data table that a recipe decides by goes to Prod with its rows before
that recipe (see "What does not travel"). Any further order the workspace needs is in its notes
file (below).

**Privileges.** The deployment and the deployments list are calls of the Dev environment's API:
they run with the Dev profile. Workato lets only someone with access to the project and the
deployment privilege in both environments deploy (documented:
<https://docs.workato.com/features/environments/deployment.html>). For the API client of the Dev
profile, check its role screen in Workato for the privilege names.

The Prod API client may be read-only. Then every Prod-side step of this skill that writes (a
property value, a start, a stop, a tag) is done by a person in the Workato UI: name the step and
what to enter, and leave it to them.

## Deploy

```bash
scripts/wk_api.py dev POST /projects/<dev project id>/deploy --write \
  --json '{"environment_type": "prod"}'
```

Observed to work. Workato documents the form
`POST /projects/<id>/deploy?environment_type=prod`, which is `-q environment_type=prod` in place
of `--json` (<https://docs.workato.com/en/workato-api/projects.html>).

The script reads the Dev token inside its own process; `wk auth token` is never run in a shell
(**Secrets**). The call deploys the whole project. Observed: in the UI (Deploy, then Customize)
a person can choose single assets, and the review screen lists what the deployment adds and
updates; a custom connector can show there as updated although both environments hold the same
released code. Read the result in the deployments list:

```bash
scripts/wk_api.py dev GET /deployments -q project_id=<dev project id>
```

Say in the same message what was deployed and what it does in Prod:

- Observed: Workato stops the running recipes the deployment carries, updates them and starts
  them again. Not verified: that a call to a recipe function during its restart fails the caller
  with `WRF00409`.
- Observed: a recipe new to Prod arrives stopped. Starting it is a separate step that needs the
  request to say so (`workato-start-stop`).
- Observed: a recipe that ran before a deployment can be stopped after it, with no stop in the
  record. Compare the `running` state of every Prod recipe of the project after the deployment
  with the state before it (see "After").

## What a deployment does not do

- **It does not delete.** An asset removed in Dev stays in Prod. Remove it there as a separate,
  explicit step, after naming what depends on it (`workato-assets`, **Nothing destructive in
  silence**).
- **It does not move.** A recipe moved to another folder in Dev arrives as a second copy in Prod.
  Stop the old Prod copy explicitly, or two recipes act on the same events; a person deletes it in
  the Workato UI, because the guard blocks a deletion with the Prod profile. Observed:
  a renamed Dev folder counts as a move too. The deployment creates a new Prod folder with a new
  copy of every recipe in it. `scripts/prod_drift.py` shows both cases beforehand, as `MISSING`
  Dev recipes next to `PROD_ONLY` Prod recipes of the same names.
- **It does not follow a rename made in Prod only.** Observed: a connection that was renamed in
  Prod is not found by its Dev name. The deployment creates an empty one, binds the recipes to it
  and stops those that ran (`docs/knowledge/workato/recipe-builder-traps.md`, "A connection
  renamed in Prod breaks the next deployment"). `scripts/prod_drift.py` does not report the
  different name, so compare the names yourself before a deployment:
  `wk -p <dev-profile> connections list -j` and the same with `<prod-profile>`.

Source: <https://docs.workato.com/features/environments/deployment.html>

## What does not travel

- **Project property values.** Not verified against Workato's documentation: a value does not travel
  with a deployment. `scripts/prod_drift.py` lists the properties that are missing, blank or
  different in Prod. Create or fill each one when the request covers it (not verified: `POST
  /properties` through `scripts/wk_api.py prod ... --write`). A person enters a secret. If the Prod API client is read-only, a person sets the value in
  the Workato UI.
- **The rows of a data table.** Observed: a table that is new to Prod arrives empty, and a later
  deployment leaves the rows of the Prod table alone. Observed: in the UI (Deploy, Customize) the
  box "Include data" next to a table takes its rows along. Documented: at most 10 thousand rows can
  be deployed (`docs/knowledge/workato/platform-notes-queueing.md`), and the deployment call has no
  option for rows. Not verified: what that box does to rows that are already in Prod, so do not
  tick it for a table that has rows there. For a recipe that decides by the table, an empty one is
  a wrong answer without an error. Either a person deploys the table alone with its rows first, or
  the rows are imported into the Prod table when the request covers that write (`workato-assets`).
  Compare the number of rows in both environments, then deploy the recipe.
- **A draft of a custom connector.** Not verified: a connector arrives as its latest released
  version.
- **Connection credentials.** Not verified: a connection new to Prod arrives without them; a
  person authorizes it in the Workato UI.
- **A binding to a connection the deployment cannot map.** Observed: a Dev recipe bound to a
  connection outside its own project and outside the project marked `shared_connections` leaves
  the Prod slot empty (**Connections stay in reach of a deployment**). `scripts/prod_drift.py`
  reports it as `BINDING`.
- **The second connection of one connector.** Observed on one recipe, at each of its
  deployments: a recipe that binds two connections of the same connector has a second slot in
  its `config` (`<provider>_secondary`), and that slot arrived empty in Prod although both
  connections belong to the recipe's own project. Read the bindings of such a recipe after every
  deployment.
- **Tags.** They travel only when the deployment includes them ("Include tags" in the UI,
  `include_tags` in the API; documented, see `docs/knowledge/workato/platform-notes-tags.md`).
  The call above does not include them. Tags in Prod are set as a separate step
  (`workato-assets`) when the request covers it.

## After

Restore what the deployment dropped: a property value, a binding, a credential. The workspace's
notes file lists the standing cases of each project. With a read-only Prod API client a person
makes these changes in the Workato UI.

**The first deployment of a project.** Before it, the registry has no `prod` half for the
project, so the next commands would skip it: without a project argument
`scripts/sync_recipes.py prod` passes over it, and named, it says "the registry has no prod ids
for this project, skipped". A person runs `scripts/init_workspace.py` again, with the same
arguments as the first time (it adds the Prod ids and sets `"snapshots": true`; it also rewrites
the harness files, which is why a person runs it):

```bash
scripts/init_workspace.py <workspace> --dev-profile <dev-profile> --prod-profile <prod-profile>
```

Add any `--pair` or `--slug` of the first run. Then the commands below copy the project like any
other.

Refresh the Prod copy and read what actually changed:

```bash
scripts/sync_recipes.py prod
git diff --stat workato/workspaces/<workspace>/projects/
```

The diff of each project's `index.json` shows the `running` state of every recipe: a recipe that
ran before the deployment and is stopped after it is a finding to report, and starting it again
needs the request to say so. A binding the deployment emptied shows in the `config` of the
recipe's JSON.

Commit it with the doc changes of the same task. If the deployment brought a recipe that is new
to Prod, refresh the Dev copies first and then write its `prod_recipe_id` into its doc:

```bash
scripts/sync_recipes.py dev
scripts/link_prod_ids.py
```

A connection's `success` status does not prove that it works (observed:
`docs/knowledge/workato/recipe-builder-traps.md`). Before a recipe that uses a new or
re-authorized connection is started, say which run would prove the connection and ask for it
(**No jobs on your own**).

If the team keeps pages about its recipes in Confluence, update every published page that states
something the deployment changed: the page of each changed recipe, and the project's main page
where it describes them, from the Prod recipes (`confluence-recipe-pages`). That is part of the
deployment, not a separate request. Report the pages and what changed.

## Undo a deployment

The way back is the same way: the old version goes into Dev and is deployed again. "Restore this
version" on the Prod recipe is a direct edit, which the next deployment overwrites (rule **Prod
changes only by deployment**).

1. **Limit the damage first.** If the recipe does harm in Prod now, offer to stop it and say what
   the stop does to its callers and its trigger (`workato-start-stop`). Stop it when the request
   says so.
2. **Find what ran before.** The commit of the Prod copy before this deployment holds it:

   ```bash
   git log --oneline -- workato/workspaces/<workspace>/projects/<slug>/
   git diff <commit before> <commit after> -- workato/workspaces/<workspace>/projects/<slug>/
   ```

   Read these files, never upload them into Dev: they hold the ids of Prod.
3. **Undo in Dev** what the deployment brought, recipe by recipe ("Undo a push" in
   `workato-recipe-edit`). Dev can hold later work that was never deployed: name it and ask what
   happens to it.
4. **Compare, then deploy again** when a person asks for that deployment. The checks before a
   deployment apply. A deployment takes the whole project, so every difference
   `scripts/prod_drift.py` shows goes to Prod, not only the undo.
5. **Say what stays.** A deployment deletes nothing, so an asset that was new to Prod is still
   there: a recipe among them stays stopped, or is stopped when the request says so. Table rows,
   property values and records that jobs already changed stay too. Name each one, and who can
   put it right.

Then do the steps of "After" again.

## This workspace

If `workato/workspaces/<workspace>/notes/workato-prod-deploy.md` exists, read it before you act:
it holds what this workspace adds to this procedure.
