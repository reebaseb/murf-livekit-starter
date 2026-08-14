"""Analytics tracking module for call logging into SQLite database."""

import logging
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import database

logger = logging.getLogger("agent.analytics")

VALID_OUTCOMES = {"SUCCESS", "FAILED"}
VALID_CHANNELS = {"Browser", "Outbound"}
VALID_CALL_TYPES = {
    "Registration",
    "Inventory Lookup",
    "Price Update",
    "Product Update",
    "Order Calculation",
    "Escalation",
    "Daily Summary",
    "Outbound Reminder",
    "Unknown",
}

VALID_FAILURE_REASONS = {
    "User Ended Call",
    "Tool Failure",
    "API Failure",
    "Incomplete Task",
    "Unknown",
}


def log_call(
    seller_name: Optional[str] = None,
    business_name: Optional[str] = None,
    call_type: Optional[str] = None,
    outcome: str = "FAILED",
    failure_reason: Optional[str] = None,
    duration: int = 0,
    channel: str = "Browser",
    call_id: Optional[str] = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Log a single call record to the call_analytics table in SQLite.

    Args:
        seller_name: Name of seller.
        business_name: Name of business.
        call_type: Type of call objective (Registration, Inventory Lookup, Price Update, etc.).
        outcome: Outcome of call ('SUCCESS' or 'FAILED').
        failure_reason: Reason for failure ('User Ended Call', 'Tool Failure', 'API Failure', etc.).
        duration: Duration of call in seconds.
        channel: Channel used ('Browser' or 'Outbound').
        call_id: Optional unique call ID (generated automatically if omitted).
        db_path: Optional custom path to SQLite database.

    Returns:
        Dictionary representing the logged call record.
    """
    database.init_db(db_path)

    final_call_id = (call_id or "").strip() or str(uuid.uuid4())
    final_seller = (seller_name or "").strip() or "Unknown"
    final_business = (business_name or "").strip() or "Unknown"

    raw_call_type = (call_type or "").strip()
    final_call_type = (
        raw_call_type
        if raw_call_type in VALID_CALL_TYPES
        else (raw_call_type or "Unknown")
    )

    final_outcome = outcome.strip().upper() if outcome else "FAILED"
    if final_outcome not in VALID_OUTCOMES:
        final_outcome = "FAILED"

    raw_channel = (channel or "").strip().capitalize()
    if raw_channel in ("Browser", "Web"):
        final_channel = "Browser"
    elif raw_channel in ("Outbound", "Sip", "Phone"):
        final_channel = "Outbound"
    else:
        final_channel = "Browser"

    final_duration = max(0, int(duration or 0))

    final_failure_reason: Optional[str] = None
    if final_outcome == "FAILED":
        clean_reason = (failure_reason or "").strip()
        if clean_reason in VALID_FAILURE_REASONS:
            final_failure_reason = clean_reason
        elif "tool" in clean_reason.lower() or "exception" in clean_reason.lower():
            final_failure_reason = "Tool Failure"
        elif "api" in clean_reason.lower() or "timeout" in clean_reason.lower():
            final_failure_reason = "API Failure"
        elif (
            "hangup" in clean_reason.lower()
            or "user" in clean_reason.lower()
            or "disconnect" in clean_reason.lower()
        ):
            final_failure_reason = "User Ended Call"
        elif clean_reason:
            final_failure_reason = "Incomplete Task"
        else:
            final_failure_reason = "Incomplete Task"

    now_iso = datetime.now(timezone.utc).isoformat()

    try:
        with database.get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            # Check for existing record to prevent duplicate entries
            cursor.execute(
                "SELECT call_id FROM call_analytics WHERE call_id = ?", (final_call_id,)
            )
            existing = cursor.fetchone()

            if existing:
                cursor.execute(
                    """
                    UPDATE call_analytics
                    SET seller_name = ?,
                        business_name = ?,
                        call_type = ?,
                        outcome = ?,
                        failure_reason = ?,
                        duration = ?,
                        channel = ?
                    WHERE call_id = ?;
                    """,
                    (
                        final_seller,
                        final_business,
                        final_call_type,
                        final_outcome,
                        final_failure_reason,
                        final_duration,
                        final_channel,
                        final_call_id,
                    ),
                )
                logger.info(
                    f"Updated existing call_analytics record call_id={final_call_id}"
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO call_analytics (
                        call_id,
                        seller_name,
                        business_name,
                        call_type,
                        outcome,
                        failure_reason,
                        duration,
                        channel,
                        created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        final_call_id,
                        final_seller,
                        final_business,
                        final_call_type,
                        final_outcome,
                        final_failure_reason,
                        final_duration,
                        final_channel,
                        now_iso,
                    ),
                )
                logger.info(f"Logged new call_analytics record call_id={final_call_id}")

            conn.commit()

            cursor.execute(
                "SELECT * FROM call_analytics WHERE call_id = ?", (final_call_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else {}
    except sqlite3.Error as e:
        logger.error(f"Database error during log_call: {e}")
        return {}
