# Group navigation into menus

- Launched: 2026-11-26 17:10 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Small UI task in QA Shift, a FastAPI course app at /Users/coschool/Documents/Manual_2_AI_QA (queue item Q1 in docs/WORK_QUEUE.md).

The top navigation in qa_shift/templates/base.html now has 19 links and wraps to two rows. Group it into a compact nav that fits one row on desktop:
- Learn: Course, Paths, Placement, Ask the course, Tools
- Practise: Playground, Agent, Coach, Secure tutor, Grader, Performance, Test generator, Synthetic data
- Operate: Traces, Monitor
- Lab mode (single link)
Use accessible disclosure menus (button with aria-expanded, keyboard and Escape support, close on outside click) in plain JS in qa_shift/static/app.js and CSS in qa_shift/static/style.css using existing tokens. Highlight the group of the current page. At phone width collapse into one menu button. Keep every existing nav data-testid attribute on its link (tests and labs rely on them) and add data-testid for each group button.

Read only base.html, app.js, style.css and any test that references nav testids (grep for "nav-"). Run `uv run pytest -q` (all must pass). Do not restart the server on port 8000. Report in five lines: files changed, tests result, anything not verified.
````
