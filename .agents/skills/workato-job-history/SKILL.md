---
name: workato-job-history
description: Read and analyze Workato job history and logs. Use when given a link to a job, when asked when a recipe last ran, who calls a recipe, why a job failed, what happened in Prod over a period, or who stopped, started or edited something, and before a job is repeated. Covers the sources of job data, reading a job from its link, how much to read, the caller seen in job titles, redaction of personal data and what may be quoted in docs.
---

# Job history and logs

Every source below only reads. A `wk` command names the profile of the environment you ask
about: `environments.dev.profile` or `environments.prod.profile` of the registry (for example
`acme-dev`, `acme-prod`). Recipe ids differ per environment: take the Prod id from the Prod copy's
`index.json` or from `prod_recipe_id` in the recipe doc.

## Sources

**The Workato MCP server: `job_list` and `job_get`.** They need no browser session. The server
acts in the environment it was authorized for, which is Dev in this repository, so it shows Dev
jobs. Observed for recipes called through the callable-recipes trigger: their job titles carry
the caller as `Calling recipe ID=<n>`, which makes job history an empirical index of who calls
such a recipe. Not verified for recipe functions.

**`wk` per recipe**, in either environment:

```bash
wk -p <prod-profile> recipes jobs <recipe id> --status failed --limit 20 -j
wk -p <prod-profile> recipes jobs get <recipe id> <job id> -j
```

The second command returns one job with its step traces.

**A window of Prod:**

```bash
scripts/prod_jobs_report.py --since <ISO 8601 time>
```

`<ISO 8601 time>` has the form `2030-01-31T08:00:00Z`. The script reads with the Prod profile of
the registry: the jobs of every recipe in the window, the failing step of each failed job and the
audit log (starts, stops, edits, connection changes). `--until` ends the window (default: now);
without `--since` the window is the 24 hours before it. It replaces e-mail addresses in titles
and errors with `<user>` and writes one JSON file into `tmp/wk/prod-jobs/` (`--out` takes only a
file under `tmp/`). Each job keeps the `calling_recipe_id` and `root_recipe_id` fields of the
API's job list, empty when Workato does not fill them. A recipe whose jobs could not be read is
listed under `errors` and the run goes on.

**The audit log** answers who stopped, started or edited something:

```bash
wk -p <prod-profile> workspace audit-log --since <ISO 8601 time> -j
scripts/wk_api.py prod GET /activity_logs
```

Observed: a recipe's `updated_at` does not date a start or a stop
(`docs/knowledge/workato/recipe-builder-traps.md`).

**The web app's job endpoint**, `<app_url>/web_api/recipes/<recipe id>/jobs` in a browser that is
signed in to Workato. Observed: it gives the `calling_recipe_id` and `root_recipe_id` fields and
the `error` body of each job. It belongs to the web app, is not part of the public API and can
change without notice. `app_url` is in the registry.

## From a job link

Observed: the address of a job page in the web app has the form
`<app_url>/recipes/<recipe id>/job/<job id>`. It names the recipe and the job, not the
environment. A recipe id listed in `workato/workspaces/<workspace>/projects/<slug>/index.json` is
a Prod id; otherwise look for it in Dev. Then read the job with the profile of that environment:

```bash
wk -p <prod-profile> recipes jobs get <recipe id> <job id> -j
```

To see everything that happened around one event, start at the linked job and follow it both
ways: the jobs of the recipes it called, and its caller.

Who changed something in another system (an assignment, a record, a setting) is in that
system's own log. The audit log of Workato covers Workato only. Say which log you read, and when
you could not read one, say that instead of guessing.

## How much to read

- Read the newest 20 jobs of a recipe unless the person names another number, and say what you
  left unread.
- A recipe that runs monthly or quarterly needs a longer window instead: the same error on
  every run of a rare schedule is a finding that one week never shows.
- One failure and a failure that repeats are different findings. Group failed jobs by the step
  that failed and its error before you report them.
- **A job record may not be the whole job.** Documented
  (<https://docs.workato.com/en/recipes/jobs.html>): a workspace without full loop visibility shows
  only the last iteration of a loop. Observed: a long list or a long text can come back cut. Do
  not add up a job from such a step, and say what the record leaves out.

## Before you name a cause

- Read the input, the output and the error of the step that failed, then the recipe JSON around
  it.
- A status or a field of another system means what that system says it means. Check its
  documentation or its own log before you call the recipe wrong.
- Say what you verified and what you conclude from it (rule **Verified or assumed** of
  `AGENTS.md`).

## Reading a job

- A job can end as `succeeded` although a step inside a Handle errors block failed and the
  on-error branch ran (not stated in Workato's documentation:
  `docs/knowledge/workato/platform-notes-error-handling.md`, "Final job status"). When the
  question is whether something really happened, read the step outputs of the job (`job_get`,
  `wk recipes jobs get`), not only its status.
- Not verified: in a job list of the MCP server, `job_count` is the lifetime count and
  `job_scope_count` the count of the filtered window.

## What may be written down

- Job titles and error texts can contain personal data, such as the e-mail address of a
  customer or a user. Never copy it into a tracked file; write `<user>` when you quote an error
  (**Real people stay out**). `scripts/prod_jobs_report.py` replaces e-mail addresses only: a
  name or another identifier in a title is yours to redact.
- Docs give dates of runs, never run counts: quote neither `job_count` nor `job_scope_count`.
- Raw job dumps and your working notes go to `tmp/`, for example
  `tmp/analysis/<YYYY-MM-DD>-<topic>/`. Only the conclusion goes into `docs/`, redacted.

## The answer

Answer the question in the first line: yes or no, who, when, how often (rule **Answer first**).
Then the evidence: each recipe by name with a link, each job as a link, the step that failed in
plain words, the error with personal data written as `<user>`. Then what you could not see: a
job whose data has aged out, a log you had no access to.

## Before a ticket

When the workspace switched the Atlassian server on, load `triage-issue` before you propose or
file a ticket for a failure: it searches for one that already covers it. Add what you found to
that ticket instead of opening a second one.

## Do not

- Do not repeat a job (`wk recipes jobs retry`) and do not start a recipe to produce one, unless a
  person asked for that run (**No jobs on your own**). If a run would prove something, say what it
  would prove and ask.
- When a person asks for a repeat, say what it does before you run it: it uses the latest
  version of the recipe, so an edit or a deployment made since applies, and a repeated job of a
  recipe function runs alone, with nothing returned to its old caller (observed:
  `docs/knowledge/workato/recipe-builder-traps.md`, "Repeating a job").

## This workspace

If `workato/workspaces/<workspace>/notes/workato-job-history.md` exists, read it before you act:
it holds what this workspace adds to this procedure.
