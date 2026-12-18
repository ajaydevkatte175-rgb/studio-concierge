"""Load the studio knowledge base and split it into sections that can be retrieved."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Chunk:
    """One retrievable piece of the catalog."""

    section: str  # the "## " heading it sits under
    title: str  # its "### " heading, or the section name for a section's intro text
    text: str

    @property
    def label(self) -> str:
        return self.title if self.title == self.section else f"{self.section} › {self.title}"

    def embedding_text(self) -> str:
        # Headings carry a lot of the meaning ("Budget brackets"), so embed them with the body.
        return f"{self.section}. {self.title}. {self.text}"


def split_catalog(markdown: str) -> list[Chunk]:
    """Split markdown into one chunk per `###` subsection.

    Text that sits directly under a `##` heading (before its first `###`) becomes a chunk
    of its own. Anything before the first `##` (the page title, notes) is skipped.
    """
    chunks: list[Chunk] = []
    section: str | None = None
    title: str | None = None
    body: list[str] = []

    def flush() -> None:
        text = "\n".join(body).strip()
        if section is not None and text:
            chunks.append(Chunk(section=section, title=title or section, text=text))
        body.clear()

    for raw in markdown.splitlines():
        line = raw.rstrip()
        if line.startswith("## "):
            flush()
            section, title = line[3:].strip(), None
        elif line.startswith("### "):
            flush()
            title = line[4:].strip()
        elif section is not None:
            body.append(line)
    flush()
    return chunks


def load_catalog(path: Path) -> list[Chunk]:
    chunks = split_catalog(path.read_text(encoding="utf-8"))
    if not chunks:
        raise ValueError(f"No '## ' or '### ' sections found in {path}")
    return chunks
