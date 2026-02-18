#!/usr/bin/env python3
"""
Generate a static HTML CRM dashboard from SQLite. Run from repo root or crm-bridge.
Output: out/crm-dashboard.html — open in browser or host for a quick link.
"""
import os
import sys
from pathlib import Path

# Allow running from repo root or from crm-bridge
ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "crm-bridge" / "src"))
os.chdir(ROOT)

from db import analyze_pain_point_trends
from recommendations import get_recommendations_from_trends

OUT_DIR = ROOT / "out"
OUT_FILE = OUT_DIR / "crm-dashboard.html"
DAYS = 14


def main():
    trends = analyze_pain_point_trends(days=DAYS)
    recs = get_recommendations_from_trends(trends)
    by_cat = trends.get("by_category") or {}
    recent = trends.get("recent") or []
    total = trends.get("total_responses") or 0

    rows = "".join(
        f"""<tr>
            <td>{_h(r.get('company', ''))}</td>
            <td>{_h(r.get('response_type', ''))}</td>
            <td>{_h(r.get('contact_name') or '—')}</td>
            <td>{_h(r.get('source_channel') or '—')}</td>
            <td>{_h((r.get('pain_point_summary') or '')[:80])}</td>
            <td>{_h(r.get('created_at', '')[:10])}</td>
        </tr>"""
        for r in recent[:50]
    )

    rec_rows = "".join(
        f"""<tr>
            <td><span class="priority {_h(r.get('priority', ''))}">{_h(r.get('priority', ''))}</span></td>
            <td>{_h(r.get('action', ''))}</td>
            <td>{_h(r.get('reason', ''))}</td>
        </tr>"""
        for r in recs
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>CRM – Lead trends</title>
    <style>
        body {{ font-family: system-ui, sans-serif; max-width: 900px; margin: 0 auto; padding: 1.5rem; background: #f8f9fa; }}
        h1 {{ margin: 0 0 0.5rem; }}
        .meta {{ color: #666; font-size: 0.9rem; margin-bottom: 1.5rem; }}
        section {{ background: #fff; border-radius: 8px; padding: 1.25rem; margin-bottom: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,.08); }}
        h2 {{ margin: 0 0 0.75rem; font-size: 1.1rem; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
        th, td {{ text-align: left; padding: 0.5rem 0.75rem; border-bottom: 1px solid #eee; }}
        th {{ color: #666; font-weight: 600; }}
        .priority {{ display: inline-block; padding: 0.2em 0.5em; border-radius: 4px; font-size: 0.8rem; }}
        .priority.high {{ background: #fee2e2; color: #991b1b; }}
        .priority.medium {{ background: #fef3c7; color: #92400e; }}
        .priority.low {{ background: #e0e7ff; color: #3730a3; }}
        .summary {{ white-space: pre-wrap; color: #374151; line-height: 1.5; }}
        .counts {{ display: flex; gap: 1rem; flex-wrap: wrap; margin-bottom: 0.5rem; }}
        .count {{ background: #f3f4f6; padding: 0.35rem 0.75rem; border-radius: 6px; font-size: 0.85rem; }}
    </style>
</head>
<body>
    <h1>CRM dashboard</h1>
    <p class="meta">Last {DAYS} days. Regenerate with: <code>python crm-bridge/scripts/generate_crm_dashboard.py</code></p>

    <section>
        <h2>Summary</h2>
        <p class="summary">{_h(trends.get('weekly_summary', ''))}</p>
        <div class="counts">
            <span class="count">Total: <strong>{total}</strong></span>
            """ + "".join(f'<span class="count">{_h(k)}: <strong>{v}</strong></span>' for k, v in by_cat.items()) + """
        </div>
    </section>

    <section>
        <h2>What to do next</h2>
        <table>
            <thead><tr><th>Priority</th><th>Action</th><th>Reason</th></tr></thead>
            <tbody>""" + rec_rows + """</tbody>
        </table>
    </section>

    <section>
        <h2>Recent leads</h2>
        <table>
            <thead><tr><th>Company</th><th>Type</th><th>Contact</th><th>Channel</th><th>Pain point</th><th>Date</th></tr></thead>
            <tbody>""" + rows + """</tbody>
        </table>
    </section>
</body>
</html>"""

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_FILE}")


def _h(s: str) -> str:
    if not s:
        return ""
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


if __name__ == "__main__":
    main()
