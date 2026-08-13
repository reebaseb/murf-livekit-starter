"""Database helper module for seller memory persistence using SQLite."""

import logging
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("agent.database")

# Default database location relative to backend directory root
DEFAULT_DB_PATH = Path(__file__).parent.parent / "seller_memory.db"


def get_db_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Create and return a SQLite database connection with row factory enabled."""
    path = Path(db_path) if db_path else DEFAULT_DB_PATH
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path | str | None = None) -> None:
    """Initialize SQLite database and create seller_memory and escalations tables if they do not exist."""
    try:
        with get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS seller_memory (
                    seller_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    business_name TEXT NOT NULL,
                    language_preference TEXT,
                    business_type TEXT,
                    popular_product TEXT,
                    usual_order_quantity TEXT,
                    preferred_delivery_slot TEXT,
                    last_product_discussed TEXT,
                    last_interaction TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_seller_name_business
                ON seller_memory(name, business_name);
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS escalations (
                    reference_id TEXT PRIMARY KEY,
                    seller_name TEXT NOT NULL,
                    business_name TEXT NOT NULL,
                    issue_type TEXT NOT NULL,
                    summary TEXT,
                    urgency TEXT NOT NULL,
                    language TEXT,
                    preferred_followup TEXT,
                    status TEXT DEFAULT 'Open',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_escalation_lookup
                ON escalations(seller_name, business_name, issue_type, status);
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS call_analytics (
                    call_id TEXT PRIMARY KEY,
                    seller_name TEXT,
                    business_name TEXT,
                    call_type TEXT,
                    outcome TEXT,
                    failure_reason TEXT,
                    duration INTEGER,
                    channel TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_call_analytics_created
                ON call_analytics(created_at DESC);
                """
            )
            conn.commit()
            logger.info(
                "seller_memory, escalations, and call_analytics tables initialized successfully."
            )
    except sqlite3.Error as e:
        logger.error(f"Error initializing SQLite database: {e}")


def lookup_seller(
    name: str, business_name: str, db_path: Path | str | None = None
) -> Optional[dict[str, Any]]:
    """Search SQLite for an existing seller matching name and business_name (case-insensitive).

    Args:
        name: Seller's name.
        business_name: Seller's business name.
        db_path: Optional path to SQLite database.

    Returns:
        Dictionary representing the seller record if found, or None if not found/error.
    """
    if not name or not business_name:
        return None

    clean_name = name.strip()
    clean_business = business_name.strip()

    try:
        with get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM seller_memory
                WHERE LOWER(TRIM(name)) = LOWER(?)
                  AND LOWER(TRIM(business_name)) = LOWER(?);
                """,
                (clean_name, clean_business),
            )
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
    except sqlite3.Error as e:
        logger.error(f"Database error during lookup_seller: {e}")
        return None


def save_seller(
    name: str,
    business_name: str,
    language_preference: Optional[str] = None,
    business_type: Optional[str] = None,
    popular_product: Optional[str] = None,
    usual_order_quantity: Optional[str] = None,
    preferred_delivery_slot: Optional[str] = None,
    last_product_discussed: Optional[str] = None,
    db_path: Path | str | None = None,
) -> Optional[dict[str, Any]]:
    """Create a new seller OR update an existing seller.

    Only updates non-empty fields provided during the conversation, preserving existing values.
    Never overwrites existing values with empty/None values.
    Automatically updates last_interaction timestamp.

    Returns:
        Updated seller dictionary if successful, or None on database error.
    """
    if not name or not business_name:
        return None

    clean_name = name.strip()
    clean_business = business_name.strip()
    now_iso = datetime.now(timezone.utc).isoformat()

    try:
        existing = lookup_seller(clean_name, clean_business, db_path=db_path)

        if existing:
            seller_id = existing["seller_id"]
            merged_lang = (
                language_preference.strip()
                if (language_preference and language_preference.strip())
                else existing["language_preference"]
            )
            merged_type = (
                business_type.strip()
                if (business_type and business_type.strip())
                else existing["business_type"]
            )
            merged_popular = (
                popular_product.strip()
                if (popular_product and popular_product.strip())
                else existing["popular_product"]
            )
            merged_quantity = (
                usual_order_quantity.strip()
                if (usual_order_quantity and usual_order_quantity.strip())
                else existing["usual_order_quantity"]
            )
            merged_slot = (
                preferred_delivery_slot.strip()
                if (preferred_delivery_slot and preferred_delivery_slot.strip())
                else existing["preferred_delivery_slot"]
            )
            merged_last_prod = (
                last_product_discussed.strip()
                if (last_product_discussed and last_product_discussed.strip())
                else existing["last_product_discussed"]
            )

            with get_db_connection(db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    UPDATE seller_memory
                    SET name = ?,
                        business_name = ?,
                        language_preference = ?,
                        business_type = ?,
                        popular_product = ?,
                        usual_order_quantity = ?,
                        preferred_delivery_slot = ?,
                        last_product_discussed = ?,
                        last_interaction = ?
                    WHERE seller_id = ?;
                    """,
                    (
                        clean_name,
                        clean_business,
                        merged_lang,
                        merged_type,
                        merged_popular,
                        merged_quantity,
                        merged_slot,
                        merged_last_prod,
                        now_iso,
                        seller_id,
                    ),
                )
                conn.commit()
        else:
            seller_id = str(uuid.uuid4())
            clean_lang = (
                language_preference.strip()
                if (language_preference and language_preference.strip())
                else None
            )
            clean_type = (
                business_type.strip()
                if (business_type and business_type.strip())
                else None
            )
            clean_popular = (
                popular_product.strip()
                if (popular_product and popular_product.strip())
                else None
            )
            clean_quantity = (
                usual_order_quantity.strip()
                if (usual_order_quantity and usual_order_quantity.strip())
                else None
            )
            clean_slot = (
                preferred_delivery_slot.strip()
                if (preferred_delivery_slot and preferred_delivery_slot.strip())
                else None
            )
            clean_last_prod = (
                last_product_discussed.strip()
                if (last_product_discussed and last_product_discussed.strip())
                else None
            )

            with get_db_connection(db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO seller_memory (
                        seller_id,
                        name,
                        business_name,
                        language_preference,
                        business_type,
                        popular_product,
                        usual_order_quantity,
                        preferred_delivery_slot,
                        last_product_discussed,
                        last_interaction
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        seller_id,
                        clean_name,
                        clean_business,
                        clean_lang,
                        clean_type,
                        clean_popular,
                        clean_quantity,
                        clean_slot,
                        clean_last_prod,
                        now_iso,
                    ),
                )
                conn.commit()

        return lookup_seller(clean_name, clean_business, db_path=db_path)
    except sqlite3.Error as e:
        logger.error(f"Database error during save_seller: {e}")
        return None


def update_seller(
    name: str,
    business_name: str,
    updates: dict[str, Any],
    db_path: Path | str | None = None,
) -> Optional[dict[str, Any]]:
    """Update specific changed fields for an existing seller while preserving existing data.

    Returns:
        Updated seller dictionary if successful, or None on error or if seller does not exist.
    """
    if not name or not business_name or not updates:
        return None

    existing = lookup_seller(name, business_name, db_path=db_path)
    if not existing:
        return None

    allowed_columns = {
        "language_preference",
        "business_type",
        "popular_product",
        "usual_order_quantity",
        "preferred_delivery_slot",
        "last_product_discussed",
    }

    clean_updates = {
        k: (v.strip() if isinstance(v, str) else v)
        for k, v in updates.items()
        if k in allowed_columns
        and v is not None
        and (not isinstance(v, str) or v.strip())
    }

    if not clean_updates:
        return existing

    clean_updates["last_interaction"] = datetime.now(timezone.utc).isoformat()
    seller_id = existing["seller_id"]

    set_clauses = [f"{col} = ?" for col in clean_updates]
    query = f"UPDATE seller_memory SET {', '.join(set_clauses)} WHERE seller_id = ?;"
    values = [*clean_updates.values(), seller_id]

    try:
        with get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(query, values)
            conn.commit()
        return lookup_seller(name, business_name, db_path=db_path)
    except sqlite3.Error as e:
        logger.error(f"Database error during update_seller: {e}")
        return None


def delete_seller(
    name: str, business_name: str, db_path: Path | str | None = None
) -> bool:
    """Delete seller from SQLite database if requested.

    Returns:
        True if seller was deleted, False otherwise.
    """
    if not name or not business_name:
        return False

    clean_name = name.strip()
    clean_business = business_name.strip()

    try:
        with get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                DELETE FROM seller_memory
                WHERE LOWER(TRIM(name)) = LOWER(?)
                  AND LOWER(TRIM(business_name)) = LOWER(?);
                """,
                (clean_name, clean_business),
            )
            conn.commit()
            return cursor.rowcount > 0
    except sqlite3.Error as e:
        logger.error(f"Database error during delete_seller: {e}")
        return False


def determine_urgency(issue_type: str, urgency_hint: Optional[str] = None) -> str:
    """Determine urgency level based on issue type according to Day 7 rules.

    Urgency rules:
    - Payment dispute: High
    - Damaged delivery / product: High
    - Refund dispute: Medium
    - Order dispute / wrong product / missing items: Medium
    - Unknown issue: Low
    """
    if urgency_hint and urgency_hint.strip().capitalize() in ("High", "Medium", "Low"):
        return urgency_hint.strip().capitalize()

    clean = (issue_type or "").strip().lower()
    if "payment" in clean or "damaged" in clean or "damage" in clean:
        return "High"
    elif (
        "refund" in clean
        or "order" in clean
        or "delivery" in clean
        or "missing" in clean
        or "wrong" in clean
    ):
        return "Medium"
    else:
        return "Low"


def sanitize_summary(summary: str) -> str:
    """Sanitize summary text to ensure no sensitive personal info is stored."""
    if not summary:
        return ""
    # Redact explicit sensitive keywords (OTP, PIN, Password, Card numbers, Bank accounts, UPI PIN)
    sanitized = re.sub(
        r"(?i)\b(otp|pin|password|cvv|card|account|upi|aadhaar|pan)\s*[:=]?\s*\S+",
        r"\1: [REDACTED]",
        summary,
    )
    # Redact standalone 4-16 digit numbers that look like OTPs, PINs, card numbers, or account numbers
    sanitized = re.sub(r"\b\d{4,16}\b", "[REDACTED]", sanitized)
    return sanitized.strip()


def _generate_reference_id(conn: sqlite3.Connection) -> str:
    """Generate unique reference ID in format ESC-1001, ESC-1002, ..."""
    cursor = conn.cursor()
    cursor.execute(
        "SELECT reference_id FROM escalations WHERE reference_id LIKE 'ESC-%'"
    )
    rows = cursor.fetchall()
    max_num = 1000
    for row in rows:
        ref_id = row["reference_id"]
        try:
            num = int(ref_id.replace("ESC-", ""))
            if num > max_num:
                max_num = num
        except (ValueError, AttributeError):
            pass
    return f"ESC-{max_num + 1}"


def create_escalation(
    seller_name: str,
    business_name: str,
    issue_type: str,
    summary: str,
    urgency: Optional[str] = None,
    language: Optional[str] = None,
    preferred_followup: Optional[str] = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Create an escalation record in SQLite with duplicate checking and urgency determination.

    Args:
        seller_name: Name of seller requesting escalation.
        business_name: Business or shop name.
        issue_type: Category of dispute (e.g. Payment Dispute, Order Dispute, Damaged Delivery).
        summary: Short, non-sensitive summary of issue.
        urgency: Optional urgency level ('High', 'Medium', 'Low'). Determined automatically if omitted.
        language: Preferred language of communication.
        preferred_followup: Preferred contact method (e.g. Phone, WhatsApp, Call).
        db_path: Optional custom path to SQLite database.

    Returns:
        Dictionary containing reference_id, is_duplicate flag, status, and urgency.
    """
    clean_seller = (seller_name or "").strip()
    clean_business = (business_name or "").strip()
    clean_issue = (issue_type or "").strip()

    if not clean_seller or not clean_business or not clean_issue:
        return {
            "error": "seller_name, business_name, and issue_type are required.",
            "is_duplicate": False,
        }

    final_urgency = determine_urgency(clean_issue, urgency)
    clean_summary = sanitize_summary(summary or "")
    clean_lang = (language or "").strip() or "English"
    clean_followup = (preferred_followup or "").strip() or "Phone Call"

    try:
        with get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            # Step 7: Duplicate prevention check
            cursor.execute(
                """
                SELECT reference_id, status, created_at FROM escalations
                WHERE LOWER(TRIM(seller_name)) = LOWER(?)
                  AND LOWER(TRIM(business_name)) = LOWER(?)
                  AND LOWER(TRIM(issue_type)) = LOWER(?)
                  AND status = 'Open';
                """,
                (clean_seller, clean_business, clean_issue),
            )
            existing = cursor.fetchone()
            if existing:
                logger.info(
                    f"Duplicate escalation detected for seller '{clean_seller}' issue '{clean_issue}'"
                )
                return {
                    "reference_id": existing["reference_id"],
                    "is_duplicate": True,
                    "status": existing["status"],
                    "issue_type": clean_issue,
                    "urgency": final_urgency,
                    "created_at": existing["created_at"],
                }

            # Generate reference ID (ESC-1001, ESC-1002, ...)
            ref_id = _generate_reference_id(conn)
            now_iso = datetime.now(timezone.utc).isoformat()

            cursor.execute(
                """
                INSERT INTO escalations (
                    reference_id,
                    seller_name,
                    business_name,
                    issue_type,
                    summary,
                    urgency,
                    language,
                    preferred_followup,
                    status,
                    created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Open', ?);
                """,
                (
                    ref_id,
                    clean_seller,
                    clean_business,
                    clean_issue,
                    clean_summary,
                    final_urgency,
                    clean_lang,
                    clean_followup,
                    now_iso,
                ),
            )
            conn.commit()
            logger.info(f"Escalation {ref_id} created successfully for {clean_seller}")
            return {
                "reference_id": ref_id,
                "is_duplicate": False,
                "status": "Open",
                "issue_type": clean_issue,
                "urgency": final_urgency,
                "created_at": now_iso,
            }
    except sqlite3.Error as e:
        logger.error(f"Database error during create_escalation: {e}")
        return {"error": str(e), "is_duplicate": False}


def get_all_escalations(
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Retrieve all escalation records sorted by creation timestamp descending (newest first).

    Returns:
        List of dictionaries containing escalation details.
    """
    try:
        with get_db_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT
                    reference_id,
                    seller_name,
                    business_name,
                    issue_type,
                    summary,
                    urgency,
                    language,
                    preferred_followup,
                    status,
                    created_at
                FROM escalations
                ORDER BY created_at DESC, ROWID DESC;
                """
            )
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
    except sqlite3.Error as e:
        logger.error(f"Database error during get_all_escalations: {e}")
        return []
