# TODO (append) — PR #30 review: OAuth/SmartAuth hardening

Local tracking file for the changes requested in
[ineoit/dolibarr-mcp#30 (comment 7578989866)](https://github.com/ineoit/dolibarr-mcp/pull/30#issuecomment-7578989866),
answered in [comment 7579341828](https://github.com/ineoit/dolibarr-mcp/pull/30#issuecomment-7579341828).
Once complete, this file is merged into `TODO.md` on the `feat/ai-flow` tip.

The OAuth code is not on `feat/issue-37`; it is on the next branch in the stack
(`feat/supplier-recurring-invoice-templates`) and every branch above it (`feat/fr-9-customer-enrichment`,
`feat/ai-flow`): `src/dolibarr_mcp/oauth.py`, `config.py`, `dolibarr_mcp_server.py`.

## Analysis of item 1 (done)

- [x] Confirm what the server-key fallback actually uses. Result:
  - Request-time fallback (`OAuthAuthMiddleware.__call__` + `handle_call_tool`): only the **configured
    `DOLIBARR_API_KEY`** is used when the per-user key cannot be resolved. If `DOLIBARR_API_KEY` is
    unset, there is no fallback key. So this part is backward-compatible by construction — the operator
    opts in by configuring the key.
  - Per-user resolution (`resolve_dolibarr_api_key`, FR-5.6 bootstrap path): **does** read other users'
    keys — `GET /users/{id}` with the bootstrap key returns the decrypted `llx_user.api_key` of that
    user, cached per user with no TTL. Preferred path is the userinfo `dolibarr_api_key` claim (FR-5.7),
    which needs no bootstrap call.

## Open items

- [x] 1. DONE (15aa1f8): fail closed — 403 when the per-user key cannot be resolved; the
  `DOLIBARR_API_KEY` fallback only applies with `OAUTH_ALLOW_SERVER_KEY_FALLBACK=true` (default false).
  Test: `test_middleware_fails_closed_when_per_user_key_unresolvable`,
  `test_middleware_server_key_fallback_only_when_opted_in`.
- [x] 2. DONE (15aa1f8): `OAUTH_AUDIENCE` mandatory in OAuth mode — RuntimeError at HTTP app build /
  public bind. Tests: `test_http_app_requires_audience_in_oauth_mode`,
  `test_public_bind_with_oauth_requires_audience`.
- [x] 3. DONE (15aa1f8): modes exclusive — `MCP_AUTH_MODE` + `MCP_HTTP_TOKEN` both set → ValueError at
  Config validation; token mode without token → ValueError; the silent oauth→token fallback in
  `effective_auth_mode` is removed. Tests: `test_config_rejects_oauth_mode_with_http_token`,
  `test_config_rejects_token_mode_without_http_token`,
  `test_no_silent_fallback_to_token_when_issuer_underivable`.
- [x] 4. DONE (15aa1f8): `docker-compose.yml` requires `OAUTH_AUDIENCE` in OAuth mode and documents mode
  exclusivity; `.env.example` documents the same contract.
- [x] 5. DONE (15aa1f8): cache entries are `(key, fetched_at)` with TTL
  (`OAUTH_API_KEY_CACHE_TTL_SECONDS`, default 300); a Dolibarr 401/403 drops the cached key
  (`invalidate_cached_api_key`). At-rest encryption evaluated: keys stay in memory only. Tests:
  `test_api_key_cache_entry_expires_after_ttl`, `test_invalidate_cached_api_key`.
- [x] 6. DONE: reviewer's three RS256 scenarios re-run against 15aa1f8 — foreign-audience token rejected,
  unresolvable per-user key → 403 not forwarded, both-set config rejected. 186 unit tests pass;
  pre-commit green.
