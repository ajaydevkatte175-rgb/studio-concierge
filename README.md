# 🏛️ Duende Concierge — AI Portfolio & Client Onboarding Desk

An intelligent, zero-hallucination, production-grade portfolio assistant and lead qualification CRM engineered for **Duende Designs Pvt. Ltd. (Viman Nagar, Pune)** AI Internship evaluation.

## 🎥 Project Demo & Walkthrough
Click the link below to watch the full walkthrough and feature demo of the application:

[▶️ Watch Project Demo Video on Google Drive](https://drive.google.com/drive/folders/10xICzG59KE2NL0r8XdjduubHNmG24a4y)


## 🌟 Executive Summary & Motivation
In luxury interior design, high-ticket clients often ask repetitive pre-consultation questions regarding design themes, carpet area budgets, execution timelines, and past portfolio projects. **Duende Concierge** was architected to serve as an instant, context-aware digital concierge for **Duende Designs' portfolio, 4-step workflow (Planning → Designing → Execution → Handover), and studio FAQs**—while capturing qualified inquiries directly into a local CRM.

Built specifically to showcase practical readiness for the AI Intern role at Duende Designs, this project balances technical depth (**pure RAG pipelines, local FAISS vector search, SQLite CRM integration**) with strict operational reliability (**zero-LLM grounded retrieval** to eliminate API costs, latency, and pricing hallucinations).

## 🏗️ Technical Architecture & Tech Stack
The application runs on a modular, privacy-first local stack:

- **Frontend UI:** Streamlit (Dark-themed, high-contrast web interface with session state management, sidebar lead form, and CRM dashboard tab).
- **Vector Database:** FAISS (Facebook AI Similarity Search) using `IndexFlatIP` with L2 normalization for blazing-fast cosine similarity retrieval.
- **Embeddings & Inference:** Hugging Face `sentence-transformers` (`all-MiniLM-L6-v2`) running completely offline to eliminate external API billing quotas and latency.
- **Lead Storage & CRM:** SQLite + Pandas for persistent lead capture, real-time table viewing, and one-click CSV export.

```text
duende_concierge/
├── .gitignore                  # Protects venv, cache, and local artifacts
├── requirements.txt            # Pinned project Python dependencies
├── build_index.py              # Offline script to build & save FAISS index
├── rag_engine.py               # FAISS + all-MiniLM-L6-v2 retrieval controller (zero LLM)
├── database.py                 # SQLite lead capture & CRM query helpers
├── app.py                      # Main Streamlit web application & UI layout
├── data/                       # Studio portfolio & process knowledge base
│   └── duende_catalog.md       # Structured Markdown catalog (projects, pricing, FAQs)
└── db/                         # Local CRM storage
    └── leads.db                # Auto-created SQLite database for client inquiries
