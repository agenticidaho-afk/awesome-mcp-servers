# Deploy and run — see what we built

Run tests, start the CRM, then try the pipeline or chat. Use this for **local run** or as a pre-flight before cloud deploy.

---

## 1. Pre-flight: run tests

```bash
# From repo root
npm test
python -m pytest crm-bridge/tests -v
# Or one command:
npm run test:report
```

All green → proceed. Fix any failures before exposing the stack.

---

## 2. Start the CRM (API + chat UI)

```bash
# From repo root
npm run crm-http
```

- **API:** http://localhost:8765  
- **Chat UI:** http://localhost:8765/chat  
- **Health:** http://localhost:8765/health (no auth)

**Optional (production-style):**  
`set CRM_HTTP_API_KEY=your-secret-key` and use `Authorization: Bearer your-secret-key` or `X-API-Key: your-secret-key` in requests. For strict auth: `set CRM_HTTP_REQUIRE_AUTH=1`.

**Chat:** Set `OPENAI_API_KEY` or `OPENROUTER_API_KEY` so the chat AI works. Then open **http://localhost:8765/chat**, ask e.g. “What are my top pain points?” and use “Log a lead” to add a response.

---

**One file per lead:** Set `CRM_LEADS_DIR` to a directory path (e.g. `out/crm-leads`) to write one JSON file per logged lead. Each file is named `{id}-{company_slug}.json` and contains the full lead record plus an `extras` section for follow-ups, research notes, and tags. Useful for keeping all data per entry in version control or backup.

## 3. Optional: run the pipeline (research → drafts)

You need API keys: Exa or Perplexity, and OpenAI or OpenRouter.

```bash
# From repo root
set EXA_API_KEY=your_exa_key
set OPENAI_API_KEY=your_openai_key
set PIPELINE_COMPANIES=Stripe,Notion
npm run pipeline
```

Output: `out/drafts.json` and `out/drafts.csv`. To email drafts to yourself: set `PIPELINE_EMAIL_TO` and `RESEND_API_KEY`.

---

## 4. Optional: CRM dashboard (static HTML)

```bash
npm run crm-dashboard
```

Open `out/crm-dashboard.html` in a browser for a summary of leads and recommendations.

---

## 5. Cloud deploy (summary)

- **CRM in the cloud (always on):** Deploy the CRM so Chat and Dashboard work from any device without Cursor or your laptop. See **[docs/CLOUD_CRM.md](./docs/CLOUD_CRM.md)** for Railway, Render, or any VPS. Uses `crm-bridge/Dockerfile` and env `PORT` (set by cloud hosts).
- **Pipeline only:** Run `npm run pipeline` on a schedule (cron, GitHub Actions, or serverless). See [CLOUD_RUN.md](./CLOUD_RUN.md).
- **CRM HTTP (self-hosted):** Run `python crm-bridge/src/crm_http.py` on a VPS or container. Set `CRM_HTTP_API_KEY` and `CRM_HTTP_REQUIRE_AUTH=1` if exposed to the internet. Use `/health` and `/ready` for probes.
- **MCPs:** Run the three MCP servers (Company Deep-Dive, Email Drafter, CRM Bridge) and point Cursor or another client at them. See [INCEPTION_RUNBOOK.md](./INCEPTION_RUNBOOK.md) and [mcp-config.example.json](./mcp-config.example.json).

---

## Quick “see it work” (local)

1. `npm run test:report` — tests pass  
2. `npm run crm-http` — start CRM  
3. Open http://localhost:8765/chat  
4. Set `OPENAI_API_KEY` (or `OPENROUTER_API_KEY`) in env if you want chat AI  
5. Log a lead via the form; ask in chat “What are my top pain points?”

You’ve now run the stack end-to-end.
