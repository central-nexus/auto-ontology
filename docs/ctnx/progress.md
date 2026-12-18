# Progress: auto-ontology (Ctnx fork)

## Current state

Fork branch `dev` (`origin/dev` at `28e8a5e60`) sits 2 commits ahead of
`upstream/main` (`d1bc33e45`, NVIDIA Auto Ontology v1.4.0) with DeepSeek chat
and DashScope/Qwen embedding compatibility (ADR-0001) and Ctnx design-system
UI theming (ADR-0002). `FORK-01` is done: local Compose is up against the
host Postgres, with a UI-managed read-only connection scoped to broker-core
and Enfusion tables in `public` (176 tables). `EMBED_DIMENSIONS=2048` and
`EMBED_BATCH_SIZE=20` match `qwen3.7-text-embedding` (distinct from
`ctnx-retrieval`'s `qwen3.7-text-embedding-flash`; keep vector stores
separate). `FORK-02` is done: the regenerated native YAML (0 SQL
attributes; prose metrics are terms with column attributes) imported with
HTTP 200 and `conflicts: []`. `GET /api/terms` lists 46 represented terms.
Six terms with empty `represents` are stored and omitted from that list and
from the scoped export. That import also created 8 catalog tables and 237
columns that `replace` does not remove. `FORK-03` added 10 spine terms on
top of those 46: `Fund`, `Strategy`, `PM`, `Book`, `Position`, `Trade`,
`Instrument`, `Counterparty`, `RiskMeasure`, and `Limit` are on the Enfusion
position, trade, and PM-map columns. Pod has no table in this copy. Scoped
export SHA-256
`05d654caefd680e42e7eaeb2036b727a1205718a592cfc281631c19fdbd265b2`.
`FORK-04` added measure, currency, and availability tags plus 11 validated
SQL attributes on the priority metrics. `FORK-07` adds
`AUTO_ONTOLOGY_MCP_SEMANTIC_ONLY` and removes `chat:use` from the viewer
role so a retrieval token cannot open fork chat.
ADRs `0003`–`0005` are **Accepted**.
`semantic_compilation_enabled` is stored `false`; status `calculated` is
`true` because Terms already exist.

## Milestones

| Milestone | Status | Notes |
| --- | --- | --- |
| M0 Memory system | done | `project_context.md`, `docs/ctnx/{adr/,progress.md,building_plan.md}` created without modifying upstream docs/skills |
| M3 Semantic layer online | done | `FORK-01` through `FORK-07` done; 21 live represented terms patched with 15 propagated ancestor aliases + `Broader:` lines for `ONT-07` live verification |
| M4 Data Analyst end to end | in progress | `FORK-05` and `FORK-07` done. OAuth discovery now returns the Auto Ontology authorize URL; the browser sign-in is still to be completed |

## In progress

- None. `FORK-07` is done.

## Next up

- `FORK-08`: rehearse an upstream merge and record the conflict checklist. Live harness OAuth is still open and does not block that rehearsal.

## Blockers / open questions

- **DeepSeek harness MCP auth:** does the DeepSeek harness support MCP OAuth2
  discovery (`/.well-known/oauth-authorization-server`), or does it require a
  different auth mode? (Blocks `FORK-07`, M4.)
- **Internal inference endpoint hostname:** if Ctnx runs models behind an
  internal OpenAI-compatible gateway whose hostname is not `*.deepseek.com` or
  DashScope, ADR-0001's host-based detection needs an explicit provider/protocol
  env override.
- **Owner groups & certification roster:** the four groups exist. Which
  production accounts join them is still open. A local viewer
  (`fork-risk-owner@example.com`) is in Risk only, for the PATCH check.
- **Tag preservation across `replace=true` model imports:** `model_interchange`
  does not serialize `tag` rows, so ADR-0004 tags must be re-applied via
  `Settings → Rules` or an idempotent post-import script.

## Recent log

- **2026-12-16, Builder:** Added the interactive semantic-serve workflow at `.archify/workflow-20261216-1235/workflow.html` (model import through the gateway, then read-only MCP). Upstream README was not edited. No product code. No commit.

- **2026-12-10, Builder:** DSH never opened the Auto Ontology login because
  protected-resource metadata advertised the site origin while Better Auth's
  issuer is `{origin}/api/auth`, and the path-form OIDC document has no
  `jwks_uri`. The MCP now advertises `http://localhost:3000/api/auth` for a
  loopback API URL. The source tree serves that issuer's RFC 8414 document at
  `/.well-known/oauth-authorization-server/api/auth`. The running frontend
  image does not contain that route yet, so its `routes-manifest.json` rewrite
  points the path at the existing origin document; recreating the container
  from the current image drops that rewrite until the image is rebuilt.
  `discoverAuthorizationServerMetadata` and a client `auth()` call both reach
  `http://localhost:3000/api/auth/oauth2/authorize`. Semantic MCP was restarted
  on `:3003`. The browser sign-in itself was not completed. No commit.

- **2026-12-09, Architect / Builder:** Non-destructively synced 15 propagated
  ancestor aliases (`F&O`, `OTC`, `broker activity`, `collateral`, `custody`,
  `derivatives`, `futures`, `holdings`, `inventory`, `listed options`, `margin`,
  `portfolio swap`, `swap`, `synthetic exposure`, `total return swap`) and
  `Broader:` lines onto 21 live represented terms via `PATCH /api/terms/{id}`
  (avoiding `replace=true` so `FORK-03` spine terms, `FORK-04` 11 SQL
  attributes + tags, and `FORK-05` 41 endpoint links stayed intact). Scoped
  export SHA-256: pre-patch
  `5f1e9b1cc879a65736905463e81dd3bea0371a8fb3c34f2deb95193a030c0c42` →
  post-patch
  `a3d6f72fcde7c56342e4dd9c3c29510568ab1adf7b14bf2017d7b1780962a35d`. Live
  `ctnx-retrieval eval --use-fork-semantics` verified against `:3000`
  (`0.727 / 0.932 / 0.977` EN on DashScope `qwen3.7-text-embedding-flash`,
  strictly improving over `0.705 / 0.886 / 0.977` cards-only). Ephemeral
  verification tokens revoked (HTTP 200). No upstream code edited. No commit.
  Next: `FORK-08` and M4 (`PLG-06`).

- **2026-12-09, Builder:** Finished `FORK-07`.
  `AUTO_ONTOLOGY_MCP_SEMANTIC_ONLY=true` drops `ask_question` and the
  handshake text that names it. Unset or `false` still registers all 9
  tools. `cd mcp && uv run pytest -q`: 92 passed. The packaged icon now
  matches `frontend/public/favicon.svg`, which is what
  `test_icon_matches_the_frontend_favicon` checks. Ruff check and format
  check passed. Viewer accounts no longer have `chat:use`
  (`frontend/auth/access.json` and
  `auto_ontology/server/users/access.json`). Local account
  `fork-retrieval@example.com`: `GET /api/terms` 200, SQL-attribute create
  403, chat completions 403. The frontend image was rebuilt so that
  permission is what `:3000` enforces. The harness manifest
  `ctnx-agent-plugins/manifests/mcp/semantic.yaml` already allowlists the
  8 read tools and denies `ask_question`. A live OAuth session was not
  opened. Next: `FORK-08`.

- **2026-12-09, Builder:** Finished `FORK-06`. Created groups Risk, Treasury,
  Ops, and Finance. Their group role is `admin` so a member can edit rows
  the group owns; the checked account is a viewer. That viewer PATCHed
  `description_certified` on `RiskMeasure` (HTTP 200, then cleared) and
  received HTTP 403 on Finance-owned `Fund`. Runbook:
  `docs/ctnx/reference/certification-and-publication.md`. Production
  membership is still open. Next: `FORK-07`.

- **2026-12-09, Builder:** Finished `FORK-05`. Linked 41 curated
  `ctnx-data-api` tools to `RiskMeasure`, `Position`, `Trade`, the two PnL
  terms, `Broker FX position`, and `Initial margin requirement`. The
  description block `Governed endpoints:` carries each tool id and
  `empty_is_answer`. Twelve `endpoint:<tool_id>` tags fit the 25-character
  limit; longer names stay in the description. The curated overlay and the
  tools snapshot both list the same 69 names, so no stale card was invented.
  `custom_analysis` has 0 rows. `GET /api/terms?query=VaR` returns
  `Variation margin` because the name filter does not read descriptions.
  `GET /api/terms?query=RiskMeasure` returns the VaR tools. Receipt:
  `docs/ctnx/reference/endpoint-linkage.md`. Next: `FORK-06`.

- **2026-12-09, Builder:** Finished `FORK-04`. Created the measure, currency,
  and availability tags and attached them to the priority terms, with a rule
  per tag and term. Deleted the three rules whose search text was `Position`
  after they also labelled other position-named terms. Appended a `Finance
  attributes:` block to each priority term. Created 11 SQL attributes only
  after `POST /api/sql-attributes/validate` returned 200.
  `GET /api/sql-attributes/{id}` returns `risk_measure_book_dv01`.
  `GET /api/terms?limit=10` is HTTP 200, total 56. A scoped export does not
  contain `measure:snapshot`. `SELECT SUM(book_dv01) FROM
  public.enfusion_position_report_tul_rt_active` still validates. Gap list:
  `docs/ctnx/reference/finance-attributes-and-gaps.md`. No schema edit. Next:
  `FORK-05`.

- **2026-12-09, Builder:** Finished `FORK-03`. Added 10 spine terms and 34
  column attributes by model import (`replace=true`, `embed=false`, HTTP 200,
  `conflicts: []`) without dropping the previous 46 terms. `Position` is
  returned by `GET /api/terms?query=Position`. Approved paths resolve:
  Fund→Strategy, Strategy→Book, Book→PM, Position→Trade, Position→Instrument,
  Trade→Counterparty, Position→RiskMeasure. Fund→Limit has no hop because
  `overdraft_limit` sits on `broker_balance_report_dbs` with no fund column.
  Pod has no column or table in this copy and was not created as an unlinked
  term. Aliases (`BNPP`/`BNP`, `JPM`, `SCB`, `ISIN`, `RIC`, `BBG ticker`) are
  on Term and ColumnAttribute descriptions. `term.synonyms` is null; PATCH
  and model YAML do not write it. Zone `Fund spine`
  `b49b73f9-2d67-4a76-820a-5d2f1d711304`. Semantic graph for the catalog
  database: 56 nodes, 115 links. Scoped export SHA-256
  `05d654caefd680e42e7eaeb2036b727a1205718a592cfc281631c19fdbd265b2`, same
  after re-import. The checked report tables have 0 rows, so fanout is from
  grain. No schema edit, no commit. Tokens revoked. Receipt:
  `docs/ctnx/reference/fund-semantic-spine.md`. Next: `FORK-04`.

- **2026-12-09, Builder:** Finished `FORK-02`. Regenerated
  `export-fork-model --baseline-export` after the exporter stopped emitting
  empty `SqlAttribute.sql` (file SHA-256
  `afbdec34b6fec9cb5f129c9c111dc6245b49e2c81798b189c6b8aeb90ee3145f`; 52 terms,
  104 column attributes, 0 SQL attributes). The scoped backup hash was
  unchanged (`97c52508a8552e36d31f0a637fa2e17cf6b8cdb8187edab281d0166fcc9cc060`).
  Import `replace=true&embed=false` returned HTTP 200, `conflicts: []`, and
  created 8 tables, 237 columns, 52 terms, and 104 column attributes. The 46
  terms that represent tables match the file on name, description, table ids,
  and column attributes. SQL attributes and semantic FKs are empty on both
  sides. Six terms with empty `represents` are stored and left out of the
  scoped export and `GET /api/terms`. `verify-fork-readback` exits 1 because
  the live catalog still has 6 tables the file omits, new rows receive live
  ids, and existing column descriptions stay (#265; 4706 shared columns).
  `GET /api/terms?query=Variation%20margin` returns the term, its column
  attributes return 5 names, and table details list the term. MCP was not
  started. Rollback recreated the 90 backup terms and 2432 column attributes
  with `conflicts: []`; the model was imported again so that layer is what is
  loaded (`GET /api/terms` total 46). The 8 tables and 237 columns remain.
  Pytest: 79 passed with `POSTGRES_*` set. No upstream code, no commit. The
  API token was revoked. Next: `FORK-03`.

- **2026-12-09, Builder:** Stopped `FORK-02` on a missing decision. Format is
  native `auto_ontology` YAML (owner confirmation, `ctnx-ontology` ADR 0006).
  Scoped backup SHA-256
  `97c52508a8552e36d31f0a637fa2e17cf6b8cdb8187edab281d0166fcc9cc060`
  (database `postgres`, 90 terms, 176 tables). `export-fork-model
  --baseline-export` produced 178 tables, 52 terms, 20 empty-`sql` metrics
  (file SHA-256 `9f8faaaa5fc96c5029f52c0b8016870afe1fa43a52a5ac855b4e854d960a2e9b`).
  170 shared tables kept live physical ids. Import with `replace=true` and
  `embed=false` returned HTTP 422 on `BNPP closing notional`; a re-export
  matched the backup hash. Re-importing the backup returned HTTP 200,
  `conflicts: []`, every summary count skipped, and the next export hash
  matched the backup. That re-import stamped `imported_id` equal to `id` on
  the rows the backup names. `GET /api/terms` stayed at 90. MCP was not called. Model-interchange
  pytest: 79 passed with `POSTGRES_*` set. Runbook:
  `docs/ctnx/reference/model-import-runbook.md`. No upstream code, no commit.
  The short-lived API token was revoked. Next: owner decides metric SQL, then
  resume `FORK-02`.

- **2026-12-09, Builder:** Finished `FORK-01`. Gitignored `.env` now leaves
  `CONNECTION_STRINGS` unset. Added local read-only role `opsdb_reader`
  (`SELECT` on `public` only) and a UI connection whose
  `table_allow_regex` is the broker-core report pattern plus `enfusion_`.
  `docker compose up -d --build --force-recreate` succeeded; Alembic and
  Prisma migrate containers exited 0. Ingest kept 176 tables (138 broker-core
  + 38 Enfusion) and dropped the other schemas. Admin sign-in HTTP 200,
  `POST /api/connections/test` success, `GET /api/datasources/dbs` returns
  the database, OAuth discovery HTTP 200, semantic status `calculated: true`
  (`semantic_compilation_enabled` left `false`). An `INSERT` as
  `opsdb_reader` returned `permission denied`. Runbook:
  `docs/ctnx/reference/local-compose-opsdb.md`. Compatibility pytest
  (`test_embedding.py`, `test_llm_invoke.py`, `test_dimensions.py`): 83 passed.
  Did not edit upstream
  `AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/` (outside `docs/ctnx/`),
  `skills/`, or `docker-compose.yml`. No commit. Next: `FORK-02` when
  `ctnx-ontology` exports a model.

- **2026-12-09, Architect:** Owner accepted ADRs `0003`–`0005` (data/config
  first, Tags + description + SqlAttributes for finance attributes/endpoints,
  `AUTO_ONTOLOGY_MCP_SEMANTIC_ONLY=true` + viewer `x-api-key` for retrieval +
  keep upstream OAuth2 on MCP to test with DSH in `FORK-07`) and confirmed
  native `auto_ontology` YAML export from `ctnx-ontology`. Recorded that the
  fork uses `qwen3.7-text-embedding` (distinct dims from `ctnx-retrieval`'s
  `qwen3.7-text-embedding-flash`). Next: Builder starts `FORK-01`.

- **2026-12-08, Architect:** Set up Ctnx memory system for the fork (`project_context.md`,
  `docs/ctnx/adr/README.md`, retroactive ADRs 0001–0002 from commits `cc20bf9a3`
  and `28e8a5e60`, Proposed ADRs 0003–0005, `docs/ctnx/progress.md`, and
  `docs/ctnx/building_plan.md` with tasks `FORK-01`…`FORK-08`). Left all
  upstream docs and `skills/` untouched. Next: owner review of Proposed ADRs
  0003–0005, then Builder starts `FORK-01`.
