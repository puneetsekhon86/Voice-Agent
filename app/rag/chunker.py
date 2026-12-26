"""Strip HTML boilerplate, group content by heading, and split into overlapping chunks."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

from bs4 import BeautifulSoup

from app.rag.extract import ExtractedPage, load_page

BOILERPLATE_TAGS = [
    "script",
    "style",
    "noscript",
    "nav",
    "header",
    "footer",
    "aside",
    "form",
    "svg",
    "iframe",
]
HEADING_TAGS = {"h1", "h2", "h3", "h4"}
CONTENT_TAGS = {"p", "li", "td", "th", "pre", "blockquote"}
MAX_SECTION_LENGTH = 255


@dataclass
class TextChunk:
    chunk_index: int
    source_url: str
    section: str | None = None
    language: str | None = None
    content: str = ""


def strip_boilerplate(html: str) -> BeautifulSoup:
    """Parse HTML and remove non-content boilerplate tags in place.

    TODO:
    1. Parse `html` with `BeautifulSoup(html, "html.parser")`.
    2. Loop through `soup.find_all(BOILERPLATE_TAGS)` and call `tag.decompose()`
       on each element to completely remove it (and its children) from the tree.
    3. Return the cleaned `soup`.
    """
    try:
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup.find_all(BOILERPLATE_TAGS):
            tag.decompose()
        return soup
    except Exception as e:
        print(f"Error parsing HTML: {e}")
        return BeautifulSoup("Failed to parse HTML", "html.parser")

def extract_sections(page: ExtractedPage) -> list[tuple[str, str]]:
    """Extract ordered (section_heading, section_text) pairs from an ExtractedPage.

    Steps:
    1. Call `soup = strip_boilerplate(page.html)` to remove non-content tags.
    2. Pick the main content root (`main` -> `article` -> `body` -> `soup`).
    3. Track `current_section` (defaulting to `page.title or "Overview"`, capped at
       `MAX_SECTION_LENGTH`) and a `buffer` of text blocks under that heading.
    4. Walk headings (`h1`–`h4`) and content tags (`p`, `li`, `td`, `th`, `pre`, `blockquote`):
       - On a heading: flush `buffer` into `sections`, clear `buffer`, update `current_section`.
       - On content: skip `<li>` containing `<p>` to avoid double-counting, normalize whitespace,
         and skip adjacent duplicate lines.
    5. Flush any remaining `buffer` after the loop and return `sections`.
    """
    soup = strip_boilerplate(page.html)
    root = soup.body or soup

    sections: list[tuple[str, str]] = []
    current_section = (page.title or "Overview").strip()[:MAX_SECTION_LENGTH]
    buffer: list[str] = []

    target_tags = list(HEADING_TAGS | CONTENT_TAGS)
    for tag in root.find_all(target_tags):
        if tag.name in HEADING_TAGS:
            heading_text = " ".join(tag.get_text(" ", strip=True).split())
            if not heading_text:
                continue
            if buffer:
                sections.append((current_section, "\n".join(buffer)))
                buffer.clear()
            current_section = heading_text[:MAX_SECTION_LENGTH]
        else:
            # Avoid double-counting nested text like <li><p>...</p></li>
            if tag.name == "li" and tag.find("p"):
                continue
            text = " ".join(tag.get_text(" ", strip=True).split())
            if text and (not buffer or buffer[-1] != text):
                buffer.append(text)

    if buffer:
        sections.append((current_section, "\n".join(buffer)))

    return sections


def split_text_with_overlap(
    text: str,
    chunk_words: int = 100,
    overlap_words: int = 20,
) -> list[str]:
    """Split a single text block into fixed-size overlapping word chunks.

    Steps:
    1. Validate `chunk_words > 0`, `overlap_words >= 0`, and `overlap_words < chunk_words`.
    2. Split text on whitespace (`words = text.split()`); return `[]` if empty.
    3. Step forward by `step = chunk_words - overlap_words` words per chunk.
    4. Join `words[start : start + chunk_words]` and stop once the end is reached.
    """
    if chunk_words <= 0:
        raise ValueError("chunk_words must be positive")
    if overlap_words < 0:
        raise ValueError("overlap_words must be non-negative")
    if overlap_words >= chunk_words:
        raise ValueError("overlap_words must be less than chunk_words")

    words = text.split()
    if not words:
        return []

    step = chunk_words - overlap_words
    pieces: list[str] = []
    for start in range(0, len(words), step):
        pieces.append(" ".join(words[start : start + chunk_words]))
        if start + chunk_words >= len(words):
            break
    return pieces


def chunk_page(
    page: ExtractedPage,
    chunk_words: int = 100,
    overlap_words: int = 20,
) -> list[TextChunk]:
    """Convert an ExtractedPage into ordered, section-attributed TextChunk objects.

    Steps:
    1. Extract `(section_name, section_text)` pairs via `extract_sections(page)`.
    2. Split each section with `split_text_with_overlap(section_text, chunk_words, overlap_words)`.
    3. Emit sequential `TextChunk` records carrying `source_url`, `section`, and `language`.
    """
    sections = extract_sections(page)
    chunks: list[TextChunk] = []
    chunk_index = 0
    for section_name, section_text in sections:
        pieces = split_text_with_overlap(section_text, chunk_words, overlap_words)
        for piece in pieces:
            chunks.append(
                TextChunk(
                    chunk_index=chunk_index,
                    source_url=page.final_url,
                    section=section_name,
                    language=page.language,
                    content=piece,
                )
            )
            chunk_index += 1
    return chunks


async def _main() -> None:
    """Manual smoke test: fetch INGEST_SOURCE_URL and inspect generated chunks."""
    page = await load_page()
    chunks = chunk_page(page)
    lengths = [len(c.content) for c in chunks]
    print(f"Source URL   : {page.final_url}")
    print(f"Total chunks : {len(chunks)}")
    if lengths:
        print(
            f"Lengths      : min={min(lengths)}, max={max(lengths)}, "
            f"avg={sum(lengths) / len(lengths):.1f}"
        )
    for chunk in chunks[:3]:
        print(f"\n--- Chunk #{chunk.chunk_index} | Section: {chunk.section} ---")
        print(chunk.content[:160])


if __name__ == "__main__":
    asyncio.run(_main())