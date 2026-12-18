# Studio Concierge

[![CI](https://github.com/ajaydevkatte175-rgb/studio-concierge/actions/workflows/ci.yml/badge.svg)](https://github.com/ajaydevkatte175-rgb/studio-concierge/actions/workflows/ci.yml)

A question-answering assistant and lead capture form for an interior design studio.

Interior studios get the same questions again and again: what have you built, how does the
process work, what does a 3BHK cost, how long will it take. This app answers them from the
studio's own knowledge base and shows the exact section it used, with its similarity score.
When nothing in the knowledge base matches, it says so and points the visitor to a
consultation form. Inquiries are saved in SQLite, and staff can view them behind a password.

There is no LLM in the loop. Answers are passages from the catalog, so the app can't make up
a price or a timeline. The trade-off is that it can't compose an answer either (see
[Limitations](#limitations)).

The studio, *Aangan & Oak Interiors*, is fictional. All catalog content is sample data.

![Chat](docs/screenshots/chat.png)

## How it works

```mermaid
flowchart LR
    subgraph Index["At start-up"]
        C[data/studio_catalog.md] --> S["Split by ### heading<br/>(32 sections)"]
        S --> V[Embed with all-MiniLM-L6-v2]
        V --> I[(FAISS IndexFlatIP)]
    end
    Q[Visitor question] --> E[Embed question] --> I
    I --> T{"cosine ≥ 0.30?"}
    T -- yes --> A[Show top 2 sections<br/>with scores]
    T -- no --> F[Point to the<br/>consultation form]
    Form[Consultation form] --> Val[Validate] --> DB[(SQLite)]
    DB --> Staff[Leads tab<br/>password-protected]
```

1. **Chunking** (`catalog.py`): one chunk per `###` section, plus a chunk for any text directly
   under a `##` heading. Headings are embedded together with the text, because they carry a
   lot of the meaning ("Budget brackets").
2. **Embedding** (`retriever.py`): `all-MiniLM-L6-v2` sentence embeddings, normalised so that
   inner product equals cosine similarity.
3. **Search**: `faiss.IndexFlatIP`, which is exact brute-force search. With 32 chunks there is
   nothing to gain from an approximate index.
4. **Cut-off**: results below 0.30 cosine are dropped. If nothing is left, the visitor gets
   the fallback message.
5. **Leads** (`leads.py`): form input is validated (required fields, phone format, budget and
   configuration from fixed lists, no past move-in dates), then stored with parameterised
   SQL.

A second embedder, `hashing`, turns words into hashed bag-of-words vectors. It needs no
download, so the tests and CI use it. It is much weaker (see below).

## Quickstart

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git clone https://github.com/ajaydevkatte175-rgb/studio-concierge.git
cd studio-concierge
uv sync                        # installs CPU-only PyTorch, not the CUDA build
cp .env.example .env           # set CONCIERGE_ADMIN_PASSWORD to use the leads tab
uv run streamlit run app.py
```

The first start downloads `all-MiniLM-L6-v2` from Hugging Face (about 90 MB). To run fully
offline, set `CONCIERGE_EMBEDDER=hashing` in `.env`.

| Variable | Default | Meaning |
| --- | --- | --- |
| `CONCIERGE_EMBEDDER` | `minilm` | `minilm` or `hashing` |
| `CONCIERGE_ADMIN_PASSWORD` | empty | Password for the leads tab; empty keeps it locked |
| `CONCIERGE_CATALOG` | `data/studio_catalog.md` | Knowledge base to index |
| `CONCIERGE_DB` | `db/leads.db` | SQLite file for inquiries (git-ignored) |

## Retrieval quality

`scripts/eval_retrieval.py` runs 30 hand-labelled questions from `data/eval_questions.csv`:
26 that the catalog answers (each labelled with the section that answers it) and 4 off-topic.

```bash
uv run python scripts/eval_retrieval.py
```

Output on 18 Dec 2026:

| embedder | cut-off | hit@1 | hit@2 | answered in-scope | refused out-of-scope |
|---|---|---|---|---|---|
| minilm | 0.30 | 22/26 | 23/26 | 24/26 | 3/4 |
| hashing | 0.15 | 13/26 | 14/26 | 21/26 | 3/4 |

- *hit@k*: the labelled section is in the top k results, ignoring the cut-off.
- *answered in-scope*: an in-scope question still gets an answer after the cut-off.
- *refused out-of-scope*: an off-topic question gets the fallback message.

Take these numbers as a sanity check, not a benchmark. I wrote both the catalog and the
questions, the set is small, and the 0.30 cut-off was chosen while looking at the same
questions. The one off-topic question that gets through is "What is the weather in Pune
today?". It scores 0.43 against "Do you work outside Pune?", and a threshold can't fix that.

## Tests

```bash
uv run ruff check . && uv run ruff format --check .
uv run pytest -q
```

31 tests cover chunking, search, lead validation and storage, and four app-level smoke tests.
The smoke tests run `app.py` headlessly with Streamlit's `AppTest`: ask a question, submit the
form, try a wrong and a right staff password. CI runs lint, the tests, and the MiniLM eval.

![Leads tab](docs/screenshots/leads.png)

## Limitations

- **It returns passages, not answers.** "Can I afford a 3BHK on ₹40 lakh?" gets the budget
  section, and the visitor has to read it.
- **Similarity is not understanding.** Questions that share words with a section can match
  it while asking something else (the Pune weather example above).
- **English only, as far as I know.** MiniLM was trained on English text. I haven't tested
  Hindi or Marathi questions.
- **The staff view is demo-grade security.** It uses one shared password from `.env`, with
  no user accounts, no rate limiting and no audit log. Anyone who can open the app can submit
  the form.
- **SQLite on local disk.** That's fine for one machine. On a host with an ephemeral
  filesystem the leads would be lost on restart.
- The hashing embedder is only good enough for tests and offline demos.

## Roadmap

- Hybrid search: BM25 plus embeddings, then a cross-encoder to re-rank the top results.
- An optional LLM step that writes a short answer from the retrieved sections and cites them,
  refusing when the sections don't cover the question.
- Real authentication for staff, and a hosted database.
- A larger evaluation set written by someone other than the catalog's author.

## Project layout

```text
app.py                       Streamlit UI
src/studio_concierge/
  catalog.py                 markdown -> chunks
  retriever.py               embedders, FAISS index, search
  leads.py                   validation and SQLite storage
  config.py                  settings from environment / .env
data/studio_catalog.md       knowledge base (fictional studio)
data/eval_questions.csv      labelled questions for the eval
scripts/eval_retrieval.py    retrieval eval
tests/                       pytest suite
docs/INTERVIEW_NOTES.md      design decisions and Q&A
```

## License

MIT
