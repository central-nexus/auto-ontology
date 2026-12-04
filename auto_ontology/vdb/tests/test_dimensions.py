# SPDX-FileCopyrightText: Copyright (c) 2026, NVIDIA CORPORATION & AFFILIATES.
# All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""EMBED_DIMENSIONS selects both the request width and the pgvector column."""

from __future__ import annotations

import pytest

from auto_ontology.vdb.dimensions import (
    configured_embed_dimensions,
    stored_embed_dimensions,
)


def test_unset_keeps_the_nemotron_width(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("EMBED_DIMENSIONS", raising=False)

    assert configured_embed_dimensions() is None
    assert stored_embed_dimensions() == 2048


def test_qwen_flash_width_is_honored(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMBED_DIMENSIONS", "1024")

    assert configured_embed_dimensions() == 1024
    assert stored_embed_dimensions() == 1024


def test_a_blank_value_is_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EMBED_DIMENSIONS", "  ")

    assert stored_embed_dimensions() == 2048


@pytest.mark.parametrize("raw", ["nope", "0", "-1"])
def test_a_bad_width_is_rejected(monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    monkeypatch.setenv("EMBED_DIMENSIONS", raw)

    with pytest.raises(ValueError):
        stored_embed_dimensions()
