"""
Tests for chat module: get_crm_context, build_system_prompt, chat (no LLM).
Run: PYTHONPATH=src python -m pytest crm-bridge/tests/test_chat.py -v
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


def test_get_crm_context_returns_dict():
    from chat import get_crm_context
    ctx = get_crm_context(days=7)
    assert "period_days" in ctx
    assert "weekly_summary" in ctx
    assert "recommendations" in ctx
    assert "recent_leads" in ctx
    assert ctx["period_days"] == 7


def test_build_system_prompt_with_error():
    from chat import build_system_prompt
    prompt = build_system_prompt({"error": "DB unavailable"})
    assert "CRM assistant" in prompt
    assert "DB unavailable" in prompt


def test_build_system_prompt_with_data():
    from chat import build_system_prompt
    ctx = {
        "period_days": 14,
        "weekly_summary": "2 demos requested.",
        "by_category": {"Request for Demo": 2},
        "recommendations": [{"action": "Follow up", "reason": "Demos", "priority": "high"}],
        "recent_leads": [{"company": "Acme", "response_type": "Request for Demo"}],
    }
    prompt = build_system_prompt(ctx)
    assert "14" in prompt
    assert "2 demos" in prompt
    assert "Follow up" in prompt
    assert "Acme" in prompt


def test_chat_empty_message():
    from chat import chat
    reply = chat("", [])
    assert "Please type" in reply or "message" in reply.lower()


def test_chat_message_too_long():
    from chat import chat
    reply = chat("x" * 5000, [])
    assert "too long" in reply.lower() or "4000" in reply


def test_chat_no_api_key_returns_error_message():
    from chat import chat
    os.environ.pop("OPENAI_API_KEY", None)
    os.environ.pop("OPENROUTER_API_KEY", None)
    reply = chat("What are my top pain points?", [])
    assert "OPENAI" in reply or "OPENROUTER" in reply or "API key" in reply or "not available" in reply.lower()
