# SPDX-FileCopyrightText: Copyright (c) 2026, NVIDIA CORPORATION & AFFILIATES.
# All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Embedding width shared by the request and the pgvector column.

Nemotron embed is 2048. Another model sets ``EMBED_DIMENSIONS`` to the width
it returns. The column is created at that width on first write, so the value
has to be right before ingest.
"""

from __future__ import annotations

import os

# Nemotron embed. pgvector then stores the column as halfvec so HNSW can index it.
_DEFAULT_EMBED_DIMENSIONS = 2048


def _positive_int(name: str, raw: str) -> int:
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from None
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer, got {raw!r}")
    return value


def configured_embed_dimensions() -> int | None:
    """``EMBED_DIMENSIONS`` when set, else None so NVIDIA requests omit it."""
    raw = os.environ.get("EMBED_DIMENSIONS", "").strip()
    if not raw:
        return None
    return _positive_int("EMBED_DIMENSIONS", raw)


def stored_embed_dimensions() -> int:
    """Width of the pgvector column."""
    return configured_embed_dimensions() or _DEFAULT_EMBED_DIMENSIONS
