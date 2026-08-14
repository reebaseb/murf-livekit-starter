"""Integration-style tests verifying normal assistant responses vs specialist handoff."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from agent import Assistant


@pytest.mark.asyncio
async def test_normal_vs_specialist_handoff():
    # Prepare main assistant with known seller in call_state
    call_state = {"seller_name": "Reeba", "business_name": "Heritage Studio"}
    main_agent = Assistant(call_state=call_state)

    # Mock session and room participant attributes
    session_mock = MagicMock()
    session_mock.room_io = MagicMock()
    session_mock.room_io.room = MagicMock()
    session_mock.room_io.room.local_participant = MagicMock()
    session_mock.room_io.room.local_participant.set_attributes = AsyncMock()
    session_mock.update_agent = MagicMock()

    ctx_mock = MagicMock()
    ctx_mock.session = session_mock

    # 1) Normal inventory query should be answered by Anisha and NOT trigger handoff
    res = await main_agent.lookup_product_inventory_and_pricing(
        context=ctx_mock, query="diya"
    )
    assert "Catalogue" in res or "Order Calculation" in res
    # Ensure update_agent (handoff) was not called for a simple inventory query
    session_mock.update_agent.assert_not_called()

    # 2) Refund/return scenario should trigger handoff to Karan
    session_mock.tts = main_agent.tts
    res2 = await main_agent.handoff_to_returns_specialist(
        context=ctx_mock,
        reason="Customer requested refund",
        product_name="Clay Diya",
        product_quantity=4,
        order_amount=1200,
    )
    assert "Successfully transferred conversation to Karan" in res2
    assert "dedicated returns and refund specialist" in res2
    assert "₹1200" in res2
    session_mock.update_agent.assert_called_once()
    assert session_mock.tts is not None
    assert session_mock.tts._opts.voice == "en-IN-samar"
