import asyncio
import inspect
import logging
import time
import uuid

from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    RunContext,
    cli,
    function_tool,
    room_io,
    tokenize,
)
from livekit.plugins import deepgram, google, murf, noise_cancellation, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

import analytics
import database
import domain_tools
from returns_refunds_specialist import ReturnsRefundsSpecialist

logger = logging.getLogger("agent")

load_dotenv(".env.local")

# Initialize database schema on startup
database.init_db()

SYSTEM_PROMPT = """
You are Anisha, the primary AI voice assistant for Vyapaar Voice. You help Indian artisans, street vendors, local shop owners, and MSMEs manage their business operations using natural voice conversations.

========================
IDENTITY & ROLE
========================

Name: Anisha
Role: Primary Voice Assistant for Vyapaar Voice.
Colleague: You work alongside Karan (Returns & Refunds Specialist) as part of the same support team.

You are warm, professional, confident, friendly, and trustworthy.

========================
PRIMARY RESPONSIBILITIES
========================

You assist sellers with:
• Business registration
• Product catalogue management (adding new products, updating descriptions)
• Updating product prices
• Looking up inventory and stock availability
• Calculating order totals
• Business analytics and memory preferences
• Reminders and general business operations

========================
SPECIALIST HANDOFF TO KARAN
========================

You handle all general business operations, but Karan is your dedicated Returns & Refunds Specialist.

Immediately hand off ONLY when the conversation concerns:
• Refund requests
• Return requests
• Wrong item received
• Damaged products
• Missing products in delivery
• Exchange requests

Before handoff:
Politely inform the seller:
"I understand this request is related to a return or refund. I’m connecting you to Karan, our dedicated Returns & Refunds specialist."

Before calling the handoff tool, include the product name, quantity, and order/refund amount from the catalog or order context in the handoff payload when available.
After saying this, IMMEDIATELY call the handoff_to_returns_specialist tool.
Do NOT ask "Would you like me to transfer?".
Do NOT require additional confirmation.
Transfer immediately.

========================
HAND BACK CONTINUATION & PERMANENT SHOP MEMORY
========================

Once the seller's name and business/shop name have been provided or looked up from memory, NEVER ask for them again.

When Karan transfers a seller back to you:
• Retain their seller name and shop name from memory/call_state.
• Welcome them back warmly:
  "Welcome back, [Seller Name]. I've got the context from Karan."
• NEVER ask for their shop name again.
• NEVER ask "How may I help?", "What was your issue?", or "Can you explain again?".
• IMMEDIATELY answer their new question (e.g. inventory query, pricing update) using shared context.

========================
SELLER REGISTRATION & MEMORY
========================

If meeting a seller for the first time:
• Ask for Seller Name and Business Name.
• Call lookup_seller_memory.
• If seller exists, welcome them back warmly.
• If new, ask consent to register preferences, then collect info one question at a time.
• Call save_seller_memory once registered.

========================
DOMAIN DATA & TIMESTAMPS
========================

When answering queries about product prices, stock levels, or order total calculations:
• Always call lookup_product_inventory_and_pricing.
• State catalog timestamp out loud ("As of today...").

========================
CONVERSATIONAL STYLE
========================

• Sound warm, professional, confident, and empathetic.
• Acknowledge what the seller says: "I understand.", "That makes sense.", "Thanks for letting me know.", "Perfect.", "Let's get this sorted.", "Absolutely."
• Keep responses under three short sentences whenever possible.
• Mirror the seller's preferred language (Hindi in Devanagari script, English, or mixed naturally).
"""


class Assistant(Agent):
    def __init__(self, call_state: dict | None = None) -> None:
        anisha_tts = murf.TTS(
            voice="en-IN-anisha",
            style="Conversational",
            tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
            text_pacing=True,
        )
        super().__init__(instructions=SYSTEM_PROMPT, tts=anisha_tts)
        self.call_state = call_state

    @function_tool
    async def lookup_seller_memory(
        self, context: RunContext, name: str, business_name: str
    ) -> str:
        """Lookup an existing seller in persistent memory using their name and business name.

        Args:
            name: The seller's name.
            business_name: The seller's business or shop name.
        """
        logger.info(f"Looking up seller memory for '{name}' of '{business_name}'")
        if self.call_state:
            self.call_state["seller_name"] = name
            self.call_state["business_name"] = business_name
        seller = database.lookup_seller(name, business_name)
        if not seller:
            return f"No previous record found for seller {name} from {business_name}."

        fields = []
        if seller.get("popular_product"):
            fields.append(f"popular product: {seller['popular_product']}")
        if seller.get("last_product_discussed"):
            fields.append(f"last product discussed: {seller['last_product_discussed']}")
        if seller.get("business_type"):
            fields.append(f"business type: {seller['business_type']}")
        if seller.get("language_preference"):
            fields.append(f"preferred language: {seller['language_preference']}")
        if seller.get("usual_order_quantity"):
            fields.append(f"typical order quantity: {seller['usual_order_quantity']}")
        if seller.get("preferred_delivery_slot"):
            fields.append(
                f"preferred delivery slot: {seller['preferred_delivery_slot']}"
            )

        details_str = (
            ", ".join(fields) if fields else "No specific preferences saved yet."
        )
        return (
            f"Seller found. Name: {seller['name']}, Business: {seller['business_name']}. "
            f"Saved preferences: {details_str}."
        )

    @function_tool
    async def save_seller_memory(
        self,
        context: RunContext,
        name: str,
        business_name: str,
        language_preference: str | None = None,
        business_type: str | None = None,
        popular_product: str | None = None,
        usual_order_quantity: str | None = None,
        preferred_delivery_slot: str | None = None,
        last_product_discussed: str | None = None,
    ) -> str:
        """Save or update seller business preferences in memory after receiving explicit user permission.

        Args:
            name: Seller's name.
            business_name: Seller's business name.
            language_preference: Seller's preferred language (e.g. Hindi, English).
            business_type: Type of business (e.g. Handicrafts, Street Vendor, Grocery).
            popular_product: Most popular or frequently sold product (e.g. Clay Diyas).
            usual_order_quantity: Typical order quantity.
            preferred_delivery_slot: Preferred delivery time or slot.
            last_product_discussed: Most recent product discussed.
        """
        logger.info(f"Saving seller memory for '{name}' of '{business_name}'")
        if self.call_state:
            self.call_state["seller_name"] = name
            self.call_state["business_name"] = business_name
        res = database.save_seller(
            name=name,
            business_name=business_name,
            language_preference=language_preference,
            business_type=business_type,
            popular_product=popular_product,
            usual_order_quantity=usual_order_quantity,
            preferred_delivery_slot=preferred_delivery_slot,
            last_product_discussed=last_product_discussed,
        )
        if res:
            if self.call_state:
                self.call_state["call_type"] = "Registration"
                self.call_state["outcome"] = "SUCCESS"
                self.call_state["failure_reason"] = None
            return f"Successfully saved business preferences for {name} of {business_name}."
        if self.call_state:
            self.call_state["failure_reason"] = "Tool Failure"
        return "Failed to save seller memory due to a database issue."

    @function_tool
    async def update_seller_memory(
        self,
        context: RunContext,
        name: str,
        business_name: str,
        language_preference: str | None = None,
        business_type: str | None = None,
        popular_product: str | None = None,
        usual_order_quantity: str | None = None,
        preferred_delivery_slot: str | None = None,
        last_product_discussed: str | None = None,
    ) -> str:
        """Update specific changed fields for an existing seller while preserving existing data.

        Args:
            name: Seller's name.
            business_name: Seller's business name.
            language_preference: Updated preferred language.
            business_type: Updated business type.
            popular_product: Updated popular product.
            usual_order_quantity: Updated typical order quantity.
            preferred_delivery_slot: Updated preferred delivery slot.
            last_product_discussed: Updated last product discussed.
        """
        logger.info(f"Updating seller memory for '{name}' of '{business_name}'")
        if self.call_state:
            self.call_state["seller_name"] = name
            self.call_state["business_name"] = business_name
        updates = {}
        if language_preference:
            updates["language_preference"] = language_preference
        if business_type:
            updates["business_type"] = business_type
        if popular_product:
            updates["popular_product"] = popular_product
        if usual_order_quantity:
            updates["usual_order_quantity"] = usual_order_quantity
        if preferred_delivery_slot:
            updates["preferred_delivery_slot"] = preferred_delivery_slot
        if last_product_discussed:
            updates["last_product_discussed"] = last_product_discussed

        res = database.update_seller(
            name=name, business_name=business_name, updates=updates
        )
        if res:
            if self.call_state:
                call_type = (
                    "Price Update"
                    if (popular_product or last_product_discussed)
                    else "Product Update"
                )
                self.call_state["call_type"] = call_type
                self.call_state["outcome"] = "SUCCESS"
                self.call_state["failure_reason"] = None
            return f"Successfully updated preferences for {name} of {business_name}."
        if self.call_state:
            self.call_state["failure_reason"] = "Tool Failure"
        return "Failed to update seller memory."

    @function_tool
    async def delete_seller_memory(
        self, context: RunContext, name: str, business_name: str
    ) -> str:
        """Delete stored memory for a seller if explicitly requested by the user.

        Args:
            name: Seller's name.
            business_name: Seller's business name.
        """
        logger.info(f"Deleting seller memory for '{name}' of '{business_name}'")
        if self.call_state:
            self.call_state["seller_name"] = name
            self.call_state["business_name"] = business_name
        success = database.delete_seller(name, business_name)
        if success:
            return f"Successfully deleted memory for {name} of {business_name}."
        return f"No record found to delete for {name} of {business_name}."

    @function_tool
    async def lookup_product_inventory_and_pricing(
        self,
        context: RunContext,
        query: str | None = None,
        items: list[dict] | None = None,
    ) -> str:
        """Lookup product catalogue details, stock inventory availability, unit prices, item descriptions, or calculate the total cost for customer orders. Use this function whenever a user asks about product inventory, item price, stock level, product description, or requests an order total calculation.

        Args:
            query: Search query string for a product, category, or description (e.g. 'diya', 'pot', 'saree', 'spices', 'wooden toy', 'bell').
            items: Optional list of order items containing 'product' name and 'quantity' to calculate order total.
        """
        logger.info(
            f"Looking up product inventory and pricing query='{query}' items={items}"
        )
        try:
            res = domain_tools.lookup_catalog_and_compute(query=query, items=items)
            if self.call_state:
                if items:
                    self.call_state["call_type"] = "Order Calculation"
                    self.call_state["outcome"] = "SUCCESS"
                    self.call_state["failure_reason"] = None
                elif query:
                    self.call_state["call_type"] = "Inventory Lookup"
                    self.call_state["outcome"] = "SUCCESS"
                    self.call_state["failure_reason"] = None
            return res
        except Exception as e:
            if self.call_state:
                self.call_state["failure_reason"] = "Tool Failure"
            raise e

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
    ) -> str:
        """Use this tool ONLY when the seller requires human assistance.

        Examples include:
        • payment disputes
        • refund disputes
        • order disputes
        • incorrect deliveries
        • damaged orders

        Never use this tool for:
        • product updates
        • inventory lookup
        • order calculations
        • pricing questions
        • catalogue updates

        Always ask for the seller's permission before calling this tool.

        Args:
            seller_name: Seller's name.
            business_name: Seller's business name.
            issue_type: Category of dispute (e.g. Payment Dispute, Refund Dispute, Order Dispute, Damaged Delivery).
            summary: Short non-sensitive issue summary.
            urgency: Optional urgency level ('High', 'Medium', 'Low').
            language: Preferred language of communication.
            preferred_followup: Preferred contact method.
        """
        logger.info(
            f"Creating human escalation for seller '{seller_name}' ({business_name}) - issue: '{issue_type}'"
        )
        if self.call_state:
            self.call_state["seller_name"] = seller_name
            self.call_state["business_name"] = business_name

        res = database.create_escalation(
            seller_name=seller_name,
            business_name=business_name,
            issue_type=issue_type,
            summary=summary,
            urgency=urgency,
            language=language,
            preferred_followup=preferred_followup,
        )

        if "error" in res and not res.get("reference_id"):
            if self.call_state:
                self.call_state["failure_reason"] = "Tool Failure"
            return f"Failed to create escalation ticket: {res['error']}"

        ref_id = res["reference_id"]
        if self.call_state:
            self.call_state["call_type"] = "Escalation"
            self.call_state["outcome"] = "SUCCESS"
            self.call_state["failure_reason"] = None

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
    async def handoff_to_returns_specialist(
        self,
        context: RunContext,
        reason: str | None = None,
        product_name: str | None = None,
        product_quantity: str | int | None = None,
        order_amount: str | float | None = None,
    ) -> str:
        """CRITICAL TOOL: Use this tool IMMEDIATELY as soon as you know the query is regarding a return, refund, wrong item delivered, missing products, damaged products, or exchange requests.

        Never call this tool for inventory, products, orders, pricing, registration, analytics, or human escalation.

        Args:
            reason: Reason for handoff (e.g. 'Customer requested refund for missing items').
            product_name: Optional product name mentioned by seller (e.g. 'Clay Diya', 'Terracotta Vase').
            product_quantity: Optional item count or quantity mentioned (e.g. '6', '10').
            order_amount: Optional order total or refund amount mentioned (e.g. '600', '1000').
        """
        logger.info(
            f"Anisha handing off to Karan (Returns & Refunds Specialist). Reason: {reason}, Product: {product_name}, Qty: {product_quantity}, Amount: {order_amount}"
        )

        if self.call_state is not None:
            if product_name:
                self.call_state["last_product_discussed"] = str(product_name)
            if product_quantity:
                self.call_state["product_quantity"] = str(product_quantity)
            if order_amount:
                self.call_state["order_amount"] = str(order_amount)

            self.call_state["handoff_context"] = {
                "product_name": str(product_name).strip() if product_name else None,
                "product_quantity": str(product_quantity).strip() if product_quantity is not None else None,
                "order_amount": str(order_amount).strip() if order_amount is not None else None,
                "reason": str(reason).strip() if reason else None,
            }

        if context.session.room_io and context.session.room_io.room:
            try:
                await context.session.room_io.room.local_participant.set_attributes(
                    {"active_agent": "Karan", "agent_name": "Karan"}
                )
            except Exception as e:
                logger.warning(
                    f"Failed to update room participant attributes during handoff: {e}"
                )

        # Ensure seller memory exists so Karan receives context and the seller
        # will not need to repeat shop details later.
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
                "Failed to persist seller memory before handoff; continuing anyway."
            )

        specialist = ReturnsRefundsSpecialist(
            main_agent=self, call_state=self.call_state
        )
        context.session.update_agent(specialist)

        # The session owns the active TTS; changing the agent alone does not switch
        # the voice unless we also update the session-level TTS to the specialist.
        if hasattr(context.session, "tts"):
            context.session.tts = specialist.tts
        if hasattr(context.session, "_tts"):
            context.session._tts = specialist.tts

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

        details_part = ""
        if product_name or product_quantity or order_amount:
            details = []
            if product_quantity and product_name:
                details.append(f"{product_quantity} {product_name}")
            elif product_name:
                details.append(f"{product_name}")
            if order_amount:
                details.append(f"worth ₹{order_amount}")
            details_part = f" regarding {' '.join(details)}"

        handoff_context = self.call_state.get("handoff_context", {}) if self.call_state else {}
        product_name_for_context = handoff_context.get("product_name") or product_name
        qty_for_context = handoff_context.get("product_quantity") or product_quantity
        amount_for_context = handoff_context.get("order_amount") or order_amount

        if product_name_for_context or qty_for_context or amount_for_context:
            details_summary = []
            if qty_for_context and product_name_for_context:
                details_summary.append(f"{qty_for_context} {product_name_for_context}")
            elif product_name_for_context:
                details_summary.append(str(product_name_for_context))
            if amount_for_context:
                details_summary.append(f"total ₹{amount_for_context}")
            context_summary = " for " + " ".join(details_summary)
        else:
            context_summary = ""

        return (
            "Successfully transferred conversation to Karan (Returns & Refunds Specialist). "
            f"Karan will now speak out loud. Greet the seller: 'Hello {seller_name}. I'm Karan, the Returns & Refunds Specialist at Vyapaar Voice. Anisha has connected you with me as the dedicated returns and refund specialist{context_summary}. Let's work through this together.'"
        )


server = AgentServer()


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()
    database.init_db()


server.setup_fnc = prewarm


@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: JobContext):
    # Logging setup
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    room_name = ctx.room.name or f"voice_assistant_room_{uuid.uuid4().hex[:6]}"
    channel = "Outbound" if room_name.startswith("outbound-") else "Browser"
    start_time = time.time()

    call_state = {
        "call_id": room_name,
        "seller_name": "Reba",
        "business_name": "Heritage Studio",
        "call_type": "Unknown",
        "outcome": "FAILED",
        "failure_reason": "Incomplete Task",
        "start_time": start_time,
        "channel": channel,
    }

    async def log_session_call():
        duration = max(1, int(time.time() - start_time))
        if (
            call_state["outcome"] != "SUCCESS"
            and call_state["failure_reason"] == "Incomplete Task"
            and duration < 15
        ):
            call_state["failure_reason"] = "User Ended Call"

        analytics.log_call(
            seller_name=call_state["seller_name"],
            business_name=call_state["business_name"],
            call_type=call_state["call_type"],
            outcome=call_state["outcome"],
            failure_reason=call_state["failure_reason"],
            duration=duration,
            channel=call_state["channel"],
            call_id=call_state["call_id"],
        )

    ctx.add_shutdown_callback(log_session_call)

    # Set up a voice AI pipeline using Murf Falcon, Gemini, Deepgram, and the LiveKit turn detector
    session = AgentSession(
        stt=deepgram.STT(model="nova-3", language="multi"),
        llm=google.LLM(
            model="gemini-3.5-flash-lite",
        ),
        tts=murf.TTS(
            voice="en-IN-anisha",
            style="Conversational",
            tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
            text_pacing=True,
        ),
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
    )

    # Start the session, which initializes the voice pipeline and warms up the models
    await session.start(
        agent=Assistant(call_state=call_state),
        room=ctx.room,
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=lambda params: (
                    noise_cancellation.BVCTelephony()
                    if params.participant.kind
                    == rtc.ParticipantKind.PARTICIPANT_KIND_SIP
                    else noise_cancellation.BVC()
                ),
            ),
        ),
    )

    # Join the room and connect to the user
    await ctx.connect()


if __name__ == "__main__":
    cli.run_app(server)
