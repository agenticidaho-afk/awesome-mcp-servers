# Email Drafter MCP (Copywriter Consultant)

**Tool #2 in the Inception stack.** This MCP turns the **Pain Point Report** from the Company Deep-Dive MCP into three hyper-personalized outreach email variations—no "I hope this finds you well," just specific triggers, your MCP pitch, and a low-friction ask.

## What it does

One tool: **`DraftOutreachEmails`**

- **Input:**
  - `painPointReport` — JSON string from `ResearchCompanyTriggers` (company name, job postings, security news, key contacts, summary triggers).
  - `productPitch` (optional) — One-line description of your MCP to weave in (e.g. "MCP that automates SOC2 evidence collection from GitHub and AWS").
- **Output:** Three email variations, each with:
  - `subject` — e.g. "[Company] + SOC2 evidence automation"
  - `body` — Exactly 3 sentences: specific hook → MCP proposal → low-friction question
  - `triggerUsed` — Which research trigger was used

You (or another agent) can then drop the chosen variation into Gmail drafts for human review and send.

## Setup

### 1. API key (OpenAI or OpenRouter)

- **OpenAI:** Get a key at [platform.openai.com](https://platform.openai.com/api-keys). Set `OPENAI_API_KEY`.
- **OpenRouter:** Get a key at [openrouter.ai](https://openrouter.ai). Set `OPENROUTER_API_KEY` (and optionally `EMAIL_DRAFTER_MODEL`, e.g. `anthropic/claude-3-haiku`).

### 2. Install and build

```bash
cd "c:\Users\danie\Desktop\Deep dive agent\email-drafter"
npm install
npm run build
```

### 3. Run

- **Stdio (for Cursor):** run `node dist/index.js`.
- **Dev:** `npm run dev`.

## Cursor MCP configuration

Add a second MCP entry alongside your Company Deep-Dive server:

```json
{
  "mcpServers": {
    "company-deep-dive": {
      "command": "node",
      "args": ["C:\\Users\\danie\\Desktop\\Deep dive agent\\dist\\index.js"],
      "env": { "EXA_API_KEY": "<exa_key>" }
    },
    "email-drafter": {
      "command": "node",
      "args": ["C:\\Users\\danie\\Desktop\\Deep dive agent\\email-drafter\\dist\\index.js"],
      "env": { "OPENAI_API_KEY": "<your_openai_key>" }
    }
  }
}
```

If you use OpenRouter instead, set `OPENROUTER_API_KEY` in `env` and optionally `EMAIL_DRAFTER_MODEL`.

## Agent workflow

1. Call **ResearchCompanyTriggers** (Company Deep-Dive MCP) with `companyName: "Stripe"` → get Pain Point Report.
2. Call **DraftOutreachEmails** (this MCP) with that report as `painPointReport` and your product pitch → get 3 email variations.
3. Copy the best variation into a draft (e.g. via your Inbox MCP’s `create_draft`) and send after review.

## Example output shape

```json
{
  "companyName": "Acme Corp",
  "productPitch": "MCP that automates SOC2 evidence collection from GitHub and AWS",
  "variations": [
    {
      "subject": "Acme Corp + your SOC2 Compliance hire",
      "body": "Hi Sarah, I saw Acme is hiring for a SOC2 Compliance Manager to own evidence collection. I built an MCP that automates that evidence pull from your GitHub and AWS so your team spends less time in spreadsheets. Would a 15-min call to see if it fits your stack make sense?",
      "triggerUsed": "Job posting for SOC2 Compliance Manager"
    },
    ...
  ]
}
```

## Human-in-the-loop

This server only **drafts** emails. It does not send. Use your Inbox MCP (or Gmail) to create drafts and send after you review—keeps you from looking like a bot and avoids spam filters.
