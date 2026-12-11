# Plan (append) — implementing the PR #30 OAuth review items

To be merged into `PLAN.md` on the `feat/ai-flow` tip. Work happens on the next branch
after `feat/issue-37` (`feat/supplier-recurring-invoice-templates`), which is where the
OAuth code (`src/dolibarr_mcp/oauth.py`) first appears in the stack; this file tracks it
locally meanwhile.

## Phase A — Tests first (red)

1. Port the reviewer's three RS256 tests (audience not checked, server-key fallback, silent
   mode switch) into `tests/test_oauth.py` as failing tests, plus tests for: fail-closed
   401/403, mandatory `OAUTH_AUDIENCE`, exclusive auth modes, cache TTL + renew-on-401.
2. Commit: `test(oauth): red tests for PR #30 review findings`.

## Phase B — Fail closed + audience (items 1, 2)

3. `OAuthAuthMiddleware`: reject 401/403 when `api_key_resolver` returns None, unless
   `OAUTH_ALLOW_SERVER_KEY_FALLBACK=true` (then forward and let `handle_call_tool` use the
   configured `DOLIBARR_API_KEY`, with a warning log).
4. `config.py`: `OAUTH_AUDIENCE` required when `effective_auth_mode == "oauth"` — raise at
   startup when empty.
5. Commit: `fix(oauth): fail closed on unresolvable per-user key; require OAUTH_AUDIENCE`.

## Phase C — Exclusive modes + deployment contract (items 3, 4)

6. `config.py`: remove the silent oauth→token fallback in `effective_auth_mode` (DECIDED).
   Enforce mutual exclusivity: `MCP_AUTH_MODE` set together with `MCP_HTTP_TOKEN` → startup
   error; `MCP_AUTH_MODE=token` without `MCP_HTTP_TOKEN` → startup error; `oauth` with no
   derivable issuer → startup error. Update `validate_auth_mode` accordingly.
7. `docker-compose.yml` / `.env.example`: `MCP_HTTP_TOKEN` mandatory unless OAuth configured;
   document `MCP_AUTH_MODE`.
8. Commit: `fix(config): exclusive auth modes; MCP_HTTP_TOKEN mandatory unless OAuth`.

## Phase D — Cache TTL and renewal (item 5)

9. `oauth.py`: add TTL to `api_key_cache` (`OAUTH_API_KEY_CACHE_TTL_SECONDS`), drop and
   re-resolve once on API 401/403, note in docstrings that keys stay in memory.
10. Commit: `fix(oauth): TTL + renew-on-failure for per-user API key cache`.

## Phase E — Verify and report

11. Run full unit suite + the ported RS256 tests green; run pre-commit.
12. Reply on PR #30 with per-item results and test evidence; then append
    `todo_append.md`/`specification_append.md`/`plan_append.md` content into
    `TODO.md`/`SPECIFICATION.md`/`PLAN.md` on the `feat/ai-flow` tip and delete the
    append files.
