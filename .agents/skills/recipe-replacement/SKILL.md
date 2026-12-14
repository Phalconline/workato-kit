---
name: recipe-replacement
description: Replace an old recipe, or an automation that runs in another system, with a recipe rebuilt in a managed project. Use when asked to migrate, port or rebuild an existing automation, to say what else can be moved, or to plan the switch from an old recipe to its replacement and the way back. Covers taking stock, the plan and the decisions, the build in Dev, the person's own to-do list, the switch, and retiring the old side.
---

# Replace an old recipe with a rebuilt one

A replacement rebuilds what an automation does as a recipe of a managed project, deploys it to
Prod and switches the work over. Each phase starts on a person's word: a plan is not a request
to build, and a build is not a request to deploy or to switch (rule **Change only what was
asked** of `AGENTS.md`).

## What holds for every replacement

- **The old automation is the reference.** Rebuild what it does. Every difference is a decision
  a person makes, shown next to what the old one does today. Report what is broken in the old
  one; change it only when the request says so.
- **The two sides never act on the same events.** Two recipes that handle one event both act on
  it. Build no switch for trial runs into the new recipe and plan no trial run next to the old
  one: a recipe acts for real from its first start.
- **The old side is stopped, not deleted.** A stopped recipe does no work and can be started
  again; a deleted one cannot. Delete it, its tables or its connections only when a person asks
  for that deletion in words (rule **Nothing destructive in silence**).
- **The new recipe depends on nothing of the old one.** It binds connections of its own project
  or of the shared project (rule **Connections stay in reach of a deployment**).

## 1. Take stock (read-only)

- The raw JSON of the old recipe (`workato-recipe-json`), its doc, and the docs around it:

  ```bash
  scripts/doc_sync.py plan <dev recipe id>
  ```

- Who calls it and what it calls; a scheduler recipe that starts or calls it; its connections
  and the rights its calls need; lookup tables, data tables, properties and message templates;
  what comes in from outside: a webhook address, an API endpoint, a schedule
  (`change-impact-review`).
- Is it still used? Read real job history (`workato-job-history`). An automation that has not
  run for a long time, or that serves an app nobody uses, is not rebuilt: say so and leave it
  out.
- Which project the new recipe belongs in. A new project is a person's decision
  (`docs/setup/maintaining.md`, "A new project later").

## 2. Plan and decide

Give the person, in one message:

- a table: the old recipe by name and link, the name of the new recipe, what stays, what
  changes, what is dropped, and why;
- the open decisions as questions in plain words: what the thing does, what goes wrong for a
  person in each option, and how the old one does it;
- **the person's own to-do list**, so that they can work in parallel: each connection to
  authorize (which account, which rights, read from the calls the old recipe makes), access to
  ask other people for, properties that need a value, addresses to create in the sending
  system, files to share with the account a connection signs in as.

Prefer the simple design: no check that an existing step already makes, and no branch for a case
nobody has seen.

## 3. Build in Dev

The `workato-recipe-edit` skill applies in full. In addition:

- A new recipe is built with the builder, or composed as raw JSON and imported (observed:
  `docs/knowledge/workato/recipe-builder-traps.md`, "Recipes from raw JSON").
- Each external system gets a connection in the new project, or one of the shared project,
  created empty for a person to authorize (`workato-assets`).
- Ids, hosts, channels and thresholds of the old recipe become project properties or named
  recipe variables. A credential the old recipe read from a property moves into a connection.
- Masks, the Jobs view, and a description that describes only this recipe (rules **Sensitive
  data stays out of job history**, **A recipe has a Jobs view**, **A description describes**).
- The new recipe stays stopped. Lint it, then have it read by someone who did not build it
  (`recipe-review`).
- Docs in the same task: the doc of the new recipe, and in the doc of the old one its new
  status and a link to its replacement. The comparison of the two belongs in these docs, never
  in a text in Workato.

## 4. Release and switch

Each step on a person's word, from the main conversation (rule **One writer**).

1. **Deploy** (`workato-prod-deploy`). A recipe new to Prod arrives stopped. Fill the properties
   in Prod; a person authorizes the connections. Prove each connection with a real call before
   anything starts: its `success` status proves nothing (`workato-assets`).
2. **Inbound events.** Give the replacement an address of its own and leave the old one as it
   is, so that the recipe state alone decides which side acts
   (`docs/knowledge/workato/platform-notes-queueing.md`, "Switching from one recipe to its
   replacement").
3. **Switch one pair at a time.** Stop the old recipe, check that none of its jobs is still
   running, then start the replacement, callees before callers (`workato-start-stop`). What
   arrives between the stop and the start can be lost: say what that is.
4. **Keep the old recipe stopped.** A recipe that starts or calls it would bring it back: skip
   that call step, and the IF around it, in every running caller.
5. **Write the way back next to the switch:** stop the replacement, undo the skip, start the old
   recipe. A switch of several recipes gets a runbook in `docs/<project-slug>/runbooks/`.

## Afterwards

- The first real jobs are the proof. Do not start a test run on your own (rule **No jobs on your
  own**); say which job would prove what.
- Hand back: the table of old and new recipes with links, what improved and what was dropped,
  what is left on the person's list, and what is not proven yet.

## This workspace

If `workato/workspaces/<workspace>/notes/recipe-replacement.md` exists, read it before you act:
it holds what this workspace adds to this procedure.
