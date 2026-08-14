"""Tests for catalogue domain tools and outbound trigger scan."""

import pytest

from agent import Assistant
from domain_tools import lookup_catalog_and_compute
from outbound_trigger import trigger_outbound_inventory_scan


def test_lookup_product_inventory_by_query():
    result = lookup_catalog_and_compute(query="Diya")
    assert "Hand-Painted Clay Diya" in result
    assert "Stock Available" in result
    assert "Timestamp" in result or "2026" in result


def test_lookup_product_not_found():
    result = lookup_catalog_and_compute(query="laptop")
    assert "No products found matching" in result
    assert "Available products include" in result


def test_compute_order_total():
    items = [
        {"product": "Hand-Painted Clay Diya", "quantity": 2},
        {"product": "Hand-Painted Terracotta Vase", "quantity": 1},
    ]
    result = lookup_catalog_and_compute(items=items)
    assert "Order Calculation Breakdown" in result
    assert "Total Calculated Order Amount" in result


def test_trigger_outbound_inventory_scan(tmp_path):
    res = trigger_outbound_inventory_scan(
        phone="+917067250520",
        seller_id="Instacart",
        product="Maggi",
        stock=10,
        daily_sales_rate=20.0,
        db_path=tmp_path / "test_outbound.db",
    )
    assert len(res) == 1
    assert res[0]["item"]["seller_id"] == "Instacart"
    assert res[0]["item"]["is_low_stock"] is True
    assert res[0]["call_result"]["status"] == "calling"
    assert res[0]["call_result"]["caller"] == "vyapaar voice assistant"


@pytest.mark.asyncio
async def test_assistant_catalog_tool_integration():
    assistant = Assistant()
    inventory_res = await assistant.lookup_product_inventory_and_pricing(
        context=None, query="Vase"
    )
    assert "Hand-Painted Terracotta Vase" in inventory_res or "Stock" in inventory_res
