# Rewrite M7 RAG testing deeply

- Launched: 2026-11-24 18:17 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
Rewrite one course module to a deeper standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it exactly. Also read the "Phase 2 features" section at the end of docs/API.md (/api/search, /api/course-tutor/ask, rag_* lab bugs).

Module M7 "RAG testing" (Phase 2, module folder m7). Files:
- content/lessons/m7/m7-l1.md (7.1 How RAG works, layer by layer): ingestion and parsing, chunking strategies and sizes with trade-offs, embeddings vs keyword (BM25) vs hybrid retrieval, vector stores, top-k, reranking, prompt assembly, generation, citations; what can fail at each layer; QA Shift's course search is BM25 over about 120-word chunks.
- content/lessons/m7/m7-l2.md (7.2 Testing retrieval): building a golden set (query to relevant ids), precision@k, recall@k, hit rate, MRR, nDCG with plain-Python implementations and worked numbers, chunk-level vs document-level relevance, slicing by query type, synonym and paraphrase weaknesses of keyword search, measuring against /api/search.
- content/lessons/m7/m7-l3.md (7.3 Testing generation: faithfulness and relevancy): claim extraction and support checking, answer relevancy, context precision and context recall, citation correctness, checking with rules, similarity and a judge (/api/judge), limits of each, the rag_ignore_context bug.
- content/lessons/m7/m7-l4.md (7.4 RAG failure modes): bad chunking, stale index, missing documents, duplicate and conflicting documents, no-answer questions, lost in the middle, retrieval that is right while generation is wrong and the reverse, indirect prompt injection through documents (defensive framing), freshness and access control; map each to a test and to rag_stale_index, rag_small_chunks, rag_ignore_context.
- content/lessons/m7/m7-l5.md (7.5 RAGAS and end-to-end RAG evals): RAGAS concepts and a minimal Illustrative example (check current docs, pin versions), what end-to-end vs component evals each catch, an eval report layout, cost of judged metrics, regression on index rebuilds.
- content/lessons/m7/m7-lab.md (Lab 8 Evaluate QA Shift course search): using content/datasets/retrieval_golden.jsonl compute recall@5 and MRR via /api/search, faithfulness checks on /api/course-tutor/ask, then rerun with each rag_* flag and report which metric catches which bug; solutions in <details>.
- content/quizzes/m7.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions.

content/datasets/retrieval_golden.jsonl: you may extend it but keep the format, keep the 2 no-answer queries and keep at least 6 queries whose relevant lessons are in m3/m4; tests/test_phase2_features.py requires overall hit rate at k=5 of at least 0.7 and a lower m3/m4 hit rate under rag_stale_index. Lessons in m0-m4 were rewritten recently, so re-check every relevant_lessons entry against current lesson text.

At the end also run the full suite `uv run pytest -q` (not only test_content) and make sure it passes.
````
