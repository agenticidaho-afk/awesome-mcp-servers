# How to run the stack (step-by-step)

Do these in order. All commands are from the **project root**:  
`c:\Users\danie\Desktop\Deep dive agent`

---

## Step 0: Open a terminal in the project folder

1. Open **PowerShell** or **Command Prompt** (or the terminal inside Cursor).
2. Go to the project folder:
   ```powershell
   cd "c:\Users\danie\Desktop\Deep dive agent"
   ```
3. You should see the project files (`package.json`, `crm-bridge`, `scripts`, etc.) when you run:
   ```powershell
   dir
   ```

---

## Step 1: Install dependencies (one-time)

**Node (for pipeline and MCPs):**
```powershell
npm install
npm run build
```

**Python (for CRM):**  
You need Python 3.9+ with `pytest` for tests. The CRM uses only the standard library plus `openai` for chat. To install the OpenAI client if you use chat:
```powershell
pip install openai
```
*(Optional until you use the chat AI.)*

---

## Step 2: Run tests (optional but recommended)

**Quick check that everything is wired correctly:**
```powershell
npm test
```
*(Node tests: pipeline path safety, copywriter, etc.)*

```powershell
python -m pytest crm-bridge/tests -v
```
*(Python tests: CRM validation, DB, HTTP, chat, red-team.)*

**Or run both and get a report:**
```powershell
npm run test:report
```

If anything fails, fix those before going on. If all pass, you’re good.

---

## Step 3: Start the CRM (this is the main “run it” step)

**In the same terminal, from the project root:**
```powershell
npm run crm-http
```

You should see something like:
```
CRM HTTP API on http://localhost:8765 (CORS enabled)
Interactive chat: http://localhost:8765/chat
```

**Leave this terminal open.** The server is running. Closing the terminal or pressing Ctrl+C will stop it.

---

## Step 4: Use the CRM in your browser

1. Open your browser (Chrome, Edge, etc.).
2. Go to: **http://localhost:8765/chat**
3. You should see the **CRM Chat** page (dark UI, “Log a lead” form at the bottom).

**Try this:**
- In the text box, type: **What are my top pain points?** (or “What should I focus on?”) and click **Send**.  
  - If you haven’t set an API key, you’ll get a short message about setting `OPENAI_API_KEY`; the rest of the app still works.
- In **Log a lead**, enter a **Company** (e.g. “Test Co”), pick a **Response type** (e.g. “Request for Demo”), optionally add **Notes**, then click **Log lead**.  
  You should see “Logged: Test Co — Request for Demo”.

**Other URLs while the CRM is running:**
- **http://localhost:8765** — API discovery (list of endpoints)
- **http://localhost:8765/health** — Health check (no auth)
- **http://localhost:8765/trends** — Lead trends (needs auth if you set `CRM_HTTP_API_KEY`)

---

## Step 5 (optional): Make the chat AI work

The chat can answer in plain English if it can call an LLM. You need **one** of:

- **OpenAI:** Get an API key from [platform.openai.com](https://platform.openai.com/). Then in a **new** PowerShell window (or before starting the server):
  ```powershell
  $env:OPENAI_API_KEY = "sk-your-key-here"
  ```
  Then start the CRM in that same window: `npm run crm-http`, and open http://localhost:8765/chat again.

- **OpenRouter:** Get a key from [openrouter.ai](https://openrouter.ai/), then:
  ```powershell
  $env:OPENROUTER_API_KEY = "your-key-here"
  ```
  Same idea: set it in the same window where you run `npm run crm-http`.

You don’t need an API key to log leads or to load the chat page; only the “AI reply” part needs it.

---

## Step 6 (optional): Run the pipeline (research → email drafts)

The pipeline: takes a list of companies → researches them (Exa or Perplexity) → drafts outreach emails (OpenAI/OpenRouter). Good for a “see the full flow” run.

**You need API keys:** Exa (or Perplexity) and OpenAI (or OpenRouter).

**In a new terminal** (so the CRM can keep running in the first one):

```powershell
cd "c:\Users\danie\Desktop\Deep dive agent"

$env:EXA_API_KEY = "your_exa_key"
$env:OPENAI_API_KEY = "your_openai_key"
$env:PIPELINE_COMPANIES = "Stripe,Notion"

npm run pipeline
```

Output appears in `out/drafts.json` and `out/drafts.csv`. No API keys = pipeline will fail when it tries to call the APIs (that’s expected).

---

## Step 7 (optional): Generate the CRM dashboard

**In a new terminal** (CRM can still be running):

```powershell
cd "c:\Users\danie\Desktop\Deep dive agent"
npm run crm-dashboard
```

Then open the file **`out/crm-dashboard.html`** in your browser (double-click or File → Open). It’s a static summary of recent leads and recommendations (uses the same SQLite DB the CRM uses).

---

## Troubleshooting

| Problem | What to do |
|--------|-------------|
| **`{"error": "Not Found"}`** | Use the exact URL **http://localhost:8765/chat** (no trailing slash, or with trailing slash—both work). The root **http://localhost:8765** returns JSON, not the chat page. Only **/chat** serves the chat UI. |
| `npm` not found | Install [Node.js](https://nodejs.org/) (LTS). Restart the terminal. |
| `python` not found | Install [Python 3](https://www.python.org/downloads/). During install, check “Add Python to PATH”. Restart the terminal. |
| Port 8765 already in use | Another app is using 8765. Stop it, or set a different port: `$env:CRM_HTTP_PORT = "8766"` then `npm run crm-http` (then open http://localhost:8766/chat). |
| Chat says “API key invalid or missing” | Set `OPENAI_API_KEY` or `OPENROUTER_API_KEY` in the **same** terminal where you started `npm run crm-http`, then restart the server. |
| “Cannot find module” or build errors | From project root run `npm install` and `npm run build` again. |

---

## Short “run it” checklist

1. `cd "c:\Users\danie\Desktop\Deep dive agent"`
2. `npm install`
3. `npm run build`
4. `npm run crm-http`
5. Open **http://localhost:8765/chat** in your browser.
6. Log a lead and/or ask “What are my top pain points?”

That’s the minimum to have the CRM running and usable.
