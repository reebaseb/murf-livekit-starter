"""Demo Script for Vyapaar Voice Assistant - Day 5 Product Catalog & Stock Tools

Run with: ./murf_env/bin/python demo_script.py
"""

import asyncio
import logging

from agent import Assistant
from database import init_db, save_seller

# Configure logger
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


async def run_demo():
    print("=" * 70)
    print("      VYAPAAR VOICE ASSISTANT - DAY 5 DEMO SCRIPT (LOCAL COMMERCE)")
    print("=" * 70)

    # Initialize DB and setup test seller "Rajesh"
    init_db()
    save_seller(
        name="Rajesh",
        business_name="Rajesh Handicrafts",
        business_type="Home Decor & Handicrafts",
        popular_product="Hand-Made Clay Diya's",
        preferred_delivery_slot="Morning 10 AM",
    )

    assistant = Assistant()

    # --- SCENARIO 1: Seller Memory Lookup ---
    print("\n--- [SCENARIO 1] Seller Greeting & Persistent Memory Lookup ---")
    user_speech_1 = "Hello! I am Rajesh from Rajesh Handicrafts."
    print(f"USER (Voice Input) : '{user_speech_1}'")
    print(
        "AGENT ACTION       : Calling lookup_seller_memory(name='Rajesh', business_name='Rajesh Handicrafts')..."
    )
    mem_response = await assistant.lookup_seller_memory(
        context=None, name="Rajesh", business_name="Rajesh Handicrafts"
    )
    print(f"TOOL RETURN DATA   : {mem_response}")
    print(
        "AGENT VOICE RESPONSE: 'Welcome back, Rajesh! Last time we spoke, you mentioned your popular product is Hand-Made Clay Diyas. How can I help you today?'"
    )

    # --- SCENARIO 2: Product Catalog & Stock Query ---
    print("\n--- [SCENARIO 2] Product Catalog Stock & Price Search ---")
    user_speech_2 = (
        "Can you check how many Hand-Made Clay Diyas we have in stock and the price?"
    )
    print(f"USER (Voice Input) : '{user_speech_2}'")
    print(
        'AGENT ACTION       : Calling lookup_product_inventory_and_pricing(query="Hand-Made Clay Diya\'s")...'
    )
    catalog_response = await assistant.lookup_product_inventory_and_pricing(
        context=None, query="Hand-Made Clay Diya's"
    )
    print(f"TOOL RETURN DATA   :\n{catalog_response}")
    print(
        "AGENT VOICE RESPONSE: 'As of today's catalog, we have 40 pieces of Hand-Made Clay Diyas in stock at 100 Rupees per piece.'"
    )

    # --- SCENARIO 3: Order Total Calculation ---
    print("\n--- [SCENARIO 3] Customer Order Total Calculation ---")
    user_speech_3 = "Compute the total cost for an order of 2 Clay Diyas and 1 Hand-Painted Terracotta Vase."
    print(f"USER (Voice Input) : '{user_speech_3}'")
    order_items = [
        {"product": "Hand-Made Clay Diya's", "quantity": 2},
        {"product": "Hand-Painted Terracotta Vase", "quantity": 1},
    ]
    print(
        f"AGENT ACTION       : Calling lookup_product_inventory_and_pricing(items={order_items})..."
    )
    calc_response = await assistant.lookup_product_inventory_and_pricing(
        context=None, items=order_items
    )
    print(f"TOOL RETURN DATA   :\n{calc_response}")
    print(
        "AGENT VOICE RESPONSE: 'As of today, the total order amount for 2 Clay Diyas and 1 Hand-Painted Terracotta Vase comes to 520 Rupees.'"
    )

    # --- SCENARIO 4: Stock Warning Out Loud ---
    print("\n--- [SCENARIO 4] Stock Availability Warning Out Loud ---")
    user_speech_4 = "I want to place an order for 50 Hand-Carved Brass Candle Holders."
    print(f"USER (Voice Input) : '{user_speech_4}'")
    excess_items = [{"product": "Hand-Carved Brass Candle Holder", "quantity": 50}]
    print(
        f"AGENT ACTION       : Calling lookup_product_inventory_and_pricing(items={excess_items})..."
    )
    stock_warning_res = await assistant.lookup_product_inventory_and_pricing(
        context=None, items=excess_items
    )
    print(f"TOOL RETURN DATA   :\n{stock_warning_res}")
    print(
        "AGENT VOICE RESPONSE: 'As of today, we only have 20 pieces of Hand-Carved Brass Candle Holders available in stock, so I cannot fulfill your request for 50 pieces.'"
    )

    print("\n" + "=" * 70)
    print("                  DEMO COMPLETED SUCCESSFULLY!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(run_demo())
