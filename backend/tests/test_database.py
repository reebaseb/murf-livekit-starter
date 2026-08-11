"""Tests for database seller memory module."""

import pytest
from database import delete_seller, init_db, lookup_seller, save_seller, update_seller


@pytest.fixture
def clean_db(tmp_path):
    db_file = tmp_path / "test_seller_memory.db"
    init_db(db_file)
    return db_file


def test_init_db(clean_db):
    assert clean_db.exists()


def test_save_and_lookup_seller(clean_db):
    res = save_seller("Rajesh", "Rajesh Handicrafts", popular_product="Clay Diyas", db_path=clean_db)
    assert res is not None
    assert res["name"] == "Rajesh"
    assert res["business_name"] == "Rajesh Handicrafts"

    found = lookup_seller("Rajesh", "Rajesh Handicrafts", db_path=clean_db)
    assert found is not None
    assert found["popular_product"] == "Clay Diyas"


def test_update_seller(clean_db):
    save_seller("Rajesh", "Rajesh Handicrafts", business_type="Pottery", db_path=clean_db)
    updated = update_seller(
        "Rajesh",
        "Rajesh Handicrafts",
        updates={"preferred_delivery_slot": "Morning"},
        db_path=clean_db,
    )
    assert updated is not None
    assert updated["business_type"] == "Pottery"
    assert updated["preferred_delivery_slot"] == "Morning"


def test_delete_seller(clean_db):
    save_seller("Rajesh", "Rajesh Handicrafts", db_path=clean_db)
    deleted = delete_seller("Rajesh", "Rajesh Handicrafts", db_path=clean_db)
    assert deleted is True
    assert lookup_seller("Rajesh", "Rajesh Handicrafts", db_path=clean_db) is None
