"""
Turn AnalyzePainPointTrends output into concrete recommendations (what to build next, what to highlight).
"""
from typing import Any


def get_recommendations_from_trends(trends: dict) -> list[dict[str, Any]]:
    """
    Given the result of analyze_pain_point_trends(), return a list of
    { "action", "reason", "priority" } for what to do next.
    """
    by_cat = trends.get("by_category") or {}
    total = trends.get("total_responses") or 0
    days = trends.get("period_days") or 7
    recs: list[dict[str, Any]] = []

    demo_count = by_cat.get("Request for Demo", 0)
    price_count = by_cat.get("Price Objection", 0)
    security_count = by_cat.get("Security Concern", 0)
    not_interested = by_cat.get("Not Interested", 0)

    if demo_count and demo_count >= 1:
        recs.append({
            "action": "Prioritize demo follow-up and capacity; send calendar link or book calls.",
            "reason": f"{demo_count} lead(s) requested a demo in the last {days} days.",
            "priority": "high",
        })
    if security_count and security_count >= 2:
        recs.append({
            "action": "Highlight security/compliance MCPs (e.g. Budget Kill-Switch, SOC2 Evidence Collector); add a security one-pager or FAQ.",
            "reason": f"{security_count} lead(s) raised security concerns.",
            "priority": "high",
        })
    elif security_count == 1:
        recs.append({
            "action": "Mention security MCPs in outreach where relevant; consider a short security FAQ.",
            "reason": "1 lead raised security concerns.",
            "priority": "medium",
        })
    if price_count and price_count >= 2:
        recs.append({
            "action": "Add ROI framing, pricing transparency, or a case study; consider a lower-friction tier or trial.",
            "reason": f"{price_count} lead(s) had price objections.",
            "priority": "high",
        })
    elif price_count == 1:
        recs.append({
            "action": "Include ROI or value props in follow-ups; consider a one-page ROI doc.",
            "reason": "1 lead had a price objection.",
            "priority": "medium",
        })
    if not_interested and not_interested >= 3:
        recs.append({
            "action": "Refine targeting (company size, role, industry) or A/B test subject lines and opening lines.",
            "reason": f"{not_interested} lead(s) not interested.",
            "priority": "medium",
        })

    if total == 0:
        recs.append({
            "action": "No lead responses yet; keep sending personalized drafts and log replies when they come in.",
            "reason": f"No responses in the last {days} days.",
            "priority": "low",
        })
    elif not recs:
        recs.append({
            "action": "Review recent entries in AnalyzePainPointTrends for themes; consider adding an 'Other' follow-up question.",
            "reason": "Responses don't yet trigger specific recommendations.",
            "priority": "low",
        })

    return recs
