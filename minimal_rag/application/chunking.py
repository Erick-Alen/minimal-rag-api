import re
from dataclasses import dataclass
from typing import Literal

ChunkStrategy = Literal["fixed", "overlap", "paragraph"]
STRATEGIES: tuple[ChunkStrategy, ...] = ("fixed", "overlap", "paragraph")
_WINDOW_WORDS = 100
_OVERLAP_WORDS = 25


@dataclass(frozen=True)
class ChunkSpan:
    start_word: int
    end_word: int
    snippet: str


def segment_text(text: str, strategy: ChunkStrategy) -> list[ChunkSpan]:
    """Return spans with zero-based, end-exclusive word offsets into the source."""
    sections = re.split(r"(?:\r?\n)[ \t]*(?:\r?\n)", text) if strategy == "paragraph" else [text]
    step = _WINDOW_WORDS - _OVERLAP_WORDS if strategy == "overlap" else _WINDOW_WORDS
    spans = []
    offset = 0
    for section in sections:
        words = section.split()
        for start in range(0, len(words), step):
            end = min(start + _WINDOW_WORDS, len(words))
            spans.append(ChunkSpan(offset + start, offset + end, " ".join(words[start:end])))
            if end == len(words):
                break
        offset += len(words)
    return spans


def chunk_pages(pages: list[tuple[int | None, str]]) -> list[tuple[int | None, str]]:
    return [
        (page, chunk.snippet) for page, text in pages for chunk in segment_text(text, "overlap")
    ]
