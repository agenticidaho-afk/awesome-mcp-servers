"""
Tests for CRM HTTP API: /health, /ready, POST /lead.
Starts server in a background thread. Run: PYTHONPATH=src python -m pytest crm-bridge/tests/test_http.py -v
"""
import json
import os
import pytest
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def _get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=5) as r:
        return r.getcode(), r.read().decode()


def _post(url, data, headers=None):
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=json.dumps(data).encode(), headers=h, method="POST")
    with urllib.request.urlopen(req, timeout=5) as r:
        return r.getcode(), r.read().decode()


def _get_error(url):
    try:
        _get(url)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    raise AssertionError("expected HTTPError")


def _post_error(url, data):
    try:
        _post(url, data)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    raise AssertionError("expected HTTPError")


class TestCRMHTTP:
    @pytest.fixture(scope="class")
    def server(self, tmp_path_factory):
        port = _free_port()
        db_path = tmp_path_factory.mktemp("db") / "test.db"
        env = os.environ.copy()
        env["CRM_HTTP_PORT"] = str(port)
        env["CRM_BRIDGE_DB"] = str(db_path)
        env.pop("CRM_HTTP_API_KEY", None)
        env.pop("CRM_HTTP_REQUIRE_AUTH", None)
        orig_env = {}
        for k in ("CRM_HTTP_PORT", "CRM_BRIDGE_DB", "CRM_HTTP_API_KEY", "CRM_HTTP_REQUIRE_AUTH"):
            orig_env[k] = os.environ.get(k)
        for k, v in (("CRM_HTTP_PORT", str(port)), ("CRM_BRIDGE_DB", str(db_path))):
            os.environ[k] = v
        for k in ("CRM_HTTP_API_KEY", "CRM_HTTP_REQUIRE_AUTH"):
            os.environ.pop(k, None)
        import http.server
        import crm_http
        server = http.server.HTTPServer(("", port), crm_http.CRMHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        time.sleep(0.3)
        base = f"http://127.0.0.1:{port}"
        yield base, server
        server.shutdown()
        for k, v in orig_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def test_health_returns_200(self, server):
        base, _ = server
        code, body = _get(f"{base}/health")
        assert code == 200
        data = json.loads(body)
        assert data.get("status") == "ok"

    def test_ready_returns_200_when_db_ok(self, server):
        base, _ = server
        code, body = _get(f"{base}/ready")
        assert code == 200
        data = json.loads(body)
        assert data.get("status") == "ready"

    def test_post_lead_success(self, server):
        base, _ = server
        code, body = _post(f"{base}/lead", {"company": "TestCo", "response_type": "Request for Demo"})
        assert code == 201
        data = json.loads(body)
        assert data.get("company") == "TestCo"
        assert "id" in data

    def test_post_lead_missing_company_400(self, server):
        base, _ = server
        code, body = _post_error(f"{base}/lead", {"response_type": "Request for Demo"})
        assert code == 400
        data = json.loads(body)
        assert "error" in data and "company" in data["error"].lower()

    def test_post_lead_invalid_type_400(self, server):
        base, _ = server
        code, body = _post_error(f"{base}/lead", {"company": "Acme", "response_type": "Invalid"})
        assert code == 400


class TestCRMHTTPRequireAuth:
    """When CRM_HTTP_REQUIRE_AUTH=1, /health is still 200 (no auth), /ready requires auth (401)."""

    @pytest.fixture(scope="class")
    def server_require_auth(self, tmp_path_factory):
        import importlib
        port = _free_port()
        db_path = tmp_path_factory.mktemp("db2") / "test2.db"
        orig = {k: os.environ.get(k) for k in ("CRM_HTTP_REQUIRE_AUTH", "CRM_HTTP_API_KEY", "CRM_HTTP_PORT", "CRM_BRIDGE_DB")}
        os.environ["CRM_HTTP_REQUIRE_AUTH"] = "1"
        os.environ["CRM_HTTP_PORT"] = str(port)
        os.environ["CRM_BRIDGE_DB"] = str(db_path)
        os.environ.pop("CRM_HTTP_API_KEY", None)
        import http.server
        import crm_http
        importlib.reload(crm_http)
        server = http.server.HTTPServer(("", port), crm_http.CRMHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        time.sleep(0.3)
        base = f"http://127.0.0.1:{port}"
        yield base, server
        server.shutdown()
        for k, v in orig.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        importlib.reload(crm_http)

    def test_health_no_auth_returns_200(self, server_require_auth):
        base, _ = server_require_auth
        code, _ = _get(f"{base}/health")
        assert code == 200

    def test_ready_without_key_returns_401(self, server_require_auth):
        base, _ = server_require_auth
        code, body = _get_error(f"{base}/ready")
        assert code == 401
        data = json.loads(body)
        assert "error" in data or "Unauthorized" in body
