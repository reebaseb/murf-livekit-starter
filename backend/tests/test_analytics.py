"""Tests for call analytics logging and dashboard API module."""

import pytest

from analytics import log_call
from dashboard_api import get_dashboard_metrics, get_failure_breakdown, get_recent_calls
from database import init_db


@pytest.fixture
def clean_db(tmp_path):
    db_file = tmp_path / "test_analytics.db"
    init_db(db_file)
    return db_file


def test_log_call_and_dashboard_metrics(clean_db):
    log_call(
        seller_name="Reeba",
        business_name="Heritage Studio",
        call_type="Inventory Lookup",
        outcome="SUCCESS",
        duration=45,
        channel="Browser",
        db_path=clean_db,
    )
    log_call(
        seller_name="Rajesh",
        business_name="Rajesh Handicrafts",
        call_type="Registration",
        outcome="FAILED",
        failure_reason="User Ended Call",
        duration=10,
        channel="Outbound",
        db_path=clean_db,
    )

    metrics = get_dashboard_metrics(clean_db)
    assert metrics["total_calls"] == 2
    assert metrics["successful_calls"] == 1
    assert metrics["failed_calls"] == 1
    assert metrics["success_rate"] == 50.0


def test_get_recent_calls_limit(clean_db):
    for i in range(5):
        log_call(
            seller_name=f"Seller {i}",
            business_name=f"Shop {i}",
            call_type="Product Update",
            outcome="SUCCESS",
            duration=30,
            db_path=clean_db,
        )

    calls = get_recent_calls(limit=3, db_path=clean_db)
    assert len(calls) == 3
    # Newest calls first
    assert calls[0]["seller_name"] == "Seller 4"


def test_failure_breakdown(clean_db):
    log_call(
        seller_name="Seller A",
        business_name="Shop A",
        call_type="Registration",
        outcome="FAILED",
        failure_reason="User Ended Call",
        duration=5,
        db_path=clean_db,
    )
    log_call(
        seller_name="Seller B",
        business_name="Shop B",
        call_type="Order Calculation",
        outcome="FAILED",
        failure_reason="Tool Failure",
        duration=20,
        db_path=clean_db,
    )

    breakdown = get_failure_breakdown(clean_db)
    assert breakdown["User Ended Call"] == 1
    assert breakdown["Tool Failure"] == 1
    assert breakdown["Incomplete Task"] == 0
