"""Tests for call analytics logging and dashboard API module."""

import pytest
from analytics import log_call
from dashboard_api import get_dashboard_metrics, get_failure_breakdown, get_recent_calls
from database import init_db


@pytest.fixture
def clean_db(tmp_path):
    db_file = tmp_path / "test_call_analytics.db"
    init_db(db_file)
    return db_file


def test_log_call_success(clean_db):
    res = log_call(
        seller_name="Rajesh",
        business_name="Rajesh Handicrafts",
        call_type="Inventory Lookup",
        outcome="SUCCESS",
        duration=45,
        channel="Browser",
        db_path=clean_db,
    )
    assert res is not None
    assert res["seller_name"] == "Rajesh"
    assert res["business_name"] == "Rajesh Handicrafts"
    assert res["call_type"] == "Inventory Lookup"
    assert res["outcome"] == "SUCCESS"
    assert res["failure_reason"] is None
    assert res["duration"] == 45
    assert res["channel"] == "Browser"


def test_log_call_failure(clean_db):
    res = log_call(
        seller_name="Anita",
        business_name="Anita Silks",
        call_type="Order Calculation",
        outcome="FAILED",
        failure_reason="Tool Failure",
        duration=30,
        channel="Outbound",
        db_path=clean_db,
    )
    assert res is not None
    assert res["seller_name"] == "Anita"
    assert res["business_name"] == "Anita Silks"
    assert res["call_type"] == "Order Calculation"
    assert res["outcome"] == "FAILED"
    assert res["failure_reason"] == "Tool Failure"
    assert res["duration"] == 30
    assert res["channel"] == "Outbound"


def test_prevent_duplicate_call_logging(clean_db):
    call_id = "test-unique-call-123"
    res1 = log_call(
        seller_name="Priya",
        business_name="Priya Clay Arts",
        call_type="Registration",
        outcome="FAILED",
        failure_reason="Incomplete Task",
        duration=15,
        channel="Browser",
        call_id=call_id,
        db_path=clean_db,
    )
    assert res1["outcome"] == "FAILED"

    # Update same call_id when objective completes
    res2 = log_call(
        seller_name="Priya",
        business_name="Priya Clay Arts",
        call_type="Registration",
        outcome="SUCCESS",
        duration=60,
        channel="Browser",
        call_id=call_id,
        db_path=clean_db,
    )
    assert res2["outcome"] == "SUCCESS"

    # Verify only 1 total call exists
    metrics = get_dashboard_metrics(clean_db)
    assert metrics["total_calls"] == 1
    assert metrics["successful_calls"] == 1
    assert metrics["failed_calls"] == 0
    assert metrics["success_rate"] == 100


def test_dashboard_metrics_and_recent_calls(clean_db):
    log_call("Seller 1", "Biz 1", "Registration", "SUCCESS", duration=50, db_path=clean_db)
    log_call("Seller 2", "Biz 2", "Price Update", "SUCCESS", duration=40, db_path=clean_db)
    log_call("Seller 3", "Biz 3", "Escalation", "FAILED", failure_reason="User Ended Call", duration=10, db_path=clean_db)

    metrics = get_dashboard_metrics(clean_db)
    assert metrics["total_calls"] == 3
    assert metrics["successful_calls"] == 2
    assert metrics["failed_calls"] == 1
    assert metrics["success_rate"] == 67

    recent = get_recent_calls(limit=10, db_path=clean_db)
    assert len(recent) == 3
    assert recent[0]["seller_name"] == "Seller 3"  # Newest first


def test_failure_breakdown_categories(clean_db):
    log_call("S1", "B1", "Registration", "FAILED", failure_reason="User Ended Call", db_path=clean_db)
    log_call("S2", "B2", "Inventory Lookup", "FAILED", failure_reason="Tool Failure", db_path=clean_db)
    log_call("S3", "B3", "Order Calculation", "FAILED", failure_reason="User Ended Call", db_path=clean_db)

    breakdown = get_failure_breakdown(clean_db)
    assert breakdown["User Ended Call"] == 2
    assert breakdown["Tool Failure"] == 1
    assert breakdown["API Failure"] == 0
    assert breakdown["Incomplete Task"] == 0
    assert breakdown["Unknown"] == 0


def test_empty_database_metrics(clean_db):
    metrics = get_dashboard_metrics(clean_db)
    assert metrics["total_calls"] == 0
    assert metrics["successful_calls"] == 0
    assert metrics["failed_calls"] == 0
    assert metrics["success_rate"] == 0
    assert metrics["success_rate_formatted"] == "0%"

    recent = get_recent_calls(limit=10, db_path=clean_db)
    assert recent == []

    breakdown = get_failure_breakdown(clean_db)
    assert breakdown == {
        "User Ended Call": 0,
        "Tool Failure": 0,
        "API Failure": 0,
        "Incomplete Task": 0,
        "Unknown": 0,
    }

