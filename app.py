"""Streamlit front end: catalog Q&A, consultation form and a password-protected leads view."""

from __future__ import annotations

import hmac
from datetime import date
from html import escape

import streamlit as st

from studio_concierge.catalog import load_catalog
from studio_concierge.config import load_settings
from studio_concierge.leads import BUDGETS, CONFIGURATIONS, Lead, LeadStore, validate
from studio_concierge.retriever import CatalogRetriever, Hit, make_embedder

STUDIO = "Aangan & Oak Interiors"
QUICK_QUESTIONS = (
    "Tell me about Brass Courtyard",
    "What are the steps of your process?",
    "What is the typical budget?",
    "How long does a 3BHK take?",
)
NO_MATCH = (
    "I couldn't find that in the studio's knowledge base. Leave your details in the "
    "consultation form and the design team will get back to you."
)

st.set_page_config(page_title=f"{STUDIO} | Concierge", layout="wide")
st.markdown(
    """
<style>
    .stApp { background-color: #0D0D0F; color: #F2F2F5; }
    .source-card {
        background-color: #16161A; border: 1px solid #2A2A32; border-left: 3px solid #C9A96E;
        border-radius: 6px; padding: 14px 16px; margin: 8px 0 10px 0;
    }
    .source-title { color: #C9A96E; font-weight: 600; font-size: 0.95rem; margin-bottom: 4px; }
    .source-meta { color: #8E8E98; font-size: 0.78rem; margin-top: 6px; }
</style>
""",
    unsafe_allow_html=True,
)

settings = load_settings()


@st.cache_resource
def get_retriever() -> CatalogRetriever:
    return CatalogRetriever(load_catalog(settings.catalog_path), make_embedder(settings.embedder))


@st.cache_resource
def get_store() -> LeadStore:
    return LeadStore(settings.db_path)


def render_sources(sources: list[dict]) -> None:
    for src in sources:
        # Escape everything: the catalog is ours, but it is still text, not markup.
        st.markdown(
            f"""<div class="source-card">
                <div class="source-title">{escape(src["label"])}</div>
                <div>{escape(src["text"])}</div>
                <div class="source-meta">cosine similarity {src["score"]:.2f}</div>
            </div>""",
            unsafe_allow_html=True,
        )


def to_message(hits: list[Hit]) -> dict:
    if not hits:
        return {"role": "assistant", "content": NO_MATCH, "sources": []}
    sources = [{"label": h.chunk.label, "text": h.chunk.text, "score": h.score} for h in hits]
    return {
        "role": "assistant",
        "content": "Here is what the studio's knowledge base says:",
        "sources": sources,
    }


retriever = get_retriever()
store = get_store()

with st.sidebar:
    st.markdown("### Book a consultation")
    st.caption(f"{STUDIO} · Pune (fictional studio, sample data)")
    with st.form("lead_form", clear_on_submit=True):
        name = st.text_input("Full name *")
        phone = st.text_input("Phone / WhatsApp")
        location = st.text_input("Project location *", placeholder="e.g. Baner, Kharadi")
        configuration = st.selectbox("Configuration *", CONFIGURATIONS)
        budget = st.selectbox("Estimated budget *", BUDGETS)
        move_in = st.date_input("Target move-in date", value=date.today(), min_value=date.today())
        notes = st.text_area("Design preferences", placeholder="e.g. warm lighting, lots of wood")
        if st.form_submit_button("Submit inquiry", width="stretch"):
            lead = Lead(name, location, configuration, budget, move_in, phone, notes)
            errors = validate(lead)
            if errors:
                for err in errors:
                    st.error(err)
            else:
                store.add(lead)
                st.success("Thanks! The design team will be in touch.")

st.title(f"{STUDIO} concierge")
st.caption(
    f"Answers come straight from the studio's knowledge base ({len(retriever.chunks)} sections, "
    f"{retriever.embedder.name} embeddings). No LLM writes the answers."
)

tab_chat, tab_leads = st.tabs(["Ask the studio", "Leads (staff)"])

with tab_chat:
    st.markdown("**Try asking:**")
    picked = None
    for col, question in zip(st.columns(len(QUICK_QUESTIONS)), QUICK_QUESTIONS, strict=True):
        if col.button(question, width="stretch"):
            picked = question

    st.session_state.setdefault("messages", [])
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            render_sources(msg.get("sources", []))

    typed = st.chat_input("Ask about projects, pricing, process or timelines")
    query = picked or typed
    if query:
        st.session_state.messages.append({"role": "user", "content": query})
        with st.chat_message("user"):
            st.text(query)
        reply = to_message(retriever.search(query, top_k=2))
        st.session_state.messages.append(reply)
        with st.chat_message("assistant"):
            st.markdown(reply["content"])
            render_sources(reply["sources"])

with tab_leads:
    if not settings.admin_password:
        st.info("Set CONCIERGE_ADMIN_PASSWORD in .env to enable this view.")
    else:
        entered = st.text_input("Staff password", type="password")
        if entered and hmac.compare_digest(entered.encode(), settings.admin_password.encode()):
            leads = store.all()
            if leads.empty:
                st.info("No inquiries yet.")
            else:
                st.dataframe(leads, width="stretch", hide_index=True)
                st.download_button(
                    "Export as CSV",
                    leads.to_csv(index=False).encode("utf-8"),
                    file_name="leads.csv",
                    mime="text/csv",
                )
        elif entered:
            st.error("Wrong password.")
