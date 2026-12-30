---
name: recipe-review
description: Review a recipe, or a chain of recipes, that was built or changed in Dev, before anyone asks for its deployment. Use for a new recipe, a rebuilt one, a change of logic, and when asked to review or validate recipes one by one. Read-only. Covers what to read, the checklist, what is not a finding, and the shape of the findings.
---

# Review a recipe before it is deployed

A review reads. It edits nothing, starts nothing and runs no job (rules **One writer** and **No
jobs on your own** of `AGENTS.md`). The person who built a recipe reads their own intent into it,
so a review is worth most when someone else does it: the `recipe-reviewer` role, or a person.

## What to read

- The raw JSON of each recipe and its step tree (`workato-recipe-json`):

  ```bash
  scripts/sync_recipes.py dev --recipe <dev recipe id>
  ```

  ```bash
  scripts/render_recipe.py <file.recipe.json> --full
  ```

  Not the builder's rendering, not the builder's own report and not the doc: those are what the
  review checks (observed: `docs/knowledge/workato/recipe-builder-traps.md`, "What the renderings
  hide").
- What the recipe is meant to do: the request, the plan, the ticket. For a recipe that replaces
  an older one, the JSON and the doc of the old one too.
- For a chain: every recipe in it, and every seam. Compare what the caller passes with what the
  callee declares, and what the callee returns with what the caller reads.

## Checklist

**It does what was asked**

- Each requirement has a step that does it. For a recipe that replaces an older one, each thing
  the old one does is kept, changed by a recorded decision or dropped by a recorded decision.
- Nothing is there that nobody asked for: an extra branch, an option, a switch for trial runs.

**It acts on the right records**

- A recipe that selects people or records takes only the ones it should, and its doc says how
  it decides, for example only active accounts.
- An empty result, more than one match and a list longer than one page each have a defined end.
- A recipe that decides by a list in a data table: the doc says what an empty table does, and the
  table has its rows in Prod before the recipe runs there.

**Failures show**

- For each call to another system: what happens when it fails. A caught error leaves a trace a
  person will see, and the job ends as failed when the work was not done
  (`docs/knowledge/workato/platform-notes-error-handling.md`).
- A retry does not repeat a write that must happen once (same page, "Retry scope").
- A variable that an Update variables step changes is declared in the `variables` form;
  otherwise the update does nothing and no error appears (observed:
  `docs/knowledge/workato/recipe-builder-traps.md`, "Variables").

**It does not call once per record without need**

- A call to another system inside a loop runs once per item. Where the connector has a batch
  action for the same work, that is a finding: every successful action counts as a task, and many
  single calls run into rate limits. A note when the list stays short, "fix soon" when it can grow.

**The stored form is what was meant** (observed, same page, "Fields the builder writes wrong")

- The `toggleCfg` of a field that holds a datapill matches a sibling step that works.
- No field holds literal `#{_dp(...)}` text, or an empty `[{}]`, where a value belongs.
- No IF formula starts with `!`.
- Every property datapill names a property that exists, and every call step's `flow_id` is the
  intended recipe and not a copy of it.
- Every connection is one of the recipe's own project or of the shared project (rule
  **Connections stay in reach of a deployment**).

**House rules**

- Masks on every step that holds a credential or personal data of people outside the
  organization, and no credential in a message, a logger step, a job report column, a function
  result or a `catch` message (rule **Sensitive data stays out of job history**).
- No hardcoded id, host, channel or threshold where a project property or a named recipe
  variable belongs (`MAGIC_LITERAL` of the lint).
- A JavaScript step follows `docs/conventions/javascript.md` (rule **A code step can be read**):
  `exports.main` alone tells what the step does, no long data stands above the logic, no number
  or pattern is without a name, and the returned fields match the output schema. A step that this
  change did not touch is not a finding.
- The description says what the recipe does and compares it with nothing (rule **A description
  describes**). Step comments are true.
- The columns of the Jobs tab fit this recipe (rule **A recipe has a Jobs view**).
- The lint is clean, or each finding is explained:

  ```bash
  scripts/lint_recipes.py --recipe <dev recipe id>
  ```

**Around the recipe**

- The repo doc says what the JSON does (`recipe-docs`).
- What Prod needs before a deployment: a property value, a connection to authorize, a table.
- What the deployment restarts, and who calls those recipes (`change-impact-review`).

## Test cases

A Workato test case runs one recipe with mock data for chosen steps and checks the result. Reading
the list is part of the review:

```bash
scripts/wk_api.py dev GET /recipes/<dev recipe id>/test_cases
```

- Say in the review which test cases the recipe has, or that it has none. None is a note, not a
  reason to hold a deployment. A test case is made in the Workato UI, by a person.
- **The review does not run one.** A step without mock data acts on the real system, and the list
  does not show which steps are mocked. Offer the run, and say that a person has to look at the
  mocks in the UI first.
- When a person asked for the run, it is made from the main conversation, never by a reviewer
  role (**No jobs on your own**). The calls are in
  `docs/knowledge/workato/recipe-builder-traps.md`, "A test case runs for real where nothing is
  mocked". Report the status of each test case, the job by its link, and the steps the coverage
  lists as not reached (documented: <https://docs.workato.com/workato-api/test-automation>).
- A passed test case proves the path it took, nothing else.
- Not verified: which Workato plans include test cases. An error on the list is reported as "could
  not be checked", not as "none".

## Not a finding

- A missing Stop job step after "Respond to API request": that step ends the job (observed:
  `docs/knowledge/workato/recipe-builder-traps.md`).
- A path that has not run yet. A review reads the logic; it does not ask for a proof run.
- Anything that `docs/conventions/decisions.md`, the recipe's doc or the last section of
  `AGENTS.md` already settles. Name the decision instead of reopening it.

## The findings

One row per finding, the most serious first:

| Field | What goes in it |
|---|---|
| Severity | blocks the deployment, fix soon, or note |
| Where | the recipe by name and link; the step by what it does (in chat also its number in the Workato UI) |
| What goes wrong | for a person or for data, in plain words, not only the rule that is broken |
| Evidence | the JSON path or the stored value, with personal data written as `<user>` |
| Verified or inferred | read in the JSON, or concluded from it |

No finding without the JSON read. A few real findings are worth more than many doubtful ones,
and "nothing found" is a valid result. End with what you read and what you could not read or
check.

## This workspace

If `workato/workspaces/<workspace>/notes/recipe-review.md` exists, read it before you act: it
holds what this workspace adds to this procedure.
