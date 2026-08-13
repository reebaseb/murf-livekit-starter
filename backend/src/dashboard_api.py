"""Dashboard API module for retrieving call analytics metrics from SQLite."""

import logging
import sqlite3
from pathlib import Path
from typing import Any

import database

logger = logging.getLogger("agent.dashboard_api")

STANDARD_FAILURE_REASONS = [
    "User Ended Call",
    "Tool Failure",
    "API Failure",
    "Incomplete Task",
    "Unknown",
]


def get_dashboard_metrics(db_path: Path | str | None = None) -> dict[str, Any]:
    """Calculate key performance metrics for the Call Analytics Dashboard.

    Returns:
        Dictionary containing total_calls, successful_calls, failed_calls,
        success_rate (integer percentage e.g. 87), and formatted success_rate string.
    """
    database.init_db(db_path)
    try:
        with database.get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM call_analytics;")
            total_calls = cursor.fetchone()[0] or 0

            cursor.execute(
                "SELECT COUNT(*) FROM call_analytics WHERE outcome = 'SUCCESS';"
            )
            successful_calls = cursor.fetchone()[0] or 0

            cursor.execute(
                "SELECT COUNT(*) FROM call_analytics WHERE outcome = 'FAILED';"
            )
            failed_calls = cursor.fetchone()[0] or 0

            success_rate = (
                round((successful_calls / total_calls) * 100)
                if total_calls > 0
                else 0
            )

            return {
                "total_calls": total_calls,
                "successful_calls": successful_calls,
                "failed_calls": failed_calls,
                "success_rate": success_rate,
                "success_rate_formatted": f"{success_rate}%",
            }
    except sqlite3.Error as e:
        logger.error(f"Database error in get_dashboard_metrics: {e}")
        return {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "success_rate": 0,
            "success_rate_formatted": "0%",
        }


def get_recent_calls(
    limit: int = 10, db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    """Retrieve the latest completed calls ordered by newest first.

    Args:
        limit: Number of recent calls to retrieve (default 10).
        db_path: Optional custom path to SQLite database.

    Returns:
        List of dictionaries containing call analytics records.
    """
    database.init_db(db_path)
    try:
        with database.get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT 
                    call_id,
                    seller_name,
                    business_name,
                    call_type,
                    outcome,
                    failure_reason,
                    duration,
                    channel,
                    created_at
                FROM call_analytics
                ORDER BY created_at DESC, ROWID DESC
                LIMIT ?;
                """,
                (limit,),
            )
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
    except sqlite3.Error as e:
        logger.error(f"Database error in get_recent_calls: {e}")
        return []


def get_failure_breakdown(db_path: Path | str | None = None) -> dict[str, int]:
    """Calculate failure breakdown counts grouped by failure reason.

    Guarantees all 5 standard categories exist in output:
    - User Ended Call
    - Tool Failure
    - API Failure
    - Incomplete Task
    - Unknown

    Returns:
        Dictionary mapping failure reason category to count.
    """
    database.init_db(db_path)
    breakdown = {reason: 0 for reason in STANDARD_FAILURE_REASONS}

    try:
        with database.get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT failure_reason, COUNT(*) as count
                FROM call_analytics
                WHERE outcome = 'FAILED'
                GROUP BY failure_reason;
                """
            )
            rows = cursor.fetchall()
            for r in rows:
                reason = r["failure_reason"]
                count = r["count"]
                if reason in breakdown:
                    breakdown[reason] = count
                elif reason:
                    # Map unclassified reasons to Unknown or Incomplete Task
                    breakdown["Unknown"] += count
            return breakdown
    except sqlite3.Error as e:
        logger.error(f"Database error in get_failure_breakdown: {e}")
        return breakdown
