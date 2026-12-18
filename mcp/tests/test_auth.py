# SPDX-FileCopyrightText: Copyright (c) 2026, NVIDIA CORPORATION & AFFILIATES.
# All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""The advertised authorization server is Better Auth's issuer, not the origin."""

from __future__ import annotations

from pathlib import Path

from auto_ontology_mcp.auto_ontology_auth import (
    authorization_server_url,
    build_auto_ontology_auth,
)
from auto_ontology_mcp.config import DEFAULT_SPEC_PATH, Settings


def _settings(api_url: str) -> Settings:
    return Settings(
        api_url=api_url,
        spec_path=Path(DEFAULT_SPEC_PATH),
        host="127.0.0.1",
        port=3003,
        timeout_s=30.0,
        chat_timeout_s=900.0,
        public_url="http://127.0.0.1:3003",
    )


def test_loopback_api_url_advertises_the_localhost_issuer() -> None:
    assert authorization_server_url("http://127.0.0.1:3000") == (
        "http://localhost:3000/api/auth"
    )


def test_localhost_origin_gains_the_auth_path() -> None:
    assert authorization_server_url("http://localhost:3000/") == (
        "http://localhost:3000/api/auth"
    )


def test_public_origin_keeps_its_host() -> None:
    assert authorization_server_url("https://auto.example.com") == (
        "https://auto.example.com/api/auth"
    )


def test_auth_path_is_not_doubled() -> None:
    assert authorization_server_url("http://localhost:3000/api/auth") == (
        "http://localhost:3000/api/auth"
    )


def test_provider_advertises_that_issuer() -> None:
    provider = build_auto_ontology_auth(_settings("http://127.0.0.1:3000"))
    advertised = [str(url).rstrip("/") for url in provider.authorization_servers]
    assert advertised == ["http://localhost:3000/api/auth"]
