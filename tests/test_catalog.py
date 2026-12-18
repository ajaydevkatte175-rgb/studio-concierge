from pathlib import Path

import pytest

from studio_concierge.catalog import load_catalog, split_catalog

CATALOG = Path(__file__).resolve().parents[1] / "data" / "studio_catalog.md"

SAMPLE = """# Title that should be skipped

> a note before the first section, also skipped

## Pricing

Intro text for the section.

### Budget brackets

From 15 to 30 lakh.

### Empty subsection

## Timelines

### Durations

About 14 weeks.
"""


def test_one_chunk_per_subsection_plus_section_intro():
    chunks = split_catalog(SAMPLE)
    assert [c.label for c in chunks] == [
        "Pricing",
        "Pricing › Budget brackets",
        "Timelines › Durations",
    ]
    assert chunks[1].text == "From 15 to 30 lakh."


def test_text_before_first_section_is_ignored():
    assert all("skipped" not in c.text for c in split_catalog(SAMPLE))


def test_embedding_text_includes_headings():
    chunk = split_catalog(SAMPLE)[1]
    assert chunk.embedding_text().startswith("Pricing. Budget brackets.")


def test_file_without_headings_is_rejected(tmp_path):
    # The first version split on "## " but the catalog had no such headings, so the whole
    # file became a single chunk. Now that is an error instead of silently bad retrieval.
    path = tmp_path / "catalog.md"
    path.write_text("1. Studio overview\nJust paragraphs, no markdown headings.\n")
    with pytest.raises(ValueError, match="No '## '"):
        load_catalog(path)


def test_real_catalog_splits_into_many_small_chunks():
    chunks = load_catalog(CATALOG)
    labels = [c.label for c in chunks]
    assert len(chunks) >= 25
    assert len(set(labels)) == len(labels)
    assert max(len(c.text) for c in chunks) < 600
