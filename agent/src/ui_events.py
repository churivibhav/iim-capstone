"""Live events for the web dashboard, sent to the browser over a LiveKit text stream.

The frontend listens on the ``bank.events`` topic and renders the customer record
and an activity log of the agent's tool calls. Everything here is best effort: with
no room (e.g. in tests) or on a send failure, events are dropped and the call goes on.
"""

import asyncio
import json
import logging
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from livekit import rtc

from bank_db import BankDB

logger = logging.getLogger("agent")

TOPIC = "bank.events"


async def publish(room: rtc.Room | None, payload: dict) -> None:
    if room is None:
        return
    try:
        await room.local_participant.send_text(json.dumps(payload), topic=TOPIC)
    except Exception:
        logger.warning("failed to publish %s event", payload.get("type"), exc_info=True)


@dataclass
class Activity:
    summary: str
    status: str = "ok"


@asynccontextmanager
async def activity(
    room: rtc.Room | None, tool: str, summary: str
) -> AsyncIterator[Activity]:
    """Report a tool call as `started`, then `ok` or `error` with its duration.

    The tool can replace the summary or mark the outcome as an error through the
    yielded Activity, e.g. ``act.summary = "card 4417 → BLOCKED"``.
    """
    event_id = uuid.uuid4().hex[:8]
    act = Activity(summary)
    await publish(
        room,
        {
            "type": "activity",
            "id": event_id,
            "tool": tool,
            "status": "started",
            "summary": summary,
            "ts": time.time(),
        },
    )
    start = time.perf_counter()
    try:
        yield act
    except Exception as e:
        act.status, act.summary = "error", str(e) or type(e).__name__
        raise
    finally:
        await publish(
            room,
            {
                "type": "activity",
                "id": event_id,
                "tool": tool,
                "status": act.status,
                "summary": act.summary,
                "duration_ms": round((time.perf_counter() - start) * 1000),
                "ts": time.time(),
            },
        )


def format_inr(amount: str) -> str:
    """Format a rupee amount with Indian digit grouping, e.g. 184520.75 -> ₹1,84,520.75."""
    rupees, _, paise = f"{float(amount):.2f}".partition(".")
    head, tail = rupees[:-3], rupees[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + ",".join([*groups, tail]) + "." + paise


def customer_snapshot(
    db: BankDB, account_number: str, include_balance: bool = False
) -> dict:
    """The customer record as shown on the dashboard, without DOB or full numbers.

    The balance is only included once the agent has told the caller about it.
    """
    account = db.get_account(account_number)
    snapshot = {
        "type": "customer",
        "verified": True,
        "name": account.customer_name,
        "customer_id": account.customer_id,
        "account_masked": f"•••• {account.account_number[-4:]}",
        "account_type": account.account_type,
        "branch": account.branch,
        "mobile_masked": f"••••••{account.mobile[-4:]}",
        "address": account.mailing_address,
        "language_pref": account.preferred_language,
        "cards": [
            {
                "last4": c.card_last4,
                "network": c.card_network,
                "variant": c.card_variant,
                "status": c.status,
                "issued_on": c.issued_on,
            }
            for c in db.get_cards(account_number)
            if c.status != "replacement_issued"
        ],
    }
    if include_balance:
        snapshot["balance"] = account.balance
    return snapshot


async def publish_customer(
    room: rtc.Room | None,
    db: BankDB,
    account_number: str,
    include_balance: bool = False,
) -> None:
    if room is None:
        return
    snapshot = await asyncio.to_thread(
        customer_snapshot, db, account_number, include_balance
    )
    await publish(room, snapshot)
