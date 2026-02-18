"""
SQLite (default) and optional Notion persistence for lead responses.
Set CRM_BACKEND=notion with NOTION_API_KEY and NOTION_DATABASE_ID to use Notion.
Input validation and length limits via validation.sanitize_lead_input.
Optional: set CRM_LEADS_DIR to a directory path (e.g. out/crm-leads) to write one JSON file per lead for full record-keeping.
"""
import json
import os
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from validation import sanitize_lead_input


def _lead_slug(company: str, max_len: int = 40) -> str:
    s = re.sub(r"[^\w\s-]", "", (company or "").strip())
    s = re.sub(r"[-\s]+", "_", s).strip("_").lower()
    return (s[:max_len]) if s else "lead"


def _write_lead_file(record: dict) -> None:
    """Write one JSON file per lead when CRM_LEADS_DIR is set. Keeps full data per entry."""
    leads_dir = (os.environ.get("CRM_LEADS_DIR") or "").strip()
    if not leads_dir:
        return
    path_dir = Path(leads_dir).resolve()
    try:
        path_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        return
    slug = _lead_slug(record.get("company", ""))
    lead_id = record.get("id", 0)
    name = f"{lead_id}-{slug}.json"
    if not name.replace("-", "").replace("_", "").replace(".", "").isalnum():
        name = f"{lead_id}-lead.json"
    path_file = path_dir / name
    payload = {
        "id": record.get("id"),
        "company": record.get("company"),
        "contact_name": record.get("contact_name"),
        "contact_email": record.get("contact_email"),
        "response_type": record.get("response_type"),
        "notes": record.get("notes"),
        "pain_point_summary": record.get("pain_point_summary"),
        "source_channel": record.get("source_channel"),
        "linkedin_profile_url": record.get("linkedin_profile_url"),
        "created_at": record.get("created_at"),
        "extras": {"follow_ups": [], "research_notes": "", "tags": []},
    }
    try:
        path_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    except OSError:
        pass

def _backend() -> str:
    return (os.environ.get("CRM_BACKEND") or "sqlite").strip().lower()

# Default DB next to the script; overridable via env.
def _db_path() -> Path:
    default = Path(__file__).resolve().parent / "lead_responses.db"
    return Path(os.environ.get("CRM_BRIDGE_DB", str(default)))

RESPONSE_TYPES = ("Price Objection", "Security Concern", "Request for Demo", "Not Interested", "Other")

def get_connection():
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn

def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS lead_responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            contact_name TEXT,
            contact_email TEXT,
            response_type TEXT NOT NULL,
            notes TEXT,
            pain_point_summary TEXT,
            source_channel TEXT,
            linkedin_profile_url TEXT,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_lead_created_at ON lead_responses(created_at);
        CREATE INDEX IF NOT EXISTS idx_lead_response_type ON lead_responses(response_type);
    """)
    # Migration: add LinkedIn columns if table existed without them
    cur = conn.execute("SELECT name FROM pragma_table_info('lead_responses') WHERE name='source_channel'")
    if cur.fetchone() is None:
        try:
            conn.execute("ALTER TABLE lead_responses ADD COLUMN source_channel TEXT")
        except sqlite3.OperationalError:
            pass
    cur = conn.execute("SELECT name FROM pragma_table_info('lead_responses') WHERE name='linkedin_profile_url'")
    if cur.fetchone() is None:
        try:
            conn.execute("ALTER TABLE lead_responses ADD COLUMN linkedin_profile_url TEXT")
        except sqlite3.OperationalError:
            pass
    conn.commit()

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
    if _backend() == "notion":
        from db_notion import log_lead_response as notion_log
        company, response_type, contact_name, contact_email, notes, pain_point_summary, channel, linkedin_profile_url = sanitize_lead_input(
            company, response_type, contact_name, contact_email, notes, pain_point_summary, source_channel, linkedin_profile_url
        )
        out = notion_log(
            company=company,
            response_type=response_type,
            contact_name=contact_name,
            contact_email=contact_email,
            notes=notes,
            pain_point_summary=pain_point_summary,
            source_channel=channel,
            linkedin_profile_url=linkedin_profile_url,
        )
        _write_lead_file(out)
        return out
    company, _, contact_name, contact_email, notes, pain_point_summary, channel, linkedin_profile_url = sanitize_lead_input(
        company, response_type, contact_name, contact_email, notes, pain_point_summary, source_channel, linkedin_profile_url
    )
    now = datetime.utcnow().isoformat() + "Z"
    conn = get_connection()
    try:
        init_schema(conn)
        cur = conn.execute(
            """INSERT INTO lead_responses
               (company, contact_name, contact_email, response_type, notes, pain_point_summary, source_channel, linkedin_profile_url, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                company,
                contact_name,
                contact_email,
                response_type,
                notes,
                pain_point_summary,
                channel,
                linkedin_profile_url,
                now,
            ),
        )
        conn.commit()
        row_id = cur.lastrowid
        out = {
            "id": row_id,
            "company": company,
            "contact_name": contact_name,
            "contact_email": contact_email,
            "response_type": response_type,
            "notes": notes,
            "pain_point_summary": pain_point_summary,
            "source_channel": channel,
            "linkedin_profile_url": linkedin_profile_url,
            "created_at": now,
        }
        _write_lead_file(out)
        return out
    finally:
        conn.close()

def analyze_pain_point_trends(days: int = 7) -> dict:
    if days < 1 or days > 365:
        raise ValueError("days must be between 1 and 365")
    if _backend() == "notion":
        from db_notion import analyze_pain_point_trends as notion_analyze
        return notion_analyze(days=days)
    since = (datetime.utcnow() - timedelta(days=days)).isoformat() + "Z"
    conn = get_connection()
    try:
        init_schema(conn)
        # Counts by response_type
        count_rows = conn.execute(
            """SELECT response_type, COUNT(*) FROM lead_responses
               WHERE created_at >= ? GROUP BY response_type""",
            (since,),
        ).fetchall()
        counts = {row[0]: row[1] for row in count_rows}
        # Recent entries for themes
        rows = conn.execute(
            """SELECT company, contact_name, response_type, pain_point_summary, notes, source_channel, linkedin_profile_url, created_at
               FROM lead_responses WHERE created_at >= ? ORDER BY created_at DESC LIMIT 100""",
            (since,),
        ).fetchall()
        total = sum(counts.values())
        by_type = dict(counts)
        recent = [
            {
                "company": r["company"],
                "contact_name": r["contact_name"],
                "response_type": r["response_type"],
                "pain_point_summary": r["pain_point_summary"],
                "notes": r["notes"],
                "source_channel": r["source_channel"] if "source_channel" in r.keys() else None,
                "linkedin_profile_url": r["linkedin_profile_url"] if "linkedin_profile_url" in r.keys() else None,
                "created_at": r["created_at"],
            }
            for r in rows
        ]
        # Summary sentence for "what the market wants"
        summary_parts = []
        if total == 0:
            summary_parts.append(f"No lead responses in the last {days} days.")
        else:
            summary_parts.append(f"In the last {days} days, {total} lead response(s) were logged.")
            if by_type.get("Request for Demo"):
                summary_parts.append(
                    f"{by_type['Request for Demo']} requested a demo — prioritize follow-up."
                )
            if by_type.get("Price Objection"):
                summary_parts.append(
                    f"{by_type['Price Objection']} had price objections — consider pricing content or ROI framing."
                )
            if by_type.get("Security Concern"):
                summary_parts.append(
                    f"{by_type['Security Concern']} raised security concerns — highlight security MCPs or compliance."
                )
            if by_type.get("Not Interested"):
                summary_parts.append(
                    f"{by_type['Not Interested']} not interested — refine targeting or messaging."
                )
        return {
            "period_days": days,
            "since": since,
            "total_responses": total,
            "by_category": by_type,
            "recent": recent,
            "weekly_summary": " ".join(summary_parts),
        }
    finally:
        conn.close()
