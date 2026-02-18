"""
Shared validation and length limits for CRM (MCP and HTTP).
Prevents DoS, injection, and oversized payloads.
"""
import re

# Length limits (chars)
MAX_COMPANY_LEN = 500
MAX_CONTACT_NAME_LEN = 200
MAX_CONTACT_EMAIL_LEN = 320
MAX_NOTES_LEN = 2000
MAX_PAIN_POINT_LEN = 2000
MAX_LINKEDIN_URL_LEN = 500

# Control chars and nulls
CONTROL_OR_NULL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _trunc(s: str | None, max_len: int) -> str | None:
    if s is None:
        return None
    s = str(s).strip()
    if not s:
        return None
    s = CONTROL_OR_NULL.sub("", s)
    return s[:max_len] if len(s) > max_len else s


def sanitize_company(company: str | None) -> str:
    if not company or not str(company).strip():
        raise ValueError("company is required")
    s = CONTROL_OR_NULL.sub("", str(company).strip())
    if len(s) > MAX_COMPANY_LEN:
        raise ValueError(f"company must be at most {MAX_COMPANY_LEN} characters")
    return s


def sanitize_optional_string(
    value: str | None,
    max_len: int,
    field_name: str,
) -> str | None:
    if value is None:
        return None
    s = CONTROL_OR_NULL.sub("", str(value).strip())
    if not s:
        return None
    if len(s) > max_len:
        raise ValueError(f"{field_name} must be at most {max_len} characters")
    return s


def sanitize_lead_input(
    company: str,
    response_type: str,
    contact_name: str | None = None,
    contact_email: str | None = None,
    notes: str | None = None,
    pain_point_summary: str | None = None,
    source_channel: str | None = None,
    linkedin_profile_url: str | None = None,
) -> tuple[str, str, str | None, str | None, str | None, str | None, str | None, str | None]:
    company = sanitize_company(company)
    contact_name = _trunc(contact_name, MAX_CONTACT_NAME_LEN)
    contact_email = _trunc(contact_email, MAX_CONTACT_EMAIL_LEN)
    if notes is not None:
        notes = sanitize_optional_string(notes, MAX_NOTES_LEN, "notes") or None
    if pain_point_summary is not None:
        pain_point_summary = sanitize_optional_string(pain_point_summary, MAX_PAIN_POINT_LEN, "pain_point_summary") or None
    if linkedin_profile_url is not None:
        linkedin_profile_url = sanitize_optional_string(linkedin_profile_url, MAX_LINKEDIN_URL_LEN, "linkedin_profile_url") or None
    channel = (source_channel or "").strip().lower() or None
    if channel and channel not in ("email", "linkedin"):
        channel = None
    return company, response_type, contact_name, contact_email, notes, pain_point_summary, channel, linkedin_profile_url
