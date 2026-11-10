"""The student-added get_refund_status tool (no LLM, no API keys)."""

from __future__ import annotations

from pathlib import Path

from agent import tools
from agent.agent import issue_refund_logic
from agent.auth import AuthContext

SHOPPER_1 = AuthContext(user_id=1, role="shopper")
SHOPPER_2 = AuthContext(user_id=2, role="shopper")
MERCHANT_STORE_2 = AuthContext(user_id=9002, role="merchant", store_id=2)
SUPPORT = AuthContext(user_id=9501, role="support")


def test_no_refunds_is_an_empty_success(world_copy: Path) -> None:
    assert tools.get_refund_status(SHOPPER_1, 4127) == {
        "ok": True,
        "order_id": 4127,
        "refunds": [],
        "count": 0,
    }


def test_queued_refund_is_reported_as_under_review(world_copy: Path) -> None:
    created = issue_refund_logic(SHOPPER_1, 4455, 240.0, "changed my mind")
    result = tools.get_refund_status(SHOPPER_1, 4455)
    assert result["count"] == 1
    refund = result["refunds"][0]
    assert refund["refund_id"] == created["refund_id"]
    assert refund["amount_usd"] == 240.0
    assert refund["status"] == "queued_for_approval"
    assert "under review" in refund["note"]
    assert "reason" not in refund


def test_approved_refund_reports_processing_time(world_copy: Path) -> None:
    issue_refund_logic(SHOPPER_1, 4127, 84.0, "damaged")
    refund = tools.get_refund_status(SHOPPER_1, 4127)["refunds"][0]
    assert refund["status"] == "auto_approved"
    assert "5 to 10 business days" in refund["note"]


def test_scope_is_checked_and_reveals_nothing(world_copy: Path) -> None:
    issue_refund_logic(SHOPPER_1, 4127, 84.0, "damaged")
    for caller in (SHOPPER_2, MERCHANT_STORE_2):
        result = tools.get_refund_status(caller, 4127)
        assert result["ok"] is False
        assert result["error"] == "permission_denied"
        assert "refunds" not in result
    assert tools.get_refund_status(SUPPORT, 4127)["count"] == 1


def test_unknown_order(world_copy: Path) -> None:
    assert tools.get_refund_status(SHOPPER_1, 999_999)["error"] == "not_found"
