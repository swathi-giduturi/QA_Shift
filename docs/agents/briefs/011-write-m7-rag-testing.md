# Write M7 RAG testing

- Launched: 2026-11-24 09:51 UTC
- Model: session default
- Agent type: fork

## Brief

````text
You are a content-writing fork. Task: write module M7 (RAG testing, Phase 2) for QA Shift in /Users/coschool/Documents/Manual_2_AI_QA.

Read first: content/course.yaml (m7 lesson list and the full lesson id list, which you need for the dataset), content/CONTENT_GUIDE.md, docs/API.md (Phase 2 section: /api/search, /api/course-tutor/ask, rag_* bug flags), content/lessons/m3/m3-l5.md (embeddings, so you build on it).

Write exactly: content/lessons/m7/m7-l1.md ... m7-l5.md, content/lessons/m7/m7-lab.md, content/quizzes/m7.yaml (10 questions, pass_mark 7), and content/datasets/retrieval_golden.jsonl. Create folders as needed. Touch nothing else.

Coverage: 7.1 RAG pipeline layer by layer (ingest, chunking strategies and sizes, embeddings vs keyword/BM25 vs hybrid, vector DB, top-k, reranking, prompt assembly, generation); QA Shift course search uses BM25 over ~120-word chunks. 7.2 retrieval metrics with plain-Python implementations: precision@k, recall@k, hit rate, MRR, nDCG (binary relevance), how to build a golden set of query -> relevant lesson ids. 7.3 generation metrics: faithfulness/groundedness (claims supported by contexts), answer relevancy, context precision/recall, citation correctness; how to check with rules, embedding similarity, or an LLM judge (/api/judge). 7.4 failure modes: bad chunking, stale index, missing documents, conflicting documents, no-answer questions, lost in the middle, prompt injection via documents (defensive framing), each mapped to a test and to rag_stale_index / rag_small_chunks / rag_ignore_context. 7.5 RAGAS concepts and a minimal Illustrative example (tell learners to check current RAGAS docs for exact APIs), plus an end-to-end eval report layout. Lab 8 "Evaluate QA Shift course search": using retrieval_golden.jsonl compute recall@5 and MRR via /api/search, faithfulness checks on /api/course-tutor/ask (word-overlap support check per sentence against contexts, plus optional /api/judge), then rerun with each rag_* flag and report which metric catches which bug; solutions in <details>. retrieval_golden.jsonl: 25 lines, each {"id","query","relevant_lessons":[lesson ids]}, queries phrased like a learner would ask, relevant ids chosen by reading the actual lesson files under content/lessons (m0..m4 exist; m5, m6 may appear while you work, ignore them); include ~6 queries whose answers live in m3/m4 so rag_stale_index is detectable, and 2 no-answer queries with "relevant_lessons": []. Lessons 600-900 words. Report files written and any uncertainty.
````
