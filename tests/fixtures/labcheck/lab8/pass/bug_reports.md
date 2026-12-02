# Bug reports

## rag_stale_index

Title: Course search index is missing modules M3 and M4.
Layer: indexing (a partial index build).
Moved: index lessons and the M3/M4 hit@5, from 0.769 to a much lower value. Examples: temperature-zero, few-shot, prompt-injection.
Did not move: faithfulness, because the tutor stays faithful to the wrong lessons, so a faithfulness-only gate passes.

## rag_small_chunks

Title: Chunks are about 25 words, so answers become fragments.
Layer: chunking.
Moved: index chunk_words and the fragment rate, from about 0.1 to above 0.5. Examples: confusion-matrix, tokens-cost.
Did not move: hit rate barely changes and faithfulness stays 1.0, so the average hides the change.

## rag_ignore_context

Title: Retrieved context is left out of the tutor prompt.
Layer: prompt assembly (generation).
Moved: faithfulness fell below 0.5 and answerable questions were refused. Examples: eval-sample-fields, few-shot.
Did not move: every retrieval metric is identical to the baseline, which is why retrieval metrics alone miss it.
