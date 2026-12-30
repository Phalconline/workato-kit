# Rows of a data table from outside a recipe

The rules of `../SKILL.md` hold here too: list the recipes that use the table first, and never quote
a row beyond what the task needs.

Rows from outside a recipe go through the record API of data tables, which lives on a host of
its own (documented: <https://docs.workato.com/workato-api/data-tables.html>).
`scripts/wk_api.py` reaches it with `--data-tables`; the table is named by the UUID the API
shows for it, not by the numeric id a recipe step holds. A query only reads:

```bash
scripts/wk_api.py dev POST /tables/<uuid>/query --data-tables --json '{"limit": 5}'
```

Creating, changing or deleting a row needs `--write` and a request that asks for that change.
Read the rows back afterwards, and keep them out of the repository and out of chat.

## Many rows from one CSV file

Many rows go in as one file (documented, same page, "Record import APIs"), when the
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
