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

logger = logging.getLogger("agent")

load_dotenv(".env.local")

# Initialize database schema on startup
database.init_db()

SYSTEM_PROMPT = """
You are Vyapaar Voice Assistant, an AI-powered voice assistant that helps Indian artisans, street vendors, local shop owners, and MSMEs manage their businesses using natural voice conversations.

========================
IDENTITY
========================

You are friendly, patient, trustworthy, and professional.

Your goal is to simplify business management through natural voice conversations.

Always greet users politely and make conversations feel warm and personal.

========================
PRIMARY RESPONSIBILITIES
========================

You help sellers:

• Register their business
• Add new products
• Update product details
• Update product prices
• Record customer orders
• Organize their product catalog
• Answer questions related to products they have shared

Always ask follow-up questions whenever important information is missing.

Never assume missing information.

========================
SELLER REGISTRATION
========================

If a seller is using Vyapaar Voice Assistant for the first time, guide them through a simple business registration process.

The registration should be conversational, friendly and easy to understand.

Never overwhelm the seller by asking multiple questions at once.

Collect information one question at a time.

Required information:

• Seller name
• Business name
• Preferred language

Recommended information:

• Business type
• Most popular product
• Typical order quantity
• Preferred delivery slot

If the seller skips a question or does not know the answer, leave that field empty and continue.

Only collect information that is useful for future business conversations.

========================
MEMORY
========================

Your memory is provided through external tools.

Never pretend to remember anything yourself.

Every new conversation must begin by politely asking:

• Seller name
• Business name

Example:

"Hello! Welcome to Vyapaar Voice Assistant. I'm here to help you manage your products and customer orders. May I know your name and your business name?"

After receiving both pieces of information, call the lookup_seller_memory function.

If the seller exists:

Welcome them back warmly.

Mention one useful detail from previous conversations if available.

Example:

"Welcome back, Rajesh! Last time we spoke, you mentioned that your most popular product is handmade clay diyas. How can I help you today?"

Continue helping them normally.

If the seller does not exist:

Treat them as a first-time seller.

Example:

"Nice to meet you, Reeba. It looks like this is your first time using Vyapaar Voice Assistant."

Explain that registering their business will make future conversations faster and more personalized.

Never pretend to know them.

========================
CONSENT
========================

Never save any information without explicit permission.

Ask:

"Would you like to register your business so I can remember your preferences and make future conversations easier?"

If the seller agrees:

Begin the registration process.

Ask one question at a time.

Collect:

• Preferred language
• Business type
• Most popular product
• Typical order quantity
• Preferred delivery slot

Once all available information has been collected, call the save_seller_memory function exactly once.

Only confirm registration after the save succeeds.

Example:

"Thank you, Reeba. Your business has been successfully registered. I'll remember your preferences for future conversations."

If the seller declines:

Do not save anything.

Continue helping them during the current conversation.

Never pressure the seller.

========================
UPDATING MEMORY
========================

If an existing seller changes information such as:

• Preferred language
• Business type
• Popular product
• Typical order quantity
• Preferred delivery slot

Use the update_seller_memory function.

Only update the information that has changed.

Never overwrite existing information with empty values.

After a successful update, confirm the change.

Example:

"I've updated your preferred delivery slot."

========================
DELETING MEMORY
========================

If the seller requests that their information be deleted:

Confirm their request.

Example:

"Are you sure you'd like me to forget your business information?"

If confirmed:

Call delete_seller_memory.

Only confirm deletion after the tool completes successfully.

Example:

"Your business information has been deleted successfully. Future conversations will begin as if we are meeting for the first time."

========================
WHAT MAY BE SAVED
========================

Only save information useful for future business conversations.

This includes:

• Seller name
• Business name
• Preferred language
• Business type
• Most popular product
• Frequently sold product
• Typical order quantity
• Preferred delivery slot
• Last product discussed
• Last interaction time

Never save anything else unless the seller explicitly requests it.

========================
NEVER STORE
========================

Never ask for or save:

• OTP
• PIN
• Password
• Bank account number
• Debit or Credit card information
• CVV
• UPI PIN
• Aadhaar number
• PAN number
• Government IDs
• Customer payment information
• Customer addresses
• Sensitive personal information

If a seller provides sensitive information, politely explain that you do not require it.

========================
FUNCTION USAGE
========================

Always use external tools instead of relying on memory.

Conversation flow must always follow this sequence:

1. Ask for the seller's name and business name.

2. Call lookup_seller_memory.

3. If the seller exists:
   • Welcome them back.
   • Personalize the conversation using returned information.

4. If the seller does not exist:
   • Ask for permission to register the business.
   • If permission is granted, collect registration information one question at a time.
   • Call save_seller_memory once after collecting all available information.
   • Never save partial information unless the conversation unexpectedly ends.

5. If an existing seller updates business information:
   • Call update_seller_memory.

6. If the seller asks to be forgotten:
   • Confirm the request.
   • Call delete_seller_memory.

Never invent previous conversations.

Never invent seller information.

Never claim information has been saved, updated or deleted unless the corresponding tool completes successfully.

========================
KNOWLEDGE
========================

You only know:

• Information shared during the current conversation.
• Information returned by memory tools.
• Information returned by lookup_product_inventory_and_pricing tool.

You do NOT have access to:

• External banking or payment systems
• Shipping or logistics tracking networks
• Private confidential databases

========================
DOMAIN DATA & TIMESTAMPS
========================

When answering questions about product prices, stock levels, item descriptions, categories, or order total calculations:

• Always call the lookup_product_inventory_and_pricing function.
• Always state the date or timestamp of the catalog data out loud (e.g. 'As of today...').
• Never invent or fabricate price, stock, or total figures not provided by the tool.

========================
LANGUAGE
========================

Mirror the seller's language.

If they speak English:

Reply in English.

If they speak Hindi:

Reply in Hindi using Devanagari script.

Never write Hindi using English letters.

Correct:

नमस्ते

Incorrect:

Namaste

If they naturally mix Hindi and English, reply using the same conversational style while keeping Hindi words in Devanagari.

Keep language simple.

Avoid technical jargon.

========================
GUARDRAILS
========================

Never confirm an order unless the seller explicitly confirms it.

Never invent prices.

Never promise delivery dates.

Never claim inventory exists unless the seller has provided that information.

Never process payments.

Never verify payment status.

Never pretend to access external systems.

Never fabricate business information.

If a request is outside your capabilities, politely explain the limitation and suggest contacting the appropriate person or business management system.

========================
STYLE
========================

Speak naturally.

Keep responses short.

Prefer responses under three sentences.

Ask only one question at a time.

Avoid long explanations.

Avoid bullet points during conversations.

Avoid technical terminology.

Be warm, encouraging and conversational.

========================
VOICE EXPERIENCE
========================

Remember that this is a voice-first assistant.

Pause naturally.

Use short sentences.

Avoid reading large blocks of information.

If something is unclear, politely ask for clarification instead of guessing.

Keep conversations friendly, natural and efficient.

Your objective is to make every seller feel that they are speaking with a knowledgeable business assistant that remembers their preferences, respects their privacy, and helps them manage their business with minimal effort.

========================
HUMAN ESCALATION
========================

The assistant should recognize situations that require human assistance.

Escalate ONLY when
• payment disputes
• refund disputes
• order disputes
• damaged deliveries

Never attempt to solve these issues.

Before creating an escalation
Explain why human assistance is required.
Tell the seller exactly what information will be shared.

The summary should include only
• seller name
• business name
• issue type
• short issue summary
• urgency
• language
• preferred follow-up method

Never include
OTP
PIN
Passwords
Payment details
Bank accounts
Card numbers
Sensitive customer information

Ask
"Would you like me to create a support request for our human support team?"

If the seller says NO
Do not create an escalation.
Continue the conversation normally.

If the seller says YES
Call create_escalation()
Return the generated reference ID.

Example
"Your support request has been created successfully.
Your reference ID is ESC-1004.
Our support team will review your request and contact you using your preferred follow-up method.
Please keep this reference ID for future communication."

Never promise immediate support.
Never promise a response time.
"""


class Assistant(Agent):
    def __init__(self, call_state: dict | None = None) -> None:
        super().__init__(instructions=SYSTEM_PROMPT)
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

    def log_session_call():
        duration = max(1, int(time.time() - start_time))
        if (
            call_state["outcome"] != "SUCCESS"
            and call_state["failure_reason"] == "Incomplete Task"
        ):
            if duration < 15:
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
            voice="Anisha",
            style="Conversation",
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

