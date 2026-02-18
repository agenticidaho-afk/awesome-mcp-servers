"""
Notion backend for lead responses. Set CRM_BACKEND=notion, NOTION_API_KEY, NOTION_DATABASE_ID.
Database should have: Company (title), Contact name (rich_text), Contact email (email or rich_text),
Response type (select), Notes (rich_text), Pain point summary (rich_text), Source channel (select), LinkedIn URL (url), Created at (date).
"""
import json
import os
import urllib.request
from datetime import datetime, timedelta
from typing import Any

NOTION_BASE = "https://api.notion.com/v1"
RESPONSE_TYPES = ("Price Objection", "Security Concern", "Request for Demo", "Not Interested", "Other")

# Property names in your Notion database (customize if yours differ)
PROP_COMPANY = "Company"
PROP_CONTACT_NAME = "Contact name"
PROP_CONTACT_EMAIL = "Contact email"
PROP_RESPONSE_TYPE = "Response type"
PROP_NOTES = "Notes"
PROP_PAIN_POINT = "Pain point summary"
PROP_SOURCE_CHANNEL = "Source channel"
PROP_LINKEDIN_URL = "LinkedIn URL"
PROP_CREATED_AT = "Created at"


def _notion_request(method: str, path: str, data: dict | None = None) -> dict:
    key = (os.environ.get("NOTION_API_KEY") or "").strip()
    if not key:
        raise ValueError("NOTION_API_KEY is required when CRM_BACKEND=notion")
    url = NOTION_BASE + path
    req = urllib.request.Request(
        url,
        method=method,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Notion-Version": "2022-06-28",
        },
    )
    if data:
        req.data = json.dumps(data).encode("utf-8")
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read().decode())


def _rich_text(content: str) -> list:
    if not (content or "").strip():
        return []
    return [{"type": "text", "text": {"content": (content or "").strip()[:2000]}}]


def _date_iso(iso_str: str) -> dict:
    return {"start": iso_str}


def log_lead_response(
    company: str,
    response_type: str,
    contact_name: str | None = None,
    contact_email: str | None = None,
    notes: str | None = None,
    pain_point_summary: str | None = None,
    source_channel: str | None = None,
    linkedin_profile_url: str | None = None,
) -> dict:
    if response_type not in RESPONSE_TYPES:
        raise ValueError(f"response_type must be one of {RESPONSE_TYPES}")
    company = (company or "").strip()
    if not company:
        raise ValueError("company is required")
    now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    db_id = (os.environ.get("NOTION_DATABASE_ID") or "").strip()
    if not db_id:
        raise ValueError("NOTION_DATABASE_ID is required when CRM_BACKEND=notion")

    channel = (source_channel or "").strip().lower() or None
    if channel and channel not in ("email", "linkedin"):
        channel = "email"

    props: dict[str, Any] = {
        PROP_COMPANY: {"title": _rich_text(company)},
        PROP_RESPONSE_TYPE: {"select": {"name": response_type}},
        PROP_CREATED_AT: {"date": _date_iso(now)},
    }
    if (contact_name or "").strip():
        props[PROP_CONTACT_NAME] = {"rich_text": _rich_text(contact_name)}
    if (contact_email or "").strip():
        props[PROP_CONTACT_EMAIL] = {"rich_text": _rich_text(contact_email)}
    if (notes or "").strip():
        props[PROP_NOTES] = {"rich_text": _rich_text(notes)}
    if (pain_point_summary or "").strip():
        props[PROP_PAIN_POINT] = {"rich_text": _rich_text(pain_point_summary)}
    if channel:
        props[PROP_SOURCE_CHANNEL] = {"select": {"name": channel}}
    if (linkedin_profile_url or "").strip():
        props[PROP_LINKEDIN_URL] = {"url": (linkedin_profile_url or "").strip()}

    out = _notion_request("POST", "/pages", {"parent": {"database_id": db_id}, "properties": props})
    page_id = out.get("id", "")
    return {
        "id": page_id,
        "company": company,
        "contact_name": contact_name,
        "contact_email": contact_email,
        "response_type": response_type,
        "notes": notes,
        "pain_point_summary": pain_point_summary,
        "source_channel": channel,
        "linkedin_profile_url": (linkedin_profile_url or "").strip() or None,
        "created_at": now,
    }


def analyze_pain_point_trends(days: int = 7) -> dict:
    if days < 1 or days > 365:
        raise ValueError("days must be between 1 and 365")
    since_dt = datetime.utcnow() - timedelta(days=days)
    since = since_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    db_id = (os.environ.get("NOTION_DATABASE_ID") or "").strip()
    if not db_id:
        raise ValueError("NOTION_DATABASE_ID is required when CRM_BACKEND=notion")

    # Query database with filter: Created at >= since
    payload: dict = {
        "filter": {
            "property": PROP_CREATED_AT,
            "date": {"on_or_after": since[:10]},
        },
        "sorts": [{"property": PROP_CREATED_AT, "direction": "descending"}],
        "page_size": 100,
    }
    all_results: list[dict] = []
    while True:
        resp = _notion_request("POST", f"/databases/{db_id}/query", payload)
        for block in resp.get("results", []):
            all_results.append(block)
        next_cursor = resp.get("next_cursor")
        if not next_cursor:
            break
        payload["start_cursor"] = next_cursor

    def get_prop(page: dict, name: str, kind: str) -> Any:
        props = page.get("properties", {}).get(name, {})
        if kind == "title":
            arr = props.get("title", [])
            return (arr[0].get("plain_text") or "").strip() if arr else ""
        if kind == "rich_text":
            arr = props.get("rich_text", [])
            return (arr[0].get("plain_text") or "").strip() if arr else ""
        if kind == "select":
            sel = props.get("select")
            return (sel.get("name") or "").strip() if sel else ""
        if kind == "date":
            d = props.get("date")
            return d.get("start") if d else ""
        if kind == "url":
            return (props.get("url") or "").strip() or None
        return ""

    by_type: dict[str, int] = {}
    recent: list[dict] = []
    for page in all_results:
        created = get_prop(page, PROP_CREATED_AT, "date")
        if created and created < since:
            continue
        rt = get_prop(page, PROP_RESPONSE_TYPE, "select")
        if rt:
            by_type[rt] = by_type.get(rt, 0) + 1
        recent.append({
            "company": get_prop(page, PROP_COMPANY, "title"),
            "contact_name": get_prop(page, PROP_CONTACT_NAME, "rich_text"),
            "response_type": rt,
            "pain_point_summary": get_prop(page, PROP_PAIN_POINT, "rich_text"),
            "notes": get_prop(page, PROP_NOTES, "rich_text"),
            "source_channel": get_prop(page, PROP_SOURCE_CHANNEL, "select") or None,
            "linkedin_profile_url": get_prop(page, PROP_LINKEDIN_URL, "url"),
            "created_at": created or "",
        })

    total = sum(by_type.values())
    summary_parts = []
    if total == 0:
        summary_parts.append(f"No lead responses in the last {days} days.")
    else:
        summary_parts.append(f"In the last {days} days, {total} lead response(s) were logged.")
        if by_type.get("Request for Demo"):
            summary_parts.append(f"{by_type['Request for Demo']} requested a demo — prioritize follow-up.")
        if by_type.get("Price Objection"):
            summary_parts.append(f"{by_type['Price Objection']} had price objections — consider pricing content or ROI framing.")
        if by_type.get("Security Concern"):
            summary_parts.append(f"{by_type['Security Concern']} raised security concerns — highlight security MCPs or compliance.")
        if by_type.get("Not Interested"):
            summary_parts.append(f"{by_type['Not Interested']} not interested — refine targeting or messaging.")

    return {
        "period_days": days,
        "since": since,
        "total_responses": total,
        "by_category": by_type,
        "recent": recent[:100],
        "weekly_summary": " ".join(summary_parts),
    }
