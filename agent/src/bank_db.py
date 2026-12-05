"""CSV-backed dummy banking database used by the voice agent demo.

The working CSVs live in ``data/`` at the repo root (override with BANK_DATA_DIR).
If a working CSV is missing it is created from ``data/seed/``.
"""

import csv
import os
import random
import shutil
import tempfile
import threading
from dataclasses import asdict, dataclass, fields
from datetime import date
from pathlib import Path

ACCOUNTS = "accounts.csv"
CARDS = "credit_cards.csv"
TRANSACTIONS = "transactions.csv"
# reference data, the same for every customer
FD_RATES = "fd_rates.csv"
DOCUMENTS = "account_documents.csv"


@dataclass
class Account:
    account_number: str
    customer_id: str
    customer_name: str
    date_of_birth: str
    mobile: str
    email: str
    address_line1: str
    address_line2: str
    city: str
    state: str
    pincode: str
    preferred_language: str
    branch: str
    account_type: str
    balance: str

    @property
    def mailing_address(self) -> str:
        parts = [
            self.address_line1,
            self.address_line2,
            self.city,
            self.state,
            self.pincode,
        ]
        return ", ".join(p for p in parts if p)


@dataclass
class CreditCard:
    card_id: str
    account_number: str
    card_last4: str
    card_network: str
    card_variant: str
    status: str
    expiry: str
    credit_limit: str
    issued_on: str
    blocked_on: str
    block_reason: str
    delivery_address: str


@dataclass
class Transaction:
    txn_id: str
    account_number: str
    card_id: str
    date: str
    description: str
    merchant: str
    amount: str
    type: str
    channel: str


@dataclass
class FdRate:
    min_days: str
    max_days: str
    tenure: str
    general_rate: str
    senior_rate: str


@dataclass
class Document:
    category: str
    document: str


def tenure_days(years: int = 0, months: int = 0, days: int = 0) -> int:
    """A deposit tenure in days, matching the day ranges in fd_rates.csv.

    A month counts as 1/12 of a 365 day year, rounded down: 6 months is 182 days.
    """
    return years * 365 + months * 365 // 12 + days


def default_data_dir() -> Path:
    env = os.environ.get("BANK_DATA_DIR")
    return Path(env) if env else Path(__file__).resolve().parents[2] / "data"


class BankDB:
    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or default_data_dir()
        self._lock = threading.Lock()
        for name in (ACCOUNTS, CARDS, TRANSACTIONS, FD_RATES, DOCUMENTS):
            path = self.data_dir / name
            seed = self.data_dir / "seed" / name
            if not path.exists() and seed.exists():
                shutil.copy(seed, path)
        self._backfill_customer_ids()

    # -- low level -----------------------------------------------------------

    def _read(self, name: str, cls: type) -> list:
        with open(self.data_dir / name, newline="", encoding="utf-8") as f:
            return [cls(**row) for row in csv.DictReader(f)]

    def _write(self, name: str, cls: type, rows: list) -> None:
        # write to a temp file and swap it in, so a crash never leaves a half-written CSV
        cols = [f.name for f in fields(cls)]
        fd, tmp = tempfile.mkstemp(dir=self.data_dir, suffix=".tmp")
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=cols)
            writer.writeheader()
            writer.writerows(asdict(r) for r in rows)
        os.replace(tmp, self.data_dir / name)

    def _backfill_customer_ids(self) -> None:
        # working data from before customer IDs existed: copy them in from the seed
        path, seed = self.data_dir / ACCOUNTS, self.data_dir / "seed" / ACCOUNTS
        if not path.exists() or not seed.exists():
            return
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        if not rows or "customer_id" in rows[0]:
            return
        with open(seed, newline="", encoding="utf-8") as f:
            ids = {r["account_number"]: r["customer_id"] for r in csv.DictReader(f)}
        for row in rows:
            row["customer_id"] = ids.get(row["account_number"], "")
        self._write(ACCOUNTS, Account, [Account(**row) for row in rows])

    # -- accounts ------------------------------------------------------------

    def get_account(self, account_number: str) -> Account | None:
        return next(
            (
                a
                for a in self._read(ACCOUNTS, Account)
                if a.account_number == account_number
            ),
            None,
        )

    def verify(self, account_last4: str, date_of_birth: str) -> Account | None:
        """Match the last four digits of the account number and DOB (YYYY-MM-DD)."""
        last4 = "".join(ch for ch in account_last4 if ch.isdigit())[-4:]
        for a in self._read(ACCOUNTS, Account):
            if a.account_number.endswith(last4) and a.date_of_birth == date_of_birth:
                return a
        return None

    def update_address(
        self,
        account_number: str,
        address_line1: str,
        address_line2: str,
        city: str,
        state: str,
        pincode: str,
    ) -> Account:
        with self._lock:
            accounts = self._read(ACCOUNTS, Account)
            account = next(a for a in accounts if a.account_number == account_number)
            account.address_line1 = address_line1
            account.address_line2 = address_line2
            account.city = city
            account.state = state
            account.pincode = pincode
            self._write(ACCOUNTS, Account, accounts)
            return account

    # -- credit cards --------------------------------------------------------

    def get_cards(self, account_number: str) -> list[CreditCard]:
        return [
            c
            for c in self._read(CARDS, CreditCard)
            if c.account_number == account_number
        ]

    def find_card(self, account_number: str, card_last4: str) -> CreditCard | None:
        return next(
            (
                c
                for c in self.get_cards(account_number)
                if c.card_last4 == card_last4 and c.status != "replacement_issued"
            ),
            None,
        )

    def block_card(self, card_id: str, reason: str) -> CreditCard:
        with self._lock:
            cards = self._read(CARDS, CreditCard)
            card = next(c for c in cards if c.card_id == card_id)
            card.status = "blocked"
            card.blocked_on = date.today().isoformat()
            card.block_reason = reason
            self._write(CARDS, CreditCard, cards)
            return card

    def issue_replacement(self, card_id: str, delivery_address: str) -> CreditCard:
        with self._lock:
            cards = self._read(CARDS, CreditCard)
            old = next(c for c in cards if c.card_id == card_id)
            old.status = "replacement_issued"

            used_last4 = {c.card_last4 for c in cards}
            last4 = f"{random.randint(0, 9999):04d}"
            while last4 in used_last4:
                last4 = f"{random.randint(0, 9999):04d}"
            today = date.today()
            new = CreditCard(
                card_id=f"CC{max(int(c.card_id[2:]) for c in cards) + 1}",
                account_number=old.account_number,
                card_last4=last4,
                card_network=old.card_network,
                card_variant=old.card_variant,
                status="active",
                expiry=f"{today.year + 5}-{today.month:02d}",
                credit_limit=old.credit_limit,
                issued_on=today.isoformat(),
                blocked_on="",
                block_reason="",
                delivery_address=delivery_address,
            )
            cards.append(new)
            self._write(CARDS, CreditCard, cards)
            return new

    # -- transactions --------------------------------------------------------

    def recent_transactions(
        self, account_number: str, card_id: str | None = None, limit: int = 5
    ) -> list[Transaction]:
        txns = [
            t
            for t in self._read(TRANSACTIONS, Transaction)
            if t.account_number == account_number
            and (card_id is None or t.card_id == card_id)
        ]
        txns.sort(key=lambda t: (t.date, t.txn_id), reverse=True)
        return txns[:limit]

    # -- reference data ------------------------------------------------------

    def fd_rates(self) -> list[FdRate]:
        return self._read(FD_RATES, FdRate)

    def fd_rate(self, days: int) -> FdRate | None:
        """The fixed deposit rate for a tenure in days, or None outside 7 days to 10 years."""
        return next(
            (r for r in self.fd_rates() if int(r.min_days) <= days <= int(r.max_days)),
            None,
        )

    def account_documents(self) -> list[Document]:
        return self._read(DOCUMENTS, Document)
