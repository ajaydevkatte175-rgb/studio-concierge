"""Smoke tests that run app.py headlessly with Streamlit's AppTest.

They use the hashing embedder so no model has to be downloaded.
"""

from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("CONCIERGE_EMBEDDER", "hashing")
    monkeypatch.setenv("CONCIERGE_DB", str(tmp_path / "leads.db"))
    monkeypatch.setenv("CONCIERGE_ADMIN_PASSWORD", "staff-only")
    st.cache_resource.clear()
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    assert not at.exception
    return at


def page_text(at: AppTest) -> str:
    return "\n".join(m.value for m in at.markdown)


def by_label(widgets, label):
    return next(w for w in widgets if w.label == label)


def test_question_returns_catalog_section(app):
    app.chat_input[0].set_value("How long does a 3BHK take?").run()
    assert not app.exception
    assert "Typical project durations" in page_text(app)


def test_off_topic_question_gets_fallback(app):
    app.chat_input[0].set_value("capital of France").run()
    assert "couldn&#x27;t find" in page_text(app) or "couldn't find" in page_text(app)


def test_form_saves_lead_and_staff_can_see_it(app):
    by_label(app.text_input, "Full name *").set_value("Test Client")
    by_label(app.text_input, "Project location *").set_value("Baner")
    by_label(app.button, "Submit inquiry").click().run()
    assert not app.exception
    assert any("Thanks" in s.value for s in app.success)

    by_label(app.text_input, "Staff password").set_value("wrong").run()
    assert any("Wrong password" in e.value for e in app.error)

    by_label(app.text_input, "Staff password").set_value("staff-only").run()
    assert app.dataframe[0].value.loc[0, "name"] == "Test Client"


def test_form_rejects_missing_name(app):
    by_label(app.text_input, "Project location *").set_value("Baner")
    by_label(app.button, "Submit inquiry").click().run()
    assert any("name" in e.value for e in app.error)
