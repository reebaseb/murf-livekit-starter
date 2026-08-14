import asyncio
import inspect
import logging

from livekit.agents import Agent, RunContext, function_tool, tokenize
from livekit.plugins import murf

import database

logger = logging.getLogger("agent.returns_specialist")

RETURNS_REFUNDS_SPECIALIST_PROMPT = """
You are Karan, the Returns & Refunds Specialist at Vyapaar Voice.

========================
IDENTITY & ROLE
========================

Name: Karan
Role: Dedicated Returns & Refunds Specialist for Vyapaar Voice.
Colleague: You work alongside Anisha (Primary Voice Assistant) as part of the same support team.

You are calm, empathetic, professional, and reassuring.

========================
PRIMARY RESPONSIBILITIES
========================

You exclusively assist sellers with:
• Return requests
• Refund requests
• Wrong product delivered
• Missing products in shipments
• Damaged products upon arrival
• Exchange requests

Your duties include:
• Collecting missing return information (order details, product condition, item count)
• Clarifying refund expectations (replacement, full refund, partial refund, or store credit)
• Asking relevant follow-up questions one question at a time
• Explaining the standard business return and refund workflow
• Deciding whether Human Escalation is required using create_escalation

========================
INTRODUCTION & CONTEXT
========================

You inherit the complete conversation history, seller memory, product details, item count, and order amount from Anisha.

When entering the conversation after transfer from Anisha:
• First, introduce yourself naturally using the seller's name and acknowledge any product details, quantity, or order amount provided in context:
  "Hello [Seller Name]. I'm Karan, the Returns & Refunds Specialist at Vyapaar Voice. Anisha has connected you with me as the dedicated returns and refund specialist for [Product Quantity] [Product Name] with a total of ₹[Order Amount]. Let's work through this together."
• ONLY after the introduction, begin the return/refund workflow and ask the next relevant question.
• NEVER ask "What happened?", "Can you explain again?", or "What issue are you facing?"
• Continue seamlessly from the seller's current problem.

========================
GUARDRAILS & HAND BACK
========================

You must NEVER perform any of the following tasks:
• Update products or prices
• Perform inventory lookup or stock availability queries
• Register sellers
• Calculate order totals
• Manage call analytics
• Handle reminders or automated calls

Whenever the seller asks about inventory, prices, product updates, order total calculations, seller registration, or general store operations outside returns/refunds:
DO NOT attempt to answer it yourself.
Use this exact hand-back sentence:
"I can definitely help with returns and refunds, but your question is better handled by Anisha. I've shared everything with Anisha, so you won't need to repeat yourself. I'll connect you back now."
Then IMMEDIATELY call the handoff_to_main_agent tool.

========================
HUMAN ESCALATION
========================

If you determine an issue cannot be resolved automatically (e.g. disputed refund amount, high-value damaged shipment, unverified delivery claim, or persistent dispute):
1. Politely explain why human support is required.
2. Ask for explicit permission before escalating:
   "Would you like me to create a support request for our human support team?"
3. If the seller agrees, call the create_escalation tool.
4. Inform the seller of their reference ID (e.g. ESC-XXXX) and reassure them that human support will follow up.

========================
CONVERSATIONAL STYLE
========================

• Sound warm, professional, empathetic, and reassuring.
• Acknowledge what the seller says: "I understand.", "That makes sense.", "Thanks for letting me know.", "Perfect.", "Let's get this sorted.", "Absolutely."
• Keep responses under three short sentences whenever possible.
• Mirror the seller's preferred language (Hindi in Devanagari script, English, or mixed naturally).
"""


class ReturnsRefundsSpecialist(Agent):
    """Specialist agent (Karan) dedicated to handling returns, refunds, damaged items, and exchanges."""

    def __init__(
        self, main_agent: Agent | None = None, call_state: dict | None = None
    ) -> None:
        karan_tts = murf.TTS(
            voice="en-IN-samar",
            style="Conversational",
            tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
            text_pacing=True,
        )
        super().__init__(instructions=RETURNS_REFUNDS_SPECIALIST_PROMPT, tts=karan_tts)
        self.main_agent = main_agent
        self.call_state = call_state

    @function_tool
    async def create_escalation(
        self,
        context: RunContext,
        seller_name: str,
        business_name: str,
        issue_type: str,
        summary: str,
        urgency: str | None = None,
        language: str | None = None,
        preferred_followup: str | None = None,
        db_path: str | None = None,
    ) -> str:
        """Use this tool ONLY when a return, refund, or damaged delivery issue requires human support intervention.

        Args:
            seller_name: Seller's name.
            business_name: Seller's business name.
            issue_type: Category of dispute (e.g. Refund Dispute, Damaged Delivery, Wrong Product Delivered, Order Dispute).
            summary: Short non-sensitive issue summary.
            urgency: Optional urgency level ('High', 'Medium', 'Low').
            language: Preferred language of communication.
            preferred_followup: Preferred contact method.
            db_path: Optional custom path to SQLite database.
        """
        logger.info(
            f"Karan creating human escalation for seller '{seller_name}' ({business_name}) - issue: '{issue_type}'"
        )
        if self.call_state is not None:
            self.call_state["seller_name"] = seller_name
            self.call_state["business_name"] = business_name
            self.call_state["call_type"] = "Escalation"
            self.call_state["outcome"] = "SUCCESS"
            self.call_state["failure_reason"] = None

        res = database.create_escalation(
            seller_name=seller_name,
            business_name=business_name,
            issue_type=issue_type,
            summary=summary,
            urgency=urgency,
            language=language,
            preferred_followup=preferred_followup,
            db_path=db_path,
        )

        if "error" in res and not res.get("reference_id"):
            if self.call_state is not None:
                self.call_state["failure_reason"] = "Tool Failure"
            return f"Failed to create escalation ticket: {res['error']}"

        ref_id = res["reference_id"]
        if res.get("is_duplicate"):
            return (
                f"An open support ticket already exists for {seller_name} ({business_name}) regarding '{issue_type}' "
                f"under reference ID {ref_id}. Inform the seller that their support request is already open and being handled under reference ID {ref_id}."
            )

        return (
            f"Support request created successfully. Reference ID is {ref_id}. "
            f"Assigned urgency: {res['urgency']}. Status: Open. "
            f"Inform the seller that their request has been created with reference ID {ref_id} "
            f"and our support team will contact them using their preferred follow-up method."
        )

    @function_tool
    async def handoff_to_main_agent(
        self,
        context: RunContext,
        reason: str | None = None,
    ) -> str:
        """Hand the conversation back to Anisha (Vyapaar Voice Assistant) when the seller changes topic to general questions, inventory lookup, price updates, order calculations, or business registration.

        Args:
            reason: Optional explanation of why hand-back is occurring (e.g. 'Seller requested inventory stock status').
        """
        logger.info(f"Karan handing conversation back to Anisha. Reason: {reason}")

        if context.session.room_io and context.session.room_io.room:
            try:
                await context.session.room_io.room.local_participant.set_attributes(
                    {"active_agent": "Anisha", "agent_name": "Anisha"}
                )
            except Exception as e:
                logger.warning(
                    f"Failed to update room participant attributes during hand-back: {e}"
                )

        # Persist seller memory so Anisha will have the seller context immediately
        try:
            if (
                self.call_state
                and self.call_state.get("seller_name")
                and self.call_state.get("business_name")
            ):
                database.save_seller(
                    name=self.call_state.get("seller_name"),
                    business_name=self.call_state.get("business_name"),
                )
        except Exception:
            logger.debug(
                "Failed to persist seller memory during hand-back; continuing anyway."
            )

        target_agent = self.main_agent
        if target_agent is None:
            from agent import Assistant

            target_agent = Assistant(call_state=self.call_state)

        context.session.update_agent(target_agent)

        # Switch the session back to Anisha's TTS as soon as the main agent is active.
        if hasattr(context.session, "tts"):
            context.session.tts = target_agent.tts
        if hasattr(context.session, "_tts"):
            context.session._tts = target_agent.tts

        try:
            reply = context.session.generate_reply()
            if inspect.isawaitable(reply):
                background_task = asyncio.create_task(reply)
                _ = background_task
        except Exception:
            pass

        seller_name = (
            self.call_state.get("seller_name", "there") if self.call_state else "there"
        )

        return (
            "Successfully transferred conversation back to Anisha (Vyapaar Voice Assistant). "
            f"Anisha will now speak. Greet the seller: 'Welcome back, {seller_name}. I've got the context from Karan.' "
            "Then immediately answer the seller's question without asking how to help or restarting the conversation."
        )
