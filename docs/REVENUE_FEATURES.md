# Features that make this amazing (and better for making money)

What’s built, what’s next, and cutting-edge ideas.

---

## Built and ready

- **Email drafts to you** – Set `PIPELINE_EMAIL_TO` + `RESEND_API_KEY`; pipeline emails you all drafts so you can hit Send from your phone.
- **Calendar + pricing/ROI links in every draft** – Put your Calendly and pricing URLs in [content/PRODUCT.md](../content/PRODUCT.md) (under **Demo / calendar:** and **Landing / pricing:**) or set `PIPELINE_CALENDLY_LINK` / `PIPELINE_PRICING_LINK`. Pipeline appends “Book a 15-min call” and “One-pager / pricing” to each draft body.
- **A/B subject lines** – Each draft email and `out/drafts.json` include **Subject A** (default) and **Subject B** so you can test two subject lines and compare opens/replies.
- **“Send this draft” button in the email** – The digest has a **mailto:** link per draft: tap it on your phone to open Gmail (or your mail app) with To/Subject/Body pre-filled; fix the To and hit Send.
- **CRM with a link** – Notion = your database URL. SQLite = run `npm run crm-dashboard` to generate **`out/crm-dashboard.html`** (summary, recommendations, recent leads); open it or host it for one-click access.
- **Product one-pager** – [content/PRODUCT.md](../content/PRODUCT.md) drives pipeline pitch and links; edit it once, use everywhere.
- **Warmth score** – Every Pain Point Report now has **`warmthScore`**: `high` | `medium` | `low` so you can prioritize companies with strong triggers and contacts.

---

## High impact (not built yet)

- **Track opens and clicks** – Resend can track opens; add a “click” redirect that logs to your CRM so you see who opened/clicked and can prioritize hot leads.
- **“Reply and we’ll log it”** – Inbound email (or webhook) that parses replies and calls LogLeadResponse so the CRM updates when they reply, without you opening Cursor.
- **Upsell: research + draft as a service** – Run the pipeline for other companies’ target lists and deliver drafts (or send-to-inbox) for a fee.

---

## Cutting edge / next level (ideas to consider)

These could make the stack stand out; they’re optional and not the main focus.

- **Best time to send** – Infer timezone or “active” time from research (e.g. company HQ, LinkedIn activity) and suggest “send Tuesday 9am their time.” Store preferred send time per company.
- **Similar companies to research** – “Companies similar to [ones that requested a demo]”: use embeddings or simple rules (same industry, same job titles) to suggest the next 10 targets.
- **Reply sentiment** – When you log a reply, optionally run a tiny LLM pass: “positive / neutral / negative” and store it so you can filter “show me warm replies.”
- **LinkedIn sync** – If you use LinkedIn InMail, log replies with `source_channel: linkedin` and optionally pull in profile or activity so you have one view across email + LinkedIn.
- **One-click “Create Gmail draft” via API** – If you have Gmail API credentials in the cloud, the pipeline could create real Gmail drafts (not just mailto) so they appear in your Gmail Drafts folder without opening the digest.
- **Lightweight “open” tracking without Resend** – A tiny redirect URL (e.g. your server or serverless) that logs “company X opened” then redirects to your calendar/pricing link; store in CRM.
- **Weekly digest email** – Optional: every Monday, email yourself the CRM dashboard summary (trends + recommendations) so you don’t have to open the link.

If you want to prioritize one of these (e.g. open tracking, reply-to-log webhook, or weekly digest), we can design the next step.
