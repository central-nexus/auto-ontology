# 0004. Representing finance attributes and report endpoints without forking core schema

- **Status:** Accepted
- **Date:** 2026-12-08
- **Deciders:** owner
- **Scope:** auto-ontology
- **Related:** G-0003, G-0005, G-0006, [0003](0003-upstream-sync-and-customization-policy.md)

## Context

Ctnx's fund domain requires two semantic capabilities that upstream Auto
Ontology (`auto_ontology/dal/schema.py`,
`auto_ontology/server/model_interchange/schemas.py`) does not model as
first-class typed columns:

1. **Finance-specific metric/column attributes:**
   - Snapshot vs flow (non-additive across dates; e.g., positions, MTM, IM/VM
     cannot be summed across `as_of_date`, whereas daily PnL / trade flows can).
   - Sign convention (e.g., long positive / short negative, borrow fee sign,
     margin outflow sign).
   - Currency and FX basis (local vs USD reporting currency, EOD FX rate).
   - As-of / availability semantics (`as_of_date`, T+0 vs T+1, EOM).
2. **Report endpoints (`ctnx-data-api` MCP tools) as governed result definitions
   linked to metrics/entities:**
   - Per G-0003 and G-0005, certified `ctnx-data-api` report endpoints (e.g.,
     `get_var_summary`, Enfusion position/trade endpoints) should be linked to
     semantic metrics and entities so the Data Analyst routes semantically to
     certified reports before falling back to SQL dry-run.
   - Upstream `custom_analysis` only validates and stores SQL queries over
     catalogued tables (`POST /api/custom-analyses/validate`), not external MCP
     tool IDs or Endpoint Cards.

## Options considered

### Part A — Finance attributes

1. **Option A1 (Schema fork):** Add custom columns (`is_snapshot`,
   `sign_convention`, `currency`, `as_of_semantics`) to `term`,
   `column_attribute`, and `sql_attribute` via Alembic and update OpenAPI +
   model interchange. Cleanest typed storage, but violates ADR-0003 and creates
   permanent migration/interchange divergence from upstream.
2. **Option A2 (Data/config first + gap list):** Encode finance attributes using
   existing upstream primitives:
   - **Tags** (`tag` / `tag_target` + `Settings → Rules`): controlled taxonomy
     tags such as `measure:snapshot`, `measure:flow`, `currency:usd`,
     `currency:local`, `availability:t+1`, `availability:eom`.
   - **Structured description blocks** on Terms, ColumnAttributes, and
     SqlAttributes (machine-parseable key-value trailer or YAML block in
     `description`, e.g., `grain`, `additive_dims`, `non_additive_dims`,
     `sign_convention`, `currency`, `as_of_column`, `availability`).
   - **SqlAttributes:** encode canonical aggregation/sign/as-of guards directly
     in reviewed `SELECT ... FROM ...` expressions.
   - Record an explicit product gap list for anything that cannot be enforced
     mechanically (e.g., automated fanout/non-additive date-sum rejection).

### Part B — Report endpoints linked to metrics

1. **Option B1 (Link inside fork via Tags + structured Term/SqlAttribute
   metadata, with Endpoint Cards owned in `ctnx-ontology` / `ctnx-retrieval`):**
   - `ctnx-ontology` generates canonical Endpoint Cards (owned by
     `ctnx-agent-contracts`, indexed by `ctnx-retrieval`), each carrying
     `metric_ids` / `term_ids` referencing fork Terms/SqlAttributes.
   - In the fork, Terms and SqlAttributes carry a controlled tag (e.g.,
     `endpoint:<tool_id>`) and a `Governed endpoints:` note in `description` so
     `get_term` / `get_sql_attribute` immediately surfaces the preferred
     `ctnx-data-api` tool to any agent reading semantic MCP.
   - Does not abuse `custom_analysis` (which expects validatable SQL).
2. **Option B2 (Add a new `endpoint_definition` table and MCP tool in the fork):**
   First-class storage in the fork, but requires a Postgres schema fork, new
   REST routes, OpenAPI regeneration, and MCP allow-list changes.

## Decision

Accepted (2026-12-09): **Option A2** for finance attributes and **Option B1**
for report endpoints.

- All finance attributes for M3 are modeled as data via Tags, structured
  description fields, and SqlAttributes, accompanied by a documented gap list.
- Report endpoint linkage uses `endpoint:<tool_id>` tags + description
  references on fork Terms/SqlAttributes, paired with full Endpoint Cards in
  `ctnx-ontology` → `ctnx-retrieval` (`ctnx-agent-contracts` schema).
- `custom_analysis` is reserved strictly for reviewed SQL queries over `opsdb`
  tables, never overloaded for external `ctnx-data-api` MCP tools.
- Revisit only if evals (`ctnx-agent-evals`, M4) show that tag/description
  conventions cause measurable routing or aggregation errors that require
  first-class typed schema support.

## Consequences

- Zero Postgres schema or OpenAPI divergence from upstream for M3/M4.
- `ctnx-ontology` must emit the agreed tag and description conventions when
  generating the fork model import (and Endpoint Cards must reference stable
  fork Term/SqlAttribute IDs).
- Consumers (`ctnx-retrieval`, Data Analyst skill) must parse the documented
  tag/description convention when reading from `get_term` / `get_sql_attribute`.
- Because `ModelTerm` / `ModelSqlAttribute` in `model_interchange/schemas.py`
  do not currently serialize `tag` rows, tags applied via REST/Rules must be
  re-applied or scripted after a `replace=true` model import (tracked as a
  documented gap in `FORK-02` / `FORK-04`).
