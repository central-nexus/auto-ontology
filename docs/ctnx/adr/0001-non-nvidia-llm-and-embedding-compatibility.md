# 0001. Non-NVIDIA LLM (DeepSeek) and embedding (DashScope/Qwen) compatibility

- **Status:** Accepted
- **Date:** 2026-12-04
- **Deciders:** owner
- **Scope:** auto-ontology
- **Related:** G-0005, [0003](0003-upstream-sync-and-customization-policy.md)

> Recorded retroactively from existing code/docs on 2026-12-08 (commit `cc20bf9a3`).

## Context

Upstream NVIDIA Auto Ontology defaults to NVIDIA NIM endpoints (`ChatNVIDIA`
for LLMs; `integrate.api.nvidia.com` with 2048-dim Nemotron embeddings and
NVIDIA-specific `extra_body` fields `input_type` / `truncate`, batch size 32).
Ctnx runs the fork against DeepSeek chat models and DashScope/Qwen
compatible-mode embeddings (and may point Compose at an external Postgres via
local overrides):

- `ChatNVIDIA` sends NVIDIA-specific fields that `api.deepseek.com` rejects, and
  LangChain's default OpenAI `json_schema` structured-output mode fails on
  DeepSeek.
- DashScope/Qwen compatible-mode embedding hosts reject NVIDIA `extra_body`
  fields (`400`), accept the standard OpenAI `dimensions` parameter instead, and
  cap batches at 20 inputs.
- pgvector column width was hardcoded to `2048` (Nemotron), causing dimension
  mismatches with other embedding widths.

## Options considered

1. **Use NVIDIA NIM endpoints exclusively**: zero code delta, but does not fit
   Ctnx's model providers or Chinese/English embedding requirements.
2. **Add minimal, host/env-gated provider compatibility in `utils/` and `vdb/`**:
   keep NVIDIA defaults intact when env vars are unset, and route DeepSeek and
   DashScope/Qwen cleanly via standard OpenAI-compatible clients.

## Decision

Option 2, implemented in commit `cc20bf9a3`:

- **`auto_ontology/utils/llm_invoke.py`:** detect DeepSeek hosts
  (`api.deepseek.com`, `*.deepseek.com`) in `_use_openai_chat()` and instantiate
  `ChatOpenAI` with explicit `temperature`; select
  `{"method": "function_calling"}` in `_structured_output_kwargs()` for
  DeepSeek models.
- **`auto_ontology/utils/embedding.py` & `auto_ontology/vdb/dimensions.py`:**
  add `EMBED_DIMENSIONS` (controls both OpenAI `dimensions` request param and
  pgvector column width via `stored_embed_dimensions()`, defaulting to `2048`)
  and `EMBED_BATCH_SIZE` (default `32`, DashScope allows `20`); omit NVIDIA
  `extra_body` fields for DashScope/Qwen hosts (`_is_qwen_embeddings()`).
- **`.gitignore`:** ignore `docker-compose.override.yml` for machine-local
  Compose overrides (external Postgres, disabling bundled pgAdmin).
- Pin behavior with unit tests in
  `auto_ontology/utils/tests/test_embedding.py`,
  `auto_ontology/utils/tests/test_llm_invoke.py`, and
  `auto_ontology/vdb/tests/test_dimensions.py`.

## Consequences

- NVIDIA defaults remain untouched when `EMBED_DIMENSIONS` and
  `EMBED_BATCH_SIZE` are unset, keeping upstream tests passing and merge
  conflicts small (localized to 6 Python files + `.env.example` + `.gitignore`).
- `EMBED_DIMENSIONS` must be configured before first ingest because pgvector
  creates the vector column at that width on first write.
- If Ctnx later routes through an internal OpenAI-compatible inference gateway
  whose hostname is not `*.deepseek.com` or DashScope, host-based detection in
  `_use_openai_chat()` / `_is_qwen_embeddings()` will need an explicit env flag
  or gateway prefix (tracked as a follow-up in `building_plan.md` open
  questions).
