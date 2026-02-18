# Feature priority: what makes this a top tool

Ranked by **impact on daily use** and **closing the loop** from research → send → learn.

---

## Tier 1 — Highest impact (build these first)

### 1. **One-step “create draft”**
**Why it matters:** The drop-off happens *after* you get 3 email variations. You still have to copy subject, body, find the contact email, and call Inbox MCP. One tool that takes (report + chosen variation + to email) and returns ready-to-use `create_draft` args (or calls Inbox MCP if configured) makes the pipeline feel **complete** and **daily-use friendly**.

**Impact:** ⭐⭐⭐⭐⭐ — Removes the last manual step.  
**Effort:** Low.

---

### 2. **Batch research (list of companies)**
**Why it matters:** The blueprint is “50 high-value targets,” not one. Doing 50 separate “research Acme, research Beta…” in Cursor is painful. A single call like “Research these 20 companies” (with rate limits) and getting back a table or list of Pain Point Reports turns this into a **scalable** outreach engine.

**Impact:** ⭐⭐⭐⭐⭐ — Unlocks real volume; differentiator vs “research one company” tools.  
**Effort:** Medium (rate limiting, batching, output format).

---

### 3. **“What to build next” from trends**
**Why it matters:** Right now `AnalyzePainPointTrends` gives you counts and a narrative; *you* decide what to do. A tool that turns that into **concrete recommendations** (“5 Security Concern → highlight Budget Kill-Switch and add a security one-pager”; “3 Price Objection → add ROI case study”) closes the loop from **data → action**. That’s what makes the CRM “market research goldmine,” not just a log.

**Impact:** ⭐⭐⭐⭐⭐ — Makes the CRM drive product and messaging decisions.  
**Effort:** Low (rules + optional LLM pass).

---

## Tier 2 — Strong value (build after Tier 1)

### 4. **Perplexity as research source**
**Why it matters:** Exa is strong for jobs/news/people; Perplexity can add different coverage or quality. Option to use Perplexity instead of or *in addition to* Exa (e.g. merge or compare) makes research more robust and less dependent on one provider.

**Impact:** ⭐⭐⭐⭐ — Better, more reliable research.  
**Effort:** Medium.

---

### 5. **Notion for CRM**
**Why it matters:** SQLite is local and dev-friendly; Notion is where many teams already live. Writing leads to a Notion DB (or syncing) means non-technical folks can view/use the same data, and you get views, filters, and sharing without building a UI.

**Impact:** ⭐⭐⭐⭐ — Team-friendly and “real CRM” feel.  
**Effort:** Medium (Notion API, env to choose backend).

---

## Tier 3 — Polish and scale

### 6. **LinkedIn in CRM**
**Why it matters:** Outreach often goes out on both email and LinkedIn. Logging “this was a LinkedIn reply” (e.g. channel + profile URL) gives you one place for **all** replies and lets you compare email vs LinkedIn response rates.

**Impact:** ⭐⭐⭐ — Full-funnel view.  
**Effort:** Small (schema + docs; no API required for v1).

---

### 7. **Tests (Exa + pipeline)**
**Why it matters:** As you add batch research, Perplexity, and Notion, regressions will hurt. A small test suite for Exa client, report shape, and maybe one end-to-end “research → report” path keeps this reliable as it grows.

**Impact:** ⭐⭐⭐ — Foundation for “top tool” reliability.  
**Effort:** Small–medium.

---

## Recommended build order

| Order | Feature | Reason |
|-------|---------|--------|
| 1 | **One-step create draft** | Fast win; completes the loop from draft → send. |
| 2 | **“What to build next” from trends** | Turns CRM into an action engine; low effort. |
| 3 | **Batch research** | Unlocks 50-target workflow; core differentiator. |
| 4 | **Perplexity research** | Better research quality and resilience. |
| 5 | **Notion for CRM** | Team and “real CRM” use cases. |
| 6 | **LinkedIn in CRM** | Schema + docs for channel. |
| 7 | **Tests** | In parallel or after Tier 1/2; keeps quality. |

---

## What “top tool” means here

- **Complete loop:** Research → draft → **one step to draft** → send → log → **recommendations from trends**.  
- **Scale:** **Batch research** so you can run 20–50 companies, not one-by-one.  
- **Quality:** **Perplexity** (and tests) so research is reliable.  
- **Team/CRM:** **Notion** (and **LinkedIn** logging) so it fits how you already work.

Building **Tier 1** (one-step draft + trend recommendations + batch research) gets you most of the way to that.
