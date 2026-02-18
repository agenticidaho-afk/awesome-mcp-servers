#!/usr/bin/env python3
"""
CRM Bridge MCP Server (stdio).
Tools: LogLeadResponse, AnalyzePainPointTrends.
"""
import json
import sys
from db import log_lead_response, analyze_pain_point_trends
from recommendations import get_recommendations_from_trends

SERVER_NAME = "crm-bridge-mcp"
SERVER_VERSION = "0.1.0"
TOOL_ERROR_MESSAGE = "Tool execution failed."
MAX_LINE_BYTES = 512 * 1024

TOOLS = [
    {
        "name": "LogLeadResponse",
        "description": "Log a lead's response after outreach. Categorize into: Price Objection, Security Concern, Request for Demo, Not Interested, or Other. Optional: contact name, email, notes, and a short pain_point_summary (what they said). Use this to build your market research goldmine.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "company": {"type": "string", "description": "Company name."},
                "response_type": {
                    "type": "string",
                    "enum": ["Price Objection", "Security Concern", "Request for Demo", "Not Interested", "Other"],
                    "description": "Category of the lead's response.",
                },
                "contact_name": {"type": "string", "description": "Optional contact name."},
                "contact_email": {"type": "string", "description": "Optional contact email."},
                "notes": {"type": "string", "description": "Optional internal notes."},
                "pain_point_summary": {"type": "string", "description": "Optional short summary of what they said (their pain points)."},
                "source_channel": {"type": "string", "enum": ["email", "linkedin"], "description": "Optional: was this reply via email or LinkedIn?"},
                "linkedin_profile_url": {"type": "string", "description": "Optional: LinkedIn profile URL if source is LinkedIn."},
            },
            "required": ["company", "response_type"],
        },
    },
    {
        "name": "AnalyzePainPointTrends",
        "description": "Analyze logged lead responses over the last N days. Returns counts by category (Price Objection, Security Concern, Request for Demo, etc.), recent entries, and a weekly_summary of what the market actually wants. Use to decide where to double down (e.g. if many Security Concern, highlight security MCPs).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "days": {
                    "type": "integer",
                    "description": "Number of days to look back (default 7 for weekly summary).",
                    "default": 7,
                },
            },
            "required": [],
        },
    },
    {
        "name": "GetRecommendationsFromTrends",
        "description": "Turn trend data into concrete next steps. Call AnalyzePainPointTrends (or pass days), then returns recommendations: e.g. '5 Security Concern → highlight Budget Kill-Switch; add security one-pager'. Each recommendation has action, reason, and priority (high/medium/low). Use to decide what to build or highlight next.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "days": {"type": "integer", "description": "Days to analyze (default 7). Same as AnalyzePainPointTrends."},
            },
            "required": [],
        },
    },
]

ALLOWED_TOOL_NAMES = {t["name"] for t in TOOLS}


def sanitize_args(raw):
    if raw is None or not isinstance(raw, dict):
        return {}
    return {k: v for k, v in raw.items() if k not in ("__proto__", "constructor", "prototype")}


def send(res):
    print(json.dumps(res), flush=True)


def handle_initialize(req_id):
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "result": {
            "protocolVersion": "2024-11-05",
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            "capabilities": {"tools": {}},
        },
    }


def handle_tools_list(req_id):
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "result": {"tools": TOOLS},
    }


def handle_tools_call(req_id, params):
    name = (params.get("name") or "").strip()
    args = sanitize_args(params.get("arguments"))
    if not name:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Missing tool name."}}
    if name not in ALLOWED_TOOL_NAMES:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Unknown tool."}}
    try:
        if name == "LogLeadResponse":
            company = (args.get("company") or "").strip()
            response_type = (args.get("response_type") or "").strip()
            contact_name = args.get("contact_name")
            contact_email = args.get("contact_email")
            notes = args.get("notes")
            pain_point_summary = args.get("pain_point_summary")
            source_channel = args.get("source_channel")
            linkedin_profile_url = args.get("linkedin_profile_url")
            result = log_lead_response(
                company=company,
                response_type=response_type,
                contact_name=contact_name,
                contact_email=contact_email,
                notes=notes,
                pain_point_summary=pain_point_summary,
                source_channel=source_channel,
                linkedin_profile_url=linkedin_profile_url,
            )
            result["_agent"] = {
                "suggested_next_step": "Lead logged. Optionally call GetRecommendationsFromTrends to refresh next steps.",
                "possible_tools": ["GetRecommendationsFromTrends"],
            }
            text = json.dumps(result, indent=2)
        elif name == "AnalyzePainPointTrends":
            days = args.get("days")
            if days is None:
                days = 7
            else:
                try:
                    days = int(days)
                except (TypeError, ValueError):
                    days = 7
            result = analyze_pain_point_trends(days=days)
            result["_agent"] = {
                "suggested_next_step": "Use weekly_summary and by_category to decide messaging; or call GetRecommendationsFromTrends for actions.",
                "possible_tools": ["GetRecommendationsFromTrends"],
            }
            text = json.dumps(result, indent=2)
        elif name == "GetRecommendationsFromTrends":
            days = args.get("days")
            if days is None:
                days = 7
            else:
                try:
                    days = int(days)
                except (TypeError, ValueError):
                    days = 7
            trends = analyze_pain_point_trends(days=days)
            recommendations = get_recommendations_from_trends(trends)
            result = {
                **trends,
                "recommendations": recommendations,
                "_agent": {
                    "suggested_next_step": "Use recommendations[].action and priority to suggest what to build or highlight next.",
                    "possible_tools": [],
                },
            }
            text = json.dumps(result, indent=2)
        else:
            raise ValueError("Unknown tool")
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"content": [{"type": "text", "text": text}]},
        }
    except Exception as e:
        msg = str(e) if len(str(e)) <= 200 and "api key" not in str(e).lower() else TOOL_ERROR_MESSAGE
        if msg == TOOL_ERROR_MESSAGE:
            sys.stderr.write(f"[{SERVER_NAME}] {e}\n")
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32603, "message": msg}}


def handle_request(req):
    req_id = req.get("id")
    method = req.get("method") or ""
    params = req.get("params") or {}
    if method == "initialize":
        return handle_initialize(req_id)
    if method == "tools/list":
        return handle_tools_list(req_id)
    if method == "tools/call":
        return handle_tools_call(req_id, params)
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def main():
    for line in sys.stdin:
        line = line.rstrip("\n\r")
        if not line:
            continue
        if len(line.encode("utf-8")) > MAX_LINE_BYTES:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Request too large."}})
            continue
        try:
            req = json.loads(line)
            if req.get("jsonrpc") == "2.0" and req.get("method"):
                res = handle_request(req)
                send(res)
        except json.JSONDecodeError:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})


if __name__ == "__main__":
    main()
