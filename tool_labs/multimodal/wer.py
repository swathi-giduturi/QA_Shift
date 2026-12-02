"""Word error rate (WER), character error rate (CER) and a normaliser, in plain Python.

WER = (substitutions + deletions + insertions) / number of words in the reference.
It is Levenshtein distance computed over words. It can exceed 1.0 when there are many insertions.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


def normalise(text: str) -> list[str]:
    """Lower-case, strip accents and punctuation, split into words. Say which rules you chose."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.findall(r"[a-z0-9']+", text)


@dataclass
class Alignment:
    substitutions: int
    deletions: int
    insertions: int
    reference_length: int

    @property
    def errors(self) -> int:
        return self.substitutions + self.deletions + self.insertions

    @property
    def rate(self) -> float:
        return self.errors / self.reference_length if self.reference_length else float(self.errors > 0)


def align(ref: list[str], hyp: list[str]) -> Alignment:
    """Edit-distance table with counts of each error type along one cheapest path."""
    # cell = (total cost, substitutions, deletions, insertions)
    prev = [(j, 0, 0, j) for j in range(len(hyp) + 1)]
    for i in range(1, len(ref) + 1):
        row = [(i, 0, i, 0)]
        for j in range(1, len(hyp) + 1):
            if ref[i - 1] == hyp[j - 1]:
                row.append(prev[j - 1])
                continue
            s, d, n = prev[j - 1], prev[j], row[j - 1]
            options = [(s[0] + 1, s[1] + 1, s[2], s[3]), (d[0] + 1, d[1], d[2] + 1, d[3]),
                       (n[0] + 1, n[1], n[2], n[3] + 1)]
            row.append(min(options))
        prev = row
    _, s, d, n = prev[-1]
    return Alignment(s, d, n, len(ref))


def wer(reference: str, hypothesis: str) -> float:
    return align(normalise(reference), normalise(hypothesis)).rate


def cer(reference: str, hypothesis: str) -> float:
    ref, hyp = list(" ".join(normalise(reference))), list(" ".join(normalise(hypothesis)))
    return align(ref, hyp).rate


def corpus_wer(pairs: list[tuple[str, str]]) -> float:
    """Pooled WER: total errors over total reference words (not the mean of per-sentence WERs)."""
    total = [align(normalise(r), normalise(h)) for r, h in pairs]
    return sum(a.errors for a in total) / sum(a.reference_length for a in total)


def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile: the value at rank ceil(p/100 * n). Easy to check by hand."""
    ordered = sorted(values)
    rank = max(1, -(-p * len(ordered) // 100))
    return ordered[int(rank) - 1]
