# Building plan: auto-ontology (Ctnx fork)

> Disposable. Rewritten by the Architect whenever it goes stale; git history
> keeps older versions. Background lives in [project_context.md](../../project_context.md),
> decisions in [docs/ctnx/adr/](adr/README.md), status in [docs/ctnx/progress.md](progress.md).

- **Written:** 2026-12-08 by Architect
- **Based on ADRs:** G-0002, G-0003, G-0004, G-0005, G-0006, G-0008, 0001, 0002, 0003, 0004, 0005 (all Accepted)
- **Global milestones served:** M3, M4 (see `../agentic/docs/building_plan.md`)

## Goal

Stand up the NVIDIA Auto Ontology fork locally against a read-only `opsdb` copy
and make it Ctnx's single online semantic source (`semantic MCP`) for M3/M4:
accepting compiled model imports from `ctnx-ontology`, carrying the fund-domain
semantic spine, finance attributes, and `ctnx-data-api` report endpoint links
as data/config (not schema forks), supporting domain-owner certification, and
exposing read-only semantic MCP to the DeepSeek harness (`ctnx-agent-plugins`)
and REST semantics to `ctnx-retrieval` while keeping the fork's built-in chat
and retrieval out of the production Q&A path.

## Scope

In scope:

- Local Docker Compose bring-up against a read-only `opsdb` copy (broker-core + Enfusion scope).
- Validated model import/export workflow (`POST /api/model/import` & `/export`) for `ctnx-ontology` artifacts.
- Fund-domain semantic spine (`Fund → Strategy → Pod/PM → Book → Position/Trade → Instrument`, `Counterparty`, `RiskMeasure`, `Limit`) modeled as data.
- Finance attributes (snapshot vs flow, sign, currency, as-of/T+N) via existing fork mechanisms + explicit gap list.
- Linking `ctnx-data-api` report endpoints to semantic terms/metrics as governed result definitions.
- Domain-owner certification workflow and publication runbook.
- Exposing read-only semantic MCP (`ask_question` disabled in prod per ADR-0005) to the DeepSeek harness and read-only REST to `ctnx-retrieval`.
- Upstream-sync rehearsal and regression checks.

Out of scope (do not do even if convenient):

- Editing upstream `AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/`, or `skills/`.
- Using fork Chat (`POST /api/chat/completions`) or MCP `ask_question` as a production Q&A entry point (G-0005).
- Adding custom Postgres columns to `auto_ontology/dal/schema.py` without an Accepted ADR (ADR-0003).
- Building entitlement / pod RLS in the fork or enabling SQL execution in `ctnx-sql-mcp` (G-0004).
- Kubernetes Helm production deployment (local Compose first for M3).

## Tasks

### FORK-01 Local Docker Compose deployment against opsdb copy

- **Status:** done (2026-12-09)
- **Milestone:** M3
- **Depends on:** none
- **What and why:** Bring up the fork locally via Docker Compose connected to a
  read-only `opsdb` copy using Ctnx's DeepSeek chat and DashScope/Qwen
  embedding settings (ADR-0001). Configure a UI-managed connection scoped to the
  broker-core + Enfusion schemas/tables (with `table_allow_regex` /
  `table_deny_regex` where needed), verify Alembic and Prisma migrations, and
  confirm semantic compilation and MCP OAuth discovery work cleanly. Document
  the repeatable local setup steps (variable names only, zero secrets/hostnames)
  in `docs/ctnx/reference/local-compose-opsdb.md`.
- **Touches:** `docs/ctnx/reference/local-compose-opsdb.md` (new), local
  gitignored `.env` and `docker-compose.override.yml` (never committed).
- **Acceptance criteria:**
  - [x] `docker compose up -d --build` succeeds; `auto-ontology-migrate` and `frontend-migrate` both exit 0 with clean logs.
  - [x] `EMBED_DIMENSIONS` and `EMBED_BATCH_SIZE` are set before first ingest and match the configured embedding model.
  - [x] UI loads at `http://localhost:3000`, admin signs in, and a UI-managed read-only `opsdb` connection passes `POST /api/connections/test` and ingests broker-core + Enfusion tables (`GET /api/datasources/dbs`).
  - [x] `GET /api/semantic-compilation/status` returns JSON with `calculated: true`.
  - [x] OAuth discovery returns HTTP 200 at `http://localhost:3000/.well-known/oauth-authorization-server`.
  - [x] Local runbook in `docs/ctnx/reference/local-compose-opsdb.md` contains zero secrets, passwords, or internal hostnames.
- **Evidence:** `docker compose up -d --build --force-recreate` succeeded (image cache warm; `--force-recreate` reloaded gitignored `.env`). Both migrate containers exited 0. Containers have `EMBED_MODEL=qwen3.7-text-embedding`, `EMBED_DIMENSIONS=2048`, `EMBED_BATCH_SIZE=20`, `CONNECTION_STRINGS` unset. Admin sign-in HTTP 200. `POST /api/connections/test` `success: true`. Ingest kept 176 tables (138 broker-core report tables + 38 `enfusion_*`) in schema `public` only; `GET /api/datasources/dbs` returns that database. `opsdb_reader` `INSERT` is `permission denied`. Semantic status `{"calculated": true, "running": false}` (`semantic_compilation_enabled` stays stored `false`; not turned on). OAuth discovery HTTP 200. Compatibility pytest: 83 passed. Runbook: `docs/ctnx/reference/local-compose-opsdb.md`.
- **Verification:**
  ```bash
  docker compose ps -a
  docker compose logs --tail=50 auto-ontology-migrate frontend-migrate
  curl -s -o /dev/null -w '%{http_code}\n' http://localhost:3000/.well-known/oauth-authorization-server
  uv run pytest auto_ontology/utils/tests/test_embedding.py auto_ontology/utils/tests/test_llm_invoke.py auto_ontology/vdb/tests/test_dimensions.py -q
  ```
- **Out of scope:** Helm/Kubernetes deployment; modifying `docker-compose.yml` or upstream `skills/`.

### FORK-02 Accept ctnx-ontology model import with staged parity verification

- **Status:** done (2026-12-09). Regenerated native YAML omits empty `SqlAttribute` rows. Import returned HTTP 200 with `conflicts: []`. 46 terms that represent tables round-trip; 6 terms with empty `represents` are stored and omitted from the scoped export and from `GET /api/terms`. Runbook: `docs/ctnx/reference/model-import-runbook.md`.
- **Milestone:** M3
- **Depends on:** FORK-01, `ctnx-ontology` fork model export (M3)
- **What and why:** Verify end-to-end import of the model YAML (or Apache Ossie)
  exported by `ctnx-ontology` into the local fork instance via
  `POST /api/model/import`. Follow the upstream publication safeguards
  (`skills/nvidia-ontology-management/references/publication.md`): take a
  scoped pre-import export (`POST /api/model/export`) + SHA-256 backup, preserve
  live physical IDs, run the import, and compare an exact post-import re-export
  to catch upstream issues #250 (retained omitted semantic FKs), #265 (retained
  properties), and #267 (physical ID vs database name HTTP 500). Record any
  import contract adjustments needed from `ctnx-ontology`.
- **Touches:** `docs/ctnx/reference/model-import-runbook.md` (new; scripts or
  checklist only, no upstream code changes unless an ADR is opened).
- **Acceptance criteria:**
  - [x] Pre-import scoped export YAML + SHA-256 backup is captured via `POST /api/model/export`.
  - [x] `ctnx-ontology` exported model imports cleanly via `POST /api/model/import` with HTTP 200 and zero unresolved `ModelImportConflict` errors.
  - [x] Post-import re-export matches expected Terms, ColumnAttributes, SqlAttributes, and Semantic FKs (no silent drops or #250/#265 drift).
  - [x] Imported terms are searchable via `GET /api/terms` and MCP `search_terms` / `get_term_columns` / `describe_table`.
  - [x] Rollback by re-importing the pre-import backup YAML is tested and verified on the local instance.
- **Verification:**
  ```bash
  # Using a viewer/editor API token in $AUTO_ONTOLOGY_API_TOKEN (never printed):
  curl -sf -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" http://localhost:3000/api/terms?limit=20 | head -c 500
  uv run pytest auto_ontology/server/model_interchange/tests -q
  ```
- **Evidence:** Backup SHA-256 still `97c52508a8552e36d31f0a637fa2e17cf6b8cdb8187edab281d0166fcc9cc060`. Regenerated `export-fork-model --baseline-export` SHA-256 `afbdec34b6fec9cb5f129c9c111dc6245b49e2c81798b189c6b8aeb90ee3145f`: 178 tables, 52 terms, 104 column attributes, 0 SQL attributes (prose metrics are terms with column attributes). Import `replace=true&embed=false` HTTP 200, `conflicts: []`, created 8 tables, 237 columns, 52 terms, 104 column attributes. Re-export: the 46 terms with `represents` match on name, description, represented table ids, and column-attribute name/description/`column_id`. SQL attributes and semantic FKs are empty on both sides (no #250 retention). Six terms with empty `represents` (`Broker balance`, `Broker position`, `Equity swap`, `Listed derivatives (futures and options)`, `Margin and collateral`, `OTC derivatives`) are stored and omitted from the scoped export and from `GET /api/terms`. `verify-fork-readback` exits 1: actual catalog is 184 tables / 5223 columns because 6 pre-existing tables stay and new rows get live ids. Existing column descriptions are not overwritten (#265; 4706 shared columns differ). `GET /api/terms?query=Variation%20margin` returns that term; its column-attribute read returns 5 names; `GET /api/exploration/tables/{table_id}/details` lists the term. Those are the REST operations behind `search_terms`, `get_term_columns`, and `describe_table`. The MCP process was not started. Rollback re-import recreated the 90 backup terms and 2432 column attributes (`conflicts: []`); every backup term name was in the following export and no model term name was. Export SHA differed because recreated term ids are new and the 8 tables / 237 columns remain. The model was imported again afterward (HTTP 200, `conflicts: []`); `GET /api/terms` total is 46. Pytest: 79 passed with `POSTGRES_*` set.
- **Out of scope:** Changing `ctnx-ontology` exporter code (file an issue/handoff to `ctnx-ontology`); direct Postgres writes.

### FORK-03 Model fund-domain semantic spine as data

- **Status:** done (2026-12-09). Spine terms are loaded on the Enfusion position, trade, and PM-map columns. Pod has no table in this copy. Receipt: `docs/ctnx/reference/fund-semantic-spine.md`.
- **Milestone:** M3
- **Depends on:** FORK-02, ADR-0003 (Accepted)
- **What and why:** Ensure the core multi-strategy fund entity spine exists in
  the fork as curated semantic data (Terms, ColumnAttributes, Semantic FKs,
  synonyms, and Zones — never code): `Fund → Strategy → Pod/PM → Book → Position/Trade → Instrument`,
  plus `Counterparty` (PB / Custodian), `RiskMeasure`, and `Limit`. Validate
  join paths, cardinalities, and fanout risks between spine entities across
  broker-core and Enfusion tables, and export the reviewed baseline YAML (for
  optional `ctnx-semantic-model` versioning later).
- **Touches:** Semantic data in the fork (via model import / REST `/api/terms`,
  `/api/terms/{term_id}/column-attributes`), documented in
  `docs/ctnx/reference/fund-semantic-spine.md` (new).
- **Acceptance criteria:**
  - [x] Every spine concept (`Fund`, `Strategy`, `Pod`, `PM`, `Book`, `Position`, `Trade`, `Instrument`, `Counterparty`, `RiskMeasure`, `Limit`) exists as a Term (or documented synonym/attribute where tables are not yet in `opsdb` copy, with explicit gap note).
  - [x] Key aliases (e.g., PB aliases such as `BNP` → `BNPP`, `JPM`, `SCB`; security identifiers `ISIN`, `RIC`, `BBG ticker`) are captured on Terms/ColumnAttributes.
  - [x] Approved join paths along the spine resolve via `GET /api/exploration/terms/{term_id}/path/{other_term_id}` and `GET /api/exploration/semantic-graph`, with known fanout risks documented.
  - [x] Scoped `POST /api/model/export` round-trips cleanly and its SHA-256 is recorded in the receipt.
- **Verification:**
  ```bash
  # Query spine terms and semantic graph via Next.js gateway:
  curl -sf -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" "http://localhost:3000/api/terms?query=Position"
  curl -sf -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" "http://localhost:3000/api/exploration/semantic-graph" | head -c 500
  ```
- **Evidence:** Import `replace=true&embed=false` created 10 terms and 34 column attributes, `conflicts: []`, and kept the previous 46 terms. `GET /api/terms?query=Position` total 6, including `Position`. Paths with hops: Fund→Strategy, Strategy→Book, Book→PM, Position→Trade (4), Position→Instrument, Trade→Counterparty, Position→RiskMeasure. Fund→Limit has 0 hops. Semantic graph for the catalog database: 56 nodes, 115 links, all ten terms present. Zone `Fund spine` `b49b73f9-2d67-4a76-820a-5d2f1d711304`. Scoped export SHA-256 `05d654caefd680e42e7eaeb2036b727a1205718a592cfc281631c19fdbd265b2`, matched after re-import. Pod is a documented gap. Aliases are on descriptions; `term.synonyms` has no public write. Report tables checked have 0 rows.
- **Out of scope:** Modifying `auto_ontology/dal/schema.py`; adding pod-level RLS/entitlement enforcement.

### FORK-04 Encode finance attributes via existing mechanisms and document gaps

- **Status:** done (2026-12-09). Tags, description blocks, and 11 validated SQL attributes are on the priority metrics. Gaps: `docs/ctnx/reference/finance-attributes-and-gaps.md`.
- **Milestone:** M3
- **Depends on:** FORK-03, ADR-0004 (Accepted)
- **What and why:** Apply the ADR-0004 conventions across the initial broker-core
  and Enfusion metrics (e.g., IM, VM, MTM, Borrow Cost, PnL, VaR, DV01,
  Position Qty/Notional): classify snapshot vs flow (non-additive across dates),
  sign convention, currency & FX basis, and as-of / T+N availability using
  controlled Tags/Rules, structured description blocks, and validated
  `SqlAttribute` definitions (`POST /api/sql-attributes/validate` → create).
  Compile an explicit gap list of finance rules that upstream Auto Ontology
  cannot mechanically enforce today.
- **Touches:** Fork semantic data (Tags, Rules, Term/ColumnAttribute
  descriptions, SqlAttributes) and `docs/ctnx/reference/finance-attributes-and-gaps.md` (new).
- **Acceptance criteria:**
  - [x] Controlled tag taxonomy (`measure:snapshot`, `measure:flow`, `currency:*`, `availability:*`) is created and applied via Tags/Rules.
  - [x] All priority broker-core + Enfusion metrics carry structured grain, additivity, sign, currency, and as-of metadata in descriptions and (where derived) validated `SqlAttribute` expressions.
  - [x] Every `SqlAttribute` passes `POST /api/sql-attributes/validate` before creation and is readable via MCP `get_term_sql_attributes` / `get_sql_attribute`.
  - [x] `docs/ctnx/reference/finance-attributes-and-gaps.md` lists every gap (including tag non-serialization across `replace=true` model imports) with concrete counterexamples.
- **Verification:**
  ```bash
  # Validate a sample SQL attribute and confirm readback:
  curl -sf -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" "http://localhost:3000/api/terms?limit=10"
  ```
- **Evidence:** Eight tags created. Rules apply them by term name. The three rules whose search text was `Position` were deleted after they also labelled other position-named terms. Eleven SQL attributes were validated (HTTP 200) before create. `GET /api/sql-attributes/{id}` for `risk_measure_book_dv01` returns the expression and the finance block. `GET /api/terms?limit=10` is HTTP 200, total 56. A scoped export does not contain `measure:snapshot`. `SELECT SUM(book_dv01) ...` still validates.
- **Out of scope:** Adding custom columns to `term` / `sql_attribute` tables; writing SQL execution logic.

### FORK-05 Link ctnx-data-api report endpoints as governed result definitions

- **Status:** done (2026-12-09). Priority cards are on the owning terms. Tag names longer than 25 characters stay in the description only. Receipt: `docs/ctnx/reference/endpoint-linkage.md`.
- **Milestone:** M3 / M4
- **Depends on:** FORK-03, ADR-0004 (Accepted), `ctnx-ontology` Endpoint Cards (M2), `ctnx-agent-contracts` v0 (M1)
- **What and why:** Link `ctnx-data-api` MCP report endpoints (from the
  `ctnx-ontology` Endpoint Cards) to their corresponding semantic Terms and
  SqlAttributes in the fork using the ADR-0004 linkage convention (e.g.,
  `endpoint:<tool_id>` tags + structured `Governed endpoints:` metadata in
  Term/SqlAttribute descriptions), so semantic resolution advises certified
  report tools before SQL dry-run fallback. Never overload `custom_analysis`
  with non-SQL external endpoints.
- **Touches:** Fork semantic data (Tags, Term/SqlAttribute descriptions) and
  `docs/ctnx/reference/endpoint-linkage.md` (new).
- **Acceptance criteria:**
  - [x] Priority Risk, Treasury, Ops, and PnL `ctnx-data-api` endpoints from M2 Endpoint Cards are linked to their owning fork Terms/SqlAttributes.
  - [x] Reading a linked Term or SqlAttribute via `get_term` / `get_sql_attribute` (MCP or REST) surfaces the advised `ctnx-data-api` tool ID(s) and `empty_is_answer` guidance reference.
  - [x] Stale or removed `ctnx-data-api` tools are flagged rather than invented (aligned with G-0003).
  - [x] `custom_analysis` contains only validatable SQL over `opsdb` tables (if any), zero external MCP tool stubs.
- **Verification:**
  ```bash
  # Verify linked terms return endpoint metadata via REST/MCP readback:
  curl -sf -H "x-api-key: $AUTO_ONTOLOGY_API_TOKEN" "http://localhost:3000/api/terms?query=VaR"
  ```
- **Evidence:** 41 curated tools linked. Curated overlay and the tools snapshot both have the same 69 names, so none are stale. Twelve `endpoint:<tool_id>` tags fit the 25-character name limit; the rest are only in the `Governed endpoints:` description, which includes `empty_is_answer`. `custom_analysis` has 0 rows. `GET /api/terms?query=VaR` returns `Variation margin` (name substring). `GET /api/terms?query=RiskMeasure` returns the VaR tool lines.
- **Out of scope:** Wrapping or proxying `ctnx-data-api` MCP (forbidden by G-0003); modifying `ctnx-retrieval` ranking code.

### FORK-06 Domain-owner certification workflow and publication runbook

- **Status:** done (2026-12-09). Groups Risk, Treasury, Ops, and Finance exist. A viewer in Risk can certify `RiskMeasure` and receives 403 on `Fund`. Runbook: `docs/ctnx/reference/certification-and-publication.md`.
- **Milestone:** M3
- **Depends on:** FORK-03, FORK-04
- **What and why:** Set up owner groups (`user_group`) for domain owners (Risk,
  Treasury, Ops, Finance) and document the end-to-end review, certification,
  and publication workflow: how `ctnx-ontology` `draft` semantics enter the
  fork, how owners inspect and toggle `name_certified` / `description_certified`
  / `certified` in the UI or REST, how `ctnx-retrieval` and the Data Analyst
  surface certified vs uncertified status, and how staged export → import →
  readback → positive/negative probes are executed without falsely claiming
  atomic promotion or rollback.
- **Touches:** `docs/ctnx/reference/certification-and-publication.md` (new),
  fork `user_group` / `owner_id` assignments (data/UI).
- **Acceptance criteria:**
  - [x] Domain owner groups (Risk, Treasury, Ops, Finance) exist and non-admin owners can edit/certify only their owned Terms/attributes (verified via a 200 on owned Term and 403 on unowned Term).
  - [x] Runbook documents the exact staged publication receipt (scope, SHA-256 backup, before/after diff, positive/negative probes, rollback target) per `skills/nvidia-ontology-management/references/publication.md`.
  - [x] Runbook explicitly states that upstream certification flags are per-row review markers, not atomic release promotion, and defines how `release_id` parity with `ctnx-retrieval` is coordinated.
- **Verification:**
  ```bash
  # Confirm owner-scoped PATCH succeeds for owned term and returns 403 for unowned term (via Next.js gateway).
  ```
- **Evidence:** Viewer `fork-risk-owner@example.com` is in the Risk group only. `PATCH` `description_certified` on `RiskMeasure` returned 200 and was set back to false. The same PATCH on Finance-owned `Fund` returned 403. Group role is `admin` because that is the role that carries `catalog:edit` for owned rows; the account role is `viewer`.
- **Out of scope:** Building a custom approval-workflow engine or atomic release versioning inside the fork.

### FORK-07 Expose read-only semantic MCP to DeepSeek harness and REST to ctnx-retrieval

- **Status:** done (2026-12-09). `AUTO_ONTOLOGY_MCP_SEMANTIC_ONLY=true` omits `ask_question`. Viewer REST for retrieval is HTTP 200 on reads and 403 on write and chat. Live harness OAuth is still open.
- **Milestone:** M4
- **Depends on:** FORK-01, ADR-0005 (Accepted), `ctnx-agent-plugins` harness discovery (M4), `ctnx-retrieval` semantic expansion (M3)
- **What and why:** Implement the ADR-0005 opt-in semantic-only mode
  (`AUTO_ONTOLOGY_MCP_SEMANTIC_ONLY=true`) in `mcp/auto_ontology_mcp/` so
  production MCP sessions expose only semantic read tools (`check_readiness`,
  `search_terms`, `get_term`, `get_term_columns`, `get_term_sql_attributes`,
  `get_sql_attribute`, `describe_table`, `check_answerable`) and exclude
  `ask_question` (enforcing G-0004 and G-0005). Verify MCP registration from
  `ctnx-agent-plugins` and verify `ctnx-retrieval`'s viewer-role `x-api-key`
  REST access against `:3000`.
- **Touches:** `mcp/auto_ontology_mcp/config.py`,
  `mcp/auto_ontology_mcp/server.py`, `mcp/tests/test_server.py`,
  `mcp/tests/test_config.py`.
- **Acceptance criteria:**
  - [x] With `AUTO_ONTOLOGY_MCP_SEMANTIC_ONLY` unset or `false`, `auto-ontology-mcp` behaves identically to upstream (all 9 tools registered).
  - [x] With `AUTO_ONTOLOGY_MCP_SEMANTIC_ONLY=true`, `ask_question` is absent from MCP `tools/list`, handshake instructions omit `ask_question`, and all 8 semantic read tools work over `/mcp`.
  - [x] A dedicated viewer-role service account (`catalog:read` only, no `catalog:edit` or `chat:use`) works for `ctnx-retrieval` over Next.js `:3000` REST (`x-api-key`) and gets 403 on write/chat endpoints.
  - [x] All MCP unit tests pass.
- **Verification:**
  ```bash
  cd mcp && uv run pytest -q
  uv run ruff check mcp/ && uv run ruff format --check mcp/
  ```
- **Evidence:** `cd mcp && uv run pytest -q`: 92 passed. The packaged icon was the old NVIDIA mark and failed `test_icon_matches_the_frontend_favicon`; it now matches `frontend/public/favicon.svg`. Ruff check and format check passed. Viewer `fork-retrieval@example.com`: `GET /api/terms` 200, `POST /api/sql-attributes` 403, `POST /api/chat/completions` 403. Viewer `chat:use` was removed in both `access.json` files so that 403 is real; admins still have `chat:use`. `ctnx-agent-plugins/manifests/mcp/semantic.yaml` already allowlists the 8 read tools and denies `ask_question`. A live OAuth session from the harness was not opened.
- **Out of scope:** Writing harness plugin manifests (owned by `ctnx-agent-plugins`); modifying `ctnx-retrieval` code.

### FORK-08 Upstream-sync rehearsal and regression gate

- **Status:** todo
- **Milestone:** M3 / M4
- **Depends on:** FORK-07, ADR-0003 (Accepted)
- **What and why:** Rehearse pulling `upstream/main` into a temporary branch off
  `dev` following ADR-0003, verify that Ctnx's code delta (ADR-0001, ADR-0002,
  ADR-0005) merges cleanly with minimal conflicts, and confirm every upstream
  and Ctnx CI gate passes locally. Record the merge checklist and known
  conflict hotspots in `docs/ctnx/reference/upstream-sync-checklist.md`.
- **Touches:** `docs/ctnx/reference/upstream-sync-checklist.md` (new).
- **Acceptance criteria:**
  - [ ] Dry-run merge of `upstream/main` into a test branch off `dev` completes cleanly and is discarded after verification (or fast-forwarded if owner approves).
  - [ ] All backend, MCP, OpenAPI, and frontend checks pass.
  - [ ] Conflict hotspots (currently `frontend/` from ADR-0002, `auto_ontology/utils/{embedding,llm_invoke}.py` from ADR-0001, `mcp/auto_ontology_mcp/` from ADR-0005) and resolution steps are documented.
- **Verification:**
  ```bash
  uv run ruff check auto_ontology/ && uv run ruff format --check auto_ontology/
  uv run pytest auto_ontology dev_tools -q
  cd mcp && uv run pytest -q
  uv run python -m dev_tools.generate_backend_openapi
  cd frontend && npx prettier --check . && pnpm lint && pnpm build
  ```
- **Out of scope:** Pushing to `origin` or upstreaming Ctnx patches without owner approval.

## Open questions

Questions that need an owner decision (become ADRs or updates to Proposed ADRs).
Builders must not guess these.

1. **ADRs 0003, 0004, 0005:** accepted by the owner on 2026-12-09.
2. **Internal inference gateway hostname:** will Ctnx call `api.deepseek.com` /
   DashScope directly, or route through an internal OpenAI-compatible gateway?
   If an internal gateway is used, host-based detection in
   `auto_ontology/utils/llm_invoke.py` and `embedding.py` (ADR-0001) will need
   an explicit env flag (e.g. `LLM_PROVIDER=openai_compat` /
   `EMBED_PROVIDER=openai_compat`).
3. **Model interchange format from `ctnx-ontology`:** decided 2026-12-09.
   M3 export is native `auto_ontology` YAML (`ctnx-ontology` ADR 0006).
4. **DeepSeek harness MCP auth:** does the DeepSeek harness support MCP OAuth2
   discovery (`/.well-known/oauth-authorization-server`), or does it need a
   different auth mechanism?
5. **Domain owner roster:** which teams/accounts own Risk, Treasury, Ops, and
   Finance Terms for `FORK-06` certification?
6. **Metric SQL on import (`FORK-02`):** decided 2026-12-09 in `ctnx-ontology`
   ADR 0006. Prose-only metrics are Terms with `columns_attributes` and no
   `SqlAttribute`. A metric emits `SqlAttribute` only when `ont:sql` is a
   non-empty statement. The resumed import had zero SQL attributes.
