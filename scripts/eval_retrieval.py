"""Measure retrieval on the hand-labelled questions in data/eval_questions.csv.

For each embedder it reports:
- hit@1 / hit@2: the expected section is the first result / in the first two results
  (counted with no score cut-off, so it measures ranking only);
- answered in-scope: in-scope questions that still get an answer at the default cut-off;
- refused out-of-scope: off-topic questions where nothing clears the cut-off.

Usage: uv run python scripts/eval_retrieval.py [--embedders minilm hashing]
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from studio_concierge.catalog import load_catalog
from studio_concierge.retriever import CatalogRetriever, make_embedder

ROOT = Path(__file__).resolve().parents[1]


def evaluate(name: str, rows: list[dict[str, str]], catalog: Path) -> dict[str, str]:
    retriever = CatalogRetriever(load_catalog(catalog), make_embedder(name))
    in_scope = [r for r in rows if r["expected"]]
    off_topic = [r for r in rows if not r["expected"]]
    hit1 = hit2 = answered = 0
    misses = []
    for row in in_scope:
        labels = [h.chunk.label for h in retriever.search(row["question"], top_k=2, min_score=-1)]
        hit1 += labels[:1] == [row["expected"]]
        hit2 += row["expected"] in labels
        answered += bool(retriever.search(row["question"], top_k=2))
        if labels[:1] != [row["expected"]]:
            misses.append(f"{row['question']!r} -> {labels[0]}")
    refused = sum(not retriever.search(r["question"], top_k=2) for r in off_topic)
    n, m = len(in_scope), len(off_topic)
    return {
        "embedder": name,
        "cut-off": f"{retriever.embedder.min_score:.2f}",
        "hit@1": f"{hit1}/{n}",
        "hit@2": f"{hit2}/{n}",
        "answered in-scope": f"{answered}/{n}",
        "refused out-of-scope": f"{refused}/{m}",
        "misses": "; ".join(misses),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--embedders", nargs="+", default=["minilm", "hashing"])
    parser.add_argument("--questions", type=Path, default=ROOT / "data" / "eval_questions.csv")
    parser.add_argument("--catalog", type=Path, default=ROOT / "data" / "studio_catalog.md")
    args = parser.parse_args()

    with args.questions.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    results = [evaluate(name, rows, args.catalog) for name in args.embedders]

    cols = ["embedder", "cut-off", "hit@1", "hit@2", "answered in-scope", "refused out-of-scope"]
    print("| " + " | ".join(cols) + " |")
    print("|" + "---|" * len(cols))
    for r in results:
        print("| " + " | ".join(r[c] for c in cols) + " |")
    for r in results:
        if r["misses"]:
            print(f"\n{r['embedder']} top-1 misses: {r['misses']}")


if __name__ == "__main__":
    main()
