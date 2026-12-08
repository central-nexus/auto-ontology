# 0005. Semantic access pattern for DeepSeek harness and ctnx-retrieval

- **Status:** Accepted
- **Date:** 2026-12-08
- **Deciders:** owner
- **Scope:** auto-ontology
- **Related:** G-0002, G-0005, G-0006, [0003](0003-upstream-sync-and-customization-policy.md)

## Context

Two Ctnx consumers need read-only access to the fork's semantic layer:

1. **DeepSeek harness (`ctnx-agent-plugins`, M4):** connects to the fork as the
   `semantic MCP` server (`auto-ontology-mcp`).
   - Upstream `auto-ontology-mcp` exposes 9 tools: `check_readiness`,
     `search_terms`, `get_term`, `get_term_columns`, `get_term_sql_attributes`,
     `get_sql_attribute`, `describe_table`, `check_answerable`, and
     `ask_question`.
   - Per G-0005, the fork's built-in chat/retrieval (`ask_question` →
     `POST /api/chat/completions`) must **not** be in Ctnx's production Q&A
     path; otherwise the Data Analyst could bypass `ctnx-data-api`,
     `ctnx-retrieval`, and `ctnx-sql-mcp` dry-run guardrails and execute SQL
     directly against `opsdb`.
   - Upstream `auto-ontology-mcp` authenticates exclusively via per-user OAuth2
     sign-in against Better Auth (`docs/mcp.md`); there is no server-level
     static token.
2. **`ctnx-retrieval` (`context MCP`, M3):** calls the fork programmatically
   during query-time context assembly (semantic expansion, term lookup,
   release/certification checks) without an interactive browser OAuth login.

## Options considered

### Part A — Keeping `ask_question` out of the production harness path

1. **Option A1 (Harness/plugin-level tool filter + skill rule only):** run
   unmodified `auto-ontology-mcp`, instruct the Data Analyst skill never to
   call `ask_question`, and disable `ask_question` in the harness plugin tool
   allow-list (if supported). Zero code change in the fork, but if the harness
   cannot hide individual MCP tools, a prompt slip could still invoke
   `ask_question` and execute live SQL against `opsdb` (violating G-0004).
2. **Option A2 (Env-gated read-only semantic mode in `auto-ontology-mcp`):**
   add an opt-in env flag (e.g., `AUTO_ONTOLOGY_MCP_SEMANTIC_ONLY=true`,
   default `false` so upstream behavior is unchanged) in
   `mcp/auto_ontology_mcp/server.py` that omits `ask_question` from the
   registered MCP tool list and updates handshake instructions accordingly.
   Guarantees mechanically that no MCP client in production can trigger fork
   chat or live SQL execution.

### Part B — Programmatic access for `ctnx-retrieval`

1. **Option B1 (REST API with viewer-scoped `x-api-key`):** `ctnx-retrieval`
   calls the Next.js gateway's read-only REST endpoints (`GET /api/terms`,
   `GET /api/terms/{term_id}`, `GET /api/terms/{term_id}/column-attributes`,
   `GET /api/terms/{term_id}/sql-attributes`, `GET /api/exploration/...`) using
   a dedicated **viewer-role** API token (`x-api-key`) minted for a service
   user. Uses upstream's documented script auth path
   (`skills/nvidia-ontology-query/SKILL.md`), requires zero fork code changes,
   and respects gateway auth + viewer permissions.
2. **Option B2 (Add static bearer token support to `auto-ontology-mcp`):** lets
   `ctnx-retrieval` speak MCP, but contradicts upstream `docs/mcp.md`'s
   deliberate design ("no way to configure a token for the server itself").

## Decision

Accepted (2026-12-09): **Option A2** for the MCP surface and **Option B1** for
`ctnx-retrieval` (keeping upstream per-user OAuth2 on `auto-ontology-mcp`,
to be verified live with DSH in `FORK-07`):

- Add an opt-in env flag (`AUTO_ONTOLOGY_MCP_SEMANTIC_ONLY=true`, default
  `false`) to `auto-ontology-mcp` so production deployments disable
  `ask_question` at the server boundary (hard-enforcing G-0004 and G-0005),
  while local validation runs can leave it `false` when running post-import
  probes.
- `ctnx-retrieval` consumes the fork's read-only semantic endpoints over the
  Next.js REST gateway (`:3000`) with a dedicated viewer-role `x-api-key`
  (never calling FastAPI `:3001` directly).
- The DeepSeek harness connects to `auto-ontology-mcp` (`.../mcp`) using its
  standard OAuth2 flow (or, if the DeepSeek harness does not support MCP OAuth2
  discovery, escalate as a blocker before implementing any auth change).

## Consequences

- Mechanically prevents the Data Analyst or any business agent from invoking
  the fork's built-in text-to-SQL agent (`ask_question`) in production.
- Keeps the fork code change tiny (~10–20 lines in `mcp/auto_ontology_mcp/`,
  defaulting to upstream behavior) and fully unit-tested in `mcp/tests/`.
- `ctnx-retrieval` needs no interactive OAuth flow; its service user holds
  viewer permissions only (`catalog:read`), never `catalog:edit` or `chat:use`.
- **Open dependency:** whether the DeepSeek harness supports MCP OAuth2
  (`/.well-known/oauth-authorization-server`) must be verified during
  `ctnx-agent-plugins` discovery (M4).
