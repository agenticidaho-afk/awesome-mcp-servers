"""
Tests for validation.py. Run: PYTHONPATH=src python -m pytest crm-bridge/tests/test_validation.py -v
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest
from validation import sanitize_company, sanitize_lead_input
from validation import MAX_COMPANY_LEN, MAX_CONTACT_NAME_LEN, MAX_NOTES_LEN


def test_company_required():
    with pytest.raises(ValueError, match="company is required"):
        sanitize_company(None)
    with pytest.raises(ValueError, match="company is required"):
        sanitize_company("   ")


def test_company_strips_and_returns():
    assert sanitize_company("  Acme Corp  ") == "Acme Corp"


def test_company_max_length_rejected():
    with pytest.raises(ValueError, match="at most"):
        sanitize_company("x" * (MAX_COMPANY_LEN + 1))


def test_company_control_chars_stripped():
    assert sanitize_company("Acme\x00Corp") == "AcmeCorp"


def test_lead_input_company_required():
    with pytest.raises(ValueError, match="company is required"):
        sanitize_lead_input("", "Request for Demo")


def test_lead_input_returns_tuple():
    out = sanitize_lead_input("Acme", "Request for Demo")
    assert len(out) == 8
    assert out[0] == "Acme"
    assert out[1] == "Request for Demo"


def test_lead_input_optional_fields():
    out = sanitize_lead_input(
        "Acme", "Price Objection",
        contact_name="Jane Doe",
        source_channel="  EMAIL  ",
    )
    assert out[2] == "Jane Doe"
    assert out[6] == "email"


def test_lead_input_notes_over_max_raises():
    with pytest.raises(ValueError, match="notes"):
        sanitize_lead_input("Acme", "Other", notes="x" * (MAX_NOTES_LEN + 1))


def test_lead_input_contact_name_truncated():
    long_name = "x" * (MAX_CONTACT_NAME_LEN + 100)
    out = sanitize_lead_input("Acme", "Other", contact_name=long_name)
    assert len(out[2]) == MAX_CONTACT_NAME_LEN


def test_lead_input_source_channel_invalid_becomes_none():
    out = sanitize_lead_input("Acme", "Other", source_channel="slack")
    assert out[6] is None
