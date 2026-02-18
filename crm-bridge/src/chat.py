"""
Interactive CRM chat: answers questions using live trends and recommendations.
Uses OPENAI_API_KEY or OPENROUTER_API_KEY (OpenAI-compatible).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from db import analyze_pain_point_trends
from recommendations import get_recommendations_from_trends

# Optional: openai package for chat. If missing, chat endpoint returns 503.
def _get_client():
    try:
        from openai import OpenAI
    except ImportError:
        return None, "Install the openai package: pip install openai"
    openrouter = (os.environ.get("OPENROUTER_API_KEY") or "").strip()
    openai_key = (os.environ.get("OPENAI_API_KEY") or "").strip()
    if openrouter and len(openrouter) >= 10:
        return OpenAI(base_url="https://openrouter.ai/api/v1", api_key=openrouter), None
    if openai_key and len(openai_key) >= 10:
        base = (os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").strip()
        return OpenAI(base_url=base, api_key=openai_key), None
    return None, "Set OPENAI_API_KEY or OPENROUTER_API_KEY to use the CRM chat."


DEFAULT_MODEL = os.environ.get("CRM_CHAT_MODEL", "gpt-4o-mini")
MAX_HISTORY_MESSAGES = 20
MAX_MESSAGE_LEN = 4000


def get_crm_context(days: int = 7) -> dict:
    """Load current trends and recommendations for the chat system prompt."""
    try:
        trends = analyze_pain_point_trends(days=days)
        recs = get_recommendations_from_trends(trends)
    except Exception as e:
        return {"error": str(e), "weekly_summary": "Could not load CRM data.", "recommendations": []}
    recent = trends.get("recent") or []
    # Keep last 15 for context size
    recent_short = recent[:15]
    return {
        "period_days": days,
        "weekly_summary": trends.get("weekly_summary") or "No summary.",
        "by_category": trends.get("by_category") or {},
        "total_responses": trends.get("total_responses") or 0,
        "recommendations": recs,
        "recent_leads": recent_short,
    }


def build_system_prompt(context: dict) -> str:
    """Build the system message that grounds the assistant in CRM data."""
    if context.get("error"):
        return (
            "You are a helpful CRM assistant. The CRM data could not be loaded right now: "
            + context["error"]
            + ". You can still explain how to use features: Log a lead (form on this page or POST /lead with company and response_type). View trends: GET /trends?days=7 or ask here. Recommendations: GET /recommendations?days=7 or ask here. Pipeline: set EXA_API_KEY, OPENAI_API_KEY, PIPELINE_COMPANIES, then npm run pipeline. Dashboard: npm run crm-dashboard → out/crm-dashboard.html. When the user asks how to do something, explain these steps clearly."
        )
    lines = [
        "You are a helpful CRM assistant for a sales/outreach team. You have access to the following live data. Use it to answer questions about lead responses, pain points, and what to do next.",
        "",
        "## Summary (last " + str(context.get("period_days", 7)) + " days)",
        context.get("weekly_summary", "No data."),
        "",
        "## Response counts by type",
        json.dumps(context.get("by_category") or {}, indent=2),
        "",
        "## Recommended actions (prioritized)",
    ]
    for i, r in enumerate(context.get("recommendations") or [], 1):
        lines.append(f"  {i}. [{r.get('priority', '')}] {r.get('action', '')} — {r.get('reason', '')}")
    lines.append("")
    lines.append("## Recent leads (sample)")
    for lead in context.get("recent_leads") or []:
        company = lead.get("company", "?")
        rt = lead.get("response_type", "?")
        notes = (lead.get("notes") or lead.get("pain_point_summary") or "")[:80]
        lines.append(f"  - {company}: {rt}" + (f" — {notes}..." if notes else ""))
    lines.append("")
    lines.append("## How to use features (explain this when the user asks)")
    lines.append("")
    lines.append("- **Log a lead:** Use the 'Log a lead' form on this page (company, response type, optional notes). Or call POST /lead with JSON: company (required), response_type (required: one of Price Objection, Security Concern, Request for Demo, Not Interested, Other), and optionally contact_name, contact_email, notes, pain_point_summary, source_channel (email or linkedin).")
    lines.append("- **View trends:** Ask me in this chat (e.g. 'What are my top pain points?') or call GET /trends?days=7 to get counts by type and a weekly summary.")
    lines.append("- **Get recommendations:** Ask me here (e.g. 'What should I focus on?') or call GET /recommendations?days=7 for prioritized actions based on lead responses.")
    lines.append("- **Run the pipeline (research + draft emails):** From the project root, set EXA_API_KEY (or PERPLEXITY_API_KEY), OPENAI_API_KEY (or OPENROUTER_API_KEY), and PIPELINE_COMPANIES='Company1,Company2' or PIPELINE_INPUT_FILE=path/to/file; then run 'npm run pipeline'. Output: out/drafts.json and out/drafts.csv.")
    lines.append("- **CRM dashboard:** Run 'npm run crm-dashboard' to generate out/crm-dashboard.html with a summary and recent leads.")
    lines.append("")
    lines.append("When the user asks how to do something or what a feature does, explain clearly using the steps above. Answer in a concise, actionable way. Do not make up data; only use the CRM data above for numbers and lead content.")
    return "\n".join(lines)


def chat(user_message: str, history: list[dict], days: int = 7) -> str:
    """
    Send user message and conversation history; return assistant reply.
    history: list of {"role": "user"|"assistant", "content": "..."}
    """
    if not (user_message and user_message.strip()):
        return "Please type a message."
    user_message = user_message.strip()
    if len(user_message) > MAX_MESSAGE_LEN:
        return f"Message is too long (max {MAX_MESSAGE_LEN} characters)."
    client, err = _get_client()
    if err or not client:
        return f"Chat is not available: {err or 'No API key configured.'}"
    context = get_crm_context(days=days)
    system_content = build_system_prompt(context)
    messages = [{"role": "system", "content": system_content}]
    for h in (history or [])[-MAX_HISTORY_MESSAGES:]:
        role = (h.get("role") or "").strip().lower()
        if role not in ("user", "assistant"):
            continue
        content = (h.get("content") or "").strip()
        if content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": user_message})
    try:
        resp = client.chat.completions.create(
            model=DEFAULT_MODEL,
            messages=messages,
            max_tokens=1024,
            temperature=0.3,
        )
        choice = resp.choices[0] if resp.choices else None
        if not choice or not getattr(choice, "message", None):
            return "The model returned an empty reply."
        return (choice.message.content or "").strip() or "No reply."
    except Exception as e:
        msg = str(e).strip()
        if "API key" in msg or "api_key" in msg.lower() or "401" in msg:
            return "API key invalid or missing. Check OPENAI_API_KEY or OPENROUTER_API_KEY."
        if len(msg) > 200:
            msg = msg[:200] + "..."
        return f"Request failed: {msg}"
