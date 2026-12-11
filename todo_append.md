# TODO (append) — PR #30 review: OAuth/SmartAuth hardening

Local tracking file for the changes requested in
[ineoit/dolibarr-mcp#30 (comment 7578989866)](https://github.com/ineoit/dolibarr-mcp/pull/30#issuecomment-7578989866),
answered in [comment 7579341828](https://github.com/ineoit/dolibarr-mcp/pull/30#issuecomment-7579341828).
Once complete, this file is merged into `TODO.md` on the `feat/ai-flow` tip.

The OAuth code is not on `feat/issue-37`; it is on the next branch in the stack
(`feat/supplier-recurring-invoice-templates`) and every branch above it
(`feat/fr-9-customer-enrichment`, `feat/ai-flow`): `src/dolibarr_mcp/oauth.py`, `config.py`,
`dolibarr_mcp_server.py`.

## Analysis of item 1 (done)

- [x] Confirm what the server-key fallback actually uses. Result:
  - Request-time fallback (`OAuthAuthMiddleware.__call__` + `handle_call_tool`): only the
    **configured `DOLIBARR_API_KEY`** is used when the per-user key cannot be resolved. If
    `DOLIBARR_API_KEY` is unset, there is no fallback key. So this part is backward-compatible
    by construction — the operator opts in by configuring the key.
  - Per-user resolution (`resolve_dolibarr_api_key`, FR-5.6 bootstrap path): **does** read
    other users' keys — `GET /users/{id}` with the bootstrap key returns the decrypted
    `llx_user.api_key` of that user, cached per user with no TTL. Preferred path is the
    userinfo `dolibarr_api_key` claim (FR-5.7), which needs no bootstrap call.

## Open items

- [ ] 1. Fail closed: return 401/403 when the per-user key cannot be resolved instead of
  forwarding with the server key; make the `DOLIBARR_API_KEY` fallback explicit opt-in
  (e.g. `OAUTH_ALLOW_SERVER_KEY_FALLBACK=true`, default false). Add test case.
- [ ] 2. Require `OAUTH_AUDIENCE` in OAuth mode (startup error or per-request 401 when unset).
  Add test case.
- [x] 3. DECIDED: modes are exclusive. `MCP_AUTH_MODE` + `MCP_HTTP_TOKEN` both set → startup
  fails; remove the silent oauth→token fallback in `Config.effective_auth_mode`; no mode
  switch in either direction. Implementation + test case still to do (see plan_append.md).
- [ ] 4. Keep OAuth opt-in and `MCP_HTTP_TOKEN` mandatory in `docker-compose.yml` unless OAuth
  is configured; verify `.env.example` documents the same. Add test case for the compose/env
  contract.
- [ ] 5. API-key cache: add a TTL, renew on API failure (401/403 from Dolibarr), and evaluate
  encrypting cached per-user keys at rest. Add test cases.
- [ ] 6. Re-run the reviewer's three RS256 token tests (audience, fallback, silent switch)
  against the fixed code and attach output to the PR.
