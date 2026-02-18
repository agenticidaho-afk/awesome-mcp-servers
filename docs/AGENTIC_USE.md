# Agentic AI agents: how to use this stack

This stack is designed so **agentic AI agents** (MCP clients, custom runtimes, or HTTP-only agents) can use it. All tools use **stable JSON input/output** and **documented schemas** so agents can chain steps reliably.

---

## Two ways agents can use it

### 1. **MCP (Model Context Protocol)** — recommended for Cursor, Claude Desktop, and other MCP clients

- The three servers expose **tools** over stdio JSON-RPC (MCP 2024-11-05).
- An agent that supports MCP can discover tools via `tools/list` and call them via `tools/call` with `name` and `arguments` (JSON object).
- **No API keys in the agent** — keys live in the MCP server env.

### 2. **CRM HTTP API** — for agents that don’t use MCP

- The **CRM** (log lead, trends, recommendations) is also exposed as a small **REST API** so any HTTP-capable agent can use it.
- Research and drafting stay **MCP-only** (they need Exa/OpenAI keys); the CRM can be called over HTTP with optional API key.

---

## MCP tools reference (for agent designers)

All responses are JSON. When an agent calls a tool, the MCP returns `result.content[0].text` = JSON string. Parse it to get the structured result.

### Company Deep-Dive MCP

| Tool | Input (JSON) | Output (JSON) | Agent hint |
|------|--------------|---------------|------------|
| **ResearchCompanyTriggers** | `{ "companyName": string, "provider"?: "exa" \| "perplexity" }` | Pain Point Report: `companyName`, `researchedAt`, `jobPostings[]`, `securityNews[]`, `keyContacts[]`, `summaryTriggers`, `warmthScore`, `_agent` | `_agent.suggested_next_step`: pass this report to **DraftOutreachEmails** as `painPointReport` (stringify this object). |
| **BatchResearchCompanies** | `{ "companyNames": string[], "delayMs"?: number, "maxCompanies"?: number }` | `{ "reports": PainPointReport[], "total": number, "errors": { company, error }[] }` + `_agent` | For each report in `reports`, call **DraftOutreachEmails** with that report. |

### Email Drafter MCP

| Tool | Input (JSON) | Output (JSON) | Agent hint |
|------|--------------|---------------|------------|
| **DraftOutreachEmails** | `{ "painPointReport": string (JSON), "productPitch"?: string }` | `{ "companyName", "variations": [ { "subject", "body", "triggerUsed" } ], "productPitch?", "_agent" }` | `_agent.suggested_next_step`: call **PrepareOutreachDraft** with this result, `variationIndex` 0–2, and `toEmail`; then suggest human create draft or send. |
| **PrepareOutreachDraft** | `{ "draftResult": string (JSON from DraftOutreachEmails), "variationIndex": 0\|1\|2, "toEmail": string, "subjectOverride"?, "bodyOverride"?: string }` | `{ "to", "subject", "body", "companyName", "variationIndex", "forCreateDraft": true }` | Pass `to`, `subject`, `body` to Inbox MCP `create_draft` or return to user. |

### CRM Bridge MCP

| Tool | Input (JSON) | Output (JSON) | Agent hint |
|------|--------------|---------------|------------|
| **LogLeadResponse** | `{ "company": string, "response_type": "Price Objection" \| "Security Concern" \| "Request for Demo" \| "Not Interested" \| "Other", "contact_name"?, "contact_email"?, "notes"?, "pain_point_summary"?, "source_channel"?: "email" \| "linkedin", "linkedin_profile_url"?: string }` | `{ "id", "company", "response_type", "created_at", ... }` + `_agent` | After logging, optionally call **GetRecommendationsFromTrends** to refresh next steps. |
| **AnalyzePainPointTrends** | `{ "days"?: number }` (default 7) | `{ "period_days", "since", "total_responses", "by_category", "recent[]", "weekly_summary", "_agent" }` | Use `weekly_summary` and `by_category` to decide messaging; optionally call **GetRecommendationsFromTrends** for actions. |
| **GetRecommendationsFromTrends** | `{ "days"?: number }` | `{ ...AnalyzePainPointTrends, "recommendations": [ { "action", "reason", "priority" } ], "_agent" }` | Use `recommendations` to suggest what to build or highlight next. |

---

## Suggested agent flows

1. **Outreach for one company**  
   `ResearchCompanyTriggers(companyName)` → parse report → `DraftOutreachEmails(painPointReport: JSON.stringify(report), productPitch)` → `PrepareOutreachDraft(draftResult, variationIndex, toEmail)` → return draft to user or call `create_draft`.

2. **Outreach for many companies**  
   `BatchResearchCompanies(companyNames)` → for each `reports[i]`: `DraftOutreachEmails(...)` then `PrepareOutreachDraft(...)`; aggregate and return or email.

3. **When a lead replies**  
   `LogLeadResponse(company, response_type, ...)`; optionally `GetRecommendationsFromTrends(days: 7)` and surface recommendations to the user.

4. **Weekly review**  
   `GetRecommendationsFromTrends(days: 7)` → show `recommendations` and `weekly_summary` to the user.

---

## CRM HTTP API (for non-MCP agents)

If your agent does **not** use MCP, you can call the CRM over HTTP.

- **Base URL:** `http://localhost:8765` (or set `CRM_HTTP_PORT`; optional `CRM_HTTP_API_KEY` for auth).
- **Endpoints:**

| Method | Path | Body / Query | Response |
|--------|------|--------------|----------|
| **POST** | `/lead` | JSON: `company`, `response_type`, optional `contact_name`, `contact_email`, `notes`, `pain_point_summary`, `source_channel`, `linkedin_profile_url` | `{ "id", "company", "response_type", "created_at", ... }` |
| **GET** | `/trends?days=7` | — | Same shape as **AnalyzePainPointTrends** (JSON). |
| **GET** | `/recommendations?days=7` | — | Same shape as **GetRecommendationsFromTrends** (JSON). |
| **GET** | `/chat` | — | HTML: interactive CRM chat UI (ask questions, see trends, log leads). |
| **POST** | `/chat` | JSON: `message` (required), `history?`, `days?` (default 7) | `{ "reply": "..." }` — AI reply grounded in live CRM data. |
| **GET** | `/` | — | `{ "service": "crm-http", "endpoints": [...] }` for discovery. |

- **Optional auth:** If `CRM_HTTP_API_KEY` is set, send `Authorization: Bearer <key>` or `X-API-Key: <key>` on each request.
- **CORS:** Enabled so browser-based agents can call the API.

**Interactive CRM chat:** Open `http://localhost:8765/chat` in a browser to work through lead trends and next steps in natural language. The AI uses live data from trends and recommendations. Set `OPENAI_API_KEY` or `OPENROUTER_API_KEY` for chat; optional `CRM_CHAT_MODEL` (default `gpt-4o-mini`). You can also POST to `/chat` from your own UI with `{ "message": "...", "history": [] }`. For LLM provider options (OpenAI, OpenRouter, Ollama, Azure, etc.) see **docs/LLM_PROVIDERS.md**.

**Starting the CRM HTTP server:**  
From repo root: `npm run crm-http` or `python crm-bridge/src/crm_http.py`. Listens on `CRM_HTTP_PORT` (default 8765). Uses the same SQLite/Notion backend as the MCP (env: `CRM_BACKEND`, `NOTION_*`). Optional: set `CRM_HTTP_API_KEY` and send `Authorization: Bearer <key>` or `X-API-Key: <key>`.

---

## Response shape: `_agent` field

All MCP tool responses that return JSON include an **`_agent`** object when useful:

```json
{
  "_agent": {
    "suggested_next_step": "Human-readable hint for the next tool or action.",
    "possible_tools": ["ToolName1", "ToolName2"]
  }
}
```

Agents can parse the main payload (e.g. `pain_point_report`, `variations`) and optionally use `_agent.suggested_next_step` or `_agent.possible_tools` to decide the next call. The rest of the response is the same as before; `_agent` is additive.

---

## Summary

- **MCP agents:** Use the three MCP servers; follow the tool list and flows above; parse JSON from `result.content[0].text`; use `_agent` when present.
- **HTTP-only agents:** Use the **CRM HTTP API** for log, trends, and recommendations; research and drafting remain via MCP or the headless pipeline script.
- **CRM is agent-first:** Same data and logic whether the agent uses MCP (CRM Bridge) or HTTP (CRM API).
