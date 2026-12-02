# Brief: add an Essentials box to lessons

Project: /Users/coschool/Documents/Manual_2_AI_QA (QA Shift course). Lessons are markdown files in
content/lessons/<module>/<lesson_id>.md. Each lesson is long (3,000-6,000 words). Learners on the
short core path need a 10-minute version at the top.

For each lesson file you are given:
1. Read the lesson (you may skip long code blocks).
2. Insert this block as the very first lines of the file, followed by one blank line, before the
   existing first paragraph. Change nothing else in the file.

```
<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- <key idea 1>
- <key idea 2>
- <key idea 3>
- <key idea 4, optional>
- <key idea 5, optional>

**Do this now:** <one concrete 5-10 minute task using the QA Shift app or a few lines of Python>
</div>
```

Rules:
- 100-200 words in the whole block. Plain, direct sentences, second person.
- Only facts that the lesson itself states. No new numbers, tools, claims or links.
- Each bullet is a takeaway a tester can act on, not a heading ("Run each case several times
  and report a rate, because one run tells you almost nothing", not "Sampling").
- The task must be one the lesson already describes or clearly supports, small enough for
  10 minutes, and must not need lab bugs, API keys or paid services.
- No emoji, no exclamation marks, no literal "TASK: " text, no attack strings, no insults, and no
  off-topic example questions (for example recipes) in the block.
- If a file already starts with `<div class="callout essentials"`, skip it.
- Do not edit any other file.

When done, run from the project root:
`uv run pytest -q tests/test_content.py`
It must pass. Report: files changed, any lesson where you were unsure a bullet is accurate.
