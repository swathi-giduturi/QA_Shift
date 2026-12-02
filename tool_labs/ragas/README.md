# RAGAS lab: retrieval and faithfulness for the course tutor

[RAGAS](https://github.com/explodinggradients/ragas) 0.4.4 scores the course tutor
(`POST /api/course-tutor/ask`, which returns the `contexts` it gave the model) against the 36
questions in `content/datasets/retrieval_golden.jsonl`.

| Metric | Kind | What it measures here |
|---|---|---|
| `IDBasedContextPrecision` | Deterministic | Share of retrieved lesson ids that are in `relevant_lessons` |
| `IDBasedContextRecall` | Deterministic | Share of `relevant_lessons` that were retrieved |
| `Faithfulness` (`ragas.metrics.collections`) | Model-graded | Share of the answer's statements supported by the contexts |

The two golden samples with no relevant lessons (`no-answer-*`) are left out of the retrieval
means, since recall is undefined for them.

The faithfulness judge is `llama3.2` in Ollama, reached through the OpenAI SDK with
`base_url=http://localhost:11434/v1` and RAGAS's `llm_factory`. It uses instructor's
`JSON_SCHEMA` mode, which makes Ollama constrain the output to the schema. In the default
mode the 3B model returned the JSON schema itself instead of an answer, and RAGAS failed.

| File | What it is |
|---|---|
| `rag_eval.py` | `evaluate()` and a CLI with `--limit`, `--faithfulness N`, `-k` |
| `smoke.py` | All 36 samples for retrieval, one for faithfulness |

## Setup

```bash
uv sync --extra tools
ollama pull llama3.2          # only for faithfulness
uv run qa-shift               # the app under test, port 8000 (another terminal)
```

## Run

```bash
uv run python -m tool_labs.ragas.smoke
uv run python -m tool_labs.ragas.rag_eval --faithfulness 5      # faithfulness on 5 samples
uv run python -m tool_labs.ragas.rag_eval --faithfulness 0 -k 8 # retrieval only, 8 contexts
```

RAGAS analytics are switched off (`RAGAS_DO_NOT_TRACK=true`).

## Expected output

Clean app, demo provider. Retrieval takes about 10 s (the demo latency is most of it);
faithfulness takes 10-35 s per sample on a laptop:

```
RAGAS on /api/course-tutor/ask: 36 golden samples (42.5 s)
  mean IDBasedContextPrecision 0.52
  mean IDBasedContextRecall    0.779
  mean Faithfulness            0.688 (on 1 samples)
  (2 no-answer samples have no relevant lessons and are left out of the means)
  recall miss testing-ai-vs-ai-testing: wanted ['m0-l2'], got ['m3-l2', 'm4-l4', 'm2-l1', 'm4-l2']
  ...
PASS
```

With `QA_SHIFT_LAB_BUGS=rag_stale_index` (modules M3 and M4 missing from the index) the mean
recall drops; `tests/test_tool_labs.py` checks that it does.

## Known limitations

- ID-based precision counts unique ids, so four chunks from one relevant lesson score 1.0 and
  hide that the other three slots were wasted. Compare with chunk-level metrics in Lab 8.
- `IDBasedContextPrecision` and `IDBasedContextRecall` come from RAGAS's older metric API
  (`ragas.metrics`); the newer `ragas.metrics.collections` has no ID-based metrics yet.
  The lab silences their deprecation warnings.
- Faithfulness from a 3B judge is noisy: the demo tutor copies sentences straight from the
  contexts, yet scored 0.69 on `assert-equals-ai` because the judge split the answer into
  statements it then could not match. Run it on several samples and read the statements
  before trusting a number.
- Faithfulness is skipped (NaN) for refused answers and empty contexts.
