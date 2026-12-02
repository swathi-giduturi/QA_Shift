"""An illustrative token splitter.

Real tokenizers (BPE and similar) are model-specific. This one only shows the idea:
common short words are one piece, long or rare words split into several pieces,
punctuation is its own piece. Use a provider's token counting for real numbers.
"""

from __future__ import annotations

import re

_PIECE = re.compile(r"\s*[A-Za-z]+|\s*\d|\s*[^\sA-Za-z\d]|\s+")


def split_pieces(text: str) -> list[str]:
    pieces: list[str] = []
    for match in _PIECE.finditer(text):
        piece = match.group(0)
        word = piece.strip()
        if not word:
            continue
        if word.isalpha() and len(word) > 6:
            lead = piece[: len(piece) - len(word)]
            chunks = [word[i : i + 4] for i in range(0, len(word), 4)]
            pieces.append(lead + chunks[0])
            pieces.extend(chunks[1:])
        else:
            pieces.append(piece)
    return pieces


def estimate_tokens(text: str) -> int:
    return len(split_pieces(text)) if text else 0
