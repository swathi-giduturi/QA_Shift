# Write Phase 1 M2+M3 lessons

- Launched: 2026-11-24 09:31 UTC
- Model: session default
- Agent type: fork

## Brief

````text
You are a content-writing fork. Task: write modules M2 (ML and GenAI fundamentals) and M3 (LLM internals for testers) for the QA Shift app in /Users/coschool/Documents/Manual_2_AI_QA.

Read first: content/course.yaml (m2, m3 lesson lists), content/CONTENT_GUIDE.md, docs/API.md.

Write exactly these files and nothing else:
- content/lessons/m2/m2-l1.md ... m2-l4.md, m2-lab.md
- content/lessons/m3/m3-l1.md ... m3-l7.md, m3-lab.md
- content/quizzes/m2.yaml and content/quizzes/m3.yaml (8-10 questions each, pass_mark 7)

Content notes: you are an experienced AI QA engineer; be technically accurate but plain. M2: map of AI/ML/DL/GenAI; train/validation/test splits, leakage, overfitting; confusion matrix, precision, recall, F1, accuracy trap on imbalanced data, threshold trade-offs, tied to tester intuition (false positives/negatives); training vs fine-tuning vs inference and where QA fits. M2 lab: compute metrics in plain Python then pandas for a provided spam-classifier results table, choose a threshold. M3: tokens (rough 3/4-word rule, non-English and code cost more tokens, use /api/tokens/estimate as illustration and the provider's token counting for real counts); context window and truncation/lost-in-the-middle bugs; sampling (temperature, top_p, seed, max_tokens; temperature 0 is not a determinism guarantee; note that current Claude models reject temperature/top_p and expose an effort setting instead, while Ollama supports them — the Playground shows warnings); messages and roles, statelessness, history; embeddings and cosine similarity with a small numpy-free Python cosine function, uses in RAG and semantic checks, limits; structured output (JSON schemas, pydantic validation) and tool calling concepts, test ideas, /api/tutor/classify and its 502 on bad JSON; why models hallucinate, knowledge cutoff, model versions, pin versions, model cards. M3 lab: use the Playground page and /api/playground/run + Python to measure distinct outputs, similarity, latency, tokens across temperatures and runs; log 20 runs to CSV; compare demo vs Ollama optionally. Do not invent numbers about real models. Lessons 500-900 words. Do not edit any other file. Report back files written and any uncertainty.
````
