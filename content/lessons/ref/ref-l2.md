<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- QA Shift is not ISTQB-accredited and does not prepare you for the CT-GenAI exam by itself. It overlaps with several chapters, and this lesson shows which.
- CT-GenAI has 5 chapters. Chapter 2 on prompt engineering is the biggest, and QA Shift teaches prompting in module m4 and AI-assisted testing in module m17.
- Gaps in QA Shift: multimodal prompts, prompt chaining and meta-prompting, energy use, shadow AI and adoption roadmaps.
- The ISQI page states a 40-question, 60-minute multiple-choice exam with a 65% pass mark. Confirm the figures with your exam provider.
- Verify the syllabus version. This map uses the v1.0 text, and v1.1 (effective 2026-04-27) is described as a minor update.

**Do this now:** Take one real requirement from your work, write a prompt with role, context, instruction, input data, constraints and output format, and run it five times in the QA Shift app or any chat tool. Note what changes between runs.
</div>

The ISTQB Certified Tester Specialist Level in Testing with Generative AI (CT-GenAI) is about using generative AI as a tester: prompting, judging the output, managing the risks and introducing it in a team. That is the reverse of most of QA Shift, which teaches testing AI products, so the overlap is smaller and sits mainly in modules m3, m4, m11, m12 and m17. This reference lesson maps the syllabus to QA Shift lessons and gives exam advice.

**By the end you can:**

- Name the five CT-GenAI chapters and what each one examines.
- Find the QA Shift lesson that supports a learning objective, or see that none does.
- Plan study that uses QA Shift labs for the hands-on parts and other sources for the gaps.
- State plainly that QA Shift is not ISTQB-accredited.

**Time:** about 60 minutes: 25 minutes of reading and a 35-minute exercise.

## What this lesson is and is not

<div class="callout warn" markdown="1">
**QA Shift is not accredited by ISTQB or by any ISTQB member board.** Finishing the course gives you no CT-GenAI certificate or exam credit. Only an ISTQB-recognised exam provider issues the certificate. This map is an independent study aid.
</div>

Sources and limits of this map:

- **Syllabus text.** The learning objectives below come from the CT-GenAI syllabus v1.0 PDF (page footers dated 25/07/2025, with some pages still marked BETA) hosted on a third-party mirror, atsqa.org, which was the readable copy available on 2026-11-27. The ISQI page https://isqi.org/ISTQB-Certified-Tester-Testing-with-Generative-AI-CT-GenAI/CT-GenAI says version 1.1 is effective from 2026-04-27 and is a minor update to v1.0. **Objective codes and wording may differ slightly in v1.1. Check the official PDF before you rely on a row.**
- **Chapter titles** are confirmed on the ISQI page and agree with the v1.0 PDF.
- **Exam format** is quoted from the ISQI page. The BCS page for the same certificate gives the pass mark as 31 of 46, which does not match a 40-question exam. This lesson treats the pass mark as unconfirmed.
- **The ISTQB page for CT-GenAI returned a server error** when fetched, so it was not used.

## The syllabus at a glance

| Ch. | Title | Syllabus time (min) | Examinable LOs | Hands-on objectives |
|---|---|---|---|---|
| 1 | Introduction to Generative AI for Software Testing | 100 | 6 | 2 |
| 2 | Prompt Engineering for Effective Software Testing | 365 | 10 | 14 |
| 3 | Managing Risks of Generative AI in Software Testing | 160 | 9 | 4 |
| 4 | LLM-Powered Test Infrastructure for Software Testing | 110 | 5 | 3 |
| 5 | Deploying and Integrating Generative AI in Test Organizations | 80 | 7 | 1 |
| | **Total** | **815 (13.6 hours)** | **37** | **24** |

Time is in the v1.0 syllabus. K-levels are K1 (recall), K2 (understand) and K3 (apply). Six objectives are K3: GenAI-2.2.1 to GenAI-2.2.5 and GenAI-3.1.2. Hands-on objectives (HO) are not examinable. Compared with CT-AI, this syllabus is far more applied: five of its six K3 objectives are about using prompts for test tasks.

## The map, chapter by chapter

Status key: **Covered** (a QA Shift lesson teaches the skill), **Partial** (related skill taught, a named part missing), **Gap** (not taught). The same caution as lesson R.1 applies: this is a judgement, not an official crosswalk.

### Chapter 1: Introduction to GenAI for software testing (100 min)

| LO | Objective (short) | QA Shift lessons | Status |
|---|---|---|---|
| GenAI-1.1.1 | Types of AI: symbolic, classical ML, deep learning, GenAI | m2-l1 AI, ML, deep learning and GenAI: the map | Covered |
| GenAI-1.1.2 | Basics of GenAI and LLMs | m3-l1 Tokens and tokenizers; m3-l2 Context windows and truncation bugs; m3-l3 Sampling | Covered |
| HO-1.1.2 | Practise tokenization and token counts | m3-l1 Tokens and tokenizers | Covered |
| GenAI-1.1.3 | Foundation, instruction-tuned and reasoning LLMs | m2-l1; m3-l2 | Partial |
| GenAI-1.1.4 | Multimodal LLMs and vision-language models | None | Gap |
| HO-1.1.4 | Prompt a multimodal LLM with text and an image | None | Gap |
| GenAI-1.2.1 | LLM capabilities for test tasks | m17-l1 Generating test cases from requirements; m17-l2 AI-written test code and how to review it | Covered |
| GenAI-1.2.2 | Interaction models for GenAI in testing | m17-l5 Agentic and AI-assisted UI testing; m4-l1 Anatomy of a prompt | Partial |

### Chapter 2: Prompt engineering for effective software testing (365 min)

| LO | Objective (short) | QA Shift lessons | Status |
|---|---|---|---|
| GenAI-2.1.1 | Structure of test prompts (role, context, instruction, input, constraints, output format) | m4-l1 Anatomy of a prompt | Covered |
| HO-2.1.1 | Identify prompt components in examples | m4-l1 | Covered |
| GenAI-2.1.2 | Core techniques: prompt chaining, few-shot, meta-prompting | m4-l2 Zero-shot, few-shot and step-by-step prompts (few-shot yes; chaining and meta-prompting are not taught) | Partial |
| HO-2.1.2a, HO-2.1.2b | Observe and identify techniques | m4-l2 | Partial |
| GenAI-2.1.3 | System prompts vs user prompts | m3-l4 Messages and roles; m4-l1 | Covered |
| GenAI-2.2.1 | GenAI for test analysis (K3) | m17-l1 Generating test cases from requirements | Partial |
| HO-2.2.1a, HO-2.2.1b | Acceptance criteria from a wireframe; chaining with human verification | m17-l1 (text requirements only) | Partial |
| GenAI-2.2.2 | GenAI for test design and implementation (K3) | m17-l1; m17-l2; m17-l4 Synthetic test data and its traps | Covered |
| HO-2.2.2a, HO-2.2.2b, HO-2.2.2c | Case generation from stories; Gherkin few-shot; prioritising with chaining | m17-l1; m17-lab Grade the test generator | Partial |
| GenAI-2.2.3 | GenAI for automated regression testing (K3) | m17-l2; m17-l5 | Partial |
| HO-2.2.3a, HO-2.2.3b | Keyword-driven scripts; test report analysis | m17-l2 | Partial |
| GenAI-2.2.4 | GenAI for test control and monitoring (K3) | None | Gap |
| HO-2.2.4 | Observe AI-prepared monitoring metrics | None | Gap |
| GenAI-2.2.5 | Select the right prompting technique for a task (K3) | m4-l2; m4-l3 Prompts are code | Partial |
| HO-2.2.5 | Select and apply techniques | m4-l2 | Partial |
| GenAI-2.3.1 | Metrics for judging GenAI results on test tasks | m17-l1; m17-l3 Mutation testing: measuring generated tests | Covered |
| HO-2.3.1 | Observe metrics on a test task | m17-lab | Covered |
| GenAI-2.3.2 | Techniques to evaluate and refine prompts | m4-l3 Prompts are code; m5-l1 Anatomy of an eval | Covered |
| HO-2.3.2 | Evaluate and optimise a prompt | m4-l3; m4-lab Break the QA Shift AI Tutor | Covered |

Chapter 2 is where QA Shift differs most in emphasis. The syllabus asks how a tester uses prompts to get test artefacts. QA Shift asks how to measure the quality of what comes back (module m17), which is the harder skill but not the same exam question.

### Chapter 3: Managing risks of GenAI in software testing (160 min)

| LO | Objective (short) | QA Shift lessons | Status |
|---|---|---|---|
| GenAI-3.1.1 | Define hallucinations, reasoning errors and biases | m3-l7 Why models hallucinate, and model versions; m12-l1 Bias and fairness testing | Covered |
| GenAI-3.1.2 | Identify hallucinations, reasoning errors and biases in output (K3) | m3-l7; m7-l3 Testing generation: faithfulness and relevancy; m17-l2 | Covered |
| HO-3.1.2a, HO-3.1.2b | Experiment with hallucinations and reasoning errors | m3-l7; m4-lab (the `tutor_wrong_fact` lab bug) | Covered |
| GenAI-3.1.3 | Mitigation techniques | m3-l7; m7-l3; m12-l3 Guardrails: design and testing | Partial |
| GenAI-3.1.4 | Mitigate non-deterministic behaviour | m3-l3 Sampling: temperature, top_p and seeds; m5-l6 Statistics for evals | Covered |
| GenAI-3.2.1 | Data privacy and security risks of GenAI in testing | m11-l4 Data leakage, privacy and canaries | Covered |
| GenAI-3.2.2 | Examples of privacy and vulnerability issues | m11-l2 Prompt injection, direct and indirect; m11-l4 | Covered |
| GenAI-3.2.3 | Mitigation strategies for privacy and security | m11-l4; m14-l4 Observability tools and privacy in logs | Covered |
| HO-3.2.3 | Spot risks in a case study | m11-lab Red-team the secure tutor | Covered |
| GenAI-3.3.1 | Energy use and environmental impact | None (m13-l5 covers cost, not energy) | Gap |
| HO-3.3.1 | Calculate energy and CO2 with a simulator | None | Gap |
| GenAI-3.4.1 | Regulations, standards and frameworks | m12-l4 Regulation and governance for testers | Covered |

### Chapter 4: LLM-powered test infrastructure (110 min)

| LO | Objective (short) | QA Shift lessons | Status |
|---|---|---|---|
| GenAI-4.1.1 | Architecture of LLM-powered test infrastructure | m8-l1 The agent loop; m17-l5 Agentic and AI-assisted UI testing | Partial |
| GenAI-4.1.2 | Retrieval-augmented generation | m7-l1 How RAG works, layer by layer | Covered |
| HO-4.1.2 | Experiment with RAG for a test task | m7-lab Evaluate QA Shift course search | Partial |
| GenAI-4.1.3 | LLM-powered agents automating test processes | m8-l1; m8-l2 Tools, tool calling and MCP; m17-l5 | Covered |
| HO-4.1.3 | Observe an agent automating a task | m8-lab Trace the QA Shift study agent | Covered |
| GenAI-4.2.1 | Fine-tuning for test tasks | m2-l4 Training, fine-tuning and inference | Partial |
| HO-4.2.1 | Observe a fine-tuning example | None | Gap |
| GenAI-4.2.2 | LLMOps | m2-l4; m16-l2 Versioning prompts, datasets and models; m14-l1 What to log for LLM features | Partial |

### Chapter 5: Deploying GenAI in test organizations (80 min)

| LO | Objective (short) | QA Shift lessons | Status |
|---|---|---|---|
| GenAI-5.1.1 | Risks of shadow AI | None | Gap |
| GenAI-5.1.2 | Define a GenAI strategy for testing | m18-l4 Your first 90 days in an AI QA role | Partial |
| GenAI-5.1.3 | Criteria for selecting LLMs and SLMs | None | Gap |
| HO-5.1.3 | Estimate recurring cost of a test task | m13-l5 Cost budgets and load testing | Partial |
| GenAI-5.1.4 | Phases of GenAI adoption | None | Gap |
| GenAI-5.2.1 | Skills testers need for GenAI | m0-l3 Map your skills to AI QA; m18-l1 AI QA roles and how teams hire | Covered |
| GenAI-5.2.2 | Cultivating AI skills in a team | m18-l4 | Partial |
| GenAI-5.2.3 | Shifts in test processes and responsibilities | m0-l2 Testing AI vs AI for testing; m18-l1 | Partial |

### Summary of the mapping

| Result | Count |
|---|---|
| Rows mapped | 55 |
| Covered | 25 |
| Partial | 20 |
| Gap | 10 |

Rows may combine hands-on objectives that share a lesson, for example HO-2.2.2a to HO-2.2.2c, so row counts are lower than the 61 objective codes in the syllabus (37 examinable plus 24 hands-on).

The gaps are multimodal prompting, prompt chaining and meta-prompting (inside a Partial row), energy use, test monitoring with GenAI, fine-tuning practice, shadow AI, model selection criteria and the adoption roadmap. Several of them (model selection, benchmarks) appear in the gap list of `docs/COMPETITIVE_ANALYSIS.md` and may be added later.

## Exam preparation advice

### Format

| Item | Value | Source |
|---|---|---|
| Questions | 40 multiple-choice | ISQI page (BCS page also says 40) |
| Duration | 60 minutes, plus 25% for non-native English speakers | ISQI page |
| Passing score | 65% on the ISQI page. The BCS page says 31 of 46, which conflicts. Treat as unconfirmed. | ISQI, BCS |
| Syllabus version | v1.1 effective 2026-04-27 | ISQI page |

Entry requirements, price and retake rules are set by the exam provider. Look at the provider's page. QA Shift does not state them.

### A study plan that uses QA Shift

1. **Read the official syllabus.** Chapter 2 holds 365 of the 815 syllabus minutes, so give it about 45% of your study time.
2. **Practise prompting for test tasks.** Do the exercises in m4-l1 to m4-l3, then repeat them with a requirement from your own work. The K3 questions ask which technique fits a task, so write down why you chose it.
3. **Learn the three named techniques you will not find in QA Shift.** Find definitions of prompt chaining and meta-prompting in the syllabus and try each on one user story.
4. **Use m17 as your hands-on source for chapter 2 and chapter 3.** The generator labs show you hallucinated APIs, tautological assertions and missing negative cases, which are the failure modes chapter 3 asks you to recognise.
5. **Add the missing chapters from other sources.** For energy and shadow AI, read the syllabus sections closely, because there is no QA Shift fallback.
6. **Take official sample exams.** The ISTQB site hosts a CT-GenAI Sample Exam A for v1.0 (questions PDF). ISQI says sample questions for v1.1 exist. Look for the set that matches your exam version.

### Practising with QA Shift

| Syllabus skill | QA Shift activity |
|---|---|
| Prompt structure (GenAI-2.1.1) | Rewrite a vague prompt into the six components, then compare outputs over five runs |
| Hallucination identification (GenAI-3.1.2) | Turn on the `tutor_wrong_fact` lab bug (see the Content guide) and find the false statement |
| Test generation quality (GenAI-2.2.2) | Run the test generator in m17-l1 and check the type counts against the requirement |
| Privacy risk (GenAI-3.2.1) | Work through m11-l4 and decide which of your own test inputs you would never paste into a hosted model |
| RAG (GenAI-4.1.2) | Search the course in m7-lab and list what the retriever returned |

### Common exam traps

- **Picking the cleverest technique.** For a task with a fixed format, few-shot prompts beat clever chaining. Pick the simplest technique that satisfies the task.
- **Treating AI output as a finished test.** Every K3 question assumes human review. Answers that skip verification are usually wrong.
- **Confusing hallucination with bias.** A false fact is a hallucination. A systematic skew across groups is bias. The syllabus separates them from reasoning errors too.
- **Using QA Shift terms in place of syllabus terms.** The exam uses syllabus vocabulary, such as foundation, instruction-tuned and reasoning models.

## Misconceptions

| Belief | Reality |
|---|---|
| "QA Shift covers CT-GenAI because it is about generative AI." | QA Shift mostly tests GenAI products. CT-GenAI is mostly about using GenAI as a testing tool. The overlap is real but partial. |
| "The v1.0 map is current." | v1.1 became effective on 2026-04-27. Compare the objective list before you rely on this table. |
| "Hands-on objectives are examined." | The syllabus lists them as not examinable, though the exam assumes you did them. |

## Interview questions

<details markdown="1">
<summary>How do you use GenAI in your testing without trusting it blindly?</summary>

Give the model structured prompts with role, context, constraints and output format. Treat every generated test as a draft, review it against the requirement, measure its quality (for example with mutation testing, m17-l3) and never paste confidential data into a hosted model.
</details>

<details markdown="1">
<summary>What is shadow AI and why does it matter to a test team?</summary>

Shadow AI is staff using AI tools that the organisation has not approved. In a test team it can leak requirements, test data or code to a third party. The syllabus lists it as a risk to recall (GenAI-5.1.1).
</details>

## Key takeaways

- CT-GenAI has 5 chapters, 37 examinable objectives and 24 hands-on objectives in the v1.0 text, and v1.1 is a minor update.
- QA Shift covers the risk and tooling chapters well and the prompting and adoption chapters in part.
- QA Shift is not accredited. Use the official syllabus and sample exams for the exam.

<div class="exercise" markdown="1">
### Exercise R.2 · 35 min

1. Download the CT-GenAI syllabus from the ISTQB or your exam provider's page and check whether it is v1.0 or v1.1. Compare the Chapter 2 objective list with the table above and note any difference.
2. Choose one user story from your own work. Write three prompts for it: a zero-shot prompt, a few-shot prompt with two examples, and a two-step chain (step one lists conditions, step two writes cases for the conditions).
3. Run each prompt three times. For each result write down what was wrong, missing or invented.
4. Decide which technique you would use for this task and give the reason in two sentences.

<details markdown="1">
<summary>Show an example reflection</summary>

The zero-shot prompt returned plausible cases with invented field names. The few-shot prompt copied the format of my examples but missed a negative case. The chain found a missing condition in step one that I added by hand before step two. For a task where the condition list matters, I would use the chain and review the condition list myself.
</details>
</div>
