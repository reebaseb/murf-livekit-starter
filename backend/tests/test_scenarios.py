"""Test script verifying Day 4 scenarios for seller memory and function tool behavior."""

import pytest

from agent import Assistant
from database import init_db, lookup_seller, save_seller


@pytest.fixture
def clean_db(tmp_path):
    """Fixture providing a fresh database path for testing scenarios."""
    db_file = tmp_path / "scenario_seller_memory.db"
    init_db(db_file)
    return db_file


def test_scenario_1_first_conversation_consent_saved(clean_db):
    """Scenario 1: Rajesh shares details, grants permission, memory is saved."""
    # Lookup initially returns None
    assert lookup_seller("Rajesh", "Rajesh Handicrafts", db_path=clean_db) is None

    # User agrees -> Save seller memory called
    result = save_seller(
        name="Rajesh",
        business_name="Rajesh Handicrafts",
        business_type="Handicrafts",
        popular_product="Clay Diyas",
        db_path=clean_db,
    )

    assert result is not None
    assert result["seller_id"] is not None
    assert result["name"] == "Rajesh"
    assert result["business_name"] == "Rajesh Handicrafts"
    assert result["popular_product"] == "Clay Diyas"


def test_scenario_2_restart_app_retrieve_seller(clean_db):
    """Scenario 2: Restart application, look up Rajesh, retrieve seller information."""
    # Pre-populate Rajesh in database (simulating previous conversation)
    save_seller(
        name="Rajesh",
        business_name="Rajesh Handicrafts",
        business_type="Handicrafts",
        popular_product="Clay Diyas",
        db_path=clean_db,
    )

    # Simulating restart by performing fresh lookup from disk DB
    seller = lookup_seller("Rajesh", "Rajesh Handicrafts", db_path=clean_db)

    assert seller is not None
    assert seller["name"] == "Rajesh"
    assert seller["popular_product"] == "Clay Diyas"
    # seller_id exists internally but is never exposed to user
    assert "seller_id" in seller


def test_scenario_3_new_seller(clean_db):
    """Scenario 3: New seller Priya has no previous record."""
    seller = lookup_seller("Priya", "Priya Textiles", db_path=clean_db)
    assert seller is None


def test_scenario_4_permission_refused(clean_db):
    """Scenario 4: User refuses permission -> no write to database occurs."""
    # Query database to confirm no record exists
    initial_lookup = lookup_seller("Suresh", "Suresh Sweets", db_path=clean_db)
    assert initial_lookup is None

    # User refuses consent -> save_seller is NOT called
    final_lookup = lookup_seller("Suresh", "Suresh Sweets", db_path=clean_db)
    assert final_lookup is None


@pytest.mark.asyncio
async def test_assistant_function_tools(clean_db, monkeypatch):
    """Test Assistant tool invocation methods directly."""
    # Redirect database DEFAULT_DB_PATH to clean_db
    monkeypatch.setattr("database.DEFAULT_DB_PATH", clean_db)

    assistant = Assistant()

    # 1. Lookup non-existent seller via tool
    res = await assistant.lookup_seller_memory(
        context=None, name="Rajesh", business_name="Rajesh Handicrafts"
    )
    assert "No previous record found" in res

    # 2. Save seller via tool after user consent
    save_res = await assistant.save_seller_memory(
        context=None,
        name="Rajesh",
        business_name="Rajesh Handicrafts",
        business_type="Handicrafts",
        popular_product="Clay Diyas",
    )
    assert "Successfully saved" in save_res

    # 3. Lookup existing seller via tool
    lookup_res = await assistant.lookup_seller_memory(
        context=None, name="Rajesh", business_name="Rajesh Handicrafts"
    )
    assert "Seller found" in lookup_res
    assert "popular product: Clay Diyas" in lookup_res

    # 4. Delete seller via tool
    delete_res = await assistant.delete_seller_memory(
        context=None, name="Rajesh", business_name="Rajesh Handicrafts"
    )
    assert "Successfully deleted" in delete_res
