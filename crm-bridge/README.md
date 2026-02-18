# CRM Bridge MCP (LinkedIn/Email CRM)

**Tool #3 in the Inception stack.** A Python MCP server that stores lead responses in a local SQLite database and analyzes pain-point trends so you know what the market actually wants—e.g. "5 people said Security Concern → double down on the Budget Kill-Switch MCP."

## What it does

Three tools:

### 1. `LogLeadResponse`

Log a lead's reply after outreach (email or LinkedIn). Categorize as:

- **Price Objection**
- **Security Concern**
- **Request for Demo**
- **Not Interested**
- **Other**

**Input:** `company` (required), `response_type` (required), and optionally `contact_name`, `contact_email`, `notes`, `pain_point_summary`, `source_channel` (email | linkedin), `linkedin_profile_url`.

**Output:** The saved record with `id` and `created_at`.

### 2. `AnalyzePainPointTrends`

Get a summary of logged responses over the last N days (default 7).

**Input:** `days` (optional, 1–365).

**Output:**

- `total_responses` — count in the period
- `by_category` — counts per response type
- `recent` — latest entries (company, response_type, pain_point_summary, etc.)
- `weekly_summary` — short narrative: "X requested demo, Y had price objections…" so you can decide where to double down.

### 3. `GetRecommendationsFromTrends`

Turns trend data into concrete next steps. Same input as AnalyzePainPointTrends (`days`). Returns the trend summary **plus** a `recommendations` array: each has `action`, `reason`, and `priority` (high/medium/low). E.g. "5 Security Concern → highlight Budget Kill-Switch; add security one-pager."

## Backends: SQLite (default) or Notion

- **SQLite:** Default. Data in `src/lead_responses.db` (or `CRM_BRIDGE_DB`).
- **Notion:** Set `CRM_BACKEND=notion`, `NOTION_API_KEY`, and `NOTION_DATABASE_ID`. Create a database with properties: Company (title), Contact name (rich_text), Contact email (rich_text), Response type (select), Notes, Pain point summary, Source channel (select), LinkedIn URL (url), Created at (date). See `db_notion.py` for exact property names.

## Setup

### 1. Python

Requires **Python 3.10+**. No pip dependencies (stdlib only: `sqlite3`, `json`).

### 2. Database

By default the SQLite file is created at:

`<crm-bridge>/src/lead_responses.db`

Override with env:

```bash
set CRM_BRIDGE_DB=C:\path\to\your\leads.db
```

### 3. Run the server

From the repo root:

```bash
cd "c:\Users\danie\Desktop\Deep dive agent\crm-bridge"
python src/mcp_server.py
```

Or from anywhere:

```bash
python "c:\Users\danie\Desktop\Deep dive agent\crm-bridge\src\mcp_server.py"
```

## Cursor MCP configuration

Add a third MCP entry:

```json
{
  "mcpServers": {
    "company-deep-dive": { ... },
    "email-drafter": { ... },
    "crm-bridge": {
      "command": "python",
      "args": ["C:\\Users\\danie\\Desktop\\Deep dive agent\\crm-bridge\\src\\mcp_server.py"]
    }
  }
}
```

If `python` doesn't work, use the full path to your Python executable (e.g. `C:\\Users\\danie\\AppData\\Local\\Programs\\Python\\Python312\\python.exe`).

Optional env for custom DB path:

```json
"env": { "CRM_BRIDGE_DB": "C:\\path\\to\\leads.db" }
```

## Agent workflow

1. **Research** → Company Deep-Dive `ResearchCompanyTriggers`
2. **Draft** → Email Drafter `DraftOutreachEmails`
3. **Send** (human) → e.g. Inbox MCP create_draft, you hit Send
4. **When they reply** → Call **LogLeadResponse** with company, response_type, and optional pain_point_summary
5. **Weekly** → Call **AnalyzePainPointTrends** with `days: 7` to get "what the market wants" and prioritize (e.g. more security content, pricing case studies, or demo capacity)

## Pain-point feedback loop

- If many **Security Concern** → highlight security/compliance MCPs (e.g. Budget Kill-Switch, SOC2 Evidence Collector).
- If many **Price Objection** → add ROI framing, case studies, or a lower-friction tier.
- If many **Request for Demo** → prioritize demo capacity and follow-up.

No API keys required; everything stays local in SQLite.

---

## HTTP API (for agentic AI agents without MCP)

Agents that don’t use MCP can call the same CRM logic over HTTP.

- **Start:** From repo root run `npm run crm-http` (or `python crm-bridge/src/crm_http.py`). Listens on port **8765** (or `CRM_HTTP_PORT`).
- **Endpoints:**
  - **GET /** — Discovery: list of endpoints.
  - **POST /lead** — Log a lead (JSON body: `company`, `response_type`, optional `contact_name`, `contact_email`, `notes`, `pain_point_summary`, `source_channel`, `linkedin_profile_url`).
  - **GET /trends?days=7** — Same as AnalyzePainPointTrends (JSON).
  - **GET /recommendations?days=7** — Same as GetRecommendationsFromTrends (JSON).
- **Auth (optional):** Set `CRM_HTTP_API_KEY`; send `Authorization: Bearer <key>` or `X-API-Key: <key>`.
- **CORS:** Enabled so browser-based agents can call the API.

Full agent-facing doc: [docs/AGENTIC_USE.md](../docs/AGENTIC_USE.md).
