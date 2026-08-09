"""Unit tests for the seller_memory database module."""

import sqlite3

import pytest

from database import (
    delete_seller,
    init_db,
    lookup_seller,
    save_seller,
    update_seller,
)


@pytest.fixture
def tmp_db(tmp_path):
    """Fixture providing a temporary SQLite database path and initializing schema."""
    db_file = tmp_path / "test_seller_memory.db"
    init_db(db_file)
    return db_file


def test_init_db_creates_table(tmp_db):
    """Test that init_db creates seller_memory table."""
    conn = sqlite3.connect(tmp_db)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='seller_memory';"
    )
    table = cursor.fetchone()
    conn.close()
    assert table is not None
    assert table[0] == "seller_memory"


def test_lookup_nonexistent_seller(tmp_db):
    """Test looking up a seller that does not exist in the database."""
    res = lookup_seller("Unknown", "Nonexistent Shop", db_path=tmp_db)
    assert res is None


def test_save_and_lookup_seller(tmp_db):
    """Test saving a new seller and looking them up."""
    saved = save_seller(
        name="Rajesh",
        business_name="Rajesh Handicrafts",
        business_type="Handicrafts",
        popular_product="Clay Diyas",
        db_path=tmp_db,
    )
    assert saved is not None
    assert saved["seller_id"] is not None
    assert saved["name"] == "Rajesh"
    assert saved["business_name"] == "Rajesh Handicrafts"
    assert saved["business_type"] == "Handicrafts"
    assert saved["popular_product"] == "Clay Diyas"
    assert saved["last_interaction"] is not None

    # Verify case-insensitive lookup
    found = lookup_seller("rajesh", "rajesh handicrafts", db_path=tmp_db)
    assert found is not None
    assert found["seller_id"] == saved["seller_id"]


def test_save_seller_update_preserves_existing_data(tmp_db):
    """Test that updating seller preferences preserves unsupplied existing fields."""
    # First save initial seller details
    save_seller(
        name="Rajesh",
        business_name="Rajesh Handicrafts",
        business_type="Handicrafts",
        popular_product="Clay Diyas",
        language_preference="Hindi",
        db_path=tmp_db,
    )

    # Save again with new field but missing optional previous fields
    updated = save_seller(
        name="Rajesh",
        business_name="Rajesh Handicrafts",
        usual_order_quantity="500 units",
        db_path=tmp_db,
    )

    assert updated is not None
    assert updated["popular_product"] == "Clay Diyas"  # Preserved
    assert updated["language_preference"] == "Hindi"  # Preserved
    assert updated["usual_order_quantity"] == "500 units"  # Updated


def test_update_seller_function(tmp_db):
    """Test direct update_seller function."""
    save_seller(
        name="Priya",
        business_name="Priya Textiles",
        business_type="Textiles",
        db_path=tmp_db,
    )

    updated = update_seller(
        name="Priya",
        business_name="Priya Textiles",
        updates={"preferred_delivery_slot": "Morning"},
        db_path=tmp_db,
    )

    assert updated is not None
    assert updated["business_type"] == "Textiles"
    assert updated["preferred_delivery_slot"] == "Morning"


def test_delete_seller(tmp_db):
    """Test deleting seller record."""
    save_seller(
        name="Amit",
        business_name="Amit Traders",
        db_path=tmp_db,
    )
    assert lookup_seller("Amit", "Amit Traders", db_path=tmp_db) is not None

    deleted = delete_seller("Amit", "Amit Traders", db_path=tmp_db)
    assert deleted is True
    assert lookup_seller("Amit", "Amit Traders", db_path=tmp_db) is None


def test_graceful_database_error_handling(tmp_path):
    """Test that invalid DB path returns None/False gracefully without crashing."""
    invalid_path = tmp_path / "nonexistent_dir" / "invalid.db"
    res = lookup_seller("Name", "Shop", db_path=invalid_path)
    assert res is None
