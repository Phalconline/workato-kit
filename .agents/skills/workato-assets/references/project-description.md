# The description of a project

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
