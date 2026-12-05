import asyncio
import json
import logging
import random
import time
from dataclasses import dataclass
from datetime import date

from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    RunContext,
    STTContextOptions,
    TurnHandlingOptions,
    UserInputTranscribedEvent,
    cli,
    function_tool,
    inference,
    llm,
    room_io,
)
from livekit.plugins import ai_coustics, sarvam

import prompts
from bank_db import BankDB, tenure_days
from ui_events import activity, format_inr, publish, publish_customer

logger = logging.getLogger("agent")

load_dotenv(".env.local")

BANK_NAME = "Sahyadri Bank"

# The 11 languages Sarvam's bulbul:v3 voice speaks, keyed by the base language Sarvam
# STT detects. The value is the BCP-47 code Sarvam TTS expects.
SUPPORTED_LANGUAGES = {
    "en": "en-IN",
    "hi": "hi-IN",
    "bn": "bn-IN",
    "gu": "gu-IN",
    "kn": "kn-IN",
    "ml": "ml-IN",
    "mr": "mr-IN",
    # Sarvam's code for Odia is "od"; "or" is the ISO 639-1 code
    "od": "od-IN",
    "or": "od-IN",
    "pa": "pa-IN",
    "ta": "ta-IN",
    "te": "te-IN",
}

MAX_VERIFICATION_ATTEMPTS = 3

NOT_VERIFIED = "The customer is not verified yet. Verify them before doing this."

VERIFICATION_FAILED = (
    "Verification failed too many times and the call will now end. In the customer's "
    "language, politely say you could not verify their identity, so you cannot proceed "
    "with their request. Suggest they visit their nearest branch with an ID proof, "
    "thank them for calling and say goodbye. Say nothing else."
)

# The simulated human colleague that calls are transferred to, and their Sarvam voice
HUMAN_AGENT_NAME = "Rohan"
HUMAN_AGENT_VOICE = "rohan"
HOLD_SECONDS = 2.0

# Spoken in Priya's voice before the transfer, in the caller's current language
HOLD_MESSAGES = {
    "en-IN": "Please stay on the line while I transfer your call to my senior colleague.",
    "hi-IN": "कृपया लाइन पर बने रहिए, मैं आपकी कॉल अपने वरिष्ठ सहकर्मी को ट्रांसफर कर रही हूँ।",
    "mr-IN": "कृपया लाइनवर थांबा, मी तुमचा कॉल माझ्या वरिष्ठ सहकाऱ्याकडे ट्रान्सफर करत आहे.",
    "gu-IN": "કૃપા કરીને લાઇન પર રહો, હું તમારો કૉલ મારા વરિષ્ઠ સહકર્મીને ટ્રાન્સફર કરું છું.",
    "bn-IN": "অনুগ্রহ করে লাইনে থাকুন, আমি আপনার কলটি আমার সিনিয়র সহকর্মীর কাছে ট্রান্সফার করছি।",
    "kn-IN": "ದಯವಿಟ್ಟು ಲೈನ್‌ನಲ್ಲಿರಿ, ನಾನು ನಿಮ್ಮ ಕರೆಯನ್ನು ನನ್ನ ಹಿರಿಯ ಸಹೋದ್ಯೋಗಿಗೆ ವರ್ಗಾಯಿಸುತ್ತಿದ್ದೇನೆ.",
    "ml-IN": "ദയവായി ലൈനിൽ തുടരുക, ഞാൻ നിങ്ങളുടെ കോൾ എന്റെ സീനിയർ സഹപ്രവർത്തകന് കൈമാറുകയാണ്.",
    "od-IN": "ଦୟାକରି ଲାଇନରେ ରୁହନ୍ତୁ, ମୁଁ ଆପଣଙ୍କ କଲ୍ ମୋର ବରିଷ୍ଠ ସହକର୍ମୀଙ୍କୁ ଟ୍ରାନ୍ସଫର କରୁଛି।",  # noqa: RUF001
    "pa-IN": "ਕਿਰਪਾ ਕਰਕੇ ਲਾਈਨ 'ਤੇ ਬਣੇ ਰਹੋ, ਮੈਂ ਤੁਹਾਡੀ ਕਾਲ ਆਪਣੇ ਸੀਨੀਅਰ ਸਾਥੀ ਨੂੰ ਟ੍ਰਾਂਸਫਰ ਕਰ ਰਹੀ ਹਾਂ।",
    "ta-IN": "தயவுசெய்து லைனில் இருங்கள், உங்கள் அழைப்பை என் மூத்த சக ஊழியரிடம் மாற்றுகிறேன்.",
    "te-IN": "దయచేసి లైన్‌లో ఉండండి, నేను మీ కాల్‌ను నా సీనియర్ సహోద్యోగికి బదిలీ చేస్తున్నాను.",
}


def caller_number_from(metadata: str | None) -> str:
    """The caller's ten digit number from the web app's dispatch metadata, or ""."""
    try:
        number = json.loads(metadata or "{}").get("caller_number", "")
    except (json.JSONDecodeError, AttributeError):
        return ""
    return "".join(ch for ch in str(number) if ch.isdigit())[-10:]


def masked_mobile(mobile: str) -> str:
    return f"••••••{mobile[-4:]}"


@dataclass
class BankSessionData:
    db: BankDB
    verified_account: str | None = None
    verification_attempts: int = 0
    # the number the call comes from ("" if unknown); a registered mobile skips the OTP
    caller_number: str = ""
    # an account that matched on DOB but still needs the OTP sent to its registered mobile
    pending_account: str | None = None
    otp: str | None = None
    otp_attempts: int = 0
    language: str = "en-IN"
    # once the caller has asked for their balance, the dashboard shows it too
    balance_shown: bool = False
    # the call's room, used to send live events to the web dashboard (None in tests)
    room: rtc.Room | None = None


async def fail_verification(context: RunContext[BankSessionData]) -> str:
    """Hang up once the agent has spoken its reply to this tool call."""
    context.disallow_interruptions()
    session = context.session
    context.speech_handle.add_done_callback(lambda _: session.shutdown())
    await publish(
        context.userdata.room, {"type": "call_ended", "reason": "verification_failed"}
    )
    return VERIFICATION_FAILED


class BankingTools(Agent):
    """The tools shared by Priya and the colleague she transfers calls to."""

    def __init__(
        self, instructions: str, chat_ctx: llm.ChatContext | None = None
    ) -> None:
        super().__init__(
            # A Large Language Model (LLM) is your agent's brain, processing user input and generating a response
            # See all available models at https://docs.livekit.io/agents/models/llm/
            llm=inference.LLM(model="openai/gpt-4.1-mini"),
            instructions=instructions,
            chat_ctx=chat_ctx,
        )

    async def _verified(self, data: BankSessionData, account) -> str:
        data.verified_account = account.account_number
        logger.info("verified account ending %s", account.account_number[-4:])
        await publish_customer(
            data.room,
            data.db,
            account.account_number,
            include_balance=data.balance_shown,
        )
        return f"Verified. The customer's first name is {account.customer_name.split()[0]}."

    @function_tool
    async def verify_customer(
        self,
        context: RunContext[BankSessionData],
        account_last4: str,
        date_of_birth: str,
    ) -> str:
        """Verify the caller's identity. Call this before any other tool.

        Args:
            account_last4: The last four digits of the customer's account number, as digits only (e.g. "4821").
            date_of_birth: The customer's date of birth in YYYY-MM-DD format (e.g. "1985-04-12").
        """
        data = context.userdata
        async with activity(
            data.room, "verify_customer", f"acct ••{account_last4[-4:]}"
        ) as act:
            if data.verification_attempts >= MAX_VERIFICATION_ATTEMPTS:
                act.status, act.summary = "error", "locked: too many failed attempts"
                return "Too many failed attempts. Apologise and tell the customer to visit their nearest branch with an ID proof."

            account = await asyncio.to_thread(
                data.db.verify, account_last4, date_of_birth
            )
            if account is None:
                data.verification_attempts += 1
                logger.info(
                    "verification failed (attempt %d)", data.verification_attempts
                )
                act.status = "error"
                act.summary = f"no match (attempt {data.verification_attempts}/{MAX_VERIFICATION_ATTEMPTS})"
            elif account.mobile == data.caller_number:
                act.summary = f"{account.customer_name} · acct ••{account.account_number[-4:]} · verified (registered mobile)"
            else:
                act.summary = f"{account.customer_name} · acct ••{account.account_number[-4:]} · unregistered caller, OTP needed"

        if account is None:
            if data.verification_attempts >= MAX_VERIFICATION_ATTEMPTS:
                return await fail_verification(context)
            return "No customer matches these details. Ask the customer to repeat them."
        if account.mobile == data.caller_number:
            return await self._verified(data, account)

        # Calling from another number: confirm with an OTP sent to the registered mobile
        data.pending_account = account.account_number
        data.otp = f"{random.randint(0, 9999):04d}"
        data.otp_attempts = 0
        async with activity(
            data.room, "send_otp", f"SMS to {masked_mobile(account.mobile)}"
        ):
            await publish(
                data.room,
                {
                    "type": "otp",
                    "status": "sent",
                    "to_masked": masked_mobile(account.mobile),
                    "code": data.otp,
                    "ts": time.time(),
                },
            )
        return (
            "The caller is not calling from the registered mobile. A four digit OTP was "
            f"sent to the registered mobile ending {account.mobile[-4:]}. Ask the "
            "customer to read it out."
        )

    @function_tool
    async def verify_otp(self, context: RunContext[BankSessionData], otp: str) -> str:
        """Check the OTP the customer read out. Only call this after verify_customer said an OTP was sent.

        Args:
            otp: The four digit OTP, as digits only (e.g. "0391").
        """
        data = context.userdata
        if data.pending_account is None or data.otp is None:
            return "No OTP has been sent. Verify the customer first."

        code = "".join(ch for ch in otp if ch.isdigit())
        async with activity(data.room, "verify_otp", "checking OTP") as act:
            matched = code == data.otp
            if matched:
                account = await asyncio.to_thread(
                    data.db.get_account, data.pending_account
                )
                data.pending_account = data.otp = None
                act.summary = f"OTP matched · {account.customer_name} verified"
            else:
                data.otp_attempts += 1
                act.status = "error"
                act.summary = f"wrong OTP (attempt {data.otp_attempts}/{MAX_VERIFICATION_ATTEMPTS})"

        if not matched:
            if data.otp_attempts >= MAX_VERIFICATION_ATTEMPTS:
                return await fail_verification(context)
            return "The OTP does not match. Ask the customer to read it out again."
        await publish(
            data.room, {"type": "otp", "status": "verified", "ts": time.time()}
        )
        return await self._verified(data, account)

    # -- general information: no verification needed ----------------------------

    @function_tool
    async def get_fd_rate(
        self,
        context: RunContext[BankSessionData],
        years: int = 0,
        months: int = 0,
        days: int = 0,
    ) -> str:
        """Get the fixed deposit interest rate for a tenure. Anyone can ask; no verification needed. Ask the customer for the tenure first if they haven't said it.

        Args:
            years: Whole years of the tenure, e.g. 1 for "one year and six months".
            months: Remaining months of the tenure, e.g. 6 for "one year and six months".
            days: Remaining days of the tenure.
        """
        data = context.userdata
        total = tenure_days(years, months, days)
        async with activity(data.room, "get_fd_rate", f"{total} days") as act:
            rate, rates = await asyncio.gather(
                asyncio.to_thread(data.db.fd_rate, total),
                asyncio.to_thread(data.db.fd_rates),
            )
            best = max(rates, key=lambda r: float(r.general_rate))
            if rate is None:
                act.status, act.summary = "error", f"{total} days is out of range"
                return "Fixed deposits are available for 7 days to 10 years. Ask the customer for a tenure in that range."
            act.summary = (
                f"{rate.tenure}: {rate.general_rate}% (senior {rate.senior_rate}%)"
            )
        return (
            f"For {rate.tenure}, the rate is {rate.general_rate}% a year, or "
            f"{rate.senior_rate}% for senior citizens aged 60 and above. The highest "
            f"rate is {best.general_rate}% for {best.tenure}. Rates are for deposits "
            "below 3 crore rupees and may change."
        )

    @function_tool
    async def get_account_opening_documents(
        self, context: RunContext[BankSessionData]
    ) -> str:
        """Get the documents needed to open a savings account. Anyone can ask; no verification needed."""
        data = context.userdata
        async with activity(
            data.room, "get_account_opening_documents", "savings account KYC"
        ) as act:
            docs = await asyncio.to_thread(data.db.account_documents)
            act.summary = f"{len(docs)} items"
        by_category: dict[str, list[str]] = {}
        for d in docs:
            by_category.setdefault(d.category, []).append(d.document)
        return (
            f"Identity proof, any one of: {'; '.join(by_category['identity'])}. "
            f"Address proof, any one of: {'; '.join(by_category['address'])}. "
            f"Also needed: {'; '.join(by_category['other'])}. "
            f"Notes: {' '.join(by_category['note'])}"
        )

    # -- verified customers only -------------------------------------------------

    @function_tool
    async def list_credit_cards(self, context: RunContext[BankSessionData]) -> str:
        """List the credit cards on the verified customer's account, with their status."""
        data = context.userdata
        if data.verified_account is None:
            return NOT_VERIFIED

        async with activity(data.room, "list_credit_cards", "fetching cards") as act:
            cards = await asyncio.to_thread(data.db.get_cards, data.verified_account)
            cards = [c for c in cards if c.status != "replacement_issued"]
            act.summary = (
                ", ".join(f"{c.card_network} {c.card_last4}: {c.status}" for c in cards)
                or "no cards"
            )
        if not cards:
            return "The customer has no credit cards."
        return "; ".join(
            f"{c.card_network} {c.card_variant} ending {c.card_last4}, status {c.status}"
            for c in cards
        )

    @function_tool
    async def block_credit_card(
        self,
        context: RunContext[BankSessionData],
        card_last4: str,
        reason: str,
    ) -> str:
        """Permanently block a credit card. Only call this after the customer has explicitly confirmed which card to block.

        Args:
            card_last4: The last four digits of the card to block.
            reason: Why the card is being blocked, e.g. "lost", "stolen", "fraud", "customer request".
        """
        data = context.userdata
        if data.verified_account is None:
            return NOT_VERIFIED

        async with activity(
            data.room, "block_credit_card", f"card {card_last4} ({reason})"
        ) as act:
            card = await asyncio.to_thread(
                data.db.find_card, data.verified_account, card_last4
            )
            if card is None:
                act.status, act.summary = "error", f"no card {card_last4}"
                return f"No card ending {card_last4} on this account."
            if card.status == "blocked":
                act.summary = f"card {card_last4} already BLOCKED"
                return f"The card ending {card_last4} is already blocked."

            await asyncio.to_thread(data.db.block_card, card.card_id, reason)
            logger.info("blocked card %s (%s)", card.card_id, reason)
            act.summary = f"card {card_last4} → BLOCKED ({reason})"
        await publish_customer(
            data.room,
            data.db,
            data.verified_account,
            include_balance=data.balance_shown,
        )
        return f"The {card.card_network} {card.card_variant} card ending {card_last4} is now blocked."

    @function_tool
    async def get_mailing_address(self, context: RunContext[BankSessionData]) -> str:
        """Get the verified customer's mailing address on file."""
        data = context.userdata
        if data.verified_account is None:
            return NOT_VERIFIED

        async with activity(
            data.room, "get_mailing_address", "fetching address"
        ) as act:
            account = await asyncio.to_thread(
                data.db.get_account, data.verified_account
            )
            act.summary = account.mailing_address
        return account.mailing_address

    @function_tool
    async def get_account_balance(self, context: RunContext[BankSessionData]) -> str:
        """Get the available balance of the verified customer's bank account."""
        data = context.userdata
        if data.verified_account is None:
            return NOT_VERIFIED

        async with activity(
            data.room, "get_account_balance", "fetching balance"
        ) as act:
            account = await asyncio.to_thread(
                data.db.get_account, data.verified_account
            )
            act.summary = f"{account.account_type} ••{account.account_number[-4:]}: {format_inr(account.balance)}"
        data.balance_shown = True
        await publish_customer(
            data.room, data.db, data.verified_account, include_balance=True
        )
        return (
            f"Available balance in the {account.account_type} account is "
            f"{account.balance} rupees as of {date.today().isoformat()}."
        )

    @function_tool
    async def update_mailing_address(
        self,
        context: RunContext[BankSessionData],
        address_line1: str,
        address_line2: str,
        city: str,
        state: str,
        pincode: str,
    ) -> str:
        """Update the customer's mailing address. Only call this after reading the full new address back to the customer and getting a yes. Write all fields in English (Latin script).

        Args:
            address_line1: House or flat number and building name.
            address_line2: Street, road and area or locality.
            city: City.
            state: Indian state.
            pincode: Six digit postal pincode.
        """
        data = context.userdata
        if data.verified_account is None:
            return NOT_VERIFIED

        async with activity(
            data.room, "update_mailing_address", f"{city} {pincode}"
        ) as act:
            pincode = "".join(ch for ch in pincode if ch.isdigit())
            if len(pincode) != 6:
                act.status, act.summary = "error", f"invalid pincode {pincode!r}"
                return (
                    "The pincode must have six digits. Ask the customer for it again."
                )

            account = await asyncio.to_thread(
                data.db.update_address,
                data.verified_account,
                address_line1,
                address_line2,
                city,
                state,
                pincode,
            )
            logger.info(
                "updated address for account ending %s", account.account_number[-4:]
            )
            act.summary = f"→ {account.mailing_address}"
        await publish_customer(
            data.room,
            data.db,
            data.verified_account,
            include_balance=data.balance_shown,
        )
        return f"Address updated to: {account.mailing_address}"

    @function_tool
    async def issue_replacement_card(
        self, context: RunContext[BankSessionData], card_last4: str
    ) -> str:
        """Issue a replacement for a blocked credit card, delivered to the current mailing address. Confirm the mailing address with the customer first.

        Args:
            card_last4: The last four digits of the blocked card being replaced.
        """
        data = context.userdata
        if data.verified_account is None:
            return NOT_VERIFIED

        async with activity(
            data.room, "issue_replacement_card", f"replacing card {card_last4}"
        ) as act:
            card = await asyncio.to_thread(
                data.db.find_card, data.verified_account, card_last4
            )
            if card is None:
                act.status, act.summary = "error", f"no card {card_last4}"
                return f"No card ending {card_last4} on this account."
            if card.status != "blocked":
                act.status, act.summary = "error", f"card {card_last4} is not blocked"
                return "Only a blocked card can be replaced. Block the card first, with the customer's confirmation."

            account = await asyncio.to_thread(
                data.db.get_account, data.verified_account
            )
            new_card = await asyncio.to_thread(
                data.db.issue_replacement, card.card_id, account.mailing_address
            )
            logger.info("issued replacement %s for %s", new_card.card_id, card.card_id)
            act.summary = f"card {card_last4} → new card {new_card.card_last4}, ship to {account.city}"
        await publish_customer(
            data.room,
            data.db,
            data.verified_account,
            include_balance=data.balance_shown,
        )
        return (
            f"Replacement {new_card.card_network} {new_card.card_variant} card ending "
            f"{new_card.card_last4} issued, to be delivered to {account.mailing_address} "
            "in five to seven working days."
        )

    @function_tool
    async def get_recent_transactions(
        self,
        context: RunContext[BankSessionData],
        card_last4: str | None = None,
        limit: int = 5,
    ) -> str:
        """Get the most recent transactions on the account, or on one credit card.

        Args:
            card_last4: Last four digits of a credit card to filter by, or null for all account transactions.
            limit: How many transactions to return, at most 10.
        """
        data = context.userdata
        if data.verified_account is None:
            return NOT_VERIFIED

        async with activity(
            data.room,
            "get_recent_transactions",
            f"card {card_last4}" if card_last4 else "account",
        ) as act:
            card_id = None
            if card_last4:
                card = await asyncio.to_thread(
                    data.db.find_card, data.verified_account, card_last4
                )
                if card is None:
                    act.status, act.summary = "error", f"no card {card_last4}"
                    return f"No card ending {card_last4} on this account."
                card_id = card.card_id

            txns = await asyncio.to_thread(
                data.db.recent_transactions,
                data.verified_account,
                card_id,
                min(limit, 10),
            )
            act.summary = f"{len(txns)} transactions" + (
                f" on card {card_last4}" if card_last4 else ""
            )
        if not txns:
            return "No transactions found."
        return "; ".join(
            f"{t.date}: {t.description}, {t.type} of rupees {t.amount}" for t in txns
        )


class BankAgent(BankingTools):
    """Priya, who answers every call."""

    def __init__(self) -> None:
        super().__init__(prompts.instructions(bank_name=BANK_NAME))

    @function_tool
    async def transfer_to_human(
        self, context: RunContext[BankSessionData], reason: str
    ):
        """Transfer the call to a senior colleague, for banking requests none of your other tools cover or when the customer asks for a person. Never use it for requests outside banking.

        Args:
            reason: A short summary of what the customer needs, in English.
        """
        data = context.userdata
        async with activity(data.room, "transfer_to_human", reason) as act:
            act.summary = f"→ {HUMAN_AGENT_NAME}: {reason}"
            await publish(
                data.room,
                {
                    "type": "handoff",
                    "status": "transferring",
                    "agent_name": HUMAN_AGENT_NAME,
                    "reason": reason,
                },
            )
        logger.info("transferring call to %s: %s", HUMAN_AGENT_NAME, reason)
        return HumanAgent(chat_ctx=self.chat_ctx), "Transferring the call."


class HumanAgent(BankingTools):
    """Simulates the human colleague a call is handed over to, with another voice."""

    def __init__(self, chat_ctx: llm.ChatContext | None = None) -> None:
        super().__init__(
            prompts.instructions("human_persona", bank_name=BANK_NAME),
            chat_ctx=chat_ctx,
        )

    async def on_enter(self) -> None:
        data = self.session.userdata
        # Priya puts the caller on hold, then the colleague's voice picks up
        await self.session.say(
            HOLD_MESSAGES.get(data.language, HOLD_MESSAGES["en-IN"]),
            allow_interruptions=False,
        )
        await asyncio.sleep(HOLD_SECONDS)
        if self.session.tts is not None:
            self.session.tts.update_options(speaker=HUMAN_AGENT_VOICE)
        await publish(
            data.room,
            {"type": "handoff", "status": "connected", "agent_name": HUMAN_AGENT_NAME},
        )
        self.session.generate_reply(
            instructions=(
                f"You have just picked up the transferred call. Greet the customer, by "
                f"first name if they are verified, introduce yourself as {HUMAN_AGENT_NAME}, "
                "a senior customer service officer, say you have the details of their "
                "request from Priya, and continue helping with it."
            )
        )

    @function_tool
    async def raise_service_request(
        self, context: RunContext[BankSessionData], category: str, description: str
    ) -> str:
        """Raise a service request for a banking need that no other tool covers.

        Args:
            category: The kind of request, e.g. "loan", "cheque book", "fixed deposit", "dispute", "complaint", "UPI".
            description: A short summary of what the customer needs, in English.
        """
        data = context.userdata
        if data.verified_account is None:
            return NOT_VERIFIED

        reference = f"SR{random.randint(100000, 999999)}"
        async with activity(data.room, "raise_service_request", category) as act:
            act.summary = f"{reference} · {category}: {description}"
        logger.info("raised service request %s (%s)", reference, category)
        return (
            f"Service request {reference} raised. The {category} team will call the "
            "customer back within two working days."
        )


server = AgentServer()


@server.rtc_session(agent_name="agent")
async def my_agent(ctx: JobContext):
    # Logging setup
    # Add any other context you want in all log entries here
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    # Sarvam handles speech in Indian languages: saaras STT detects the spoken
    # language on each turn, and bulbul TTS speaks the reply in that language.
    tts = sarvam.TTS(model="bulbul:v3", target_language_code="en-IN", speaker="priya")

    session = AgentSession[BankSessionData](
        userdata=BankSessionData(
            db=BankDB(),
            room=ctx.room,
            caller_number=caller_number_from(ctx.job.metadata),
        ),
        # language="unknown" turns on Sarvam's automatic language detection
        stt=sarvam.STT(model="saaras:v4", language="unknown"),
        # Keyterms bias the STT toward distinctive words it would otherwise misspell.
        # See more at https://docs.livekit.io/agents/models/stt/keyterms/
        stt_context_options=STTContextOptions(
            keyterms=[
                BANK_NAME,
                "credit card",
                "RuPay",
                "Visa",
                "Mastercard",
                "fixed deposit",
                "Form 60",
            ],
            keyterm_detection={"enabled": True},
        ),
        tts=tts,
        turn_handling=TurnHandlingOptions(
            # The LiveKit turn detector determines when the user is done speaking and the agent should respond.
            # See more at https://docs.livekit.io/agents/build/turns
            turn_detection=inference.TurnDetector(),
            # allow the LLM to generate a response while waiting for the end of turn
            # See more at https://docs.livekit.io/agents/build/audio/#preemptive-generation
            preemptive_generation={"enabled": True},
        ),
    )

    # keep references so fire-and-forget publishes aren't garbage collected
    background_tasks: set[asyncio.Task] = set()

    @session.on("user_input_transcribed")
    def _on_transcribed(ev: UserInputTranscribedEvent) -> None:
        # Switch the TTS voice to whichever supported language the caller just spoke
        if not ev.is_final or ev.language is None:
            return
        language = SUPPORTED_LANGUAGES.get(ev.language.language)
        if language and language != session.userdata.language:
            logger.info("caller switched language to %s", language)
            session.userdata.language = language
            tts.update_options(target_language_code=language)
            task = asyncio.create_task(
                publish(ctx.room, {"type": "language", "code": language})
            )
            background_tasks.add(task)
            task.add_done_callback(background_tasks.discard)

    async def _delete_room() -> None:
        await ctx.delete_room()

    @session.on("close")
    def _on_close(_) -> None:
        # The session also closes when the agent hangs up, e.g. after failed
        # verification: disconnect the caller and end the job too
        ctx.add_shutdown_callback(_delete_room)
        ctx.shutdown(reason="session closed")

    # Start the session, which initializes the voice pipeline and warms up the models
    await session.start(
        agent=BankAgent(),
        room=ctx.room,
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=ai_coustics.audio_enhancement(
                    model=ai_coustics.EnhancerModel.QUAIL_VF_S
                ),
            ),
        ),
    )

    # Join the room and connect to the user
    await ctx.connect()

    caller = session.userdata.caller_number
    async with activity(
        ctx.room,
        "incoming_call",
        f"from {masked_mobile(caller)}" if caller else "from an unknown number",
    ):
        pass

    # Speak first: a fixed greeting is faster and more predictable than a generated one
    await session.say(prompts.load("greeting", bank_name=BANK_NAME))


if __name__ == "__main__":
    cli.run_app(server)
