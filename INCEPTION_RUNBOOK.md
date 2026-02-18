# Inception Runbook: Deep Researcher Outreach Pipeline

This runbook is the single place to run the full **Market-Fit & Outreach Agent** stack: research → draft → human send → log response → analyze trends.

---

## Prerequisites

- **Company Deep-Dive MCP** running (Exa API key).
- **Email Drafter MCP** running (OpenAI or OpenRouter key).
- **CRM Bridge MCP** running (no key; SQLite local).
- Optional: **Inbox MCP** (Gmail) for creating drafts from Cursor.

Paths and keys: see [mcp-config.example.json](./mcp-config.example.json) and each folder’s README.

**Don’t want Cursor on your laptop?** Run the pipeline in the cloud (cron, serverless, or GitHub Actions) and get drafts in `out/drafts.json` + `out/drafts.csv`. See [CLOUD_RUN.md](./CLOUD_RUN.md).

---

## Pipeline: One company from research to draft

### Step 1 — Research (you or the agent)

Ask the agent (or call the tool yourself):

> “Run ResearchCompanyTriggers for **Acme Corp**.”

The agent uses **Company Deep-Dive MCP** → `ResearchCompanyTriggers` with `companyName: "Acme Corp"` and returns a **Pain Point Report** (jobs, security news, key contacts, summary triggers).

### Step 2 — Draft (agent)

> “Using that Pain Point Report, draft 3 outreach emails with DraftOutreachEmails. Product pitch: **MCP that automates SOC2 evidence collection from GitHub and AWS**.”

The agent uses **Email Drafter MCP** → `DraftOutreachEmails` with the report JSON and your pitch. You get 3 subject/body variations.

### Step 3 — Human: pick one and create draft

- Choose the best variation.
- If you use **Inbox MCP**: ask the agent to create a Gmail draft with that subject/body (and the contact email from the report or your list). You do **not** let the agent send; you review and hit Send yourself.
- Alternative: paste the chosen email into Gmail (or a Google Sheet) and send manually.

### Step 4 — When they reply: log (you or agent)

> “Log this lead response: company **Acme Corp**, **Request for Demo**, contact **Jane Doe**, pain point summary: **Wants to see SOC2 automation for their eng team**.”

The agent uses **CRM Bridge MCP** → `LogLeadResponse` with:
- `company`, `response_type` (Price Objection | Security Concern | Request for Demo | Not Interested | Other), and optionally `contact_name`, `pain_point_summary`, `notes`.

### Step 5 — Weekly: analyze trends (you or agent)

> “What do our lead responses say? Run AnalyzePainPointTrends for the last 7 days.”

The agent uses **CRM Bridge MCP** → `AnalyzePainPointTrends` with `days: 7`. Use the **weekly_summary** and **by_category** to decide where to double down (e.g. more security content, pricing case studies, or demo capacity).

---

## One-shot prompt (paste into Cursor)

Use this to run research + draft in one go for a company:

```
Run the full Inception outreach pipeline for [COMPANY_NAME]:

1. Call ResearchCompanyTriggers with companyName: "[COMPANY_NAME]".
2. Using the returned Pain Point Report, call DraftOutreachEmails with that report and productPitch: "MCP that automates SOC2 evidence collection from GitHub and AWS" (or adjust to my actual product).
3. Show me the 3 email variations. Then suggest: "I can create a Gmail draft with your chosen variation if you have Inbox MCP; you review and send."
```

Replace `[COMPANY_NAME]` (e.g. `Stripe`, `Notion`).

---

## High-conversion outreach script (reference for your agent)

Use this structure when iterating on drafts. The Email Drafter is prompted to follow it; you can paste it into prompts when refining.

**Subject:** `[Company Name] + [Specific Problem, e.g. SOC2 Audits]`

**Body (3 sentences):**

- Sentence 1: “I saw [Company] is currently hiring for [Role] to help with [Specific Task].” (or a recent headline from the report)
- Sentence 2: “I’m building an MCP-based agentic tool specifically for [Industry] that automates the ‘evidence collection’ part of that workflow directly from your GitHub and AWS.”
- Sentence 3: “I’m looking for 2–3 more ‘founding’ partners to integrate this with for free in exchange for feedback on the pain points. Would this be a distraction, or is this something your team is already looking at?”

---

## Pain-point feedback loop (from the blueprint)

When you ask “What is your biggest headache with agents?” and they reply, **log it** and **use it**.

- **5 people say “API key leaking”** → Double down on **Budget Kill-Switch** (or security) MCP.
- **“Data in a weird legacy SQL server”** → Build or highlight a **Legacy Bridge** MCP.
- **Many “Request for Demo”** → Prioritize demo capacity and follow-up.
- **Many “Price Objection”** → Add ROI framing, case studies, or a lower-friction tier.

Run **AnalyzePainPointTrends** weekly and adjust messaging and product focus accordingly.

---

## Human-in-the-loop checklist

- [ ] Agent only **creates drafts**; you **send** after review.
- [ ] Spend ~20 min each morning reviewing drafts; send only the ones that look human and relevant.
- [ ] When leads reply, **LogLeadResponse** so the CRM stays your market research goldmine.
- [ ] Once a week, run **AnalyzePainPointTrends** and update your positioning or next MCP builds.

---

## File reference

| What | Where |
|------|--------|
| Company Deep-Dive (research) | [src/](.) (this repo root), [README.md](./README.md) |
| Email Drafter (3 variations) | [email-drafter/](./email-drafter/), [email-drafter/README.md](./email-drafter/README.md) |
| CRM Bridge (log + trends) | [crm-bridge/](./crm-bridge/), [crm-bridge/README.md](./crm-bridge/README.md) |
| Cursor MCP config (all 3) | [mcp-config.example.json](./mcp-config.example.json) |
