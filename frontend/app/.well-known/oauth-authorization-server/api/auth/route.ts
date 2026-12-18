// SPDX-FileCopyrightText: Copyright (c) 2024-2026, NVIDIA CORPORATION & AFFILIATES.
// All rights reserved.
// SPDX-License-Identifier: Apache-2.0

import { oauthProviderAuthServerMetadata } from '@better-auth/oauth-provider';
import { auth } from '@/auth/auth';

// RFC 8414 looks up an issuer that has a path at
// `/.well-known/oauth-authorization-server` plus that path. Better Auth's
// issuer is `{origin}/api/auth`, so DSH requests this URL. The OIDC document
// served under `/api/auth` has no `jwks_uri` (tokens are opaque) and the MCP
// SDK rejects it before opening a browser. This serves the same OAuth
// metadata as the origin document, whose `issuer` is already `{origin}/api/auth`.
export const GET = oauthProviderAuthServerMetadata(auth);
