# Duende Concierge Client Portal 

An AI-powered **Portfolio Assistant & Client Onboarding CRM** built for **Duende Designs Pvt. Ltd. (Viman Nagar, Pune)**.

It uses **pure Retrieval-Augmented Generation (RAG)** with **FAISS** and **`all-MiniLM-L6-v2` embeddings** (zero LLM required) to answer client questions about signature projects, the 4-step design process, budgets, and timelines—while capturing and managing qualified project inquiries in a built-in **SQLite CRM**.

---

## Live Demo & Walkthrough Video

* **Demo Video 


---

## Key Features

* **Zero-LLM Semantic Search (No Hallucinations):** Answers are retrieved directly from `data/duende_catalog.md` using cosine similarity over normalized embeddings—fast, free, and 100% grounded in studio facts.
* **Similarity Confidence Scoring:** Every response displays the matched studio section alongside its vector similarity score.
* **Client Inquiry & Lead Qualification Form:** Sidebar consultation form capturing Name, Phone/WhatsApp, Location, BHK/Property Type, Budget Tier, Move-in Date, and Design Preferences.
* **Built-in SQLite CRM & CSV Export:** Dedicated admin tab to view all captured inquiries and export them as a CSV file for follow-up.
* **Dark, High-Contrast Studio UI:** Designed in Streamlit with custom CSS to reflect a refined luxury interior studio aesthetic.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | Streamlit (Custom dark theme) |
| **Embeddings** | Hugging Face `sentence-transformers` (`all-MiniLM-L6-v2`) |
| **Vector Database** | FAISS (`IndexFlatIP` with L2 normalization) |
| **Lead Storage** | SQLite + Pandas |
| **Language** | Python |

---

## Project Structure

```text
duende_concierge/
├── data/
│   └── duende_catalog.md      # Structured studio knowledge base
├── db/
│   └── leads.db               # Auto-created SQLite database
├── app.py                     # Streamlit frontend & CRM dashboard
├── rag_engine.py              # FAISS + MiniLM retrieval engine (no LLM)
├── database.py                # SQLite lead capture & query helpers
├── requirements.txt           # Python dependencies
├── .gitignore
└── README.md