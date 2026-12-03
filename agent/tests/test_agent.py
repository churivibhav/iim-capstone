import shutil
from pathlib import Path

import pytest
from livekit.agents import AgentSession, inference

from agent import BankAgent, BankSessionData
from bank_db import BankDB
from ui_events import customer_snapshot, format_inr

SEED_DIR = Path(__file__).resolve().parents[2] / "data" / "seed"

# Demo persona from data/seed/accounts.csv
ACCOUNT = "50100012344821"
DOB = "1985-04-12"


@pytest.fixture
def db(tmp_path: Path) -> BankDB:
    for csv_file in SEED_DIR.glob("*.csv"):
        shutil.copy(csv_file, tmp_path / csv_file.name)
    return BankDB(tmp_path)


def test_verify(db: BankDB) -> None:
    assert db.verify("4821", DOB).account_number == ACCOUNT
    assert db.verify("4821", "1985-04-13") is None
    assert db.verify("0000", DOB) is None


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
