import sqlite3
from datetime import date, timedelta

import pytest

from studio_concierge.leads import BUDGETS, CONFIGURATIONS, Lead, LeadStore, validate

TODAY = date(2026, 12, 1)


def make_lead(**overrides) -> Lead:
    values = {
        "name": "Test Client",
        "location": "Baner",
        "configuration": CONFIGURATIONS[1],
        "budget": BUDGETS[0],
        "move_in": TODAY + timedelta(days=90),
        "phone": "+91 90000 00000",
        "notes": "warm lighting",
    }
    values.update(overrides)
    return Lead(**values)


def test_valid_lead_has_no_errors():
    assert validate(make_lead(), today=TODAY) == []


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"name": "  "}, "name"),
        ({"location": ""}, "location"),
        ({"phone": "call me"}, "Phone"),
        ({"phone": "12345"}, "Phone"),
        ({"budget": "₹1 Cr – ₹2.5 Cr"}, "budget"),
        ({"configuration": "Castle"}, "configuration"),
        ({"move_in": TODAY - timedelta(days=1)}, "past"),
        ({"notes": "x" * 1001}, "1000"),
    ],
)
def test_invalid_leads_are_explained(overrides, message):
    errors = validate(make_lead(**overrides), today=TODAY)
    assert any(message in e for e in errors)


def test_phone_is_optional():
    assert validate(make_lead(phone=""), today=TODAY) == []


def test_store_round_trip(tmp_path):
    store = LeadStore(tmp_path / "db" / "leads.db")
    lead_id = store.add(make_lead(move_in=date.today()))
    rows = store.all()
    assert lead_id == 1
    assert rows.loc[0, "name"] == "Test Client"
    assert rows.loc[0, "bhk"] == CONFIGURATIONS[1]


def test_store_refuses_invalid_lead(tmp_path):
    store = LeadStore(tmp_path / "leads.db")
    with pytest.raises(ValueError, match="name"):
        store.add(make_lead(name="", move_in=date.today()))
    assert store.all().empty


def test_works_with_a_database_from_the_first_version(tmp_path):
    path = tmp_path / "leads.db"
    with sqlite3.connect(path) as conn:
        conn.execute(
            "CREATE TABLE leads (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,"
            " phone TEXT, location TEXT NOT NULL, bhk TEXT NOT NULL, budget TEXT NOT NULL,"
            " move_in_date TEXT NOT NULL, notes TEXT, created_at TEXT NOT NULL)"
        )
    conn.close()
    store = LeadStore(path)
    store.add(make_lead(move_in=date.today()))
    assert len(store.all()) == 1
