# QA Shift vs free AI QA courses: gap analysis

Research date: 2026-11-26. About 40 free offerings were checked on their own pages by two research
helpers. "Unverified" means a page blocked automated reading or did not state the fact. Prices and
"free" status change: DeepLearning.AI says its courses are free only "for a limited time during the
platform beta".

## 1. What exists for free

### Aimed at testers

| Offering | Free status | Length | Hands-on | Covers |
|---|---|---|---|---|
| ISTQB CT-AI v2.0 syllabus (AI Testing) | Syllabus free, exam paid | 3-day course equivalent | No (in free form) | ML basics, AI quality characteristics, data testing, model testing, ML development testing, some GenAI red teaming |
| ISTQB CT-GenAI v1.1 syllabus (Testing with Generative AI) | Syllabus free, exam paid | Not stated | No | GenAI basics, prompt engineering for testing, GenAI risks, LLM-powered test infrastructure, adopting GenAI in test teams |
| Test Automation University: Intro to Testing ML Models | Free | Not stated | Yes (Colab) | ML basics, behavioural testing, adversarial attacks, fairness, ML in production |
| Test Automation University: Playwright and Agentic AI | Free | Not stated | Yes | AI for testing: Playwright MCP planner, generator, healer, agentic flows |
| Evidently AI: LLM evaluations for AI builders | Free | 3 weeks, 10 tutorials | Yes | Eval methods, LLM judges, app testing, RAG evaluation, adversarial testing |
| Evidently AI: LLM evaluations for product teams | Free | 7 emails | No | Eval concepts, judges, safety, observability |
| Katalon, Tricentis, testRigor academies | Free status unverified | Up to ~7 h | Tool-based | AI for testing inside each vendor's tool |
| Ministry of Testing free items | Mixed, unverified | Not stated | Unknown | MCP for testers, AI-written tests (paid courses go deeper) |

### Aimed at developers and ML engineers (usable by testers)

| Offering | Free status | Length | Hands-on | Covers |
|---|---|---|---|---|
| DeepLearning.AI short courses: Evaluating AI Agents; Red Teaming LLM Applications; Automated Testing for LLMOps; Quality and Safety for LLM Applications; Building and Evaluating Advanced RAG; Safe and Reliable AI via Guardrails; NeMo Agent Toolkit reliability | Free for now | 1-3 h each | Most yes | Agent evals, red teaming, CI evals, hallucination and leakage, RAG triad, guardrails |
| DeepLearning.AI: Evaluating and Improving Agentic Applications | Unclear (certificate paid) | 15 h | Yes | Requirements to test cases, trustworthy test sets, validating judges, trajectories, regression tests from production failures |
| LangChain Academy: Intro to Agent Observability and Evaluations | Free | 7.5 h | Yes | Tracing, datasets, evaluators, experiments, human feedback, online evaluation, dashboards (LangSmith) |
| Anthropic prompt evaluations (GitHub, archived) | Free (API cost) | 9 notebooks | Yes | Code-graded, model-graded and human-graded evals, promptfoo |
| Hugging Face Agents course; LLM course; evaluation guidebook | Free | Weeks / reading | Partly | Agents, LLM internals, benchmarks, judges, reproducibility |
| Microsoft: Generative AI for Beginners; AI Agents for Beginners; Responsible GenAI on Learn | Free | 21 + 18 lessons | Yes | Prompting, RAG, agents, security basics, harm measurement |
| Microsoft AI Red Teaming 101 + Playground Labs | Free (API cost) | 10 episodes, 12 labs | Yes, practice targets | Direct and indirect injection, multi-turn attacks, PyRIT automation |
| AI Red Team Academy (community) | Free | 60-80 h stated | Yes, 8 Docker labs | Injection, RAG and vector attacks, multi-agent exploitation, supply chain, model extraction |
| Google Machine Learning Crash Course | Free | Not stated | Yes | ML basics, metrics, embeddings, LLM intro, fairness |
| Arize University, Langfuse Academy, OWASP GenAI learning, promptfoo and DeepEval docs | Free | Short or reading | Varies | Eval basics, tracing, red-team configuration, OWASP risks |

### What the free landscape looks like

- No single free course covers testing AI end to end for testers. Learners must stitch together
  5-10 developer courses, each 1-15 hours.
- Most free material is written for Python developers and ML engineers, not for testers.
- Certification exists (ISTQB CT-AI, CT-GenAI) but its free form is theory only.
- Practice targets are rare: only Microsoft's red-teaming labs and the community AI Red Team Academy
  give a system to attack, and both are security-only.
- Topics no free course covered well: statistics for non-deterministic testing, performance and cost
  testing, career and interview preparation. CI eval gates appear only in one short course.

## 2. Coverage matrix

Legend: Deep = dedicated module with hands-on; Some = a lesson or a section; Light = mentioned; - = absent.
Columns are the strongest free options per area plus QA Shift.

| Topic | ISTQB CT-AI | ISTQB CT-GenAI | TAU (ML + agentic) | Evidently applied | DLAI shorts (combined) | LangChain Academy | MS red-team labs | **QA Shift** |
|---|---|---|---|---|---|---|---|---|
| Bridge for manual / Java testers (mindset, Python, pytest) | Light | Light | Light | - | - | - | - | **Deep** (M0, M1, M1B) |
| ML basics and classic metrics | Deep | Light | Some | - | - | - | - | **Deep** (M2) |
| Testing classic ML models and training data | Deep | - | Some | - | Light | - | - | Some (M2 only) |
| LLM internals (tokens, sampling, context) | - | Some | - | - | Light | - | Light | **Deep** (M3) |
| Prompt engineering for testers | - | Deep | - | - | Light | Some | - | **Deep** (M4) |
| Eval datasets and metrics | Some | - | Some | Deep | Deep | Deep | - | **Deep** (M5, M6) |
| LLM-as-judge and judge validation | - | - | - | Deep | Deep | Some | Some | **Deep** (5.4, Lab 6) |
| Statistics for non-deterministic testing | - | - | - | - | - | - | - | **Deep** (3.3, 5.6, 16.3) |
| RAG testing | - | - | - | Some | Some | - | - | **Deep** (M7) |
| Agent testing (trajectories, tools) | - | - | - | Light | Deep | Some | - | **Deep** (M8, M9) |
| Multi-agent testing | - | - | - | - | Light | - | - | **Deep** (M10) |
| Security and red teaming | Some | Some | Some | Some | Deep | - | Deep | **Deep** (M11) |
| Bias, toxicity, responsible AI, regulation | Deep | Some | Some | - | Some | - | - | **Deep** (M12) |
| Performance, rate limits, caching, cost | - | - | - | - | Light | - | - | **Deep** (M13) |
| Observability and tracing | - | - | Light | Some | Some | Deep | - | **Deep** (M14) |
| Monitoring, drift, online evals, feedback | - | - | Light | Some | Some | Deep | - | **Deep** (M15) |
| CI eval gates and release strategies | - | - | - | - | Some | Light | - | **Deep** (M16) |
| AI for testing (generation, self-healing, agentic UI) | - | Deep | Deep | - | - | - | - | Some (M17, conceptual for MCP) |
| Mutation testing of generated tests | - | - | - | - | - | - | - | **Deep** (17.3, Lab 18) |
| Career, portfolio, interviews | - | - | - | - | - | - | - | **Deep** (M18) |
| Integrated practice system with planted defects | - | - | - | - | - | - | Security only | **Deep** (46 lab bugs, mystery capstone) |
| Real tools run hands-on (DeepEval, promptfoo, Phoenix, LangSmith, PyRIT, Giskard) | - | - | Playwright | Evidently | Yes | LangSmith | PyRIT | Light (mostly Illustrative) |
| Real LLM behaviour in labs | - | - | Yes | Yes | Yes | Yes | Yes | **- (demo model only)** |
| Video | - | Companion videos | Yes | Yes | Yes | Yes | Yes | - |
| Certificate or graded assessment | Exam (paid) | Exam (paid) | Yes | Expired | Paid | No | No | Quizzes only |

## 3. Where QA Shift stands

**Breadth:** wider than any single free offering. It is the only one found that covers all 15 topic
areas, plus a bridge from Java and manual testing, plus a career module.

**Depth:** deeper than every free option except two narrow cases: ISTQB CT-AI is deeper on testing
classic ML models and training data, and the community AI Red Team Academy is deeper on offensive
security (supply chain, model extraction).

**Size:** about 575,000 words and 255 hours. That is 15-200 times the length of the free courses.
This is both the biggest strength and the biggest adoption risk (see section 5).

**Verification:** every free course found is published, reviewed by its provider and run against
real models. QA Shift is drafted with AI help, unreviewed by a human expert, unpiloted, and every lab
runs only on an offline demo model.

## 4. The best parts

1. **Built for testers, not adapted from developer material.** Every module maps new ideas to
   TestNG, REST Assured, Cucumber, Jira and bug reports. No free course does this.
2. **One practice system for the whole course.** The app itself is the system under test, with 46
   planted defects across tutor, RAG, judge, agents, guardrails, performance, monitoring, CI and
   test generation. Free courses either build a throwaway demo per lesson or offer security-only
   targets.
3. **The mystery-mode capstone.** Finding hidden defects in an unfamiliar AI system, scored without
   revealing answers, is a realistic skills assessment no free course offers.
4. **Statistics for non-deterministic testing.** Repro rates, Wilson intervals, runs needed, flaky
   gates, the CI gate false-alarm analysis. This is absent from all free material found and is
   exactly where testers coming from deterministic testing get stuck.
5. **The full production loop.** Observability, online evals, drift, alerting, CI gates and
   canary releases are taught as one chain. Free courses cover pieces (LangChain Academy is the
   closest), not the chain.
6. **Honesty built into the content.** Lessons label illustrative numbers, use the app's real
   weaknesses as teaching examples, and record findings in a backlog.

## 5. What we missed or under-cover

| # | Gap | Who covers it | Impact |
|---|---|---|---|
| G1 | **Real-model practice.** All labs use the demo model; learners never see real variance, real hallucinations, real jailbreak success | Every developer course | High: the core skill is judging real model behaviour |
| G2 | **Real tools hands-on.** DeepEval, promptfoo, RAGAS, Phoenix or Langfuse, PyRIT and Giskard are mostly described, marked Illustrative, not run | DLAI, LangChain Academy, Anthropic, Microsoft | High: job posts name these tools |
| G3 | **Testing classic ML models and training data.** Data quality and pipeline testing, labelling quality, robustness and adversarial examples for non-LLM models, ML development testing | ISTQB CT-AI chapters 5-7, TAU ML course | Medium-high: many AI QA roles still test classifiers and recommenders |
| G4 | **Certification alignment.** No mapping to ISTQB CT-AI v2.0 or CT-GenAI learning objectives, no exam-prep path | ISTQB syllabi | Medium-high: employers in India and Europe ask for ISTQB |
| G5 | **Course length and pathing.** 255 hours with one linear path; no placement test, no short core path, no "skip Python if you know it" | Free courses are 1-15 h | High for adoption: working testers abandon long courses |
| G6 | **Hands-on agentic UI testing and MCP.** Playwright MCP planner, generator and healer; testing an MCP server | TAU Playwright + Agentic AI, Katalon, Microsoft agents lesson 11 | Medium: fast-growing area of AI for testing |
| G7 | **Multimodal and voice.** Image, document, speech and voice-agent testing | DLAI W&B (image), DeepEval (voice agents) | Medium and growing |
| G8 | **Offensive depth.** AI supply chain, model extraction, vector-database attacks, guardrail frameworks (Guardrails AI, NeMo Guardrails) run hands-on | AI Red Team Academy, DLAI Guardrails | Medium |
| G9 | **Video and short formats.** All text; no walkthrough videos or 10-minute summaries | All developer courses | Medium: learning preference and accessibility |
| G10 | **Graded labs and certificates.** Quizzes exist, but labs are not auto-checked and there is no completion certificate | TAU, DLAI (paid), testRigor | Medium |
| G11 | **Model selection and benchmarks.** Reading public benchmarks, choosing a model for a product, evaluating fine-tuned models | HF evaluation guidebook, DLAI | Low-medium |
| G12 | **Java options.** Every lab is Python; testers at Java shops get no guidance on Java tooling | None found either | Low (no free course offers it) but a differentiator |
| G13 | **Text-to-SQL and data agents.** Testing agents that query databases | DLAI Building and Evaluating Data Agents | Low-medium |

## 6. Recommendations to make the course structure better

Ordered by value for effort.

1. **DONE 2026-11-26. Add learning paths and a placement test (fixes G5).** Keep all content, but publish:
   - a **Core path** of about 60-70 hours: selected lessons from Phases 0-2 plus 9.1-9.2, 11.2, 14.3,
     16.1 and the capstone;
   - **Specialist tracks**: Agents (M8-M10), Security and responsible AI (M11-M12), Production
     (M13-M16), AI for testing (M17);
   - a 20-question **placement quiz** that lets Python-literate testers skip M1 and M1B;
   - an "Essentials" box (10-minute summary) at the top of each lesson.
   This needs course.yaml fields (path tags) and small UI changes, not new lessons.
2. **Add a real-model track (fixes G1).** Make Ollama the recommended provider for labs where it
   matters (3.3, Lab 4, Lab 5, Lab 6, Lab 8, 11.2, Lab 12), verify each lab once on Ollama, and add a
   "what changed on a real model" note to each. Close backlog items 1-2.
3. **Add a Tool Labs module (fixes G2).** Five free, open-source labs run against QA Shift: DeepEval
   (tutor rules), promptfoo (prompt regression and red-team mode), RAGAS (course search),
   Arize Phoenix or Langfuse self-hosted (traces from the app), PyRIT or Giskard (secure tutor).
4. **Add a module on testing classic ML models and data (fixes G3, helps G4).** Data validation,
   labelling quality, slice metrics, robustness and adversarial inputs, model and data drift, ML
   pipeline testing. Add a small classifier service to the app as its practice target.
5. **Publish a certification map (fixes G4).** One appendix lesson mapping ISTQB CT-AI v2.0 and
   CT-GenAI chapters to QA Shift lessons, with the gaps filled by item 4.
6. **Link curated free companions per module.** Instead of rebuilding everything, point each
   module to the best free external course for a second view: for example M9 to DeepLearning.AI
   Evaluating AI Agents, M11 to Microsoft's red-teaming labs, M14-M15 to LangChain Academy,
   M7 to DeepLearning.AI Advanced RAG, M17 to TAU Playwright and Agentic AI. Verify links yearly.
7. **Extend M17 with hands-on MCP and agentic UI testing (fixes G6)**, and add one lesson each on
   multimodal and voice testing (G7) and on guardrail frameworks and supply-chain risk (G8).
8. **Auto-check labs and issue completion records (fixes G10).** Each lab ships a `check.py` that
   verifies the learner's artefacts; completion of quizzes, labs and capstone produces a printable
   record.
9. **Short videos later (G9).** Record 5-10 minute walkthroughs for the core path only.

## 7. Before publishing anything

The comparison is only as strong as the content's accuracy. The free courses are reviewed by their
providers; QA Shift is not yet. Priorities from docs/BACKLOG.md still apply first: human expert
review (item 4), a pilot with 2-3 learners (item 5), real-model verification (items 1-2), and
checking citations and dates written from memory (items 20, 46, 51, 65).
