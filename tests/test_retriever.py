import numpy as np
import pytest

from studio_concierge.catalog import Chunk
from studio_concierge.retriever import CatalogRetriever, HashingEmbedder, make_embedder, tokenize

CHUNKS = [
    Chunk("Pricing", "Budget brackets", "Projects cost 15 to 30 lakh for compact homes."),
    Chunk("Timelines", "Durations", "A 3BHK apartment takes about 14 to 18 weeks."),
    Chunk("FAQ", "Site visits", "We visit the site to take measurements."),
]


@pytest.fixture
def retriever():
    return CatalogRetriever(CHUNKS, HashingEmbedder())


def test_tokenize_drops_stopwords_and_folds_plurals():
    assert tokenize("What are the Timelines for 3BHK homes?") == ["timeline", "3bhk", "home"]


def test_hashing_embedder_is_stable_across_instances():
    a = HashingEmbedder().encode(["site visit"])
    b = HashingEmbedder().encode(["site visit"])
    assert np.array_equal(a, b)


def test_finds_the_matching_chunk(retriever):
    hits = retriever.search("how many weeks for a 3BHK apartment", top_k=1)
    assert [h.chunk.title for h in hits] == ["Durations"]


def test_results_are_sorted_best_first(retriever):
    hits = retriever.search("site visit measurements budget", top_k=3, min_score=0)
    scores = [h.score for h in hits]
    assert scores == sorted(scores, reverse=True)


def test_unrelated_question_gets_no_answer(retriever):
    assert retriever.search("capital of France") == []


def test_blank_question_gets_no_answer(retriever):
    assert retriever.search("   ") == []


def test_top_k_larger_than_catalog(retriever):
    assert len(retriever.search("lakh weeks site", top_k=10, min_score=-1)) == len(CHUNKS)


def test_empty_catalog_is_rejected():
    with pytest.raises(ValueError):
        CatalogRetriever([], HashingEmbedder())


def test_unknown_embedder_name():
    with pytest.raises(ValueError, match="Unknown embedder"):
        make_embedder("gpt")
