import re

import tiktoken

_ENCODING = tiktoken.get_encoding("cl100k_base")
_PARAGRAPH_RE = re.compile(r"\n\s*\n+")


def _token_len(text: str) -> int:
    return len(_ENCODING.encode(text))


def _pack_units(units: list[str], separator: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Greedily pack whitespace/paragraph units into token-bounded chunks.

    Units are only ever joined at their original boundaries (never sliced), so a
    multi-byte character can't be split across a chunk edge the way raw
    token-index slicing would.
    """
    unit_tokens = [_token_len(unit) for unit in units]
    chunks: list[str] = []
    start = 0
    n = len(units)

    while start < n:
        end = start
        total = 0
        while end < n and (total + unit_tokens[end] <= chunk_size or end == start):
            total += unit_tokens[end]
            end += 1

        chunks.append(separator.join(units[start:end]))

        if end >= n:
            break

        back = end
        overlap_total = 0
        while back > start and overlap_total < chunk_overlap:
            back -= 1
            overlap_total += unit_tokens[back]
        start = back if back > start else end

    return chunks


def split_text(text: str, chunk_size: int = 700, chunk_overlap: int = 120) -> list[str]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be non-negative and smaller than chunk_size")

    paragraphs = [p.strip() for p in _PARAGRAPH_RE.split(text.strip()) if p.strip()]
    if not paragraphs:
        return []

    chunks: list[str] = []
    for chunk in _pack_units(paragraphs, "\n\n", chunk_size, chunk_overlap):
        if _token_len(chunk) <= chunk_size:
            chunks.append(chunk)
            continue
        # A single paragraph is itself too large; fall back to word-level packing
        # so we still never slice inside a word or a multi-byte character.
        words = chunk.split()
        chunks.extend(_pack_units(words, " ", chunk_size, chunk_overlap))

    return chunks
