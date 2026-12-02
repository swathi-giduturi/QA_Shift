# RAG eval report: QA Shift course search and course tutor

Header: date 2026-11-27, QA Shift demo provider and model qa-shift-demo-1, prompt version rag-v1, index of 148 lessons and
4,705 chunks of 120 words, golden set retrieval_golden.jsonl (36 queries, 34 answerable, 2 no-answer), lab bugs none.

## Retrieval

hit@5 0.824, recall@5 0.794, MRR 0.755 over 34 queries. The M3/M4 slice has hit@5 0.769 (n=13). The paraphrase slice
is too small (n=5) to quote its gap with confidence.

## Generation

34 answered, 0 refused. Faithfulness 1.0, citation precision 0.701, fragment rate 0.101.

## No-answer

One no-answer query is answered on the healthy app (the infrastructure question). Layer: generation, because a
retrieval score threshold cannot separate it from real queries.

## Top issues

1. Generation: the tutor answers a no-answer question. Gate with an xfail test until fixed.
2. Retrieval: paraphrase queries miss more often; add queries to the golden set.
3. Indexing: nothing gates the number of lessons in the index except test_rag.py.

## Bug runs

- rag_stale_index: index lessons fell and the M3/M4 hit rate collapsed; faithfulness unchanged.
- rag_small_chunks: chunk_words fell to 25 and the fragment rate jumped; hit rate barely moved.
- rag_ignore_context: faithfulness fell and refusals rose; every retrieval metric is the same as the baseline.
