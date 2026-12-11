# Specification (append) — OAuth/SmartAuth hardening for PR #30 review

To be merged into `SPECIFICATION.md` on the `feat/ai-flow` tip. Amends FR-5 / NFR-1.

## FR-5.8 — Fail closed on unresolvable per-user key (amends FR-5.6/FR-5.7)

- When OAuth mode is active and the authenticated user's own API key cannot be resolved
  (no `dolibarr_api_key` userinfo claim, no `usr:<id>` subject, user has no key, lookup
  fails), the HTTP request is rejected with 401/403. The request MUST NOT be forwarded.
- The server MUST NOT silently fall back to the configured `DOLIBARR_API_KEY` for tool calls.
  A fallback is allowed only when explicitly enabled
  (`OAUTH_ALLOW_SERVER_KEY_FALLBACK=true`, default false), and `DOLIBARR_API_KEY` then serves
  solely as the bootstrap key for `GET /users/{id}` — it is never used as the caller's key
  unless the opt-in is set.

## FR-5.9 — Audience is mandatory in OAuth mode (amends FR-5.4)

- `OAUTH_AUDIENCE` MUST be set when `MCP_AUTH_MODE=oauth`; startup fails fast (or every token
  validation returns 401) when it is empty, so tokens issued for another OAuth client are
  never accepted.

## FR-5.10 — Auth modes are exclusive (amends FR-5.5) — DECIDED

- `MCP_AUTH_MODE` and `MCP_HTTP_TOKEN` are mutually exclusive: setting **both** fails at
  startup with a clear error. Setting `MCP_AUTH_MODE=token` without `MCP_HTTP_TOKEN` (or
  vice versa) also fails.
- The silent fallback in `Config.effective_auth_mode` is **removed**: if
  `MCP_AUTH_MODE=oauth` but no issuer can be derived (no `OAUTH_ISSUER`, no derivable
  `DOLIBARR_URL`), startup aborts instead of switching to the static token. No mode switch
  in either direction, ever.
- `docker-compose.yml` and `.env.example` keep `MCP_HTTP_TOKEN` mandatory unless OAuth is
  configured.

## FR-5.11 — Per-user API key cache (amends FR-5.6/FR-5.7)

- The per-user key cache has a TTL (`OAUTH_API_KEY_CACHE_TTL_SECONDS`, default e.g. 300s);
  entries older than the TTL are re-resolved.
- On a Dolibarr API 401/403 while using a cached per-user key, the cache entry is dropped and
  the key re-resolved once before failing.
- Cached keys are held in memory only; at-rest encryption of persisted caches is evaluated,
  not required.

## NFR-1 amendment

- NFR-1 Security: in OAuth mode the effective rights of a request are exactly those of the
  OAuth-authenticated user (or an explicit, logged server-key fallback); never more.
