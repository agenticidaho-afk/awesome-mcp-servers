#!/usr/bin/env python3
"""
CRM HTTP API for agentic AI agents that don't use MCP.
Endpoints: POST /lead, GET /trends?days=7, GET /recommendations?days=7, GET /chat (interactive AI), POST /chat, GET / (discovery).
Set CRM_HTTP_PORT (default 8765), optional CRM_HTTP_API_KEY for Bearer or X-API-Key auth.
Chat uses OPENAI_API_KEY or OPENROUTER_API_KEY. CORS enabled.
"""
import hmac
import json
import os
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from db import log_lead_response, analyze_pain_point_trends
from recommendations import get_recommendations_from_trends

PORT = int((os.environ.get("PORT") or os.environ.get("CRM_HTTP_PORT") or "8765").strip() or "8765")
API_KEY = (os.environ.get("CRM_HTTP_API_KEY") or "").strip()
REQUIRE_AUTH = os.environ.get("CRM_HTTP_REQUIRE_AUTH", "").strip().lower() in ("1", "true", "yes")
RESPONSE_TYPES = ("Price Objection", "Security Concern", "Request for Demo", "Not Interested", "Other")
MAX_BODY_BYTES = 64 * 1024  # 64 KB for POST /lead
MAX_CHAT_BODY_BYTES = 16 * 1024  # 16 KB for POST /chat
RATE_LIMIT_REQUESTS = 60
RATE_LIMIT_WINDOW_SEC = 60
CHAT_RATE_LIMIT = 30
CHAT_RATE_WINDOW_SEC = 60
_lead_rate: dict[str, list[float]] = {}
_chat_rate: dict[str, list[float]] = {}
_SRC_DIR = Path(__file__).resolve().parent

def _load_chat_html() -> bytes:
    for base in (_SRC_DIR, Path.cwd() / "crm-bridge" / "src", Path.cwd()):
        p = base / "chat.html"
        if p.is_file():
            return p.read_bytes()
    return b""
_CHAT_HTML = _load_chat_html()

_NAV = b'<nav class="crm-nav"><a href="/chat">Chat</a> | <a href="/dashboard">Dashboard</a></nav><style>.crm-nav{margin:-1.5rem -1.5rem 1rem -1.5rem;padding:.6rem 1.5rem;background:#1a2332;font-size:.9rem}.crm-nav a{color:#58a6ff;text-decoration:none}.crm-nav a:hover{text-decoration:underline}</style>'

def _load_dashboard_html() -> bytes:
    for base in (Path.cwd(), _SRC_DIR.parent.parent):
        p = base / "out" / "crm-dashboard.html"
        if p.is_file():
            raw = p.read_bytes()
            if b"<body>" in raw:
                raw = raw.replace(b"<body>", b"<body>" + _NAV, 1)
            return raw
    return b""

def _get_dashboard_html() -> bytes:
    out = _load_dashboard_html()
    if out:
        return out
    return b"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>CRM - Dashboard</title></head><body>""" + _NAV + b"""<h1>Dashboard</h1><p>Run from project root to generate: <code>npm run crm-dashboard</code></p><p>Then refresh this page.</p></body></html>"""


def _agent_hint(suggested: str, possible_tools: list):
    return {"_agent": {"suggested_next_step": suggested, "possible_tools": possible_tools}}


class CRMHandler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-API-Key")

    def _auth(self) -> bool:
        if REQUIRE_AUTH and not API_KEY:
            return False  # Production: require key when REQUIRE_AUTH=1
        if not API_KEY:
            return True
        provided = None
        auth = self.headers.get("Authorization", "").strip()
        if auth.startswith("Bearer "):
            provided = auth[7:].strip()
        else:
            provided = (self.headers.get("X-API-Key") or "").strip()
        if provided is None:
            return False
        return hmac.compare_digest(provided.encode("utf-8"), API_KEY.encode("utf-8"))

    def _json(self, obj, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self._cors()
        self.end_headers()
        self.wfile.write(json.dumps(obj, indent=2).encode("utf-8"))

    def _err(self, message: str, status: int = 400):
        self._json({"error": message}, status=status)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        raw_path = urlparse(self.path).path or "/"
        path = raw_path.rstrip("/") or "/"
        path_lower = path.lower()
        # Allow GET /, /chat, /health, /dashboard without auth so the chat UI loads in the browser
        if path not in ("/health", "/dashboard", "/", "/chat") and not self._auth():
            self._err("Unauthorized", 401)
            return
        qs = parse_qs(urlparse(self.path).query)
        if path == "/" or path == "":
            if _CHAT_HTML:
                self.send_response(302)
                self.send_header("Location", "/chat")
                self._cors()
                self.end_headers()
                return
            self._json({
                "service": "crm-http",
                "endpoints": [
                    "GET /health - liveness (no auth)",
                    "GET /ready - readiness (DB reachable, optional auth)",
                    "POST /lead - log a lead response (JSON body)",
                    "GET /trends?days=7 - analyze trends",
                    "GET /recommendations?days=7 - trends + recommended actions",
                    "GET /chat - interactive CRM chat UI",
                    "POST /chat - chat with AI (JSON: message, history?, days?)",
                ],
            })
            return
        if _CHAT_HTML and path_lower == "/chat":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self._cors()
            self.end_headers()
            self.wfile.write(_CHAT_HTML)
            return
        if path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self._cors()
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok", "service": "crm-http"}, indent=2).encode("utf-8"))
            return
        if path_lower == "/chat":
            if _CHAT_HTML:
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self._cors()
                self.end_headers()
                self.wfile.write(_CHAT_HTML)
                return
            self._err("Chat UI not found", 404)
            return
        if path == "/dashboard":
            try:
                body = _get_dashboard_html()
            except Exception:
                body = _NAV + b'<h1>Dashboard</h1><p>Could not load dashboard. Run <code>npm run crm-dashboard</code> from project root, then refresh.</p>'
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self._cors()
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/ready":
            try:
                analyze_pain_point_trends(days=1)
                self._json({"status": "ready", "db": "ok"})
            except Exception:
                self.send_response(503)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self._cors()
                self.end_headers()
                self.wfile.write(json.dumps({"status": "not_ready", "error": "Unavailable"}, indent=2).encode("utf-8"))
            return
        if path == "/trends":
            days = 7
            if "days" in qs and qs["days"]:
                try:
                    days = max(1, min(365, int(qs["days"][0])))
                except ValueError:
                    pass
            try:
                out = analyze_pain_point_trends(days=days)
                out.update(_agent_hint(
                    "Use weekly_summary and by_category to decide messaging; or GET /recommendations for actions.",
                    ["GetRecommendationsFromTrends"],
                ))
                self._json(out)
            except Exception:
                self._err("Internal error", 500)
            return
        if path == "/recommendations":
            days = 7
            if "days" in qs and qs["days"]:
                try:
                    days = max(1, min(365, int(qs["days"][0])))
                except ValueError:
                    pass
            try:
                trends = analyze_pain_point_trends(days=days)
                recs = get_recommendations_from_trends(trends)
                out = {**trends, "recommendations": recs}
                out.update(_agent_hint(
                    "Use recommendations[].action and priority to suggest what to build or highlight next.",
                    [],
                ))
                self._json(out)
            except Exception:
                self._err("Internal error", 500)
            return
        self._err("Not Found", 404)

    def _client_ip(self) -> str:
        return self.client_address[0] if self.client_address else "unknown"

    def _check_lead_rate_limit(self) -> bool:
        now = time.monotonic()
        key = self._client_ip()
        if key not in _lead_rate:
            _lead_rate[key] = []
        window = [t for t in _lead_rate[key] if now - t < RATE_LIMIT_WINDOW_SEC]
        if len(window) >= RATE_LIMIT_REQUESTS:
            return False
        window.append(now)
        _lead_rate[key] = window
        return True

    def _check_chat_rate_limit(self) -> bool:
        now = time.monotonic()
        key = self._client_ip()
        if key not in _chat_rate:
            _chat_rate[key] = []
        window = [t for t in _chat_rate[key] if now - t < CHAT_RATE_WINDOW_SEC]
        if len(window) >= CHAT_RATE_LIMIT:
            return False
        window.append(now)
        _chat_rate[key] = window
        return True

    def do_POST(self):
        if not self._auth():
            self._err("Unauthorized", 401)
            return
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path == "/lead":
            try:
                length = int(self.headers.get("Content-Length", 0))
            except ValueError:
                length = 0
            if length > MAX_BODY_BYTES:
                self._err("Request body too large", 413)
                return
            if not self._check_lead_rate_limit():
                self._err("Too many requests", 429)
                return
            try:
                body = self.rfile.read(length).decode("utf-8") if length else "{}"
                data = json.loads(body or "{}")
            except json.JSONDecodeError:
                self._err("Invalid JSON body")
                return
            company = (data.get("company") or "").strip()
            response_type = (data.get("response_type") or "").strip()
            if not company or response_type not in RESPONSE_TYPES:
                self._err("company (string) and response_type (one of " + ", ".join(RESPONSE_TYPES) + ") required")
                return
            try:
                out = log_lead_response(
                    company=company,
                    response_type=response_type,
                    contact_name=data.get("contact_name"),
                    contact_email=data.get("contact_email"),
                    notes=data.get("notes"),
                    pain_point_summary=data.get("pain_point_summary"),
                    source_channel=data.get("source_channel"),
                    linkedin_profile_url=data.get("linkedin_profile_url"),
                )
                out.update(_agent_hint(
                    "Lead logged. Optionally GET /recommendations to refresh next steps.",
                    ["GetRecommendationsFromTrends"],
                ))
                self._json(out, 201)
            except ValueError as e:
                self._err(str(e), 400)
            except Exception as e:
                self._err("Internal error", 500)
            return
        if path == "/chat":
            try:
                length = int(self.headers.get("Content-Length", 0))
            except ValueError:
                length = 0
            if length > MAX_CHAT_BODY_BYTES:
                self._err("Request body too large", 413)
                return
            if not self._check_chat_rate_limit():
                self._err("Too many requests", 429)
                return
            try:
                body = self.rfile.read(length).decode("utf-8") if length else "{}"
                data = json.loads(body or "{}")
            except json.JSONDecodeError:
                self._err("Invalid JSON body", 400)
                return
            message = (data.get("message") or "").strip()
            if not message:
                self._err("message is required", 400)
                return
            history = data.get("history")
            if not isinstance(history, list):
                history = []
            days = 7
            if "days" in data and isinstance(data["days"], (int, float)):
                days = max(1, min(365, int(data["days"])))
            try:
                from chat import chat as chat_reply
                reply = chat_reply(user_message=message, history=history, days=days)
                self._json({"reply": reply})
            except Exception:
                self._err("Chat failed.", 500)
            return
        self._err("Not Found", 404)

    def log_message(self, format, *args):
        pass  # quiet by default; set to print for debug


def main():
    # Bind to 0.0.0.0 so cloud hosts (Railway, Render) can reach the server
    server = HTTPServer(("0.0.0.0", PORT), CRMHandler)
    print(f"CRM listening on 0.0.0.0:{PORT} (CORS enabled)", flush=True)
    if _CHAT_HTML:
        print("Chat UI: loaded at /chat", flush=True)
    else:
        print("Chat UI: not found", flush=True)
    print("Ready. Health check: GET /health", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Fatal: {e}", flush=True)
        raise
