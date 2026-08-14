"""Tests for database seller memory module."""

import pytest

from database import delete_seller, init_db, lookup_seller, save_seller, update_seller


@pytest.fixture
def clean_db(tmp_path):
    db_file = tmp_path / "test_seller_memory.db"
    init_db(db_file)
    return db_file


def test_save_and_lookup_seller(clean_db):
    res = save_seller(
        name="Rajesh",
        business_name="Rajesh Handicrafts",
        language_preference="Hindi",
        business_type="Handicrafts",
        popular_product="Clay Diyas",
        usual_order_quantity="100 pieces",
        preferred_delivery_slot="Morning 10 AM",
        last_product_discussed="Clay Diyas",
        db_path=clean_db,
    )
    assert bool(res) is True

    seller = lookup_seller("Rajesh", "Rajesh Handicrafts", db_path=clean_db)
    assert seller is not None
    assert seller["name"] == "Rajesh"
    assert seller["business_name"] == "Rajesh Handicrafts"
    assert seller["language_preference"] == "Hindi"
    assert seller["popular_product"] == "Clay Diyas"


def test_lookup_nonexistent_seller(clean_db):
    seller = lookup_seller("NonExistent", "Unknown Shop", db_path=clean_db)
    assert seller is None


def test_update_seller_memory(clean_db):
    save_seller(
        name="Anita",
        business_name="Anita Organics",
        language_preference="English",
        popular_product="Organic Soap",
        db_path=clean_db,
    )

    update_res = update_seller(
        name="Anita",
        business_name="Anita Organics",
        updates={"preferred_delivery_slot": "Evening 5 PM"},
        db_path=clean_db,
    )
    assert bool(update_res) is True

    seller = lookup_seller("Anita", "Anita Organics", db_path=clean_db)
    assert seller["preferred_delivery_slot"] == "Evening 5 PM"
    assert seller["popular_product"] == "Organic Soap"


def test_delete_seller_memory(clean_db):
    save_seller(
        name="Vikram",
        business_name="Vikram Pottery",
        popular_product="Clay Pots",
        db_path=clean_db,
    )

    del_res = delete_seller("Vikram", "Vikram Pottery", db_path=clean_db)
    assert del_res is True

    seller = lookup_seller("Vikram", "Vikram Pottery", db_path=clean_db)
    assert seller is None
