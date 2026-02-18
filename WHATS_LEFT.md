# What’s Left to Build (Inception Stack)

## ✅ Built (including priority features)

| Piece | Status |
|-------|--------|
| **Company Deep-Dive MCP** | Done — `ResearchCompanyTriggers` (Exa), Pain Point Report |
| **Email Drafter MCP** | Done — `DraftOutreachEmails` (3 variations, OpenAI/OpenRouter) |
| **CRM Bridge MCP** | Done — `LogLeadResponse`, `AnalyzePainPointTrends` (SQLite) |
| **Runbook + one-shot prompt** | Done — INCEPTION_RUNBOOK.md, Cursor rule, mcp-config.example.json |
| **PrepareOutreachDraft** | Done — one-step draft: draftResult + variationIndex + toEmail → { to, subject, body } for create_draft |
| **GetRecommendationsFromTrends** | Done — CRM Bridge: turns trend data into action recommendations (high/medium/low priority) |
| **BatchResearchCompanies** | Done — Company Deep-Dive: list of companies, rate-limited, returns reports + errors |
| **Perplexity research** | Done — ResearchCompanyTriggers accepts provider "exa" \| "perplexity" (PERPLEXITY_API_KEY) |
| **Notion for CRM** | Done — CRM_BACKEND=notion with NOTION_API_KEY + NOTION_DATABASE_ID |
| **LinkedIn in CRM** | Done — LogLeadResponse: source_channel (email \| linkedin), linkedin_profile_url |
| **Tests** | Done — tests/exa.test.ts (batch + prepareOutreachDraft), npm run test |

You can run: research (single or batch, Exa or Perplexity) → draft → prepare draft → (you send) → log reply (email/LinkedIn) → analyze trends → get recommendations. Notion optional for CRM.

---

## Optional / natural next steps

These weren’t required for v1 but would make the stack more complete.

### 1. **Notion backend for CRM** (blueprint mentioned it)

- **Current:** SQLite only.
- **Add:** Optional Notion integration so `LogLeadResponse` and `AnalyzePainPointTrends` can read/write a Notion database instead of (or in addition to) SQLite.
- **Effort:** Medium — Notion API, env var to choose backend.

### 2. **Perplexity as a research source** (blueprint said “Perplexity or Exa”)

- **Current:** Exa only for Company Deep-Dive.
- **Add:** Use Perplexity API as an alternative or in parallel (e.g. one tool with `provider: "exa" | "perplexity"`, or a second research tool).
- **Effort:** Small–medium — Perplexity API integration in `exa.ts` or a separate path.

### 3. **“Create draft for this email” in one step**

- **Current:** You (or the agent) copy the chosen variation and call Inbox MCP `create_draft` with to/subject/body.
- **Add:** A small helper (e.g. “CreateOutreachDraft” in Email Drafter or a tiny script) that takes `painPointReport` + `variationIndex` + `toEmail` and returns the exact `create_draft` args or calls Inbox MCP if configured. Keeps “one place” for research → draft → draft creation.
- **Effort:** Small — mostly wiring and docs.

### 4. **Batch research (list of companies)**

- **Current:** One company per `ResearchCompanyTriggers` call.
- **Add:** A tool or script that takes a list of company names (e.g. 10–50), calls research for each (with rate limiting), and returns a list of Pain Point Reports (or a summary table). Fits “find 50 high-value targets” in the blueprint.
- **Effort:** Medium — new tool or script, rate limits, optional output format (e.g. CSV/JSON).

### 5. **LinkedIn in the CRM** (blueprint: “LinkedIn/Email CRM”)

- **Current:** Email response logging only; no LinkedIn data.
- **Add:** Optional LinkedIn fields (e.g. profile URL, InMail vs email) in `LogLeadResponse`, or a separate “LogLinkedInResponse” if you have LinkedIn API/access. Or at least document “use pain_point_summary for LinkedIn replies too.”
- **Effort:** Small (schema + docs) to medium (if you add LinkedIn API).

### 6. **“What should we build next?” from trends**

- **Current:** `AnalyzePainPointTrends` returns counts and a narrative; you interpret.
- **Add:** A small tool or prompt that takes the trends output and suggests actions (e.g. “5 Security Concern → highlight Budget Kill-Switch; 3 Price Objection → add ROI one-pager”). Could be rule-based or a single LLM call.
- **Effort:** Small.

### 7. **Tests**

- **Current:** No automated tests.
- **Add:** A few unit/integration tests for Exa client, copywriter JSON parsing, CRM DB and MCP request handling.
- **Effort:** Small–medium.

---

## Summary

- **Must-have for the blueprint:** Done. Research, draft, log, analyze are in place.
- **Nice-to-have:** Notion CRM, Perplexity, one-step draft creation, batch research, LinkedIn nuance, trend-based recommendations, tests.

If you say which of these you want next (e.g. “Notion for CRM” or “batch research for 50 companies”), we can scope and implement it.
