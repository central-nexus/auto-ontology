# Model import from ctnx-ontology

Checklist for `FORK-02`. Variable names only. This file has no passwords, API
keys, tokens, or Ctnx hostnames. Keep export YAML in a gitignored directory.
Record SHA-256 hashes in the receipt. Do not commit the YAML.

The interchange format is native Auto Ontology YAML (`data_layer` +
`semantic_layer`). The owner confirmed that on 2026-12-09 (`ctnx-ontology`
ADR 0006). Apache Ossie is a different document shape.

Writes go through the Next.js gateway at `http://localhost:3000`. FastAPI
`:3001` trusts `x-auto-ontology-user-id` and is not the client path. The caller
needs `modelInterchange:export` and `modelInterchange:import` (an admin token).
Mint the token in the UI (user menu → API Tokens) and put it in
`AUTO_ONTOLOGY_API_TOKEN`. A token acts as its owner. Revoke it when the
session is over. Never print the token.

`POST /api/model/import` defaults to `replace=true`. Replacement deletes
in-scope Terms, column attributes, and SQL attributes the file does not name.
The import is one transaction: a 409 or 422 leaves the previous catalog in
place. `embed` defaults to true and calls the embedding endpoint for rows the
import creates. This run used `embed=false` so a validation failure could not
start that job. A later import that is meant to stick should use the default
`embed=true` unless the operator has a separate reason to skip vectors.

Publication order is the one in
`skills/nvidia-ontology-management/references/publication.md`:

1. Scoped export and SHA-256 backup.
2. Build the `ctnx-ontology` file with `--baseline-export` so live physical
   ids are copied (issue #267).
3. Read the file before posting it. Empty `sql` fails the whole import.
4. Import.
5. Re-export the same database ids and compare Terms, column attributes, SQL
   attributes, and semantic FKs.
6. On a mismatch, re-import the backup and confirm the SHA-256.

## 1. Scoped backup

```bash
curl -sf -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" \
  http://localhost:3000/api/datasources/dbs
```

Take the catalog database `id` (this instance has one database). Empty
`databases` in the export body means every catalog database; pass the id you
intend to restore.

```bash
curl -sf -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" \
  -H 'Content-Type: application/json' \
  -o pre-import-export.yaml \
  -d "{\"databases\":[\"$DATABASE_ID\"],\"format\":\"auto_ontology\",\"include_ontology\":false}" \
  http://localhost:3000/api/model/export
sha256sum pre-import-export.yaml
```

`include_ontology` applies only to `format: ossie`. Leave it false.

## 2. Build the fork model from the baseline

From the `ctnx-ontology` checkout, with the merged bundle already built:

```bash
uv run ctnx-ontology export-fork-model \
  --data ontology/dist/bundle.ttl \
  --baseline-export /path/to/pre-import-export.yaml \
  --output /path/to/fork_model.yaml
```

`--baseline-export` copies database, schema, table, and column ids for
`schema.table` names that already exist. It refuses an ambiguous match. Tables
the baseline does not contain stay on the same database id when the baseline
has exactly one database.

## 3. Read the file before import

Count manual SQL attributes whose `sql` is empty. The fork importer parses
`sql` with `validate_sql` and requires a full query that names a catalog
table. An empty string is HTTP 422, and the first failure aborts the
transaction:

```text
SqlAttribute '<name>': SQL parse error: Invalid query syntax or unsupported dialect. Supported dialects: postgres. Last parser error: No expression was parsed from ''
```

Leave those attributes in the file. Posting a copy that drops them would
import a different document from the one `ctnx-ontology` exported, and a
`replace=true` import would delete in-scope compiled Terms the file no longer
names.

Also compare table names with the backup:

- A table only in `fork_model.yaml` is inserted as a catalog row, including
  when the read-only connection never ingested it.
- A table only in the backup stays. Replacement removes semantic rows, and it
  leaves catalog tables in place.
- Shared tables must keep the baseline physical ids. A new id for an existing
  database name is issue #267 and can surface as HTTP 500.

## 4. Import

```bash
curl -sS -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" \
  -F "file=@fork_model.yaml;type=application/x-yaml" \
  -o import-response.json \
  -w '%{http_code}\n' \
  'http://localhost:3000/api/model/import?replace=true&embed=true'
```

HTTP 200 is the success body (`success`, `summary`). `summary.conflicts` is
the per-field list of certified values the import kept. HTTP 409 is
`ModelImportConflict` (`duplicate_payload_id`, `duplicate_payload_path`,
`ambiguous_id`, `identity_path_mismatch`, `natural_name_conflict`,
`integrity_conflict`) and the transaction is rolled back. HTTP 422 is a
validation error, also rolled back. HTTP 503 means another import holds the
lock.

## 5. Re-export and compare

```bash
curl -sf -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" \
  -H 'Content-Type: application/json' \
  -o post-import-export.yaml \
  -d "{\"databases\":[\"$DATABASE_ID\"],\"format\":\"auto_ontology\",\"include_ontology\":false}" \
  http://localhost:3000/api/model/export
```

Compare the post-import file to `fork_model.yaml` on:

- Term id, name, and description
- Column-attribute id, name, description, and `column_id`
- SQL-attribute id, name, description, `sql`, `term_id`, and `sql_column_is`
- Semantic FK triples (`column_attribute_id`, `column_id`, `use_in_join_paths`)

A 200 and a summary count are not parity. Known product limits:

- Issue #250: a semantic FK omitted from the file can remain after
  `replace=true`.
- Issue #265: a matched row can keep its stored properties.
- Issue #267: a different physical id with the same database name can be HTTP 500.

`GET /api/terms?query=<term name>` is the REST call behind MCP `search_terms`.
`GET /api/terms/{term_id}/column-attributes` is `get_term_columns`.
`GET /api/exploration/tables/{table_id}/details` is `describe_table`. MCP
itself is OAuth on `auto-ontology-mcp` and is not part of Compose.

## 6. Rollback

Re-import the backup from step 1, then export again. The second export's
SHA-256 must equal the backup.

```bash
curl -sS -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" \
  -F "file=@pre-import-export.yaml;type=application/x-yaml" \
  -o rollback-response.json \
  -w '%{http_code}\n' \
  'http://localhost:3000/api/model/import?replace=true&embed=false'
```

`embed=false` on the rollback avoids a second embedding pass over rows the
backup already describes. This product has no atomic release rollback. The
backup file is the rollback target, and only a matching re-export shows that
the restore landed.

## Receipt from this machine (2026-12-09)

Scope: catalog database `333ba929-578e-4041-8485-325b4f20a5a6`, name
`postgres`, schema `public`. Pre-import export SHA-256
`97c52508a8552e36d31f0a637fa2e17cf6b8cdb8187edab281d0166fcc9cc060`
(2,409,478 bytes). `GET /api/terms` total was 90. The live export contains
176 tables, 4,986 columns, 2,432 column attributes, 0 SQL attributes, and 0
semantic FKs.

`ctnx-ontology export-fork-model` read `ontology/dist/bundle.ttl` with that
backup as `--baseline-export`. Output SHA-256
`9f8faaaa5fc96c5029f52c0b8016870afe1fa43a52a5ac855b4e854d960a2e9b`:
1 database, 178 tables, 4,943 columns, 52 terms, 21 column attributes, 20
manual SQL attributes, 0 semantic FKs, 0 foreign keys. The database id and
dialect match the live catalog (`postgres`). 170 shared tables and 4,706
shared columns have the same physical ids.

`POST /api/model/import?replace=true&embed=false` of that file returned
**HTTP 422**. Every one of the 20 manual SQL attributes has `sql: ""`. The
parser stopped on the first, `BNPP closing notional`:

```text
SqlAttribute 'BNPP closing notional': SQL parse error: Invalid query syntax or unsupported dialect. Supported dialects: postgres. Last parser error: No expression was parsed from ''
```

The other nineteen empty attributes, in export order, are: `BNPP realized
amount`, `Borrow available quantity`, `Borrow fee / rate`, `Broker activity
net amount`, `Broker cash balance (base currency)`, `Broker commission
(gross)`, `Broker position market value`, `Broker realized PnL`, `Broker
unrealized PnL`, `Daily interest on cash / collateral`, `Excess equity /
margin excess`, `Futures and options fees and commissions`, `Initial margin
requirement`, `Margin call amount`, `Net liquidation value`, `Swap financing
cost`, `Swap mark-to-market`, `Swap reset cash flow`, `Variation margin`.

A scoped re-export after the 422 has the same SHA-256 as the backup.
`GET /api/terms` total stayed 90. No `ModelImportConflict` was returned.
Issues #250 and #265 were not observable, because the transaction did not
commit. The exporter writes `semantic_fks: []`, and the live catalog also has
none.

The backup YAML was then re-imported with `replace=true` and `embed=false`.
HTTP 200, `conflicts: []`, and every summary count was skipped (1 database, 1
schema, 176 tables, 4,986 columns, 90 terms, 2,432 column attributes, 0 SQL
attributes). The following export SHA-256 matches the backup. That checks the
rollback file against the current catalog. It does not undo an applied
ontology import, because that import returned 422.

The re-import does stamp `imported_id` to the live `id` on each matched row
whose `imported_id` was null. After this run that stamp is set on the 1
database, 1 schema, 176 tables, 4,986 columns, 90 terms, and 2,432 column
attributes named in the backup, and `imported_id` equals `id` on each of
those rows. Export YAML still writes `id`, which is why the hash matches.
The `term` table has 139 `source = semantic` rows; 49 of them are not linked
to a table in this database, were absent from the backup, and were left
unstamped. 477 column attributes were likewise outside the backup.

`uv run pytest auto_ontology/server/model_interchange/tests -q` passed
79 tests when `POSTGRES_USER` and the other app-database variables from
`.env` are set. Those tests open the import advisory-lock connection.
`auto_ontology/tests/conftest.py` loads `.env`; this test directory does not.

## Contract adjustments for ctnx-ontology

Blocked until an owner chooses one of these. This repo does not guess, and it
does not change the importer without an Accepted ADR.

1. **Metric SQL.** `ont:formula` is prose. `export-fork-model` stores that
   prose on the SQL attribute description and leaves `sql` empty. The fork
   importer rejects the whole file. Either the exporter emits a full catalog
   query (`SELECT ... FROM public.<table>` using ingested column names) for
   each of the 20 metrics, or an Accepted ADR changes the fork so a manual
   SQL attribute may be stored with a description and `sql_column_is` and an
   empty statement.
2. **Table scope.** Eight bundle tables are absent from the ingested catalog
   and would be created as catalog rows: `broker_activity_report_yuanta_financing`,
   `broker_cash_movement_report_cms`, `broker_closeout_report_jpm_fno`,
   `broker_fee_report_jpm`, `broker_fee_report_ubs`,
   `broker_transfer_report_jpm_fno_eod`, `enfusion_position_report2`,
   `se_short_selling_report_hkex`. Six ingested tables are absent from the
   bundle and would remain: `broker_activity_report_dup`,
   `broker_balance_report_dup`, `broker_borrow_report_latest`,
   `enfusion_activity_report`, `enfusion_balance_report`,
   `enfusion_position_report_ht2`. 237 model columns are absent from the live
   catalog; 280 live columns are absent from the model.
3. **Compiled terms.** None of the 52 exported term names match the 90
   compiled terms. A successful `replace=true` import deletes in-scope
   compiled terms the file does not name. The backup above is the restore
   target for that replacement.
4. **Semantic FKs.** The exporter currently writes an empty `semantic_fks`
   list, so this import cannot be the check for issue #250.
