# Where’s my CRM? Quick link to jump in

## You have two CRM options

### 1. **Notion (recommended – you get a real link)**

If you run the CRM with **Notion** (see [crm-bridge/README.md](../crm-bridge/README.md)):

- Set `CRM_BACKEND=notion`, `NOTION_API_KEY`, and `NOTION_DATABASE_ID`.
- Your leads are stored in a **Notion database**.

**Your quick link:**  
Open Notion → open that database → copy the URL. It looks like:

`https://www.notion.so/your-workspace/YOUR_DATABASE_ID?v=...`

**Save it:**  
- Bookmark it in your browser, or  
- Put it in a file or env, e.g. `CRM_QUICK_LINK=https://www.notion.so/...`

Then you can jump straight to your CRM from your phone or laptop anytime.

---

### 2. **SQLite (local file – no link)**

If you use the **default SQLite** backend:

- Data is in a file: `crm-bridge/src/lead_responses.db` (or wherever `CRM_BRIDGE_DB` points).
- There is **no web page and no link**. You’d open the file with a DB viewer (e.g. DB Browser for SQLite) or use the MCP tools (LogLeadResponse, AnalyzePainPointTrends, GetRecommendationsFromTrends) from Cursor.

**To get a quick dashboard link (SQLite):**  
- Run: `npm run crm-dashboard` (or `python crm-bridge/scripts/generate_crm_dashboard.py` from repo root).  
- This generates **`out/crm-dashboard.html`** with: summary, “what to do next” recommendations, and recent leads.  
- Open that file in your browser (e.g. `file:///path/to/out/crm-dashboard.html`), or upload it to any host (GitHub Pages, S3, Netlify) and use that URL as your one-click CRM view. Run the script after logging new leads (or on a schedule) to refresh.

---

## Summary

| Backend | Do you have a link? | Where to go |
|--------|----------------------|-------------|
| **Notion** | Yes | Your Notion database URL (bookmark it). |
| **SQLite** | Yes (dashboard) | Run `npm run crm-dashboard` → open or host `out/crm-dashboard.html`. |

**Recommendation:** Use Notion and bookmark your database URL so you can open your CRM quickly from your phone or laptop.
