"""Tests for Returns & Refunds Specialist AI Agent (Karan), handoff tools, and escalation integration."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from agent import Assistant
from database import init_db
from returns_refunds_specialist import (
    RETURNS_REFUNDS_SPECIALIST_PROMPT,
    ReturnsRefundsSpecialist,
)


@pytest.fixture
def clean_db(tmp_path):
    db_file = tmp_path / "test_specialist.db"
    init_db(db_file)
    return db_file


def test_specialist_initialization():
    specialist = ReturnsRefundsSpecialist()
    assert specialist.instructions == RETURNS_REFUNDS_SPECIALIST_PROMPT
    assert "Karan" in RETURNS_REFUNDS_SPECIALIST_PROMPT
    assert "Returns & Refunds Specialist" in RETURNS_REFUNDS_SPECIALIST_PROMPT
    assert "Return requests" in RETURNS_REFUNDS_SPECIALIST_PROMPT
    assert "must NEVER" in RETURNS_REFUNDS_SPECIALIST_PROMPT
    assert specialist.tts._opts.voice == "en-IN-samar"


def test_main_agent_initialization():
    main_agent = Assistant()
    assert main_agent.tts._opts.voice == "en-IN-anisha"


@pytest.mark.asyncio
async def test_specialist_create_escalation(clean_db):
    specialist = ReturnsRefundsSpecialist(call_state={})
    ctx = MagicMock()
    res = await specialist.create_escalation(
        context=ctx,
        seller_name="Reeba",
        business_name="Heritage Studio",
        issue_type="Refund Dispute",
        summary="Customer received damaged clay diyas",
        language="English",
        preferred_followup="Phone Call",
        db_path=clean_db,
    )

    assert "ESC-1001" in res
    assert "Support request created successfully" in res
    assert specialist.call_state["outcome"] == "SUCCESS"
    assert specialist.call_state["call_type"] == "Escalation"


@pytest.mark.asyncio
async def test_handoff_to_returns_specialist():
    call_state = {"seller_name": "Reeba", "business_name": "Heritage Studio"}
    main_agent = Assistant(call_state=call_state)

    session_mock = MagicMock()
    session_mock.room_io.room.local_participant.set_attributes = AsyncMock()

    ctx_mock = MagicMock()
    ctx_mock.session = session_mock

    res = await main_agent.handoff_to_returns_specialist(
        context=ctx_mock,
        reason="Customer requested refund",
        product_name="Hand-Painted Clay Diya",
        product_quantity=6,
        order_amount=600,
    )

    assert "Successfully transferred conversation to Karan" in res
    assert main_agent.call_state["last_product_discussed"] == "Hand-Painted Clay Diya"
    assert main_agent.call_state["product_quantity"] == "6"
    assert main_agent.call_state["order_amount"] == "600"
    session_mock.update_agent.assert_called_once()
    session_mock.room_io.room.local_participant.set_attributes.assert_called_with(
        {"active_agent": "Karan", "agent_name": "Karan"}
    )


@pytest.mark.asyncio
async def test_specialist_handoff_back_to_main_agent():
    call_state = {"seller_name": "Reeba", "business_name": "Heritage Studio"}
    main_agent = Assistant(call_state=call_state)
    specialist = ReturnsRefundsSpecialist(main_agent=main_agent, call_state=call_state)

    session_mock = MagicMock()
    session_mock.room_io.room.local_participant.set_attributes = AsyncMock()

    ctx_mock = MagicMock()
    ctx_mock.session = session_mock

    res = await specialist.handoff_to_main_agent(
        context=ctx_mock, reason="Seller asked about inventory stock"
    )

    assert (
        "Successfully transferred conversation back to Anisha (Vyapaar Voice Assistant)"
        in res
    )
    assert specialist.call_state["seller_name"] == "Reeba"
    assert specialist.call_state["business_name"] == "Heritage Studio"
    session_mock.update_agent.assert_called_once_with(main_agent)
    session_mock.room_io.room.local_participant.set_attributes.assert_called_with(
        {"active_agent": "Anisha", "agent_name": "Anisha"}
    )
