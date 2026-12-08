# 0003. Upstream-sync policy: customize via data and config first, code second

- **Status:** Accepted
- **Date:** 2026-12-08
- **Deciders:** owner
- **Scope:** auto-ontology
- **Related:** G-0005, [0001](0001-non-nvidia-llm-and-embedding-compatibility.md), [0002](0002-internal-design-system-and-branding.md)

## Context

`central-nexus/auto-ontology` tracks `NVIDIA/auto-ontology` (`upstream/main`),
which moves rapidly (schema migrations, model-interchange fixes, frontend
redesigns, MCP updates). Today Ctnx carries two commits on `dev` ahead of
`upstream/main` (`cc20bf9a3` and `28e8a5e60`). Without an explicit boundary on
what may be changed in code vs data/config, fund-specific features would
accumulate code conflicts and make upstream upgrades expensive or impossible.

Additionally, upstream `skills/` syncs to a public NVIDIA catalog, and upstream
`AGENTS.md` / `CLAUDE.md` / `docs/` are maintained by NVIDIA.

## Options considered

1. **Hard fork**: modify Postgres schema, backend routes, and UI freely for
   fund-specific concepts; stop tracking `upstream/main`. Fast short-term, but
   forfeits upstream bug fixes (e.g., model import issues #250/#265/#267,
   Ossie converter updates, security fixes).
2. **Data/config first, minimal isolated code delta**: express fund semantics
   through model YAML/Ossie imports, SQL attributes, tags, rules, zones, owner
   groups, feature flags, `.env`, and `docker-compose.override.yml`. Only edit
   upstream code when a genuine integration blocker exists, and keep every code
   change small, env-gated, and pinned by unit tests.

## Decision

Option 2:

1. **Customization hierarchy (strict order):**
   - **Data first:** fund-domain entities, relationships, metrics, and
     certification live in imported model YAML/Ossie, Terms, ColumnAttributes,
     SqlAttributes, Semantic FKs, Tags, Rules, Zones, and Owner Groups.
   - **Config second:** runtime behavior uses `.env`, `docker-compose.override.yml`
     (gitignored), and UI feature flags (`Settings → Management`).
   - **Code last (requires an ADR):** upstream Python/TypeScript/Alembic code is
     modified only when data/config cannot solve an integration requirement
     (e.g., provider compatibility in ADR-0001). Prefer additive modules and
     env-gated branches over editing core upstream logic. Never fork
     `auto_ontology/dal/schema.py` without an explicit Accepted ADR.
2. **Protected upstream paths:**
   - Do **not** edit upstream `AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/`, or
     `skills/` for Ctnx memory or internal workflows.
   - All Ctnx memory and runbooks live in root `project_context.md` and
     `docs/ctnx/`.
3. **Sync cadence and mechanics:**
   - Keep `main` tracking `upstream/main` cleanly; all Ctnx commits live on `dev`.
   - Sync from `upstream/main` at each upstream minor release (or when a
     needed bug fix lands) by merging `upstream/main` into a short-lived sync
     branch off `dev`, resolving conflicts, and passing all CI gates in
     `CLAUDE.md` plus `mcp` tests before fast-forwarding `dev`.
   - Future UI theming changes should stay in CSS variables
     (`frontend/app/globals.css`) to avoid widening ADR-0002's conflict surface.

## Consequences

- Upstream upgrades remain tractable and security/import fixes can be pulled in
  regularly.
- Some fund-domain metadata (e.g. typed finance attributes, external endpoint
  cards) will live in structured conventions or adjacent repos (`ctnx-ontology`,
  `ctnx-retrieval`) rather than custom Postgres columns until an ADR justifies a
  schema change.
- Builders must open a `Proposed` ADR before touching `auto_ontology/dal/schema.py`
  or adding new `/api/...` routes.
