# Who this course is for

QA Shift is for working testers who want to move into AI QA: testing products built on large
language models, retrieval, agents and classic ML models.

## The learner we designed for

You are a good fit if most of these are true:

- You have tested software for a living, manually, with automation, or both.
- You know the usual QA ideas: test cases, boundary values, regression, bug reports, test plans, CI.
- You may have used Selenium with Java and Cucumber. The lessons map new ideas to those tools.
- You have little or no AI background. You do not know how a language model works, and you have
  not tested one.
- You can give the course regular time: about 60 hours for the core path, about 301 for everything.

## What you need before you start

| Area | Needed | If you do not have it |
|---|---|---|
| Testing experience | About a year or more of hands-on testing | Learn testing basics first; this course does not teach them |
| Reading code | Able to read a short script in any language | Phase 0 teaches the Python you need from scratch |
| Python | Not required | Modules m1 and m1b teach Python and pytest for testers |
| Maths and statistics | School-level arithmetic and percentages | The few statistics used (rates, confidence intervals, agreement scores) are taught where they appear |
| Machine learning | Not required | Phase 1 starts from zero |
| Command line | Able to open a terminal and run a command you are given | `STARTUP_GUIDE.md` gives each command |
| English | Comfortable reading technical English | All lessons are in English |

## What you need on your machine

- A laptop with macOS, Linux or Windows, 8 GB of memory or more, and about 2 GB of free disk space.
- Git, Python 3.11 or newer, and the `uv` tool. See `STARTUP_GUIDE.md`.
- No paid account and no API key. The built-in demo model is enough for every lab.
- Optional: 16 GB of memory and a few more GB of disk if you want the labs that run real local models.

The labs' Windows PowerShell commands were written but not run on Windows, so expect to adjust one
or two.

## Who can skip parts

The placement quiz (20 questions) checks Python, pytest and ML basics, and marks the lessons you
can skip. As a guide:

| If you already | You can probably skip |
|---|---|
| Write Python tests with pytest | Most of Phase 0 (m1, m1b) |
| Know train/test splits, precision and recall | The first half of Phase 1 (m2) |
| Have built or tested an LLM feature | Skim Phase 1, start properly at Phase 2 |

## Who this is not for

- People new to testing. The course assumes you already think like a tester.
- People who want to become ML engineers or data scientists. You will test models, not design
  or train large ones. Fine-tuning is explained but not practised.
- People looking for a certificate. The record page is your own record. The course maps its
  lessons to the ISTQB CT-AI and CT-GenAI syllabuses so you can prepare for those exams separately.
- Teams wanting a tool tutorial only. Tools (DeepEval, promptfoo, RAGAS, Phoenix, PyRIT) have
  labs, but the course teaches the testing ideas first and the tools second.

## What you can do at the end

- Write evaluation datasets and automated checks for an LLM feature, and say how sure the result is.
- Test retrieval, agents and multi-agent flows, and tell which layer a failure comes from.
- Run a small red-team exercise, test guardrails, and report findings safely.
- Test a classic ML model and its data: validation, slices, calibration, drift, pipeline.
- Set up monitoring checks and a CI gate for an AI feature.
- Use AI to help with testing, and measure whether the generated tests are any good.

## Paths

| Path | Hours | For |
|---|---|---|
| Core | about 60 | The shortest route to being useful on an AI QA team |
| Tracks (evals, agents, security, production, foundations, AI for testing, career) | varies | Going deeper in one area after the core |
| Full | about 301 | Everything, including the reference module and tool labs |

Time labels are estimates from lesson length and stated practice time. They have not yet been
checked with real learners.
