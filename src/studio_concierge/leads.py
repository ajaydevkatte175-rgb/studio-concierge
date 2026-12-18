"""Validate and store consultation requests in SQLite."""

from __future__ import annotations

import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import pandas as pd

CONFIGURATIONS = ("2 BHK", "3 BHK", "4 BHK", "Penthouse / Villa", "Commercial")
# Same brackets as the "Budget brackets" section of the catalog.
BUDGETS = ("₹15L – ₹30L", "₹30L – ₹60L", "₹60L – ₹1.5 Cr", "₹1.5 Cr+")

_PHONE = re.compile(r"^\+?[0-9][0-9 \-]{8,15}[0-9]$")

# Column names match the first version of the app, so an existing leads.db keeps working.
_SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT,
    location TEXT NOT NULL,
    bhk TEXT NOT NULL,
    budget TEXT NOT NULL,
    move_in_date TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL
)
"""


@dataclass(frozen=True)
class Lead:
    name: str
    location: str
    configuration: str
    budget: str
    move_in: date
    phone: str = ""
    notes: str = ""


def validate(lead: Lead, today: date | None = None) -> list[str]:
    """Return a list of problems; an empty list means the lead can be saved."""
    today = today or date.today()
    errors = []
    if not lead.name.strip():
        errors.append("Please enter your name.")
    elif len(lead.name) > 100:
        errors.append("Name is too long.")
    if not lead.location.strip():
        errors.append("Please enter the project location.")
    if lead.phone.strip() and not _PHONE.match(lead.phone.strip()):
        errors.append("Phone number should be 10 to 15 digits, optionally starting with +.")
    if lead.configuration not in CONFIGURATIONS:
        errors.append("Please choose a configuration.")
    if lead.budget not in BUDGETS:
        errors.append("Please choose a budget range.")
    if lead.move_in < today:
        errors.append("Move-in date can't be in the past.")
    if len(lead.notes) > 1000:
        errors.append("Notes are limited to 1000 characters.")
    return errors


class LeadStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(db_path)) as conn, conn:
            conn.execute(_SCHEMA)

    def add(self, lead: Lead) -> int:
        """Validate and insert a lead; returns its id. Raises ValueError if it's invalid."""
        errors = validate(lead)
        if errors:
            raise ValueError("; ".join(errors))
        row = (
            lead.name.strip(),
            lead.phone.strip(),
            lead.location.strip(),
            lead.configuration,
            lead.budget,
            lead.move_in.isoformat(),
            lead.notes.strip(),
            datetime.now().isoformat(timespec="seconds"),
        )
        with closing(sqlite3.connect(self.db_path)) as conn, conn:
            cur = conn.execute(
                "INSERT INTO leads (name, phone, location, bhk, budget, move_in_date, notes,"
                " created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                row,
            )
            return int(cur.lastrowid)

    def all(self) -> pd.DataFrame:
        with closing(sqlite3.connect(self.db_path)) as conn:
            return pd.read_sql_query("SELECT * FROM leads ORDER BY id DESC", conn)
