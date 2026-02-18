"""Tests for recommendations.get_recommendations_from_trends."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from recommendations import get_recommendations_from_trends


def test_empty_trends_returns_low_priority():
    recs = get_recommendations_from_trends({"by_category": {}, "total_responses": 0, "period_days": 7})
    assert len(recs) >= 1
    assert any("No responses" in r.get("reason", "") for r in recs)


def test_demo_count_adds_high_priority():
    recs = get_recommendations_from_trends({
        "by_category": {"Request for Demo": 2},
        "total_responses": 2,
        "period_days": 7,
    })
    assert any("demo" in r.get("action", "").lower() for r in recs)
    assert any(r.get("priority") == "high" for r in recs)


def test_security_two_adds_high():
    recs = get_recommendations_from_trends({
        "by_category": {"Security Concern": 2},
        "total_responses": 2,
        "period_days": 14,
    })
    assert any("security" in r.get("action", "").lower() for r in recs)


def test_each_rec_has_action_reason_priority():
    recs = get_recommendations_from_trends({
        "by_category": {"Request for Demo": 1},
        "total_responses": 1,
        "period_days": 7,
    })
    for r in recs:
        assert "action" in r and "reason" in r and "priority" in r
