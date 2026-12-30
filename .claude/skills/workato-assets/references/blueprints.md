# Blueprints

For a workspace that uses the blueprint tools of the Workato MCP server:

- For an existing blueprint, `blueprint_pull` before applying edits.
- Not verified: `blueprint_push` overwrites without a conflict check. Check the saved state in a
  separate session before pushing; if it changed, reload and reapply the edits.
- Not verified: `blueprint_read` alone reads only the session's local copy. After pushing, pull
  the saved blueprint and verify it with `blueprint_read`.
- Report what changed.
