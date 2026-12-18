// SPDX-FileCopyrightText: Copyright (c) 2024-2026, NVIDIA CORPORATION & AFFILIATES.
// All rights reserved.
// SPDX-License-Identifier: Apache-2.0

import { oauthProviderAuthServerMetadata } from '@better-auth/oauth-provider';
import { auth } from '@/auth/auth';

// Publishes Auto Ontology's OAuth authorization-server metadata (RFC 8414) so an MCP
// client can discover how to sign a user in.
//
// Better Auth's issuer is `{origin}/api/auth`, not the site origin. RFC 8414
// therefore looks this document up at
// `/.well-known/oauth-authorization-server/api/auth` (see the route beside this
// one). The origin path stays as well: without it a client finds the page auth
// gate and is redirected to /login. `/.well-known` is exempted from that gate
// in proxy.ts. The document is public by design and contains no secrets.
// The OIDC document under `/api/auth` omits `jwks_uri` because tokens are
// opaque, and the MCP SDK rejects that document instead of continuing.
export const GET = oauthProviderAuthServerMetadata(auth);
