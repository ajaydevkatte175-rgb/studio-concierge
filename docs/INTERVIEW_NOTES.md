# Interview notes: Studio Concierge

My prep notes for explaining this project.

## 30-second pitch

"It's a concierge for an interior design studio's website. Visitors ask about projects,
pricing, process or timelines, and it answers with the matching section of the studio's
knowledge base plus a similarity score. It never generates text, so it can't invent a price.
If nothing matches well enough, it asks them to fill a consultation form. Inquiries are
validated, stored in SQLite, and staff see them behind a password. Retrieval is MiniLM
embeddings in a FAISS index. On a small labelled set it puts the right section first for
22 of 26 questions."

## Key decisions and trade-offs

| Decision | Why | Cost |
| --- | --- | --- |
| Retrieval only, no LLM | Prices and timelines must be exactly what the studio wrote; no API key or cost | Can't combine sections or answer "can I afford X" |
| all-MiniLM-L6-v2 | 22.7M parameters and 384-dim vectors, so it runs on CPU in milliseconds | English-focused; weaker than larger embedding models |
| One chunk per `###` heading | Each section answers one question; the longest is 95 tokens, well under MiniLM's 256 limit | The catalog has to be written with headings (now enforced) |
| Embed heading + text | "Budget brackets" says a lot that the body text only implies | Slightly longer inputs |
| FAISS `IndexFlatIP` | Exact search; normalised vectors make inner product = cosine | At 32 chunks, plain NumPy would do the same; FAISS only matters at scale |
| Cut-off per embedder (0.30 / 0.15) | Cosine scores sit on different scales for different models | Chosen by eye on a small set |
| Hashing embedder for tests | Tests and CI run offline in about 2 s, no 90 MB download | Only matches exact words |
| SQLite | Zero setup for a single-studio demo | Single machine, no concurrent writers at scale |
| CPU-only torch index in `pyproject.toml` | The default Linux torch wheel pulls several GB of CUDA libraries | One more thing to explain in the config |

## Modules in two minutes each

**`catalog.py`** reads the markdown line by line. A `##` line starts a new section, a `###`
line starts a new chunk inside it, and other lines are collected into the current chunk.
Text directly under a `##` (before any `###`) becomes its own chunk, and anything before the
first `##` is skipped. If a file has no headings at all, it raises instead of returning one
giant chunk. That exact bug existed before (below).

**`retriever.py`** defines an `Embedder` protocol (`name`, `min_score`, `encode`) with two
implementations. `CatalogRetriever` embeds every chunk once, L2-normalises the vectors, and
adds them to `IndexFlatIP`. A search embeds the question, normalises it, takes the top k, and
drops anything under the embedder's cut-off. Blank questions return nothing.

**`leads.py`** has a `Lead` dataclass, a `validate()` that returns readable error messages
(the UI shows them), and `LeadStore` with parameterised inserts. Each call opens its own
connection with `closing()`, and `with conn` commits the transaction. The table keeps the
first version's column names, so an existing `leads.db` still works; a test covers that.

**`app.py`** is the Streamlit UI. The retriever and the store live in `st.cache_resource`, so
the model loads once per process and is shared by all visitors. Chat history is in
`st.session_state`, which is per browser tab. Source cards are HTML for styling, so all text
goes through `html.escape` first. The staff tab compares the password with
`hmac.compare_digest` on bytes. It's constant-time, and with `str` it would raise on
non-ASCII input.

## Bugs I found while cleaning this up

1. **Retrieval returned the whole catalog for every question.** The chunker split on `## `,
   but the catalog file had plain numbered headings, so the split produced one 10 KB chunk.
   Every answer was the entire document, with a similarity score that meant nothing. Fixed
   by giving the catalog real markdown headings and making a heading-less file an error.
2. **The leads database was committed.** `db/leads.db` held real names and phone numbers
   from manual testing. I untracked it and ignored `db/*.db`. Lesson: runtime data never goes
   in the repo, and a `.gitignore` belongs in the first commit.
3. **Unreadable in light mode.** The CSS painted only the background dark, so in a
   light-mode browser the button labels and form labels were dark on dark. Setting
   `base = "dark"` in `.streamlit/config.toml` themes every widget. Headless screenshots
   caught it.
4. **Budget options didn't match the catalog** (the form offered "₹1 Cr – ₹2.5 Cr", the
   catalog said "₹60 lakh to ₹1.5 crore"). Both now come from one list.

## Likely questions

**Why not use an LLM? Isn't this just search?**
Yes, it's semantic search, and that's deliberate for the first version. Studios quote prices
and timelines, and a wrong number is worse than no answer. The next step would be RAG: pass
the top sections to an LLM, tell it to answer only from them and cite the section, and refuse
when they don't cover the question. The current retriever would stay as the first stage.

**How do you know retrieval is any good?**
I labelled 30 questions: 26 with the section that answers them, 4 off-topic. The script
reports hit@1, hit@2, and how often the cut-off answers in-scope questions and refuses
off-topic ones. MiniLM gets 22/26 at hit@1; the hashing baseline gets 13/26. It's small and
I wrote both the catalog and the questions, so I treat it as a regression check.

**Why 0.30?**
Three of the four off-topic questions top out at 0.15-0.18, and 21 of the 26 real questions
score above 0.35 (the two lowest, 0.23 and 0.27, get refused). But
"weather in Pune" scores 0.43 against "Do you work outside Pune?", so no single threshold
separates everything. Better options are a cross-encoder re-ranker or a small "is this
about the studio?" classifier.

**What if the catalog had 100,000 chunks?**
Switch to an approximate index (FAISS HNSW or IVF), or pgvector if the data is already in
Postgres. Build the index offline and load it at start-up instead of embedding on every
restart. Add BM25 alongside the embeddings for exact terms like project names.

**Is cosine similarity the same as inner product here?**
Only because both sides are L2-normalised: `a·b / (|a||b|)` becomes `a·b` when both norms
are 1. That's why the code calls `faiss.normalize_L2` on chunks *and* on the query.

**Why crc32 in the hashing embedder and not Python's `hash()`?**
`hash()` of a string is randomised per process (`PYTHONHASHSEED`), so vectors built in one
run wouldn't match another. crc32 is stable.

**Is the form safe?**
Inserts are parameterised, so there's no SQL injection. Rendered text is escaped. Input is
validated server-side. What's missing for production: rate limiting or a captcha on the form,
real staff accounts, and a retention policy, since phone numbers are personal data (India's
DPDP Act applies).

**How does Streamlit handle many users?**
Each session reruns the script top to bottom on every interaction, in its own thread.
Cached resources (model, index, store) are shared, and SQLite serialises writes. That's fine
for a studio website's traffic but not for high write volume.
