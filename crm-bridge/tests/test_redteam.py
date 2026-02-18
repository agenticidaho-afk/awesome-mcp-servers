"""
Red-team tests: attack surfaces and info-leak checks.
Run: PYTHONPATH=src python -m pytest crm-bridge/tests/test_redteam.py -v
"""
import json
import os
import tempfile
from pathlib import Path

import pytest

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))


# --- Lead file path safety (CRM_LEADS_DIR) ---

def test_lead_slug_rejects_path_traversal():
    """Company must not produce path traversal in filename."""
    from db import _lead_slug
    assert ".." not in _lead_slug("../../../etc/passwd")
    assert "/" not in _lead_slug("foo/bar")
    assert "\\" not in _lead_slug("foo\\bar")
    assert _lead_slug("") == "lead"
    # Only safe chars in final name
    name = f"1-{_lead_slug('Acme Inc.')}.json"
    assert name.replace("-", "").replace("_", "").replace(".", "").isalnum()


def test_lead_file_always_under_dir(monkeypatch):
    """Written lead file must be under CRM_LEADS_DIR (no escape via company)."""
    import json
    from db import log_lead_response, _write_lead_file
    with tempfile.TemporaryDirectory() as d:
        monkeypatch.setenv("CRM_LEADS_DIR", d)
        monkeypatch.setenv("CRM_BRIDGE_DB", str(Path(d) / "x.db"))
        monkeypatch.delenv("CRM_BACKEND", raising=False)
        from db import get_connection, init_schema
        conn = get_connection()
        init_schema(conn)
        conn.close()
        out = log_lead_response(company="../../../etc/evil", response_type="Other")
        lead_dir = Path(d).resolve()
        files = list(lead_dir.glob("*.json"))
        assert len(files) == 1
        assert files[0].resolve().is_relative_to(lead_dir) or str(files[0].resolve()).startswith(str(lead_dir))


# --- Validation: oversized and malicious input ---

def test_validation_company_required():
    from validation import sanitize_company
    with pytest.raises(ValueError, match="company is required"):
        sanitize_company("")
    with pytest.raises(ValueError, match="company is required"):
        sanitize_company("   ")


def test_validation_control_chars_stripped():
    from validation import sanitize_company
    assert sanitize_company("Acme\x00\x1f") == "Acme"


def test_validation_company_max_length():
    from validation import sanitize_company, MAX_COMPANY_LEN
    with pytest.raises(ValueError, match="at most"):
        sanitize_company("x" * (MAX_COMPANY_LEN + 1))


def test_validation_response_type_not_in_allowlist():
    from db import log_lead_response
    with pytest.raises(ValueError, match="response_type must be one of"):
        log_lead_response(company="Acme", response_type="<script>alert(1)</script>")


# --- HTTP: error responses must not leak internals ---

def test_ready_error_no_raw_exception(monkeypatch):
    """When DB/trends fail, /ready must return generic error (no exception text leak)."""
    import urllib.request
    import urllib.error
    import threading
    import time
    import socket
    from unittest.mock import patch
    port = 0
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        port = s.getsockname()[1]
    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / "test.db"
    monkeypatch.setenv("CRM_HTTP_PORT", str(port))
    monkeypatch.setenv("CRM_BRIDGE_DB", str(db_path))
    monkeypatch.delenv("CRM_HTTP_API_KEY", raising=False)
    monkeypatch.delenv("CRM_HTTP_REQUIRE_AUTH", raising=False)
    import crm_http
    from http.server import HTTPServer
    def fail(*args, **kwargs):
        raise RuntimeError("secret_leak_do_not_expose_path_xyz")
    with patch.object(crm_http, "analyze_pain_point_trends", side_effect=fail):
        server = HTTPServer(("", port), crm_http.CRMHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        time.sleep(0.4)
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{port}/ready")
            with urllib.request.urlopen(req, timeout=5) as r:
                body = r.read().decode()
        except urllib.error.HTTPError as e:
            body = e.read().decode()
        finally:
            server.shutdown()
    data = json.loads(body)
    err = data.get("error", "")
    assert "secret_leak" not in err and "path_xyz" not in err, "Ready must not leak exception text"
    assert err == "Unavailable" or "unavailable" in err.lower(), "Ready should return generic Unavailable"


# Pipeline path safety is covered by Node tests: tests/pipeline-utils.test.ts
