<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Every QA Shift module has one or two free outside resources listed below as a second view. Use them to hear the same idea from another teacher, not to replace the module.
- Each row says whether the page was fetched and whether the page itself states that it is free. Rows marked Unverified were not confirmed.
- "Free" often means "free for now" or "free to read, paid to run". DeepLearning.AI short courses were free during a platform beta, and the model APIs used in many labs cost money.
- Research date is 2026-11-27. Pages move, get archived and start charging, so check a link before you plan around it.
- Prefer a companion that matches the module's problem (for example agent evaluation for module m9) over a general course.

**Do this now:** Pick the module you are working on, open its first companion link, and spend 10 minutes noting one idea the companion explains differently from QA Shift.
</div>

QA Shift is long, but it is not the only free material on AI testing. This reference lesson pairs every module, from m0 to m18 plus the capstone, with the best one or two free external courses or resources found in the research behind `docs/COMPETITIVE_ANALYSIS.md`. Each entry was fetched on the research date to confirm that the page exists and what it says about price. Most of the courses are written for developers, so use them as a second view on a topic you have just practised in the QA Shift app.

**By the end you can:**

- Choose an external companion for any QA Shift module and say why.
- Judge a "free" claim: what is free, what needs an account, what costs money to run.
- Re-verify a link and record what you found.

**Time:** about 60 minutes: 15 minutes of reading and a 45-minute exercise (the exercise is the real use of this lesson).

## How the entries were checked

- **Research date: 2026-11-27.** Each URL below was fetched on that date by an automated reader that summarises the page.
- **Verified** means the page loaded and itself states that the item is free (or is public documentation or an open-source repository).
- **Page verified, price not stated** means the page loaded but did not say whether it costs money. Do not assume.
- **Unverified** means the page could not be read, or a key claim (such as free access) is not shown on the page.
- A reader summary can be wrong. Open the link yourself before you commit hours to it.
- "Free for now" for DeepLearning.AI means the page says access is free for a limited time during its platform beta. Graded assignments and certificates need a paid plan.
- Where a course needs model API calls, the course may be free and your practice may still cost money.

## The table

| Module | Companion (best 1 to 2) | URL | Free status (checked 2026-11-27) | Why it helps |
|---|---|---|---|---|
| m0 Mindset shift | Evidently AI: LLM evaluations course (7 emails) | https://www.evidentlyai.com/llm-evaluations-course | Verified: page says 100% free. It describes a seven-day email format for non-coders. A certificate quiz deadline on the page has passed. | Gives a short non-coder view of why LLM evaluation differs from classic testing |
| m1 Python for Java testers | The Python Tutorial (python.org) | https://docs.python.org/3/tutorial/ | Verified: public documentation, no sign-in. Price not stated on the page. | The official tutorial for programmers new to Python, a second view on m1 lessons |
| m1b pytest in depth | pytest documentation: Get started | https://docs.pytest.org/en/stable/getting-started.html | Verified: public documentation. Price not stated on the page. | The source of truth for fixtures, `pytest.approx` and `pytest.raises` taught in m1b |
| m2 ML and GenAI fundamentals | Test Automation University: Intro to Testing Machine Learning Models | https://testautomationu.applitools.com/testing-machine-learning-models/ | Verified: page shows "Enroll Now - Free". Seven chapters, taught by Carlos Kidman. Duration not stated. | A tester-led course that also touches CT-AI chapter 5 and 6 topics |
| m2 (second) | Google Machine Learning Crash Course | https://developers.google.com/machine-learning/crash-course | Page verified, price not stated on the page. Covers regression, classification, data, overfitting, embeddings, LLMs, fairness. | A broad ML primer with exercises for the metrics in m2-l3 |
| mlt Testing classic ML models and data | Test Automation University: Intro to Testing Machine Learning Models | https://testautomationu.applitools.com/testing-machine-learning-models/ | Same page as the m2 row (not re-checked separately). | A second view on testing a trained model and its data, the topic of lessons 2.5 to 2.11 |
| m3 LLM internals for testers | Hugging Face LLM Course | https://huggingface.co/learn/llm-course/chapter1/1 | Verified: page says completely free and without ads. Chapters on Transformers, tokenizers, datasets and fine-tuning. | Shows tokenizers and models in code, a second view on m3-l1 |
| m4 Prompt engineering for testers | Anthropic: Prompt engineering interactive tutorial | https://github.com/anthropics/courses/tree/master/prompt_engineering_interactive_tutorial | Verified: public repository. **Archived and read-only.** Uses an older model, so some answers will differ. Running it needs API access, which may cost money. | Nine chapters of exercises on structure, examples and avoiding hallucinations |
| m4 (second) | Microsoft: Generative AI for Beginners | https://github.com/microsoft/generative-ai-for-beginners | Verified: public repository, MIT license, 21 lessons. | Includes prompt-engineering lessons from another vendor's view |
| m5 Evaluation fundamentals | Anthropic: Prompt evaluations (9 lessons) | https://github.com/anthropics/courses/tree/master/prompt_evaluations | Verified: public notebooks. Archived and read-only. Needs API access to run. | Covers human-graded, code-graded and model-graded evals plus promptfoo |
| m5 (second) | Hugging Face blog: Let's talk about LLM evaluation | https://huggingface.co/blog/clefourrier/llm-evaluation | Page verified, free to read (no price shown). The longer evaluation guidebook repository says it is no longer maintained and points to a newer copy at huggingface.co/spaces/OpenEvals/evaluation-guidebook, which was not fetched (unverified). | Explains benchmarks, human judges and model judges |
| m6 Functional testing of LLM features | DeepEval documentation | https://deepeval.com/docs/getting-started | Verified: described as an open-source LLM eval package. A hosted platform (Confident AI) is separate and optional. | Pytest-style LLM tests, the style m6-lab uses |
| m6 (second) | promptfoo documentation | https://www.promptfoo.dev/docs/intro/ | Verified: open-source CLI and library for evals and red teaming. Red-team generation may use hosted services. | Config-driven checks you can compare with DeepEval |
| m7 RAG testing | DeepLearning.AI: Building and Evaluating Advanced RAG | https://www.deeplearning.ai/short-courses/building-evaluating-advanced-rag/ | Free for now: about 2 h 5 min, beginner. Graded quiz needs a paid plan. | Teaches the RAG triad (context relevance, groundedness, answer relevance) |
| m7 (second) | Ragas documentation | https://docs.ragas.io/en/stable/ | Page verified. The page did not state a license or price. | Library for retrieval and generation metrics used in m7-l5 |
| m8 Agent internals | Hugging Face AI Agents Course | https://huggingface.co/learn/agents-course/unit0/introduction | Verified: free enrollment and free certification, self-paced (about 3 to 4 hours a week per chapter). | Agent theory and frameworks, a second view on the agent loop |
| m8 (second) | Microsoft: AI Agents for Beginners | https://github.com/microsoft/ai-agents-for-beginners | Verified: public repository, MIT license, 18 lessons. | Lesson-by-lesson agent design patterns |
| m9 Agent testing | DeepLearning.AI: Evaluating AI Agents | https://www.deeplearning.ai/short-courses/evaluating-ai-agents/ | Free for now: 2 h 41 min, 15 video lessons. Graded assignment needs a paid plan. | Tracing agent steps and evaluating components, a direct match to m9-l1 and m9-l2 |
| m10 Multi-agent systems testing | Microsoft: AI Agents for Beginners | https://github.com/microsoft/ai-agents-for-beginners | Verified as a repository (see m8). **Unverified:** whether it has a lesson on multi-agent testing; the page lists topics such as AutoGen and Semantic Kernel only. | Closest free design material found. No dedicated free multi-agent testing course was found |
| m11 Security and red teaming | DeepLearning.AI: Red Teaming LLM Applications | https://www.deeplearning.ai/short-courses/red-teaming-llm-applications/ | Free for now: 1 h 39 min, taught by Giskard staff, beginner. Graded quiz and certificate need a paid plan. | Manual and automated red teaming of a chatbot |
| m11 (second) | Microsoft AI Red Teaming 101 and Playground Labs | https://learn.microsoft.com/en-us/security/ai-red-team/training | Verified: 10 episodes. The labs repository (github.com/microsoft/AI-Red-Teaming-Playground-Labs) is MIT-licensed with 12 challenges, needs Docker and an Azure OpenAI or OpenAI key. API use may cost money. | Direct, indirect and multi-turn attacks you can practise on targets |
| m12 Responsible AI | DeepLearning.AI: Safe and reliable AI via guardrails | https://www.deeplearning.ai/short-courses/safe-and-reliable-ai-via-guardrails/ | Free for now: 1 h 42 min, 10 video lessons, 1 graded assignment. | Input and output guards for hallucination and PII, a match to m12-l3 |
| m12 (second) | Microsoft Learn: Implement a responsible generative AI solution in Microsoft Foundry | https://learn.microsoft.com/en-us/training/modules/responsible-ai-studio/ | Page verified (9 units, about 45 minutes). The page did not state a price, and the exercise uses a Foundry portal, which may need an Azure account. | Plan, map, measure and mitigate harms |
| m13 Performance and cost | Anthropic API docs: Rate limits | https://platform.claude.com/docs/en/api/rate-limits | Verified: public documentation. Using the API costs money. | A real example of RPM, input and output token limits, retry-after and caching effects. This is documentation, not a course; no free course on LLM load and cost testing was found |
| m14 Observability and tracing | LangChain Academy: Introduction to Agent Observability and Evaluations | https://academy.langchain.com/courses/intro-to-langsmith | Verified: listed as free, 43 lessons, about 7.5 hours of video. Uses LangSmith, a vendor product. | Tracing, datasets, evaluators and monitoring end to end |
| m14 (second) | Langfuse documentation | https://langfuse.com/docs | Verified: open source and self-hostable per the page. | A self-hostable tracing tool to compare with the QA Shift trace pages |
| m15 Monitoring and online evals | LangChain Academy (production sections) | https://academy.langchain.com/courses/intro-to-langsmith | Verified as above. The same course covers online evaluation, automations and dashboards. | The closest free match to m15 |
| m15 (second) | DeepLearning.AI: Quality and Safety for LLM Applications | https://www.deeplearning.ai/short-courses/quality-safety-llm-applications/ | Free for now: 2 h 16 min, 7 video lessons, beginner. | Hallucination, jailbreak and leakage checks and monitoring over time |
| m16 Evals in CI/CD | DeepLearning.AI: Automated Testing for LLMOps | https://www.deeplearning.ai/short-courses/automated-testing-llmops/ | Free for now: 1 h 12 min, intermediate. Uses CircleCI. | Rules-based and model-graded evals run in CI |
| m16 (second) | promptfoo documentation | https://www.promptfoo.dev/docs/intro/ | Verified (see m6). The page says it can run in CI/CD, for example through a GitHub Action. | A config you can wire into your own gate |
| m17 AI for testing | Test Automation University: Playwright and Agentic AI | https://testautomationu.applitools.com/playwright-agentic-ai-test-frameworks/ | Page verified (nine chapters, Rex Jones II). **Free status not shown on the page:** "Enroll Now" leads to a login page. A search result reported it as free; treat as unverified. | Agentic UI test frameworks, a second view on m17-l5 |
| m17 (second) | ISTQB CT-GenAI syllabus (see lesson R.2) | https://isqi.org/ISTQB-Certified-Tester-Testing-with-Generative-AI-CT-GenAI/CT-GenAI | Page verified. The syllabus PDF is described as a free download; the exam costs money. | A structured list of what testers should know when using GenAI |
| m18 Your AI QA career | ISTQB CT-AI certification page | https://www.istqb.org/certifications/certified-tester-ai-testing-ct-ai | Page verified. Syllabus is free; the exam costs money. | A recognised credential employers ask for. **No free career or interview course was verified.** Ministry of Testing returned an access error (403), so its free items are unverified |
| Capstone | Microsoft AI Red Teaming Playground Labs | https://github.com/microsoft/AI-Red-Teaming-Playground-Labs | Verified: public repository, MIT license, 12 challenges. Needs Docker and a model API key. | Another system to attack, security-only, after you finish the QA Shift capstone |
| Capstone (second) | DeepLearning.AI: Evaluating AI Agents | https://www.deeplearning.ai/short-courses/evaluating-ai-agents/ | Free for now (see m9). | A concise review of agent evaluation before you write the final report |

## Links that failed or changed

The first attempt at some addresses did not work. These are recorded so the next verifier does not repeat the mistake.

| Item | What happened |
|---|---|
| `testautomationu.applitools.com/intro-to-testing-machine-learning-models/` | Returned 404. The working address is the one in the table. |
| `testautomationu.applitools.com/playwright-and-agentic-ai/` | Returned 404. The working address is in the table. |
| `deeplearning.ai/.../safe-reliable-ai-via-guardrails/` | Returned a server error. The `safe-and-reliable-ai-via-guardrails` address loaded. |
| ISTQB page for CT-GenAI | Returned a server error on fetch. The ISQI page was used instead. |
| `learn.microsoft.com/.../introduction-ai-red-teaming/` | Returned 404. The training page in the table loaded. |
| `github.com/Azure/PyRIT` | Archived on 2026-03-27 (per the page) and moved to `github.com/microsoft/PyRIT`. Use the new address for the red-team tool. |
| Anthropic `courses` repository | Archived and read-only since 2026-09-15 (per the page). Content still readable, but not updated. |
| Not checked | Katalon, Tricentis and testRigor academies, LangChain and Arize university pages other than those above, Langfuse Academy and Google MLCC pricing. Their free status stays unverified. |

## How to use a companion well

1. **Do the QA Shift lesson first.** The companion then reads as a second opinion, not the first explanation.
2. **Time-box it.** A two-hour course is a weekend, not a free evening. Pick the one video or chapter that matches the lesson.
3. **Record disagreements.** If the external course says something that contradicts a QA Shift lesson (a metric definition, a threshold), find the original source. Report the lesson problem in the QA Shift backlog.
4. **Check the model.** Many external notebooks were written for older models and APIs. Expect outputs that differ from the screenshots, and that is itself a testing lesson.
5. **Watch the bill.** Free course plus paid API equals a cost. Use the demo provider in QA Shift when you only need to see the idea.

## Misconceptions

| Belief | Reality |
|---|---|
| "Free" means the whole course costs nothing. | The course may be free while the API, the certificate or the hosted tool is not. |
| An archived repository is useless. | It still teaches the idea. It will not receive fixes, so expect outdated model names. |
| The companion replaces the module. | None of them is written for testers moving from Java and Selenium. They are second views. |
| A link that worked last month still works. | The checks here show moved, archived and failing addresses within one research pass. |

## Interview questions

<details markdown="1">
<summary>You must recommend a free course on agent evaluation to a colleague. How do you check it is suitable?</summary>

Open the course page, confirm that it states the price and what is paywalled, check the duration and level against the colleague's background, and check the date and model versions. Then run one lesson yourself before recommending it.
</details>

<details markdown="1">
<summary>A free course's notebook gives different output from the video. Is the course wrong?</summary>

Not necessarily. Model versions and provider behaviour change. Check the model name used, rerun several times, and note the variance. This is the same non-determinism that QA Shift teaches in module m3.
</details>

## Key takeaways

- Every module now has at least one named free second view, except that module m10 and module m18 have no verified dedicated course.
- Read the price line on the page itself. "Free for now", "free to read" and "free to run" are different things.
- Link checks expire. Record the date, and repeat them at least once a year.

<div class="exercise" markdown="1">
### Exercise R.3 · 45 min

1. Pick three rows from the table that are relevant to your next three weeks of study.
2. For each, open the URL and fill in your own record with: date, page loads (yes or no), the exact sentence on the page about price, duration, and the name of the model or tool version it uses.
3. Compare your record with the table. Write down any difference (a new price, an archived banner, a new version).
4. Take the one-hour companion with the best fit and do its first lesson. Write three bullets: one idea it shares with QA Shift, one it explains differently, and one it does not cover that QA Shift does.

<details markdown="1">
<summary>Show an example record</summary>

Date 2026-12-02. Page loads: yes. Price sentence: "Course access is free for a limited time during the platform beta." Duration 1 h 39 min. Tool: Giskard open-source library. Difference from the table: none. Shared idea: prompt injection against a chatbot. Different: it automates the attacks with a library, while QA Shift m11 starts by hand. Not covered: the course says nothing about canary tokens in the secure tutor.
</details>
</div>
