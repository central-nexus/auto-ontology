# Local Compose against the opsdb copy

Repeatable local setup for `FORK-01`. Variable names only. This file has no
passwords, API keys, tokens, or Ctnx hostnames.

The app store and the opsdb copy are two databases on the host Postgres that
is already published on port `5432`. Compose does not start the bundled
Postgres or pgAdmin. `docker-compose.yml` is not modified. The machine-local
override and `.env` stay gitignored.

## Settings (`.env`, gitignored)

Copy [`.env.example`](../../../.env.example) to `.env` when the file is missing.
Set these before the first ingest:

| Variable | Local value |
| --- | --- |
| `POSTGRES_HOST` | `localhost` on the host. Containers override this; see below. |
| `POSTGRES_PORT` | `5432` |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` | Login for the app database. |
| `POSTGRES_DATABASE` | `auto_ontology` |
| `APP_URL` | `http://localhost:3000` |
| `AUTH_SECRET` | Local auth secret. |
| `AUTO_ONTOLOGY_ADMIN_EMAIL` / `AUTO_ONTOLOGY_ADMIN_PASSWORD` | Bootstrap admin. |
| `REASONING_ENDPOINT` / `REASONING_MODEL` / `REASONING_API_KEY` | DeepSeek chat (ADR-0001). |
| `NON_REASONING_ENDPOINT` / `NON_REASONING_MODEL` / `NON_REASONING_API_KEY` | Same DeepSeek chat triplet. |
| `EMBED_ENDPOINT` / `EMBED_API_KEY` | DashScope compatible-mode embeddings (ADR-0001). |
| `EMBED_MODEL` | `qwen3.7-text-embedding` |
| `EMBED_DIMENSIONS` | `2048` |
| `EMBED_BATCH_SIZE` | `20` |

`2048` is one of the widths `qwen3.7-text-embedding` accepts, and it is the
width of the pgvector columns (`halfvec(2048)`). `20` is the DashScope batch
cap. Both must be set before the first ingest; changing `EMBED_DIMENSIONS`
after vectors exist does not resize the column.

Leave `CONNECTION_STRINGS` unset. Ingestion uses that variable whenever it is
set, and an env URL cannot carry a schema or table filter. With it unset, both
ingestion and query resolution use the UI connection below.
`GET /api/connections/source` returns `false`.

Optional local names, not read by the application, so the read-only password
is not typed into the shell history twice:

- `OPSDB_READER_USER` — `opsdb_reader` on this machine
- `OPSDB_READER_PASSWORD` — password for that role

## Compose override (`docker-compose.override.yml`, gitignored)

Put the bundled `postgres` service on profile `bundled` and `pgadmin` on
profile `manual`, so `docker compose up` does not start them. For
`auto-ontology-migrate`, `frontend-migrate`, `ingestion-service`,
`auto-ontology`, and `auto-ontology-frontend`:

- set `POSTGRES_HOST` to `host.docker.internal` and `POSTGRES_PORT` to `5432`
- add extra host `host.docker.internal:host-gateway`

`host.docker.internal` is Docker's alias for the host, not a Ctnx hostname.
On the migrate, ingestion, and backend services, replace `depends_on` so they
do not wait for the bundled Postgres (`!override`). The frontend still waits
for a healthy backend and a successful `frontend-migrate`.

## Read-only role on the opsdb copy

On this machine the copy is the database named `postgres` (the same server as
`auto_ontology`). Broker-core and Enfusion report tables are in schema
`public`. The Postgres connector ignores a connection's `schemas` allowlist
(only Databricks, Snowflake, Kyuubi, Trino, and BigQuery honor it), so the
role grant is what keeps other schemas out.

```sql
CREATE ROLE opsdb_reader LOGIN PASSWORD '<OPSDB_READER_PASSWORD>';
GRANT CONNECT ON DATABASE postgres TO opsdb_reader;
GRANT USAGE ON SCHEMA public TO opsdb_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO opsdb_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT ON TABLES TO opsdb_reader;
```

Do not grant `INSERT`, `UPDATE`, `DELETE`, or any schema other than `public`.
A write as this role fails with `permission denied`.

## Start

```bash
docker compose up -d --build
```

`.env` is loaded with `env_file`. After editing it, recreate containers so
the new values are picked up:

```bash
docker compose up -d --build --force-recreate
```

`auto-ontology-migrate` (Alembic, schema `public`) and `frontend-migrate`
(Prisma, schema `frontend`) both exit 0.

```bash
docker compose ps -a
docker compose logs --tail=50 auto-ontology-migrate frontend-migrate
```

## UI connection

`http://localhost:3000/` redirects to `/login` until there is a session.
`/login` is the sign-in page. Sign in as `AUTO_ONTOLOGY_ADMIN_EMAIL`.

Create the connection through the Next.js gateway (`:3000`), never FastAPI
`:3001`. `POST /api/connections/test` must return `success: true` (Postgres
returns an empty schema list from the test; that is expected). Then
`POST /api/connections` with:

| Field | Value |
| --- | --- |
| `type` | `postgresql` |
| `host` | `host.docker.internal` |
| `port` | `5432` |
| `user` | `opsdb_reader` |
| `password` | `OPSDB_READER_PASSWORD` |
| `database` | `postgres` |
| `schemas` | `["public"]` (stored; not enforced by the Postgres connector) |
| `table_allow_regex` | see the pattern below |

```text
^(broker_(activity|balance|position|borrow)_report|enfusion_)
```

The allow regex is `ctnx-ontology`'s broker-core pattern
(`BROKER_CORE_PATTERN` in `ctnx-ontology/src/ontology_generator/coverage.py`:
`broker_activity_report`, `broker_balance_report`, `broker_position_report`,
`broker_borrow_report`) plus Enfusion tables (`enfusion_`). No deny regex is
required on this copy: the role cannot use other schemas, and the allow regex
drops the other `public` tables. Creating the connection starts ingest.
Ingest deletes catalog schemas and tables that the filter no longer returns.

## Checks

```bash
curl -s -o /dev/null -w '%{http_code}\n' \
  http://localhost:3000/.well-known/oauth-authorization-server
```

Expect `200`.

With an admin session (or `x-api-key`) on `:3000`:

- `GET /api/connections/source` → `false`
- `GET /api/connections` → one credential-free connection (`password` absent)
- `GET /api/datasources/dbs` → the opsdb copy, one schema
- `GET /api/schemas/{db_id}` → `public`
- `GET /api/tables/{schema_id}` → only broker-core and Enfusion tables
- `GET /api/semantic-compilation/status` → JSON with `"calculated": true`

`calculated` is true when any Term exists. The master switch
`semantic_compilation_enabled` is stored `false` on this instance
(Settings → Management), so the scheduler stays idle and does not start a new
compile. This runbook does not turn that switch on.

Compatibility tests, from the repo root:

```bash
uv run pytest auto_ontology/utils/tests/test_embedding.py \
  auto_ontology/utils/tests/test_llm_invoke.py \
  auto_ontology/vdb/tests/test_dimensions.py -q
```

## Result on this machine (2026-12-09)

- `docker compose up -d --build --force-recreate` succeeded. Both migrate
  containers exited 0. Alembic was already at head. Prisma reported the
  `frontend` schema already in sync.
- Running containers have `EMBED_MODEL=qwen3.7-text-embedding`,
  `EMBED_DIMENSIONS=2048`, `EMBED_BATCH_SIZE=20`, and `CONNECTION_STRINGS`
  unset. Those embedding settings were in `.env` before this ingest. The
  vector columns were already `halfvec(2048)`.
- Admin sign-in returned HTTP 200, role `admin`.
- `POST /api/connections/test` returned `success: true`.
- Ingest kept 176 of 199 visible `public` tables, deleted the other nine
  catalog schemas, and finished with 176 tables and 4986 columns.
  `GET /api/tables/{schema_id}` returned 62 `broker_activity_report*`,
  37 `broker_balance_report*`, 30 `broker_position_report*`,
  9 `broker_borrow_report*`, and 38 `enfusion_*` tables, and nothing else.
  `enfusion_position_report_general` and
  `enfusion_activity_blotter_report` are present.
- An `INSERT` as `opsdb_reader` failed with `permission denied`.
- OAuth discovery returned HTTP 200.
- `GET /api/semantic-compilation/status` returned
  `calculated: true`, `running: false`. Last successful compile was
  2026-12-02, before the switch was stored off.
- `uv run pytest` on `test_embedding.py`, `test_llm_invoke.py`, and
  `test_dimensions.py`: 83 passed.
