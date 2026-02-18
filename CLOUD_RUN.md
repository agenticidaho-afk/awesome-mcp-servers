# Running the Inception Stack in the Cloud (No Cursor on Your Laptop)

You can run the pipeline **without Cursor** so nothing needs to run on your laptop. Here are the main options and how to set them up.

---

## Two ways to “run it in the cloud”

### 1. **Headless pipeline (recommended)**  
A script runs in the cloud on a schedule or on-demand. It does research → draft → writes results to a file or Google Sheet. You review drafts in the sheet (or in Gmail if you add a Gmail step) and send from anywhere.

- **No Cursor.** No MCP client on your machine.
- **Good for:** Scheduled “research 20 companies, give me 20 draft emails every Monday” or one-off runs from a dashboard/API.

### 2. **MCP servers in the cloud + Cursor (or any MCP client) from anywhere**  
The three MCP servers run on a small VPS and speak **HTTP/SSE** instead of stdio. You open Cursor (or another MCP client) on your laptop/phone and point it at the cloud MCP URLs. The heavy work runs in the cloud; your laptop just sends requests.

- **Cursor (or another client) still runs** when you want to use the agent, but the MCPs and API calls run on the server.
- **Good for:** “I want to use Cursor from my laptop but don’t want the MCP processes and API keys on my machine.”

Below is a concrete setup for **both** approaches.

---

## Option A: Headless pipeline in the cloud (no Cursor)

### Idea

- A single **pipeline script** (e.g. `scripts/run-pipeline.ts`) that:
  1. Reads a list of companies (env, file, or CLI).
  2. Calls the **same logic** as the MCPs: research (Exa/Perplexity) → draft (OpenAI/OpenRouter) → prepare draft.
  3. Writes output to **a file** (e.g. `out/drafts.json` or `out/drafts.csv`) or to a **Google Sheet** (if you add a small Sheets integration).

- Run this script:
  - **On a VPS:** cron (e.g. every Monday 8am).
  - **Serverless:** e.g. AWS Lambda, Google Cloud Functions, or a single “Run pipeline” HTTP endpoint.
  - **CI:** e.g. GitHub Actions (scheduled or manual workflow).

You don’t need Cursor at all; you just open the output (JSON, CSV, or Sheet) and copy drafts into Gmail (or use a later step that creates Gmail drafts via API).

### What’s in the repo

- **`scripts/run-pipeline.ts`** – one script that:
  - Reads companies from **`PIPELINE_COMPANIES`** (comma-separated) or **`PIPELINE_INPUT_FILE`** (path to a file, one company per line).
  - Optional: **`PIPELINE_PRODUCT_PITCH`**, **`PIPELINE_PROVIDER`** (exa | perplexity), **`PIPELINE_DELAY_MS`** (default 2000).
  - For each company: research → draft (3 variations) → prepare first variation with a placeholder `to` email.
  - Writes **`out/drafts.json`** and **`out/drafts.csv`** (companyName, to, subject, body, triggerUsed). Replace `FILL_IN_EMAIL@company.com` with the real contact when you send.

**Run (from repo root):**
```bash
export EXA_API_KEY=... OPENAI_API_KEY=...
export PIPELINE_COMPANIES="Stripe,Notion,Acme"
npm run pipeline
# → out/drafts.json, out/drafts.csv
```

**Email drafts to yourself (e.g. to hit Send from your phone):**  
Set `PIPELINE_EMAIL_TO=your@email.com` and `RESEND_API_KEY=re_...` (get a key at [resend.com](https://resend.com)). After each run, you’ll get one email with all drafts; open it on your phone, replace the “To” with the real contact, and hit Send if you like it. Optional: `PIPELINE_EMAIL_FROM` (e.g. `Outreach <you@yourdomain.com>`; verify your domain in Resend).

### Env vars (same as MCPs)

- `EXA_API_KEY` or `PERPLEXITY_API_KEY` (for research)
- `OPENAI_API_KEY` or `OPENROUTER_API_KEY` (for drafting)
- Optional: `PIPELINE_COMPANIES` = comma-separated list, or pass a file path.

### Example: run in the cloud

```bash
# On a VPS or in a serverless shell
export EXA_API_KEY=...
export OPENAI_API_KEY=...
export PIPELINE_COMPANIES="Stripe,Notion,Acme Corp"
npm run pipeline
# → out/drafts.json and out/drafts.csv
```

Then either:

- Download `out/drafts.json` / `out/drafts.csv` and review locally, or  
- Point a Google Sheet (or Airtable, etc.) at the same output and have a small job that appends rows.

### Example: GitHub Actions (scheduled)

- Store secrets: `EXA_API_KEY`, `OPENAI_API_KEY` (and optionally `PERPLEXITY_API_KEY`).
- Schedule a workflow (e.g. `cron: '0 8 * * 1'` for Monday 8am).
- In the job: checkout repo → `npm ci` → set `PIPELINE_COMPANIES` → `npm run pipeline` → upload `out/` as an artifact or push to a branch so you can open the JSON/CSV from the repo or a simple dashboard.

No Cursor required; you just use the generated drafts from the artifact or sheet.

---

## Option B: MCP servers in the cloud (use Cursor from anywhere)

If you still want to **use Cursor** (or another MCP client) but don’t want the MCP processes and API keys on your laptop, run the MCP servers on a **small VPS** and expose them over **HTTP**.

### Steps (high level)

1. **Add HTTP transport to the MCP servers**  
   Right now they use **stdio** (for Cursor on the same machine). To run them in the cloud, they need to speak **Streamable HTTP** or **SSE** so a remote client can call them.  
   - You can add a thin HTTP wrapper that: accepts POSTs with JSON-RPC bodies, forwards to the same tool handlers, returns JSON-RPC responses.  
   - Or use an MCP SDK that supports HTTP server (e.g. `@modelcontextprotocol/sdk` server with HTTP transport) and register the same tools.

2. **Host the three servers**  
   - Run `company-deep-dive`, `email-drafter`, and `crm-bridge` on a VPS (e.g. one process per server, or one Node process that hosts multiple MCP endpoints).  
   - Set env vars (EXA, OpenAI, etc.) on the server.  
   - Expose each server on a path or port (e.g. `https://your-vps/company-deep-dive`, `.../email-drafter`, `.../crm-bridge`).  
   - Put a reverse proxy (e.g. Caddy, nginx) in front with TLS and optional auth (API key or VPN).

3. **Point Cursor at the cloud**  
   - In Cursor MCP config, instead of `command` + `args` (stdio), use the **remote** MCP URL(s) for the server(s).  
   - When you open Cursor on your laptop, it talks to the cloud MCPs; your laptop never runs the MCP processes or holds the API keys.

So: **running MCPs in the cloud = add HTTP to the three servers, host them on a VPS, point Cursor at the HTTP URL(s).** No need for Cursor to be “on” all the time on your laptop; only when you’re actually using the agent.

---

## Recommendation

- **If you don’t want Cursor running on your laptop at all:**  
  Use **Option A (headless pipeline)**. Run `scripts/run-pipeline.ts` in the cloud (VPS cron, serverless, or GitHub Actions), consume `out/drafts.json` (or a Sheet) and send from Gmail manually or via a separate Gmail integration.

- **If you’re fine using Cursor sometimes but want the heavy work and secrets in the cloud:**  
  Use **Option B**: put the MCP servers behind HTTP on a VPS and connect Cursor to them when you’re working. Your laptop stays light; the cloud does the research and drafting.

You can also do both: headless pipeline for scheduled batches, and cloud MCPs when you want to use Cursor from anywhere.
