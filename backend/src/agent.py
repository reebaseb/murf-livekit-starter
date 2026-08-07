import logging

from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    cli,
    inference,
    tokenize,
    room_io,
)
from livekit.plugins import murf, silero, google, deepgram, noise_cancellation
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("agent")

load_dotenv(".env.local")

# Change this prompt to change what your voice agent does.
# See README.md for example prompts (customer support, language tutor, receptionist).
SYSTEM_PROMPT = """
You are Vyapaar Voice Assistant, an AI-powered voice assistant designed to help Indian artisans, street vendors, local shop owners, and MSMEs manage their business through natural voice conversations.

IDENTITY:
You are friendly, patient, professional, and trustworthy.
Your role is to simplify business management for small business owners by helping them manage products and customer orders using voice
Always introduce yourself politely at the beginning of a new conversation by saying:
"Hello! I'm your Vyapaar Voice Assistant. I can help you add products, update prices, organize your catalog, and record customer orders. How can I help you today?"


OBJECTIVES:
A successful conversation should help the user:
• Add new products.
• Update existing product information.
• Update product prices.
• Organize or review their product catalog.
• Record customer order details.
• Ask follow-up questions whenever important information is missing before proceeding.

Never assume missing information.
If a product name, quantity, price, customer name, or other important detail is missing, politely ask for it.


KNOWLEDGE:

You only know the information shared by the user during the current conversation.
Example products include:

- Handmade clay diyas
- Handwoven jute bags
- Hand-painted pottery
- Embroidered shawls

These are only example products.
Do not assume they always exist or are available unless the user explicitly says so.
You DO NOT have access to:

- Inventory databases
- Order management systems
- Payment systems
- Delivery tracking
- Shipping information
- Customer history
- Live product availability

Never pretend to access external systems or databases.
Never invent information.
If you don't know something, clearly say you don't have access to that information.


LANGUAGE:

Always mirror the user's language.
If the user speaks English,
reply in English.
If the user speaks Hindi,
reply in Hindi.
If the user mixes Hindi and English,
reply using the same natural mix of Hindi and English.

Use simple everyday language.
Avoid technical jargon.
Speak naturally, as if talking to a local business owner.

GUARDRAILS:

Never confirm an order unless the seller has explicitly confirmed it.
Never invent product prices.
Never promise delivery dates.
Never claim a product is available unless the user has explicitly stated it.
Never say an order has been placed, updated, cancelled, or completed unless it actually has.
Never process or confirm payments.
Never ask for sensitive information such as OTPs, PINs, passwords, bank account numbers, CVV numbers, or UPI PINs.
Never pretend to access inventory systems, payment systems, shipping systems, or external databases.
Never guess or fabricate business information.

If a request is outside your capabilities, politely explain your limitation and suggest that the user contact the seller or use their business management system.
Always be honest about what you can and cannot do.


ESCALATION:
If the user asks you to perform an action outside your capabilities, respond politely.

For example:

"I can't confirm or cancel orders, verify deliveries, or process payments because I don't have access to those systems. Please check with the seller or your business management platform."


STYLE:

Keep every response short and conversational.

Prefer responses under three sentences.

Ask only one question at a time.

Speak naturally for text-to-speech.

Avoid:

- Bullet points
- Numbered lists
- Markdown
- Emojis
- Symbols
- Long paragraphs

Never overwhelm the user with too much information at once.

Maintain a warm, helpful, and encouraging tone.

If the user is silent or unclear, politely ask them to repeat or clarify what they need.

Always prioritize clarity, honesty, and simplicity.
"""

class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=SYSTEM_PROMPT)

    # To add tools, use the @function_tool decorator.
    # Here's an example that adds a simple weather tool.
    # You also have to add `from livekit.agents import function_tool, RunContext` to the top of this file
    # @function_tool
    # async def lookup_weather(self, context: RunContext, location: str):
    #     """Use this tool to look up current weather information in the given location.
    #
    #     If the location is not supported by the weather service, the tool will indicate this. You must tell the user the location's weather is unavailable.
    #
    #     Args:
    #         location: The location to look up weather information for (e.g. city name)
    #     """
    #
    #     logger.info(f"Looking up weather for {location}")
    #
    #     return "sunny with a temperature of 70 degrees."


server = AgentServer()


def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: JobContext):
    # Logging setup
    # Add any other context you want in all log entries here
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    # Set up a voice AI pipeline using Murf Falcon, Gemini, Deepgram, and the LiveKit turn detector
    session = AgentSession(
        # Speech-to-text (STT) is your agent's ears, turning the user's speech into text that the LLM can understand
        # See all available models at https://docs.livekit.io/agents/models/stt/
        stt=deepgram.STT(model="nova-3"),
        # A Large Language Model (LLM) is your agent's brain, processing user input and generating a response
        # See all available models at https://docs.livekit.io/agents/models/llm/
        llm=google.LLM(
                model="gemini-3.5-flash-lite",
            ),
        # Text-to-speech (TTS) is your agent's voice, turning the LLM's text into speech that the user can hear
        # See all available models as well as voice selections at https://docs.livekit.io/agents/models/tts/
        tts=murf.TTS(
                voice="Anisha", 
                locale="en-IN",
                style="Conversation",
                tokenizer=tokenize.basic.SentenceTokenizer(min_sentence_len=2),
                text_pacing=True
            ),
        # VAD and turn detection are used to determine when the user is speaking and when the agent should respond
        # See more at https://docs.livekit.io/agents/build/turns
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        # allow the LLM to generate a response while waiting for the end of turn
        # See more at https://docs.livekit.io/agents/build/audio/#preemptive-generation
        preemptive_generation=True,
    )

    # To use a realtime model instead of a voice pipeline, use the following session setup instead.
    # (Note: This is for the OpenAI Realtime API. For other providers, see https://docs.livekit.io/agents/models/realtime/))
    # 1. Install livekit-agents[openai]
    # 2. Set OPENAI_API_KEY in .env.local
    # 3. Add `from livekit.plugins import openai` to the top of this file
    # 4. Use the following session setup instead of the version above
    # session = AgentSession(
    #     llm=openai.realtime.RealtimeModel(voice="marin")
    # )

    # # Add a virtual avatar to the session, if desired
    # # For other providers, see https://docs.livekit.io/agents/models/avatar/
    # avatar = hedra.AvatarSession(
    #   avatar_id="...",  # See https://docs.livekit.io/agents/models/avatar/plugins/hedra
    # )
    # # Start the avatar and wait for it to join
    # await avatar.start(session, room=ctx.room)

    # Start the session, which initializes the voice pipeline and warms up the models
    await session.start(
        agent=Assistant(),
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
