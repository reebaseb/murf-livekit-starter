"""Database helper module for seller memory persistence using SQLite."""

import logging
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
    """Initialize SQLite database and create seller_memory table if it does not exist."""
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
            conn.commit()
            logger.info("seller_memory table initialized successfully.")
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
