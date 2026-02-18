# Security

This document describes the threat model, red-team findings, and mitigations for the Deep Researcher / Inception stack (Company Deep-Dive, Email Drafter, CRM Bridge, pipeline).

## Threat model

- **CRM HTTP API** may be exposed to other agents or the internet; unauthenticated or weakly protected endpoints could be abused to log spam, poison data, or exfiltrate trends.
- **Pipeline** runs with env and file access; a controlled or poisoned `PIPELINE_INPUT_FILE` could lead to path traversal and reading arbitrary files.
- **MCP servers** accept tool arguments from clients; oversized or malicious input could stress APIs, cause DoS, or leak secrets in error messages.
- **Secrets** (API keys, `CRM_HTTP_API_KEY`) must never appear in responses or logs.

## Red-team findings and mitigations

### 1. CRM HTTP API

| Finding | Mitigation |
|--------|------------|
| No auth by default → anyone can POST /lead (spam/poisoning) and read /trends, /recommendations | Set `CRM_HTTP_API_KEY` when exposing the API; use Bearer or `X-API-Key` header. API key checked with constant-time comparison (`hmac.compare_digest`). |
| No rate limit → DoS via many POST /lead requests | Per-IP rate limit for POST /lead: 60 requests per 60 seconds (in-memory). Returns 429 when exceeded. |
| No max body size → large payloads could stress server/memory | Max `Content-Length` 64 KB for POST /lead; 413 if exceeded. |
| No input length limits → oversized fields could stress DB/APIs | All lead fields validated and length-limited in `crm-bridge/src/validation.py`; `db.log_lead_response` sanitizes via `sanitize_lead_input()`. HTTP layer passes body to db and returns 400 on `ValueError`. |

**Recommendation:** When the HTTP API is exposed (e.g. for non-MCP agents), set `CRM_HTTP_API_KEY`. Do not expose the API to the public internet without auth.

### 2. Pipeline path safety

| Finding | Mitigation |
|--------|------------|
| `PIPELINE_INPUT_FILE` used with `fs.readFileSync(file)`; attacker controlling env could point to e.g. `../../etc/passwd` | Path is resolved relative to `process.cwd()` and must lie under an allowed root. Root = `PIPELINE_INPUT_DIR` (resolved under cwd) if set, else `process.cwd()`. `path.relative(root, resolved)` must not start with `..` and must not be absolute. Otherwise the script exits with an error. |

### 3. MCP input limits

| Component | Limit | Behavior |
|-----------|--------|----------|
| Company Deep-Dive: `companyName` | 200 chars | Reject with clear error if exceeded. |
| Company Deep-Dive: `BatchResearchCompanies` | 50 companies max; each name 200 chars | Array capped at 50; names truncated to 200 chars. |
| Email Drafter: `painPointReport` | 500 KB | Reject if byte length exceeded. |
| Email Drafter: `productPitch` | 1000 chars | Truncate to 1000 chars. |
| Email Drafter: `toEmail` | 200 chars | Reject if exceeded. |
| Email Drafter: `draftResult` | 1 MB | Reject if byte length exceeded. |

### 4. Secrets and error handling

- Tool error responses are sanitized: messages containing "API key" or longer than 200 chars are replaced with a generic "Tool execution failed." (see `src/index.ts` and `email-drafter/src/index.ts`).
- CRM HTTP never returns raw exception text: `/ready` returns generic `"error": "Unavailable"` (503); GET `/trends` and `/recommendations` return `"Internal error"` (500); POST `/chat` returns `"Chat failed."` (500); POST `/lead` already returned generic "Internal error" (500) for unexpected exceptions.
- All CRM lead input is sanitized (control chars stripped, lengths enforced) in `validation.py` and used consistently in `db.py` and (via db) in `crm_http.py`.

### 5. Per-lead file path safety (CRM_LEADS_DIR)

- When `CRM_LEADS_DIR` is set, one JSON file per lead is written. Filename is `{id}-{slug}.json` where `slug` is derived from the company name via `_lead_slug()`: only alphanumeric, spaces, and hyphens are kept; then normalized to a single safe segment (no `..`, `/`, or `\`). Files are written under `Path(CRM_LEADS_DIR).resolve()` only, so path traversal via company name is not possible.

### 6. CRM backend (SQLite / Notion)

- Lead data is validated and sanitized in `db.log_lead_response` via `sanitize_lead_input()` before insert. This applies to both MCP callers and the HTTP API.
- `response_type` must be one of the allowed values; `source_channel` is normalized to `email` or `linkedin` (or null).

## Deployment checklist

Before exposing the stack in production (e.g. CRM HTTP API or pipeline in the cloud):

| Item | Action |
|------|--------|
| **CRM HTTP auth** | Set `CRM_HTTP_API_KEY` and send `Authorization: Bearer <key>` or `X-API-Key` on every request. For production, consider `CRM_HTTP_REQUIRE_AUTH=1` so unauthenticated requests get 401 even if the key is optional elsewhere. |
| **Path safety** | Do not set `PIPELINE_INPUT_FILE` to user-controlled or untrusted paths. Use `PIPELINE_INPUT_DIR` to restrict file input to a subdirectory. |
| **Secrets** | Never commit API keys. Use env vars or a secrets manager. Rotate keys if exposed. |
| **Rate limits** | CRM HTTP enforces 60/min per IP for POST /lead and 30/min for POST /chat. For multi-instance deployments, consider a shared rate limiter. |
| **Health** | Use GET `/health` (no auth) for liveness and GET `/ready` (auth if required) for readiness. Point load balancers or orchestrators at these. |
| **Logging** | Avoid logging request bodies or API keys. Use generic "Internal error" for 500s. |

See also [CLOUD_RUN.md](./CLOUD_RUN.md) for pipeline and MCP deployment.

## Final red-team sign-off (pre-deploy)

| Check | Status |
|-------|--------|
| CRM HTTP: auth optional, constant-time key compare, REQUIRE_AUTH for production | OK |
| CRM HTTP: POST /lead 64 KB max, 60/min per IP; POST /chat 16 KB max, 30/min per IP | OK |
| All lead input sanitized (validation.py) and length-limited before DB | OK |
| Pipeline: PIPELINE_INPUT_FILE path under root, no traversal | OK |
| MCP: companyName 200 chars, batch 50, painPointReport 500 KB, draftResult 1 MB | OK |
| Error responses: no API keys or stack traces; generic "Internal error" for 500 | OK |
| Chat: API key errors sanitized; message length 4000 chars | OK |
| Health: GET /health no auth for load balancers; /ready for DB check | OK |
| Red-team test: `pytest crm-bridge/tests/test_redteam.py` (path safety, no error leak) | OK |

**Verdict:** Mitigations in place. Safe to run locally; for production, set `CRM_HTTP_API_KEY` and consider `CRM_HTTP_REQUIRE_AUTH=1`. See Deployment checklist above.

## Red-team test

Automated checks for path safety, validation, and error-message leaks:

```bash
# From repo root
python -m pytest crm-bridge/tests/test_redteam.py -v
```

Covers: lead filename slug (no path traversal); lead file written only under `CRM_LEADS_DIR`; company required and length/control-char validation; `response_type` allowlist (no injection); `/ready` returns generic "Unavailable" on failure (no exception text). Pipeline path traversal is tested in Node: `npm test` (see `tests/pipeline-utils.test.ts`).

## Reporting vulnerabilities

If you find a security issue, please report it privately (e.g. to the maintainers) rather than opening a public issue.
