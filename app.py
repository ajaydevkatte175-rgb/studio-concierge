import streamlit as st
from datetime import date
from rag_engine import DuendeRAGEngine
from database import init_db, save_lead, get_all_leads

st.set_page_config(
    page_title="Duende Concierge | AI Portfolio Assistant",
    layout="wide",
    initial_sidebar_state="expanded"
)

# High-contrast dark theme styling
st.markdown("""
<style>
    .stApp {
        background-color: #0D0D0F;
        color: #F2F2F5;
    }
    .source-card {
        background-color: #16161A;
        border: 1px solid #2A2A32;
        border-left: 3px solid #C9A96E;
        border-radius: 6px;
        padding: 14px 16px;
        margin-top: 8px;
        margin-bottom: 10px;
    }
    .source-title {
        color: #C9A96E;
        font-weight: 600;
        font-size: 0.95rem;
        margin-bottom: 4px;
    }
    .source-meta {
        color: #8E8E98;
        font-size: 0.78rem;
        margin-top: 6px;
    }
</style>
""", unsafe_allow_html=True)

init_db()


@st.cache_resource
def load_rag_engine():
    return DuendeRAGEngine()


rag = load_rag_engine()

# Sidebar: Lead Qualification Form
with st.sidebar:
    st.markdown("### Book a Studio Consultation")
    st.caption("Duende Designs Pvt. Ltd. | Viman Nagar, Pune")

    with st.form("lead_form", clear_on_submit=True):
        name = st.text_input("Full Name *")
        phone = st.text_input("Phone / WhatsApp")
        location = st.text_input("Project Location *", placeholder="e.g., Koregaon Park, Viman Nagar")
        bhk = st.selectbox("Configuration *", ["2 BHK", "3 BHK", "4 BHK", "Penthouse / Villa", "Commercial"])
        budget = st.selectbox(
            "Estimated Budget *",
            ["₹15L – ₹30L", "₹30L – ₹60L", "₹60L – ₹1 Cr", "₹1 Cr – ₹2.5 Cr", "₹2.5 Cr+"]
        )
        move_in = st.date_input("Target Move-in Date", value=date.today())
        notes = st.text_area("Design Preferences (Optional)", placeholder="e.g., Modern Vintage, warm lighting")
        submitted = st.form_submit_button("Submit Inquiry", use_container_width=True)

        if submitted:
            if not name.strip() or not location.strip():
                st.error("Please enter your name and project location.")
            else:
                save_lead(name, phone, location, bhk, budget, move_in, notes)
                st.success("Inquiry saved. Our design team will reach out shortly.")

# Main layout
st.title("Duende Concierge")
st.caption("Portfolio, Process & Client Onboarding Assistant | Powered by FAISS Vector Retrieval")

tab_chat, tab_leads = st.tabs(["Portfolio & FAQ Assistant", "Captured Leads (CRM)"])

with tab_chat:
    # Quick prompt buttons
    st.markdown("**Quick questions:**")
    cols = st.columns(4)
    quick_queries = [
        "Tell me about Kanaka",
        "What is your 4-step process?",
        "What is the typical project budget?",
        "How long does a 3BHK take?"
    ]
    selected_quick = None
    for col, q in zip(cols, quick_queries):
        if col.button(q, use_container_width=True):
            selected_quick = q

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("sources"):
                for src in msg["sources"]:
                    st.markdown(
                        f"""<div class="source-card">
                            <div class="source-title">{src['title']}</div>
                            <div>{src['content']}</div>
                            <div class="source-meta">Similarity Score: {src['score']}</div>
                        </div>""",
                        unsafe_allow_html=True
                    )

    user_input = st.chat_input("Ask about projects, pricing, process, or timelines...")
    query = selected_quick or user_input

    if query:
        st.session_state.messages.append({"role": "user", "content": query})
        with st.chat_message("user"):
            st.markdown(query)

        results = rag.search(query, top_k=2, min_score=0.25)

        with st.chat_message("assistant"):
            if results:
                reply = f"Here is the most relevant information from our studio knowledge base for **\"{query}\"**:"
                st.markdown(reply)
                for src in results:
                    st.markdown(
                        f"""<div class="source-card">
                            <div class="source-title">{src['title']}</div>
                            <div>{src['content']}</div>
                            <div class="source-meta">Similarity Score: {src['score']}</div>
                        </div>""",
                        unsafe_allow_html=True
                    )
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": reply,
                    "sources": results
                })
            else:
                fallback = (
                    "I could not find an exact match in our current studio catalog. "
                    "Please submit your project details in the sidebar form so our architects can assist you directly."
                )
                st.markdown(fallback)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": fallback,
                    "sources": []
                })

with tab_leads:
    st.subheader("Qualified Client Inquiries")
    df_leads = get_all_leads()
    if df_leads.empty:
        st.info("No leads captured yet. Submit an inquiry using the sidebar form.")
    else:
        st.dataframe(df_leads, use_container_width=True, hide_index=True)
        csv = df_leads.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Export Leads as CSV",
            data=csv,
            file_name="duende_leads.csv",
            mime="text/csv"
        )