"""Domain tools module for Day 5: Product catalogue lookup, stock availability verification, order total calculation, and data timestamping."""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("agent.domain_tools")

# Path to local product catalogue JSON file
CATALOG_FILE_PATH = Path(__file__).parent / "catalog_data.json"


def get_current_timestamp_str() -> str:
    """Return formatted date timestamp string in IST / readable format."""
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%d %H:%M UTC (Today, Aug 10, 2026)")


def load_catalog_data() -> dict[str, Any]:
    """Load catalogue data from JSON file or return default fallback catalog."""
    if CATALOG_FILE_PATH.exists():
        try:
            with open(CATALOG_FILE_PATH, encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error reading catalog JSON file: {e}")

    # Default catalog fallback dataset
    return {
        "last_updated": "2026-08-10T10:00:00+05:30",
        "currency": "INR",
        "products": [
            {
                "product_id": "P101",
                "name": "Macrame Wall Hanging",
                "category": "Home Decor",
                "unit_price_inr": 450.0,
                "stock_quantity": 40,
                "unit": "piece",
                "description": "Handcrafted bohemian cotton macrame wall hanging for home decor",
            },
            {
                "product_id": "P102",
                "name": "Hand-Painted Terracotta Vase",
                "category": "Home Decor",
                "unit_price_inr": 320.0,
                "stock_quantity": 25,
                "unit": "piece",
                "description": "Artisanal hand-painted floral clay flower vase",
            },
            {
                "product_id": "P103",
                "name": "Handcrafted Wooden Elephant Statue",
                "category": "Handicrafts",
                "unit_price_inr": 550.0,
                "stock_quantity": 30,
                "unit": "piece",
                "description": "Carved wooden elephant figurine painted with traditional colors",
            },
            {
                "product_id": "P104",
                "name": "Handloom Cushion Cover Set",
                "category": "Home Decor",
                "unit_price_inr": 680.0,
                "stock_quantity": 50,
                "unit": "set (5 pcs)",
                "description": "Ethnic woven cotton cushion covers with mirror work",
            },
            {
                "product_id": "P105",
                "name": "Hand-Carved Brass Candle Holder",
                "category": "Handicrafts",
                "unit_price_inr": 480.0,
                "stock_quantity": 20,
                "unit": "piece",
                "description": "Solid polished brass vintage traditional candle stand",
            },
            {
                "product_id": "P106",
                "name": "Bamboo Storage Basket",
                "category": "Handicrafts",
                "unit_price_inr": 290.0,
                "stock_quantity": 75,
                "unit": "piece",
                "description": "Eco-friendly handwoven natural bamboo organizer basket",
            },
        ],
    }


def lookup_catalog_and_compute(
    query: Optional[str] = None, items: Optional[list[dict[str, Any]]] = None
) -> str:
    """Lookup product stock/price or compute total for an order list from catalogue data.

    Args:
        query: Search term for product lookup (e.g. 'diya', 'silk saree', 'pot', 'spices', 'wooden toy').
        items: List of order item dicts, e.g. [{'product': 'Handmade Clay Diya', 'quantity': 20}]

    Returns:
        Formatted catalogue stock report or computed order total breakdown with timestamp.
    """
    catalog = load_catalog_data()
    products = catalog.get("products", [])

    # Case 1: Compute order total for a list of items
    if items:
        total_amount = 0.0
        breakdown_lines = []
        stock_warnings = []

        for item in items:
            p_name = str(item.get("product", "")).strip().lower()
            qty = int(item.get("quantity", 1))

            matched = None
            for p in products:
                if p_name in p["name"].lower() or p["name"].lower() in p_name:
                    matched = p
                    break

            if matched:
                stock = matched["stock_quantity"]
                unit_price = matched["unit_price_inr"]
                item_total = unit_price * qty
                total_amount += item_total

                if qty > stock:
                    stock_warnings.append(
                        f"Warning: Requested {qty} of '{matched['name']}', but only {stock} {matched['unit']}(s) available in stock!"
                    )

                breakdown_lines.append(
                    f"• {matched['name']}: {qty} {matched['unit']}(s) @ ₹{unit_price:.2f} each = ₹{item_total:.2f}"
                )
            else:
                breakdown_lines.append(
                    f"• Item '{item.get('product')}' not found in catalogue."
                )

        warning_text = (" " + " ".join(stock_warnings)) if stock_warnings else ""
        lines_str = "\n".join(breakdown_lines)

        return (
            f"Order Calculation Breakdown:\n"
            f"{lines_str}\n"
            f"Total Calculated Order Amount: ₹{total_amount:.2f}.{warning_text}\n"
            f"[Catalog Data Timestamp: As of today]"
        )

    # Case 2: Product or Stock Query
    if query:
        clean_q = query.strip().lower()
        results = []
        for p in products:
            if (
                clean_q in p["name"].lower()
                or clean_q in p["category"].lower()
                or clean_q in p.get("description", "").lower()
            ):
                desc_str = (
                    f" | Description: {p['description']}" if "description" in p else ""
                )
                results.append(
                    f"• {p['name']} ({p['category']}): Price = ₹{p['unit_price_inr']:.2f} per {p['unit']} | Stock Available = {p['stock_quantity']} {p['unit']}(s){desc_str}."
                )

        if results:
            res_str = "\n".join(results)
            return (
                f"Catalogue Stock & Pricing Results for '{query}':\n"
                f"{res_str}\n"
                f"[Catalog Data Timestamp: As of today]"
            )
        else:
            p_names = ", ".join([p["name"] for p in products])
            return (
                f"No products found matching '{query}' in catalogue. "
                f"Available products include: {p_names}. "
                f"[Catalog Data Timestamp: As of today]"
            )

    # Case 3: Summary catalog list if neither query nor items specified
    all_summary = [
        f"• {p['name']}: ₹{p['unit_price_inr']} / {p['unit']} (Stock: {p['stock_quantity']})"
        for p in products
    ]
    return (
        "Product Catalogue Summary:\n"
        + "\n".join(all_summary)
        + "\n[Catalog Data Timestamp: As of today]"
    )
