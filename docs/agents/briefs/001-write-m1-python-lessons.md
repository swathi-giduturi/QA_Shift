# Write M1 Python lessons

- Launched: 2026-11-24 09:31 UTC
- Model: session default
- Agent type: fork

## Brief

````text
You are a content-writing fork. Task: write module M1 (Python for Java testers) for the QA Shift app in /Users/coschool/Documents/Manual_2_AI_QA.

Read first: content/course.yaml (module m1 lesson list), content/CONTENT_GUIDE.md (format, voice, callout/exercise/details markup, quiz YAML), docs/API.md (app endpoints learners can call).

Write exactly these files and nothing else:
- content/lessons/m1/m1-l01.md ... m1-l11.md and m1-lab1a.md (ids/titles per course.yaml)
- content/quizzes/m1.yaml (8-10 questions, pass_mark 7)

Content notes: Java-vs-Python side-by-side comparisons; uv as primary setup (venv+pip alternative); 1.6 includes a short pydantic intro (validate a JSON dict); 1.8 covers pathlib, json, JSONL, csv, pandas groupby, python-dotenv secrets and .gitignore; 1.9 uses requests/httpx with timeouts against the QA Shift API (/api/health, /api/course, /api/lessons/{id}); 1.10 async with httpx.AsyncClient + asyncio.gather calling /api/llm/generate several times in parallel, measuring wall time; 1.11 calls POST /api/llm/generate on the local QA Shift app (demo provider, no key needed) and optionally Ollama directly. Lab 1A: Python katas over a provided eval-results JSONL (you write the sample data inline in the lab), e.g. pass rate per tag, worst samples, latency p95, write CSV report; give solutions in <details>. Every code sample must be correct Python 3.12. Keep each lesson 500-900 words. Do not edit any other file. Report back the list of files written and anything you were unsure of.
````
