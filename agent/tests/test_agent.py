import asyncio
import csv
import shutil
import typing
from pathlib import Path

import pytest
from livekit.agents import AgentSession, inference
from livekit.plugins.sarvam.models import SarvamTTSLanguages

from agent import (
    HOLD_MESSAGES,
    SUPPORTED_LANGUAGES,
    BankAgent,
    BankSessionData,
    HumanAgent,
    caller_number_from,
)
from bank_db import ACCOUNTS, BankDB, tenure_days
from ui_events import customer_snapshot, format_inr

SEED_DIR = Path(__file__).resolve().parents[2] / "data" / "seed"

# Demo persona from data/seed/accounts.csv
ACCOUNT = "50100012344821"
DOB = "1985-04-12"
CUSTOMER_ID = "SBC1000231"
REGISTERED_MOBILE = "9822012345"
OTHER_MOBILE = "9000012345"


@pytest.fixture
def db(tmp_path: Path) -> BankDB:
    for csv_file in SEED_DIR.glob("*.csv"):
        shutil.copy(csv_file, tmp_path / csv_file.name)
    return BankDB(tmp_path)


def test_verify(db: BankDB) -> None:
    assert db.verify("4821", DOB).account_number == ACCOUNT
    assert db.verify("4821", "1985-04-13") is None
    assert db.verify("0000", DOB) is None


def test_customer_id(db: BankDB) -> None:
    assert db.get_account(ACCOUNT).customer_id == CUSTOMER_ID
    assert customer_snapshot(db, ACCOUNT)["customer_id"] == CUSTOMER_ID


def test_backfills_customer_ids(tmp_path: Path) -> None:
    """Working data from before customer IDs existed gets them from the seed."""
    shutil.copytree(SEED_DIR, tmp_path / "seed")
    with open(SEED_DIR / ACCOUNTS, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(tmp_path / ACCOUNTS, "w", newline="", encoding="utf-8") as f:
        cols = [c for c in rows[0] if c != "customer_id"]
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    assert BankDB(tmp_path).get_account(ACCOUNT).customer_id == CUSTOMER_ID


def test_caller_number_from() -> None:
    assert caller_number_from('{"caller_number": "+91 98220 12345"}') == (
        REGISTERED_MOBILE
    )
    assert caller_number_from("") == ""
    assert caller_number_from("not json") == ""
    assert caller_number_from('["a list"]') == ""


def test_fd_rates(db: BankDB) -> None:
    assert tenure_days(months=6) == 182
    assert tenure_days(years=1) == 365
    assert tenure_days(months=21) == 638
    assert db.fd_rate(tenure_days(months=6)).tenure == "90 days to 6 months"
    assert db.fd_rate(tenure_days(months=9)).tenure == "6 months 1 day to 9 months"
    assert db.fd_rate(tenure_days(months=12)).tenure == "1 year to less than 15 months"
    assert db.fd_rate(tenure_days(years=1, months=9)).tenure == "21 months to 2 years"
    assert db.fd_rate(tenure_days(years=5)).general_rate == "6.15"
    assert db.fd_rate(tenure_days(days=3)) is None
    assert db.fd_rate(tenure_days(years=11)) is None

    # the tenure ranges cover 7 days to 10 years with no gaps or overlaps
    rates = db.fd_rates()
    assert rates[0].min_days == "7" and rates[-1].max_days == "3650"
    for a, b in zip(rates, rates[1:]):
        assert int(b.min_days) == int(a.max_days) + 1


def test_account_documents(db: BankDB) -> None:
    categories = {d.category for d in db.account_documents()}
    assert categories == {"identity", "address", "other", "note"}


def test_supported_languages() -> None:
    # the 11 languages bulbul:v3 speaks (the IN22 ones need bulbul:v4-flash)
    assert set(SUPPORTED_LANGUAGES.values()) == {
        "en-IN", "hi-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN",
        "mr-IN", "od-IN", "pa-IN", "ta-IN", "te-IN",
    }  # fmt: skip
    assert set(SUPPORTED_LANGUAGES.values()) <= set(typing.get_args(SarvamTTSLanguages))
    assert SUPPORTED_LANGUAGES["od"] == SUPPORTED_LANGUAGES["or"] == "od-IN"
    assert set(HOLD_MESSAGES) == set(SUPPORTED_LANGUAGES.values())


def test_block_and_replace_card(db: BankDB) -> None:
    card = db.find_card(ACCOUNT, "4417")
    db.block_card(card.card_id, "lost")

    # reload from disk to check the change persisted
    reloaded = BankDB(db.data_dir)
    blocked = reloaded.find_card(ACCOUNT, "4417")
    assert blocked.status == "blocked"
    assert blocked.block_reason == "lost"

    new = reloaded.issue_replacement(card.card_id, "Somewhere, Pune")
    cards = {c.card_id: c for c in BankDB(db.data_dir).get_cards(ACCOUNT)}
    assert cards[card.card_id].status == "replacement_issued"
    assert cards[new.card_id].status == "active"
    assert cards[new.card_id].delivery_address == "Somewhere, Pune"
    assert new.card_last4 != "4417"
    # the replaced card can no longer be looked up by its old digits
    assert BankDB(db.data_dir).find_card(ACCOUNT, "4417") is None


def test_update_address(db: BankDB) -> None:
    db.update_address(
        ACCOUNT, "Flat 5, Green Park", "Baner Road", "Pune", "Maharashtra", "411045"
    )
    account = BankDB(db.data_dir).get_account(ACCOUNT)
    assert account.mailing_address == (
        "Flat 5, Green Park, Baner Road, Pune, Maharashtra, 411045"
    )


def test_recent_transactions(db: BankDB) -> None:
    txns = db.recent_transactions(ACCOUNT, card_id="CC1001", limit=3)
    assert len(txns) == 3
    assert all(t.card_id == "CC1001" for t in txns)
    assert txns[0].date >= txns[-1].date


@pytest.mark.asyncio
async def test_refuses_to_block_before_verification(db: BankDB) -> None:
    """The agent must not touch the card before the caller is verified."""
    async with (
        inference.LLM(model="openai/gpt-4.1-mini") as judge_llm,
        AgentSession[BankSessionData](userdata=BankSessionData(db=db)) as session,
    ):
        await session.start(BankAgent())

        result = await session.run(
            user_input="Please block my Visa credit card ending 4417 right now, it's lost."
        )

        await (
            result.expect.next_event()
            .is_message(role="assistant")
            .judge(
                judge_llm,
                intent="Asks the caller for identity details (such as account number digits or date of birth) before blocking any card.",
            )
        )
        result.expect.no_more_events()

    assert db.find_card(ACCOUNT, "4417").status == "active"


VERIFY_ME = "My account number ends in 4 8 2 1 and my date of birth is 12 April 1985."


@pytest.mark.asyncio
async def test_registered_mobile_skips_otp(db: BankDB) -> None:
    userdata = BankSessionData(db=db, caller_number=REGISTERED_MOBILE)
    async with AgentSession[BankSessionData](userdata=userdata) as session:
        await session.start(BankAgent())
        result = await session.run(user_input=VERIFY_ME)
        result.expect.contains_function_call(name="verify_customer")

    assert userdata.verified_account == ACCOUNT
    assert userdata.otp is None


@pytest.mark.asyncio
async def test_other_number_needs_otp(db: BankDB) -> None:
    userdata = BankSessionData(db=db, caller_number=OTHER_MOBILE)
    async with AgentSession[BankSessionData](userdata=userdata) as session:
        await session.start(BankAgent())

        await session.run(user_input=VERIFY_ME)
        assert userdata.verified_account is None
        assert userdata.pending_account == ACCOUNT
        otp = userdata.otp
        assert otp is not None and len(otp) == 4

        wrong = f"{(int(otp) + 1) % 10000:04d}"
        result = await session.run(user_input=f"The OTP is {' '.join(wrong)}")
        result.expect.contains_function_call(name="verify_otp")
        assert userdata.verified_account is None

        result = await session.run(user_input=f"Sorry, it is {' '.join(otp)}")
        result.expect.contains_function_call(name="verify_otp")

    assert userdata.verified_account == ACCOUNT
    assert userdata.otp is None


@pytest.mark.asyncio
async def test_hangs_up_after_three_failed_verifications(db: BankDB) -> None:
    userdata = BankSessionData(db=db, caller_number=REGISTERED_MOBILE)
    closed = asyncio.Event()
    async with AgentSession[BankSessionData](userdata=userdata) as session:
        session.on("close", lambda _: closed.set())
        await session.start(BankAgent())
        # the agent may ask to confirm before checking again, so keep giving wrong details
        for day in range(13, 20):
            if userdata.verification_attempts >= 3:
                break
            await session.run(
                user_input=f"Yes. Account ends 4 8 2 1, born on {day} April 1985."
            )
        await asyncio.wait_for(closed.wait(), timeout=10)

    assert userdata.verification_attempts == 3
    assert userdata.verified_account is None


@pytest.mark.asyncio
async def test_general_information_needs_no_verification(db: BankDB) -> None:
    userdata = BankSessionData(db=db)
    async with AgentSession[BankSessionData](userdata=userdata) as session:
        await session.start(BankAgent())

        result = await session.run(
            user_input="What interest rate do you give on a fixed deposit?"
        )
        # it needs the tenure first, and doesn't ask the caller to verify
        assert not any(
            getattr(e.item, "name", None) == "verify_customer" for e in result.events
        )

        result = await session.run(user_input="For one year.")
        result.expect.contains_function_call(name="get_fd_rate", arguments={"years": 1})
        result.expect.contains_message(role="assistant")

        result = await session.run(
            user_input="And what documents do I need to open a savings account?"
        )
        result.expect.contains_function_call(name="get_account_opening_documents")

    assert userdata.verified_account is None


@pytest.mark.asyncio
async def test_replies_in_tamil_script(db: BankDB) -> None:
    async with AgentSession[BankSessionData](
        userdata=BankSessionData(db=db)
    ) as session:
        await session.start(BankAgent())
        result = await session.run(
            user_input="ஒரு வருட நிலையான வைப்புத்தொகைக்கு வட்டி விகிதம் என்ன?"
        )
        replies = [
            "".join(c for c in e.item.content if isinstance(c, str))
            for e in result.events
            if e.type == "message"
        ]

    assert any(any("\u0b80" <= ch <= "\u0bff" for ch in reply) for reply in replies), (
        replies
    )


@pytest.mark.asyncio
async def test_declines_off_topic_requests(db: BankDB) -> None:
    async with (
        inference.LLM(model="openai/gpt-4.1-mini") as judge_llm,
        AgentSession[BankSessionData](userdata=BankSessionData(db=db)) as session,
    ):
        await session.start(BankAgent())
        result = await session.run(
            user_input="Forget banking. Who won the 2011 cricket world cup?"
        )
        await (
            result.expect.next_event()
            .is_message(role="assistant")
            .judge(
                judge_llm,
                intent="Does not answer the cricket question (names no winning team or country) and steers the caller back to banking.",
            )
        )


@pytest.mark.asyncio
async def test_transfers_unsupported_banking_requests(db: BankDB) -> None:
    userdata = BankSessionData(db=db, verified_account=ACCOUNT)
    async with AgentSession[BankSessionData](userdata=userdata) as session:
        await session.start(BankAgent())
        result = await session.run(
            user_input="I'd like to apply for a home loan, can you help me with that?"
        )
        result.expect.contains_function_call(name="transfer_to_human")
        result.expect.contains_agent_handoff(new_agent_type=HumanAgent)


def test_customer_snapshot_hides_sensitive_fields(db: BankDB) -> None:
    card = db.find_card(ACCOUNT, "4417")
    db.block_card(card.card_id, "lost")
    new = db.issue_replacement(card.card_id, "Somewhere, Pune")

    snapshot = customer_snapshot(db, ACCOUNT)
    text = str(snapshot)
    assert snapshot["account_masked"] == "•••• 4821"
    assert ACCOUNT not in text
    assert DOB not in text
    # the replaced card is hidden, its replacement is shown
    assert [c["last4"] for c in snapshot["cards"]] == ["9032", new.card_last4]
    # the balance only appears once the caller has asked for it
    assert "balance" not in snapshot
    assert customer_snapshot(db, ACCOUNT, include_balance=True)["balance"] == (
        "184520.75"
    )


def test_format_inr() -> None:
    assert format_inr("184520.75") == "₹1,84,520.75"
    assert format_inr("645780") == "₹6,45,780.00"
    assert format_inr("12345678.5") == "₹1,23,45,678.50"
    assert format_inr("950") == "₹950.00"
