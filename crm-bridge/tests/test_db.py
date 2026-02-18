"""
Tests for db.py: log_lead_response, analyze_pain_point_trends (SQLite backend).
Uses a temporary database. Run with: PYTHONPATH=src python -m pytest crm-bridge/tests/test_db.py -v
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest


@pytest.fixture(autouse=True)
def temp_db(monkeypatch):
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    monkeypatch.setenv("CRM_BRIDGE_DB", path)
    monkeypatch.delenv("CRM_BACKEND", raising=False)
    yield path
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass


def test_log_lead_response_minimal():
    from db import log_lead_response

    out = log_lead_response(company="TestCo", response_type="Request for Demo")
    assert "id" in out
    assert out["company"] == "TestCo"
    assert out["response_type"] == "Request for Demo"
    assert "created_at" in out


def test_log_lead_response_with_optionals():
    from db import log_lead_response

    out = log_lead_response(
        company="Acme",
        response_type="Security Concern",
        contact_name="Jane",
        contact_email="jane@acme.com",
        notes="Asked about SOC2",
    )
    assert out["company"] == "Acme"
    assert out["contact_name"] == "Jane"
    assert out["contact_email"] == "jane@acme.com"
    assert out["notes"] == "Asked about SOC2"


def test_log_lead_response_invalid_type():
    from db import log_lead_response

    with pytest.raises(ValueError, match="response_type must be one of"):
        log_lead_response(company="Acme", response_type="Invalid Type")


def test_log_lead_response_validation_company_too_long():
    from db import log_lead_response
    from validation import MAX_COMPANY_LEN

    with pytest.raises(ValueError, match="company must be at most"):
        log_lead_response(company="x" * (MAX_COMPANY_LEN + 1), response_type="Other")


def test_analyze_pain_point_trends_empty():
    from db import analyze_pain_point_trends

    trends = analyze_pain_point_trends(days=7)
    assert trends["total_responses"] == 0
    assert trends["period_days"] == 7
    assert "by_category" in trends
    assert "weekly_summary" in trends
    assert "recent" in trends


def test_analyze_pain_point_trends_after_log():
    from db import log_lead_response, analyze_pain_point_trends

    log_lead_response(company="TrendCo", response_type="Request for Demo")
    trends = analyze_pain_point_trends(days=7)
    assert trends["total_responses"] == 1
    assert trends["by_category"].get("Request for Demo") == 1
    assert len(trends["recent"]) == 1
    assert trends["recent"][0]["company"] == "TrendCo"


def test_analyze_pain_point_trends_days_bounds():
    from db import analyze_pain_point_trends

    with pytest.raises(ValueError, match="days must be between"):
        analyze_pain_point_trends(days=0)
    with pytest.raises(ValueError, match="days must be between"):
        analyze_pain_point_trends(days=400)


def test_lead_slug():
    from db import _lead_slug

    assert _lead_slug("Acme Inc.") == "acme_inc"
    assert _lead_slug("") == "lead"
    assert _lead_slug("  Foo-Bar  ") == "foo_bar"
    assert _lead_slug("x" * 50)[:40] == "x" * 40


def test_log_lead_creates_file_when_crm_leads_dir_set(monkeypatch, temp_db):
    import json
    from db import log_lead_response

    with tempfile.TemporaryDirectory() as d:
        monkeypatch.setenv("CRM_LEADS_DIR", d)
        out = log_lead_response(company="FileCo", response_type="Other")
        lead_id = out["id"]
        files = list(Path(d).glob("*.json"))
        assert len(files) == 1
        content = json.loads(files[0].read_text(encoding="utf-8"))
        assert content["id"] == lead_id
        assert content["company"] == "FileCo"
        assert "extras" in content
        assert content["extras"]["follow_ups"] == []
        assert "research_notes" in content["extras"]
        assert "tags" in content["extras"]
