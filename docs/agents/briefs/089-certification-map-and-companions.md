# Certification map and companions

- Launched: 2026-11-26 22:24 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Queue item Q2 for QA Shift, a course app at /Users/coschool/Documents/Manual_2_AI_QA. Read the Q2 row in docs/WORK_QUEUE.md (your task), then docs/drafts/REWRITE_BRIEF.md and content/CONTENT_GUIDE.md (format rules, including the Essentials box at the top of every lesson and balanced quiz options). docs/COMPETITIVE_ANALYSIS.md lists the free courses already researched with their URLs; start from it.

Build a reference module:
- Add to content/course.yaml, inside the existing phase p6 after the capstone module, a module `ref` (code REF, title "Certification and free companions", weeks "Any time") with three lessons: ref-l1 "ISTQB CT-AI v2.0 map", ref-l2 "ISTQB CT-GenAI map", ref-l3 "Free companion courses by module", each about 60 minutes. Also add `ref` to the `full` path's module list. Do not change anything else in course.yaml.
- ref-l1 and ref-l2: map each syllabus chapter (and the learning objectives you can verify from the official or accredited pages) to QA Shift lessons by id and title, mark gaps (for example CT-AI chapters on input-data and ML-model testing, which a later queue item will add), give exam-prep advice (format, how to practise with QA Shift labs), and state clearly that QA Shift is not ISTQB-accredited.
- ref-l3: for every QA Shift module m0 to m18 and the capstone, name the best one or two free external courses or resources as a second view, with URL, free status and a one-line reason; fetch each page to verify it still exists and is free; mark anything unverified; add the research date.
- content/quizzes/ref.yaml: 12 scenario questions, pass_mark 9, balanced options.
These are reference lessons: the v2 depth structure can be adapted (tables instead of incidents where that serves the reader), but each lesson needs the Essentials box and ends with an exercise block.

Finish with `uv run pytest -q` passing (Ollama tests may skip). Do not restart the server on port 8000. Report briefly: files changed, number of mappings, links verified vs unverified, gaps found.
````
