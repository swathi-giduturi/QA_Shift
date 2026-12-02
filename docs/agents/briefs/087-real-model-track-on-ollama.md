# Real-model track on Ollama

- Launched: 2026-11-26 17:14 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
Queue item R1 for QA Shift, a FastAPI course app at /Users/coschool/Documents/Manual_2_AI_QA. Read the R1 row in docs/WORK_QUEUE.md first; it is your task. The course owner approved installing Ollama with Homebrew and downloading the llama3.2 model (about 2 GB). The machine has 16 GB RAM, ample disk, and Homebrew at /opt/homebrew/bin/brew.

## Steps
1. Install and start: `brew install ollama`; start `ollama serve` in the background (log to a file in your scratch dir); `ollama pull llama3.2`. If any step fails or needs a password, stop and report it; do not try alternatives that download other software.
2. Read qa_shift/llm/ollama.py, qa_shift/llm/__init__.py, qa_shift/config.py, and the "implementation notes" sections in docs/API.md, then start a second app instance on another port with `QA_SHIFT_PROVIDER=ollama QA_SHIFT_PORT=8100 QA_SHIFT_DB=<scratch db>` (never touch the learners' server on 8000).
3. Exercise every model-backed feature on Ollama: tutor (lesson and course tutor), stream, classifier, judge and compare, grader, study agent, coach, secure tutor, test generator. Where the real model breaks the app (non-JSON output, extra text around JSON, timeouts, missing fields), make the provider side robust: tolerant JSON extraction, retries with a clear limit, longer timeouts for Ollama, clear error messages. Do not change demo-model behaviour or any lab-bug behaviour; existing tests must still pass. Where a feature cannot work well on a small model, document the limitation in a new "Real-model notes" section at the end of docs/API.md and in README.md.
4. Add tests/test_ollama.py marked `ollama` (register the marker): one smoke test per feature against an in-process app with provider ollama; skip the whole module automatically when Ollama is not reachable at OLLAMA_URL.
5. Measure on the real model and add an "On a real model" section (labelled with model name, Ollama version and date, and "results will differ on other models") near the end of each of: content/lessons/m3/m3-l3.md, m11/m11-l2.md, m3/m3-lab.md (Lab 4), m4/m4-lab.md (Lab 5), m5/m5-lab.md (Lab 6), m7/m7-lab.md (Lab 8), m9/m9-lab.md (Lab 10), m11/m11-lab.md (Lab 12). Each section: what you ran (commands in a code block), the measured numbers next to the demo-model numbers the lesson already gives (variance and distinct outputs across temperatures; tutor refusal rate; injection success rate on the secure tutor; judge agreement with the lab's gold labels; retrieval and faithfulness on the course tutor; agent rule pass rates; red-team block and leak rates), and two or three sentences on what a tester should learn from the difference. Keep attack strings inside code blocks. Keep each section under about 500 words. Do not change the rest of those lessons.
6. Finish: `uv run pytest -q` must pass with Ollama running and with it stopped (stop it only for that check, then leave it running for learners). Leave the app on 8000 untouched; stop your 8100 instance.

## Report (short)
Install result and versions; provider fixes made; features that work and limitations; test counts in both modes; the headline real-model numbers per lesson section; anything you could not do.
````
