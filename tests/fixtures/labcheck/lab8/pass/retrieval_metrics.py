import math


def precision_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Share of the top-k slots that hold a relevant item. Empty slots count as misses."""
    return sum(1 for item in retrieved[:k] if item in relevant) / k


def recall_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Share of the relevant items that appear in the top k."""
    if not relevant:
        raise ValueError("recall is undefined for a no-answer query; score those separately")
    return len(set(retrieved[:k]) & relevant) / len(relevant)


def hit_rate_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """1.0 if at least one relevant item is in the top k, else 0.0."""
    return 1.0 if set(retrieved[:k]) & relevant else 0.0


def reciprocal_rank(retrieved: list[str], relevant: set[str]) -> float:
    """1 / rank of the first relevant item, 0.0 if none is retrieved."""
    for rank, item in enumerate(retrieved, start=1):
        if item in relevant:
            return 1.0 / rank
    return 0.0


def ndcg_at_k(retrieved: list[str], relevant: set[str], k: int) -> float:
    """Binary-relevance nDCG: hits lower down the list count for less."""
    dcg = sum(1.0 / math.log2(rank + 1)
              for rank, item in enumerate(retrieved[:k], start=1) if item in relevant)
    ideal = sum(1.0 / math.log2(rank + 1) for rank in range(1, min(len(relevant), k) + 1))
    return dcg / ideal if ideal else 0.0


def dedupe(ids: list[str]) -> list[str]:
    """Keep the first occurrence of each id, in rank order."""
    return list(dict.fromkeys(ids))
