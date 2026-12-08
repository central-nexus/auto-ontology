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
separate). No `ctnx-ontology` model import or fund-domain semantic spine has
been loaded yet. ADRs `0003`–`0005` are **Accepted**.
`semantic_compilation_enabled` is stored `false`; status `calculated` is
`true` because Terms already exist.

## Milestones

| Milestone | Status | Notes |
| --- | --- | --- |
| M0 Memory system | done | `project_context.md`, `docs/ctnx/{adr/,progress.md,building_plan.md}` created without modifying upstream docs/skills |
| M3 Semantic layer online | in progress | `FORK-01` done. `FORK-02` … `FORK-04`, `FORK-06` (plus part of `FORK-05`, `FORK-08`) remain; `FORK-02` waits on `ctnx-ontology` model export |
| M4 Data Analyst end to end | not started | `FORK-05` (endpoint linkage), `FORK-07` (MCP exposure to harness); waits on `ctnx-agent-plugins` harness discovery & ADR-0005 |

## In progress

- None (`FORK-01` finished).

## Next up

- `FORK-02`: Accept `ctnx-ontology` model import with staged parity verification (waits on that repo's model export).

## Blockers / open questions

- **DeepSeek harness MCP auth:** does the DeepSeek harness support MCP OAuth2
  discovery (`/.well-known/oauth-authorization-server`), or does it require a
  different auth mode? (Blocks `FORK-07`, M4.)
- **Internal inference endpoint hostname:** if Ctnx runs models behind an
  internal OpenAI-compatible gateway whose hostname is not `*.deepseek.com` or
  DashScope, ADR-0001's host-based detection needs an explicit provider/protocol
  env override.
- **Model YAML vs Apache Ossie:** confirm whether `ctnx-ontology` M3 export
  targets native `auto_ontology` YAML (`AutoOntologyModelDocument`) or Apache
  Ossie (`format: ossie`).
- **Owner groups & certification roster:** confirm which Risk, Treasury, Ops,
  and Finance owners will hold `catalog:edit` / owner-group membership in M3
  (`FORK-06`).
- **Tag preservation across `replace=true` model imports:** `model_interchange`
  does not serialize `tag` rows, so ADR-0004 tags must be re-applied via
  `Settings → Rules` or an idempotent post-import script.

## Recent log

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
