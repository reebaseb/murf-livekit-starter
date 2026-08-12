"""Tests for database escalation handling and duplicate prevention."""

import pytest

from database import (
    create_escalation,
    determine_urgency,
    get_all_escalations,
    init_db,
    sanitize_summary,
)


@pytest.fixture
def clean_db(tmp_path):
    db_file = tmp_path / "test_escalations.db"
    init_db(db_file)
    return db_file


def test_determine_urgency():
    assert determine_urgency("Payment Dispute") == "High"
    assert determine_urgency("Damaged Delivery") == "High"
    assert determine_urgency("Refund Dispute") == "Medium"
    assert determine_urgency("Order Dispute") == "Medium"
    assert determine_urgency("Unknown Issue") == "Low"


def test_sanitize_summary():
    raw = "Customer refuses payment. OTP 4829, PIN: 1234, Card 4111222233334444."
    sanitized = sanitize_summary(raw)
    assert "4829" not in sanitized
    assert "1234" not in sanitized
    assert "4111222233334444" not in sanitized
    assert "[REDACTED]" in sanitized


def test_create_escalation_and_id_sequence(clean_db):
    res1 = create_escalation(
        seller_name="Rajesh",
        business_name="Rajesh Handicrafts",
        issue_type="Payment Dispute",
        summary="Customer claims payment made via UPI",
        language="Hindi",
        preferred_followup="WhatsApp",
        db_path=clean_db,
    )
    assert res1["reference_id"] == "ESC-1001"
    assert res1["is_duplicate"] is False
    assert res1["urgency"] == "High"
    assert res1["status"] == "Open"

    res2 = create_escalation(
        seller_name="Anita",
        business_name="Anita Organics",
        issue_type="Refund Dispute",
        summary="Customer wants refund for opened jar",
        language="English",
        preferred_followup="Phone Call",
        db_path=clean_db,
    )
    assert res2["reference_id"] == "ESC-1002"
    assert res2["is_duplicate"] is False
    assert res2["urgency"] == "Medium"


def test_duplicate_escalation_prevention(clean_db):
    first = create_escalation(
        seller_name="Rajesh",
        business_name="Rajesh Handicrafts",
        issue_type="Payment Dispute",
        summary="Payment unverified for order P101",
        db_path=clean_db,
    )
    assert first["reference_id"] == "ESC-1001"

    duplicate = create_escalation(
        seller_name="Rajesh",
        business_name="Rajesh Handicrafts",
        issue_type="Payment Dispute",
        summary="Attempting to re-open payment dispute",
        db_path=clean_db,
    )
    assert duplicate["is_duplicate"] is True
    assert duplicate["reference_id"] == "ESC-1001"


def test_get_all_escalations_order(clean_db):
    create_escalation(
        "Rajesh", "Rajesh Handicrafts", "Payment Dispute", "Issue 1", db_path=clean_db
    )
    create_escalation(
        "Anita", "Anita Organics", "Refund Dispute", "Issue 2", db_path=clean_db
    )

    all_esc = get_all_escalations(clean_db)
    assert len(all_esc) == 2
    # Newest request first
    assert all_esc[0]["reference_id"] == "ESC-1002"
    assert all_esc[1]["reference_id"] == "ESC-1001"
