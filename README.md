# Company Deep-Dive MCP

**The brain of your "Deep Researcher" marketing agent.** This MCP server doesn’t just find companies—it looks for **triggers**. If a company is hiring for "SOC2 Compliance Managers," that triggers an email about your SOC2 Evidence Collector. If they had a recent security audit in the news, that’s a pain point to reference.

## What it does

Tools: **`ResearchCompanyTriggers`** (single company, provider `exa` or `perplexity`) and **`BatchResearchCompanies`** (list of companies, rate-limited).

- **Input:** Company name(s); optional `provider` (exa | perplexity). For batch: `companyNames` array, optional `delayMs`, `maxCompanies`.
- **Output:** A **Pain Point Report** (or array of reports) with:
  1. **Recent job postings** related to AI or Compliance (SOC2, security engineers, etc.).
  2. **Recent news** about data breaches or security audits.
  3. **Key contacts** when findable (e.g. Head of AI, CTO).
  4. **Summary triggers** — short bullets for an LLM to use when drafting outreach.

The report is designed to be fed into your next MCP (the **Hyper-Personalized Email Drafter**) or any LLM prompt so emails mention specific roles, events, and pain points instead of generic cold copy.

## Setup

### 1. Get an Exa API key

- Sign up at [exa.ai](https://exa.ai/) and create an API key.

### 2. Install and build

```bash
cd "c:\Users\danie\Desktop\Deep dive agent"
npm install
npm run build
```

### 3. Set your API key

**Option A — Environment variable (recommended)**

- Windows (PowerShell): `$env:EXA_API_KEY = "your_key_here"`
- Or add to a `.env` file and load it before starting (e.g. with `dotenv` or your shell).

**Option B — Copy from example**

```bash
copy .env.example .env
# Edit .env and set EXA_API_KEY=your_actual_key
```

Then ensure your MCP host (e.g. Cursor) passes `EXA_API_KEY` into the server process (see Cursor config below).

### 4. Run the server

- **Stdio (for Cursor):** run `node dist/index.js` and communicate via JSON-RPC on stdin/stdout.
- **Dev:** `npm run dev` (uses `tsx` to run `src/index.ts`).

## Cursor MCP configuration

Add this to your Cursor MCP settings (e.g. **Settings → Cursor Settings → MCP** or your MCP config file) so the AI can call `ResearchCompanyTriggers`:

```json
{
  "mcpServers": {
    "company-deep-dive": {
      "command": "node",
      "args": ["C:\\Users\\danie\\Desktop\\Deep dive agent\\dist\\index.js"],
      "env": {
        "EXA_API_KEY": "<your_exa_api_key>"
      }
    }
  }
}
```

Replace `<your_exa_api_key>` with your real key. Use the path that matches your machine (the path above uses the project folder name "Deep dive agent").

## Example: Pain Point Report shape

After calling `ResearchCompanyTriggers` with `companyName: "Acme Corp"`, you get a structure like:

```json
{
  "companyName": "Acme Corp",
  "researchedAt": "2026-02-17T12:00:00.000Z",
  "jobPostings": [
    {
      "title": "SOC2 Compliance Manager - Acme Corp",
      "url": "https://...",
      "snippet": "...",
      "relevance": "Compliance / SOC2"
    }
  ],
  "securityNews": [
    {
      "headline": "Acme Corp completes SOC2 Type II audit",
      "url": "https://...",
      "date": "2026-01-15",
      "snippet": "..."
    }
  ],
  "keyContacts": [
    { "name": "Jane Doe", "title": "CTO at Acme", "source": "https://linkedin.com/..." }
  ],
  "summaryTriggers": "Hiring for compliance/SOC2 roles — good fit for SOC2 Evidence Collector MCP. Key contacts found — use for personalized outreach."
}
```

Your copywriter agent (or next MCP) can use `summaryTriggers`, `jobPostings`, and `keyContacts` to draft the kind of email from your script: *"I saw [Company] is hiring for [Role]… I built an MCP that automates evidence collection…"*.

## Human-in-the-loop

This server **only researches and returns a report**. It does not send emails. Use the **Draft** method: have your agent create drafts (e.g. in Gmail or a sheet); you review and send. That keeps you from looking like a bot and avoids bans.

## Stack overview

- **Tool 1 — Company Deep-Dive (this repo):** `ResearchCompanyTriggers` → Pain Point Report.
- **Tool 2 — Email Drafter:** [`email-drafter/`](./email-drafter/) — `DraftOutreachEmails` + `PrepareOutreachDraft` (one-step draft for Inbox MCP).
- **Tool 3 — CRM Bridge:** [`crm-bridge/`](./crm-bridge/) — `LogLeadResponse` (email/LinkedIn), `AnalyzePainPointTrends`, `GetRecommendationsFromTrends`; SQLite or Notion.

**Run the full pipeline:** see [INCEPTION_RUNBOOK.md](./INCEPTION_RUNBOOK.md) for step-by-step instructions and a one-shot prompt. Use [mcp-config.example.json](./mcp-config.example.json) to configure all three MCPs in Cursor.

**Quick links:**  
- [Where’s my CRM? How to get a link](./docs/CRM_AND_QUICK_LINKS.md)  
- [Our product one-pager](./content/PRODUCT.md) (edit for your pitch)  
- [Features that could make this great for making money](./docs/REVENUE_FEATURES.md)  
- [Agentic AI agents: MCP + CRM HTTP API](./docs/AGENTIC_USE.md)  
- [**Deploy and run** — tests, CRM, chat, pipeline](./DEPLOY.md) · [Security](./SECURITY.md)
