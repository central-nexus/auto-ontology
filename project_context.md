# Project context: auto-ontology (NVIDIA Auto Ontology fork)

> Stable Ctnx knowledge for this fork. Update only together with an accepted ADR
> or for factual drift. Status lives in [docs/ctnx/progress.md](docs/ctnx/progress.md);
> tasks in [docs/ctnx/building_plan.md](docs/ctnx/building_plan.md).
>
> **Layout exception:** Upstream `AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/`,
> and `skills/` are owned by NVIDIA upstream (`skills/` syncs to a public
> catalog). Do **not** edit them for Ctnx memory or internal details. All Ctnx
> memory lives here and under `docs/ctnx/`.

## Reading order (Ctnx agents)

1. This file (`project_context.md`): purpose, architecture, Ctnx fork delta, contracts, invariants, commands.
   Interactive Ctnx workflow: [Semantic serve workflow](.archify/workflow-20261216-1235/workflow.html).
2. [docs/ctnx/progress.md](docs/ctnx/progress.md): current state, blockers, recent log.
3. [docs/ctnx/building_plan.md](docs/ctnx/building_plan.md): current tasks (`FORK-NN`).
4. [docs/ctnx/adr/README.md](docs/ctnx/adr/README.md): repo-local decisions; open the ones your task references.
5. Global workspace context (checked out alongside this repo at `../agentic/`):
   `../agentic/project_context.md`, `../agentic/docs/adr/`, `../agentic/docs/agent-workflow.md`.
6. Upstream docs for mechanics: [docs/architecture.md](docs/architecture.md),
   [docs/mcp.md](docs/mcp.md), [DEPLOYMENT.md](DEPLOYMENT.md),
   [CLAUDE.md](CLAUDE.md), and the upstream skills in
   [skills/nvidia-ontology-setup/](skills/nvidia-ontology-setup/SKILL.md),
   [skills/nvidia-ontology-management/](skills/nvidia-ontology-management/SKILL.md),
   [skills/nvidia-ontology-query/](skills/nvidia-ontology-query/SKILL.md).

## Roles (one per session)

- **Architect**: writes `Proposed` ADRs in `docs/ctnx/adr/` and rewrites `docs/ctnx/building_plan.md`. No product code.
- **Builder**: implements one `FORK-NN` task, runs its verification, updates the task status and `docs/ctnx/progress.md`. If a decision is missing or an ADR would be contradicted, stop and record a blocker in `docs/ctnx/progress.md`.
- **Reviewer**: checks a change against acceptance criteria, ADRs, and invariants; records the result in `docs/ctnx/progress.md`.

Only the owner sets an ADR to `Accepted`. Never edit an accepted ADR except its `Status` line; supersede it with a new one.

### End of every session

Add one entry to `docs/ctnx/progress.md` → *Recent log* (date, role, change, verification, next step) and refresh *Current state* if it changed.

### Repo must-knows

- **Branches & remotes:** `origin` is `central-nexus/auto-ontology` (active Ctnx branch: `dev`); `upstream` is `NVIDIA/auto-ontology` (`upstream/main`).
- **Never edit `skills/` with internal details:** `skills/` mirrors to a public NVIDIA catalog; keep staging hostnames, credentials, and internal fund specifics out of `skills/` and all docs.
- **Never call FastAPI `:3001` directly from external clients:** FastAPI trusts `x-auto-ontology-user-id` without verification; all external API and MCP traffic goes through the Next.js gateway (`:3000`).
- **MCP is read-only:** Writes (terms, SQL attributes, model import, certification, compilation) go through Next.js `/api/...` REST endpoints.
- **Fork chat and retrieval are not production Q&A entry points** (G-0005).
- **OpenAPI spec sync:** Any change to a backend `@router` handler (including its docstring) requires regenerating `docs/openapi/backend.json` and `ingestion.json` (`uv run python -m dev_tools.generate_backend_openapi`); frontend spec sync uses `pnpm openapi` (writes both `docs/openapi/auto-ontology-api.json` and `mcp/auto_ontology_mcp/auto-ontology-api.json`).

---

## 1. Purpose and position

This repository is Ctnx's fork of **NVIDIA Auto Ontology** (v1.4.0 base on `upstream/main`). In the Ctnx AI-infra architecture (see `../agentic/project_context.md`, G-0002, G-0005), it serves as the **single online semantic source (`semantic MCP`)** and governance UI:

- **Online serving:** exposes business glossary terms, physical column mappings, derived SQL attributes, table-to-term descriptions, and semantic relationships over read-only MCP (`auto-ontology-mcp`) and authenticated REST (`/api/...`).
- **Offline-to-online handoff:** receives compiled semantic models (native Auto Ontology YAML or Apache Ossie) exported by `ctnx-ontology` via `POST /api/model/import`.
- **Governance:** provides the web UI and REST surface for domain owners (Risk, Treasury, Ops, Finance) to review, certify, and export semantic definitions.
- **Boundary:** the fork's built-in text-to-SQL ReAct chat (`POST /api/chat/completions`, MCP `ask_question`) and internal retrieval are **not** used as Ctnx's production Q&A entry point; production Q&A runs through the DeepSeek harness (`ctnx-agent-plugins`), `ctnx-retrieval` (context MCP), `ctnx-data-api` MCP, and `ctnx-sql-mcp` (dry-run only per G-0004).

**Lifecycle:** active (fork branch `dev`).

---

## 2. Architecture

Full upstream architecture and step-by-step compilation/retrieval pipelines are documented in [docs/architecture.md](docs/architecture.md) and [docs/mcp.md](docs/mcp.md). Summary of how the fork sits in Ctnx infra:

```mermaid
flowchart LR
    ONT["ctnx-ontology (offline compiler)"] -->|model YAML / Ossie via REST| FE["Next.js Web App & API Gateway (:3000)"]
    OWN["Domain owners (UI)"] -->|review & certify| FE
    H["DeepSeek harness (ctnx-agent-plugins)"] -->|MCP (OAuth)| MCP["auto-ontology-mcp (:3003, read-only)"]
    RT["ctnx-retrieval (context MCP)"] -.->|semantic terms / resolution| FE
    MCP -->|HTTPS public API| FE
    FE --> BE["FastAPI Backend (:3001)"]
    BE --> ING["Ingestion & Compilation (:3002)"]
    FE & BE & ING --> PG[("Postgres + pgvector")]
    ING -.->|read-only schema & samples| OPS[("opsdb copy")]
    BE & ING --> LLM["DeepSeek chat / DashScope Qwen embed"]
```

### Module map

| Path | Role |
| --- | --- |
| `auto_ontology/server/` | FastAPI backend (`create_app()` in `__main__.py`), `/api/...` routes (`terms/`, `sql_attributes/`, `model_interchange/`, `exploration/`, `custom_analyses/`, `connections/`, `semantic_compilation/`, `tags/`, `rules/`, `zones/`, `chat/`) |
| `auto_ontology/dal/` | SQLAlchemy Core Postgres layer (`schema.py` is the single schema source of truth; Alembic owns `public` schema) |
| `auto_ontology/ingestion_service/` | Standalone ingestion and semantic compilation scheduler/service (`:3002`) |
| `auto_ontology/semantic/` | Per-table & cross-table semantic compilation (`visit_enter.py`, `compile.py`, `semantic_fk.py`, `embed.py`, `sql_attribute_extractor.py`) |
| `auto_ontology/vdb/` | pgvector store (`postgres.py`) and Ctnx configurable vector width (`dimensions.py`) |
| `auto_ontology/utils/` | Model invocation (`llm_invoke.py` — includes Ctnx DeepSeek support) and embedding client (`embedding.py` — includes Ctnx DashScope/Qwen support) |
| `auto_ontology/retrieval/` | Upstream ReAct text-to-SQL agent and `entity_coverage` (`check_answerable`); ReAct chat is **not** Ctnx's production Q&A path |
| `frontend/` | Next.js web UI, Better Auth / OAuth2 authorization server, Prisma (`frontend` schema), `/api/...` auth gateway (includes Ctnx design-system theme & branding) |
| `mcp/auto_ontology_mcp/` | Separate lightweight FastMCP server (`:3003`, `tools.py` curated allow-list, `auto_ontology_auth.py` OAuth verification, `readiness.py`, `chat.py`) |
| `docs/` | Upstream docs (`architecture.md`, `mcp.md`, `openapi/auto-ontology-api.json`, etc.) — **do not edit** |
| `docs/ctnx/` | Ctnx memory: `adr/`, `progress.md`, `building_plan.md` |
| `skills/` | Upstream public NVIDIA skills (`nvidia-ontology-setup`, `-management`, `-query`) — **do not edit with internal details** |
| `helm/`, `docker-compose.yml` | Upstream Kubernetes Helm chart ([DEPLOYMENT.md](DEPLOYMENT.md)) and local Compose stack |

### Ctnx delta vs `upstream/main` (as of `28e8a5e60`)

Two commits on `dev` ahead of `upstream/main` (`d1bc33e45`, v1.4.0):

1. **`cc20bf9a3` (LLM & embedding provider compatibility, ADR-0001):**
   - `auto_ontology/utils/embedding.py`, `auto_ontology/vdb/dimensions.py`, `auto_ontology/vdb/__init__.py`, `auto_ontology/semantic/embed.py`, `auto_ontology/semantic/semantic_fk.py`: DashScope/Qwen compatible-mode embedding support (omits NVIDIA-specific `extra_body` fields, sends OpenAI `dimensions`), configurable `EMBED_DIMENSIONS` (default `2048`) and `EMBED_BATCH_SIZE` (default `32`).
   - `auto_ontology/utils/llm_invoke.py`: routes DeepSeek hosts (`api.deepseek.com` / `*.deepseek.com`) through `ChatOpenAI` with explicit `temperature` and `method="function_calling"` for structured output.
   - `.gitignore`: ignores machine-local `docker-compose.override.yml`.
2. **`28e8a5e60` (Design system & branding, ADR-0002):**
   - `frontend/app/globals.css`, `frontend/common/`, `frontend/components/`, `frontend/public/`: aligns color tokens, icons, and branding with Ctnx's internal design system (replaces NVIDIA logo with generic `logo.svg`).

---

## 3. Contracts

| Direction | Contract | Counterparty | Owner of the shape |
| --- | --- | --- | --- |
| provides | Read-only Semantic MCP tools (`check_readiness`, `search_terms`, `get_term`, `get_term_columns`, `get_term_sql_attributes`, `get_sql_attribute`, `describe_table`, `check_answerable`) | DeepSeek harness (`ctnx-agent-plugins`), `ctnx-retrieval` | Upstream `mcp/auto_ontology_mcp/tools.py` & `docs/openapi/auto-ontology-api.json` (mapped to `Semantic Resolution` in `ctnx-agent-contracts`) |
| provides | Authenticated REST API (`/api/terms`, `/api/sql-attributes`, `/api/exploration/...`, `/api/model/export`, `/api/model/import`, `/api/custom-analyses`) | `ctnx-ontology`, `ctnx-retrieval`, domain-owner UI/scripts | Upstream `docs/openapi/auto-ontology-api.json` |
| consumes | Model import document (`auto_ontology` YAML or Apache Ossie) | `ctnx-ontology` | Upstream `auto_ontology/server/model_interchange/schemas.py` |
| consumes | Endpoint Card metadata (linked to metrics/terms as governed result definitions) | `ctnx-ontology` | `ctnx-agent-contracts` (linkage mechanism pending ADR-0004) |
| consumes | Read-only source DB schema & samples (`opsdb` copy) | `opsdb` | Database schema |

---

## 4. Invariants

1. **Read-only MCP surface (G-0002, G-0005):** `mcp/auto_ontology_mcp/tools.py` exposes only an explicit allow-list of read operations; startup fails if any curated route is missing from the OpenAPI spec (`mcp/tests/test_tools.py`, `mcp/tests/test_server.py`).
2. **Gateway-enforced authentication:** All external clients and `auto-ontology-mcp` call the Next.js gateway (`:3000`), never FastAPI (`:3001`) directly; ports `3001` and `3002` stay on a private network.
3. **Fork chat/retrieval out of production Q&A (G-0005):** `POST /api/chat/completions` and MCP `ask_question` are used only for semantic-layer validation probes (e.g. post-import verification), never as Ctnx's production Data Analyst path.
4. **Embedding width consistency:** `EMBED_DIMENSIONS` sets both the embedding request width and the pgvector column width (`auto_ontology/vdb/tests/test_dimensions.py`); it must be set before first ingest.
5. **Provider-safe requests (ADR-0001):** DashScope/Qwen embedding requests omit NVIDIA-only `extra_body` fields (`auto_ontology/utils/tests/test_embedding.py`), and DeepSeek chat requests use `ChatOpenAI` + `function_calling` (`auto_ontology/utils/tests/test_llm_invoke.py`).
6. **Public catalog hygiene:** No internal hostnames, credentials, tokens, or Ctnx-specific details in `skills/` or any tracked file.
7. **Honest publication & certification:** Model import (`replace=true` default) requires a scoped pre-import export backup + SHA-256 and exact post-import re-export parity check (`skills/nvidia-ontology-management/references/publication.md`). Never claim atomic promotion or rollback where upstream does not support it.

---

## 5. Configuration

Variable **names** only (full documentation in [.env.example](.env.example); never commit `.env` or `docker-compose.override.yml`):

- **Database (app store):** `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DATABASE`
- **Source databases (fallback when no UI connections exist):** `CONNECTION_STRINGS`
- **Model triplets (`_ENDPOINT`, `_API_KEY`, `_MODEL`):** `DEFAULT_MODELS_*`, `REASONING_*`, `NON_REASONING_*`, `EMBED_*`, `RERANK_*`
- **Ctnx embedding overrides:** `EMBED_DIMENSIONS` (pgvector width & OpenAI `dimensions`), `EMBED_BATCH_SIZE` (inputs per request; DashScope max 20)
- **LLM & compilation tuning:** `LLM_INVOKE_TIMEOUT_S`, `LLM_MAX_INFLIGHT`, `SEMANTIC_LLM_MAX_INFLIGHT`, `SEMANTIC_FK_VALIDATION_ENABLED`, `TABLE_SQL_ATTRIBUTES_ENABLED`, `INGEST_INTERVAL_HOURS`, `INGESTION_SERVICE_URL`
- **Web app & auth:** `APP_URL`, `AUTH_SECRET`, `AUTO_ONTOLOGY_ADMIN_EMAIL`, `AUTO_ONTOLOGY_ADMIN_PASSWORD`, `PYTHON_API_URL`
- **MCP server:** `AUTO_ONTOLOGY_API_URL` (Next.js `:3000`), `AUTO_ONTOLOGY_MCP_PUBLIC_URL` (must match frontend & client URL), `AUTO_ONTOLOGY_MCP_HOST`, `AUTO_ONTOLOGY_MCP_PORT`, `AUTO_ONTOLOGY_MCP_TIMEOUT_S`, `AUTO_ONTOLOGY_MCP_CHAT_TIMEOUT_S`, `AUTO_ONTOLOGY_OPENAPI_SPEC`
- **Optional integrations:** `VAULT_ADDR`, `VAULT_NAMESPACE`, `VAULT_ROLE_ID`, `VAULT_SECRET_ID` (Vault); `KUMO_PREDICTION_ENABLED`, `KUMO_RFM_API_URL`, `KUMO_RFM_API_KEY` (KumoRFM, off by default)

---

## 6. Run and test

### Local stack (Docker Compose)

```bash
# Copy .env.example to .env and fill required values; optionally add docker-compose.override.yml
docker compose up -d --build
# Stop (keep data):
docker compose down
```

Services: UI `:3000`, FastAPI `:3001` (internal), Ingestion `:3002` (internal), pgAdmin `:5050`, Postgres `$POSTGRES_PORT`.

### MCP server (runs alongside the stack)

```bash
AUTO_ONTOLOGY_API_URL=http://localhost:3000 uv run --directory mcp auto-ontology-mcp
# Verify OAuth discovery before connecting a client (must return 200):
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:3000/.well-known/oauth-authorization-server
```

### Verification & CI gates (from [CLAUDE.md](CLAUDE.md))

```bash
# Backend lint & format
uv run ruff check auto_ontology/ && uv run ruff format --check auto_ontology/

# Backend tests (all)
uv run pytest auto_ontology dev_tools -q

# Ctnx fork compatibility tests (fast subset)
uv run pytest auto_ontology/utils/tests/test_embedding.py auto_ontology/utils/tests/test_llm_invoke.py auto_ontology/vdb/tests/test_dimensions.py -q

# MCP server tests
cd mcp && uv run pytest -q

# Backend OpenAPI spec check (regenerate whenever any @router handler/docstring changes)
uv run python -m dev_tools.generate_backend_openapi

# Frontend format, lint, build
cd frontend && npx prettier --check . && pnpm lint && pnpm build
```

---

## 7. Known limits and gaps

- **No atomic certification or versioned release promotion:** `name_certified`, `description_certified`, and `certified` flags are per-row booleans in Postgres; they do not gate serving, create immutable `release_id` snapshots, or support atomic rollback (`skills/nvidia-ontology-management/references/publication.md`).
- **Model import caveats (upstream issues #250, #265, #267):** `POST /api/model/import` with `replace=true` may retain omitted semantic FKs or existing properties, and physical ID vs natural database name mismatches can surface as HTTP 500. Always preserve live physical IDs and verify via exact re-export comparison.
- **No direct public `POST /api/terms` or structural FK mutation API:** New terms and semantic FKs arrive via compilation or model YAML/Ossie import.
- **No first-class finance attribute fields:** Upstream `term`, `column_attribute`, and `sql_attribute` tables lack dedicated typed columns for snapshot-vs-flow additivity, sign convention, currency/FX basis, or as-of/T+N availability (addressed in ADR-0004).
- **No first-class external report-endpoint object:** Upstream `custom_analysis` stores SQL over catalogued tables, not external MCP tool definitions like `ctnx-data-api` (addressed in ADR-0004).
- **MCP OAuth-only auth:** `auto-ontology-mcp` requires per-user OAuth2 sign-in with no server-level token; programmatic callers like `ctnx-retrieval` need either REST API tokens (`x-api-key`) or an agreed service-account/OAuth pattern (addressed in ADR-0005).
- **Table-level ingest scope:** `table_allow_regex` / `table_deny_regex` are applied at extraction on UI connections (not `CONNECTION_STRINGS`), and end-to-end table exclusion is still open upstream (#255).

---

## 8. Decisions

Full index: [docs/ctnx/adr/README.md](docs/ctnx/adr/README.md). Global ADRs: `../agentic/docs/adr/README.md` (especially G-0002, G-0004, G-0005, G-0008).

- **ADR-0001 (Accepted, retroactive):** Support DeepSeek chat (`ChatOpenAI` + `function_calling`) and DashScope/Qwen embeddings (`EMBED_DIMENSIONS`, `EMBED_BATCH_SIZE`, no NVIDIA `extra_body` fields).
- **ADR-0002 (Accepted, retroactive):** Align Next.js UI tokens, icons, and branding with Ctnx's internal design system.
- **ADR-0003 (Proposed):** Upstream-sync policy — customize via data/config first, code second; isolate Ctnx docs under `docs/ctnx/`.
- **ADR-0004 (Proposed):** Represent finance attributes and `ctnx-data-api` report endpoints using existing fork mechanisms + Endpoint Card linkage before considering schema forks.
- **ADR-0005 (Proposed):** Access pattern for DeepSeek harness (read-only MCP without `ask_question` in prod) and `ctnx-retrieval` (REST `x-api-key` vs MCP).

---

## 9. Glossary

- **Term:** Business concept in the fork's semantic layer (`term` table), mapped to one or more catalog tables (`table__term`).
- **ColumnAttribute:** Physical column mapped onto a Term (`column_attribute`), with description, datatype, and `certified` flag.
- **SqlAttribute:** Reusable derived SQL expression under a Term (`sql_attribute`, full `SELECT ... FROM ...` query), used for metrics/filters.
- **Semantic FK (`column__semantic_fk`):** Inferred or imported foreign-key link from a catalog column to a ColumnAttribute, used to compute join paths.
- **Ossie / Model YAML:** Portable semantic model interchange formats (`format: auto_ontology | ossie`) imported/exported via `/api/model/import` and `/api/model/export`.
- **Certified:** Domain-owner review flag (`name_certified`, `description_certified`, `certified`) on a Term or attribute; informational, not an atomic release gate.
- **Pod / PM / Book / PB:** Fund-domain entities defined in `../agentic/project_context.md` §9.
