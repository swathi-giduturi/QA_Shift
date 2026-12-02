<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- QA Shift is not ISTQB-accredited and is not a CT-AI exam course. It teaches overlapping skills, and this lesson shows where they overlap.
- The CT-AI v2.0 syllabus has 7 chapters. Module M2B (lessons 2.5 to 2.11 and Lab 3B) now covers chapters 5 and 6 (input data testing, model testing) and most of chapter 7. The remaining gaps are neural networks, ML hardware and frameworks.
- The exam is 40 multiple-choice questions in 60 minutes, and the ISTQB page states a passing score of 29 points. Check the current figures before you book.
- Hands-on objectives (HO) are not examinable. K-level objectives are, so practise explaining and applying ideas, not only running tools.
- Use the status column (Covered, Partial, Gap) to plan which syllabus chapters to read from the official PDF.

**Do this now:** Open the free syllabus PDF, pick the five learning objectives marked Gap or Partial below that worry you most, and write one sentence for each saying what you would test and how.
</div>

The ISTQB Certified Tester AI Testing (CT-AI) certificate is the credential employers most often name when they ask for AI testing skills. This lesson maps the v2.0 syllabus to QA Shift lessons so you can see what you already practise, what you must study elsewhere, and how to prepare for the exam. It is a reference lesson: tables replace the incident stories of the other lessons.

**By the end you can:**

- Name the seven CT-AI v2.0 chapters and what each one examines.
- Find the QA Shift lesson that supports a given learning objective, or see that none does yet.
- Plan exam preparation that combines the free syllabus, QA Shift labs and sample questions.
- Explain to an employer exactly what QA Shift does and does not certify.

**Time:** about 60 minutes, which is 25 minutes of reading and a 35-minute exercise.

## What this lesson is and is not

<div class="callout warn" markdown="1">
**QA Shift is not accredited by ISTQB or by any ISTQB member board.** Completing the course, its quizzes or its capstone does not give you a CT-AI certificate, exam credit or a claim to be "ISTQB trained". Only an ISTQB-recognised exam provider issues the certificate. This map is an independent study aid written by the QA Shift authors from the public syllabus.
</div>

Two cautions about the mapping itself:

- **It is a judgement, not an official crosswalk.** "Covered" means a QA Shift lesson teaches the same skill at roughly the same depth. It does not mean the lesson uses the syllabus wording or that reading it prepares you for every exam question on that objective.
- **Syllabi change.** The data below comes from the CT-AI v2.0 GA syllabus (release date 2026/04/17, 93 pages) read in November 2026. The chapter numbers, section titles and learning objective codes for chapters 3, 5, 6 and 7 were checked again against the PDF linked from the ISTQB page on 2026-11-27, when module M2B was added. Look at the ISTQB page for the current version before you rely on it.

## The syllabus at a glance

Source: the free CT-AI v2.0 syllabus PDF (hosted by ISTQB member boards, for example at atsqa.org) and the ISTQB certification page at https://www.istqb.org/certifications/certified-tester-ai-testing-ct-ai (fetched 2026-11-27).

| Ch. | Title | Syllabus time (min) | Examinable LOs | Hands-on objectives |
|---|---|---|---|---|
| 1 | Introduction to Artificial Intelligence | 120 | 8 | 0 |
| 2 | Quality Characteristics for AI-Based Systems | 45 | 3 | 0 |
| 3 | Machine Learning | 375 | 8 | 5 |
| 4 | Testing AI-Based Systems | 195 | 7 | 1 |
| 5 | Input Data Testing for Machine Learning Systems | 180 | 6 | 1 |
| 6 | Model Testing for Machine Learning Systems | 225 | 9 | 1 |
| 7 | Machine Learning Development Testing | 30 | 2 | 0 |
| | **Total** | **1,170 (19.5 hours)** | **43** | **8** |

Notes on reading the table:

- Syllabus time is the suggested training time for an accredited course, not the time you need to self-study.
- LO codes look like AI-3.3.1. The K-level (K2 understand, K3 apply) says how deep the exam asks. Only four objectives are K3: AI-3.3.1 (calculate metrics from a confusion matrix), AI-4.2.2 (red teaming), AI-5.1.5 (dataset constraint testing) and AI-6.1.5 (metamorphic testing).
- Codes starting HO- are hands-on objectives. The syllabus says they are not examinable. They still matter, because the exam questions assume you have done the work.
- The syllabus lists the Foundation Level certificate (CTFL) as the entry criterion for the exam.

## The map, chapter by chapter

Status key: **Covered** means a QA Shift lesson teaches the skill. **Partial** means related skills are taught but a specific part of the objective is not. **Gap** means no QA Shift lesson teaches it (as of this writing). Lesson ids and titles are from `course.yaml`. Learning objective text is shortened from the syllabus.

### Chapter 1: Introduction to AI (120 min)

| LO | Objective (short) | QA Shift lessons | Status |
|---|---|---|---|
| AI-1.1.1 | AI-based vs conventional systems | m0-l1 Why AI breaks assertEquals; m0-l2 Testing AI vs AI for testing | Covered |
| AI-1.1.2 | Narrow, general and super AI | m2-l1 AI, ML, deep learning and GenAI: the map | Partial |
| AI-1.1.3 | Types of AI technologies | m2-l1 AI, ML, deep learning and GenAI: the map | Covered |
| AI-1.1.4 | Generative AI | m2-l1; m3-l1 Tokens and tokenizers; m3-l7 Why models hallucinate, and model versions | Covered |
| AI-1.1.5 | Hardware choices for ML | None | Gap |
| AI-1.1.6 | Options for developing and hosting AI models | m2-l4 Training, fine-tuning and inference | Partial |
| AI-1.1.7 | ML development frameworks | None | Gap |
| AI-1.1.8 | Regulations and standards | m12-l4 Regulation and governance for testers | Covered |

### Chapter 2: Quality characteristics for AI-based systems (45 min)

| LO | Objective (short) | QA Shift lessons | Status |
|---|---|---|---|
| AI-2.1.1 | Classify behaviours by ISO/IEC 25059 characteristics | m0-l5 New kinds of bugs; m12-l1 Bias and fairness testing; m13-l1 Latency anatomy: TTFT, throughput, percentiles | Partial |
| AI-2.1.2 | AI in safety-related systems | m9-l5 Safety and excessive agency; m12-l4 Regulation and governance for testers | Partial |
| AI-2.2.1 | Acceptance criteria for AI-based systems | m5-l1 Anatomy of an eval; m16-l1 Eval gates and baselines; capstone-l2 Rubric and self-assessment | Partial |

QA Shift never teaches the ISO/IEC 25059 quality model by name. Its modules teach several of the characteristics one at a time (bias, security, performance, robustness), so read the syllabus table of characteristics once and file each QA Shift lesson under it.

### Chapter 3: Machine learning (375 min)

This is the longest chapter. QA Shift covers the workflow and the metrics well, and does not cover neural network internals.

| LO | Objective (short) | QA Shift lessons | Status |
|---|---|---|---|
| AI-3.1.1 | Forms of ML (supervised, unsupervised, reinforcement) | m2-l1 | Covered |
| AI-3.1.2 | The ML workflow | m2-l2 How models learn: data splits and overfitting; m2-l4; mlt-l7 Testing the ML pipeline (load, validate, split, featurize, fit, evaluate, package) | Covered |
| HO-3.1.3 | Create an ML model | m2-lab Score a classifier in Python (scores a given classifier); mlt-l7 and mlt-lab retrain the triage model by seed but do not build one from scratch | Partial |
| AI-3.1.4 | Pretrained models, fine-tuning, RAG | m2-l4; m7-l1 How RAG works, layer by layer | Covered |
| AI-3.2.1 | Data preparation activities | m2-l2; m1-l08 Files, JSON, CSV, pandas and secrets; mlt-l1 Data validation and schema contracts; mlt-l7 (imputation, featurisation, grouped split) | Covered |
| HO-3.2.2 | Perform data preparation | mlt-l1 (validate and profile a dataset; the app does the cleaning and featurisation, learners check it) | Partial |
| AI-3.2.3 | Training, validation and test sets | m2-l2 | Covered |
| AI-3.3.1 | Calculate metrics from a confusion matrix (K3) | m2-l3 Metrics testers already understand; m2-lab; mlt-l3 Metrics beyond accuracy, and slice analysis | Covered |
| HO-3.3.2 | Evaluate a model with selected metrics | m2-lab Score a classifier in Python; mlt-l3; mlt-lab Find the planted bugs in the triage model | Covered |
| HO-3.3.3 | Impact of model and dataset combinations | m2-l2; mlt-l2 (label-noise experiment); mlt-l7 (seed spread); one model type only | Partial |
| AI-3.4.1 | Structure of a deep neural network | m2-l1 | Partial |
| HO-3.4.2 | Implement a perceptron | None | Gap |
| AI-3.4.3 | Neural network coverage measures (neuron coverage) | None | Gap |

### Chapter 4: Testing AI-based systems (195 min)

| LO | Objective (short) | QA Shift lessons | Status |
|---|---|---|---|
| AI-4.1.1 | Testability of locked vs adaptive systems | m15-l3 Drift detection; m16-l2 Versioning prompts, datasets and models | Partial |
| AI-4.1.2 | Why a statistical approach is needed | m3-l3 Sampling: temperature, top_p and seeds; m5-l6 Statistics for evals; m16-l3 Flaky evals and statistical gates in CI | Covered |
| AI-4.1.3 | Test oracle problems and solutions | m0-l1; m0-l6 From test case to eval; m5-l1; m5-l3 Rule-based and similarity metrics (includes metamorphic checks); m5-l4 LLM-as-judge and its biases | Covered |
| AI-4.2.1 | How generative AI can be tested | m5-l1 to m5-l6; m6-l1 to m6-l4 | Covered |
| AI-4.2.2 | Implement red teaming for GenAI (K3) | m11-l5 Red-team process and tooling; m11-lab Red-team the secure tutor | Covered |
| HO-4.2.3 | Exploratory testing of an LLM with boundary value analysis | m4-l4 Breaking prompts on purpose; m4-lab Break the QA Shift AI Tutor | Partial |
| AI-4.3.1 | Test levels for ML systems | m16-l1 Eval gates and baselines; m1b-l18 Running tests in CI; mlt-l7 (pipeline component and system checks) | Partial |
| AI-4.3.2 | Risk-based testing for ML systems | m11-l1 Threat modelling LLM applications; capstone-l1 Capstone brief and deliverables | Partial |

### Chapter 5: Input data testing for ML systems (180 min)

Module M2B, "Testing classic ML models and data", teaches this chapter against the QA Shift defect triage model (`/api/ml/*`). Its lab plants data and pipeline defects for you to find.

| LO | Objective (short) | QA Shift lessons | Status |
|---|---|---|---|
| AI-5.1.1 | Approaches to reduce input data risk | mlt-l1 Data validation and schema contracts; m5-l2 Building an eval dataset | Covered |
| AI-5.1.2 | Test for bias | m12-l1 Bias and fairness testing; mlt-l3 (slice analysis by language); mlt-l5 (counterfactual checks across languages); the triage data has no protected attributes, so disparate impact on people is taught only in m12-l1 | Covered |
| AI-5.1.3 | Data pipeline testing | mlt-l7 Testing the ML pipeline: leakage, splits, reproducibility and skew; mlt-l1 (validation rules and error handling) | Covered |
| AI-5.1.4 | Test data representativeness | mlt-l1 (distribution comparison with chi-square); mlt-l6 Data and model drift | Covered |
| AI-5.1.5 | Apply dataset constraint testing (K3) | mlt-l1 (single-value, multi-value and comparison constraints) | Covered |
| AI-5.1.6 | Label correctness testing | mlt-l2 Labelling quality: agreement and label noise; m5-l5 Human evaluation and agreement | Covered |
| HO-5.1.7 | Perform input data testing | mlt-l1; mlt-l2; mlt-lab | Covered |

### Chapter 6: Model testing for ML systems (225 min)

| LO | Objective (short) | QA Shift lessons | Status |
|---|---|---|---|
| AI-6.1.1 | Approaches to reduce ML model risk | m5-l1; m16-l1; mlt-l3 to mlt-l7 | Covered |
| AI-6.1.2 | Review ML model documentation | mlt-l7 (review the model card as a test oracle); mlt-l4 (the documented threshold) | Covered |
| AI-6.1.3 | Functional performance testing for probabilistic ML | mlt-l3 (confidence intervals, small slices); mlt-l4 Thresholds and calibration; m2-l3; m5-l6 Statistics for evals | Covered |
| AI-6.1.4 | Adversarial testing of ML systems | mlt-l5 Robustness and perturbation testing (text perturbations against a classifier); m11-l2 Prompt injection, direct and indirect; m11-l3 Jailbreaks and system prompt leakage; no image adversarial examples | Covered |
| AI-6.1.5 | Metamorphic testing to derive test cases (K3) | mlt-l5 (invariance and directional relations, measured); m5-l3 (metamorphic checks for LLM output) | Covered |
| HO-6.1.6 | Apply metamorphic testing | mlt-l5; m5-l3 | Covered |
| AI-6.1.7 | Drift testing in operation | mlt-l6 Data and model drift (PSI, static and dynamic checks); m15-l3 Drift detection | Covered |
| AI-6.1.8 | Detect overfitting and underfitting | m2-l2 How models learn: data splits and overfitting; mlt-l7 (train, test and holdout gaps) | Covered |
| AI-6.1.9 | A/B testing for ML systems | m16-l4 Release strategies: canary, shadow, A/B and rollback | Covered |
| AI-6.1.10 | Back-to-back testing | mlt-l7 (training pipeline metrics against the serving path on the same rows); mlt-l2 (two annotators compared) | Covered |

### Chapter 7: ML development testing (30 min)

| LO | Objective (short) | QA Shift lessons | Status |
|---|---|---|---|
| AI-7.1.1 | Approaches to reduce ML development risk | mlt-l7 (data allocation review, reproducibility, cross-checking evaluation); m16-l1; m16-l2 | Covered |
| AI-7.1.2 | Forms of ML deployment testing (including shadow testing) | m16-l4 Release strategies: canary, shadow, A/B and rollback; mlt-l7 | Covered |

### Summary of the mapping

| Result | Count |
|---|---|
| Objectives mapped (examinable LOs and hands-on objectives, 51 in total) | 51 |
| Covered | 34 |
| Partial | 13 |
| Gap | 4 |

Module M2B (lessons 2.5 to 2.11 and Lab 3B) closed the chapter 5 gaps and the model documentation and back-to-back testing gaps in chapter 6, and turned most chapter 5 to 7 Partial rows into Covered. The 4 remaining gaps are ML hardware (AI-1.1.5), ML development frameworks (AI-1.1.7) and the two neural network rows in chapter 3 (HO-3.4.2, AI-3.4.3). Most of the 13 Partial rows are partial because QA Shift uses one simple model type (logistic regression) and LLM applications, not deep neural networks or image models. Before module M2B the count was 17 Covered, 22 Partial and 12 Gap.

## Where QA Shift goes beyond CT-AI

CT-AI v2.0 spends 195 minutes on testing AI-based systems and only a section on generative AI. QA Shift is much deeper on LLM applications. These parts have no CT-AI exam equivalent: RAG testing (module m7), agents and multi-agent systems (m8 to m10), performance and cost (m13), tracing and monitoring (m14, m15), CI eval gates (m16) and the capstone. Do not ignore them because they are not on the exam. They are what many AI QA job descriptions ask for.

## Exam preparation advice

### Format

From the ISTQB certification page (fetched 2026-11-27):

| Item | Value |
|---|---|
| Questions | 40 |
| Duration | 60 minutes, plus 25% for non-native language candidates |
| Passing score | 29 points (the page also states 44 total points) |
| Syllabus | v2.0 |
| Learning objective list | Not on the page; in the syllabus PDF |

The syllabus gives the entry criterion (CTFL) and the exam rules live in an ISTQB document called Exam Structures and Rules. Confirm the price, language, proctoring and retake rules with your exam provider. This lesson does not state them because they vary by region and change.

### A study plan that uses QA Shift

1. **Read the syllabus once, fast (3 to 4 hours).** Mark each learning objective you could not explain to a colleague.
2. **Fill the gaps first.** Study the Chapter 3 neural network sections and the hardware and framework topics in Chapter 1 from the syllabus plus a free companion from lesson R.3 (for example the Test Automation University course on testing machine learning models). Then read chapters 5 and 6 next to module M2B, because the exam uses the syllabus terms (dataset constraint testing, label correctness testing, back-to-back testing) and the lessons only map to them.
3. **Use QA Shift labs as your hands-on work.** For each Covered or Partial row, run the lesson's exercise on your own machine. The exam asks K2 questions such as "explain why", which come easily after you have seen the effect yourself.
4. **Practise the K3 objectives with numbers.** Calculate precision, recall and F1 from a confusion matrix by hand and check with `m2-lab`. Write three metamorphic relations for a feature of the QA Shift app and run them.
5. **Take the official sample exams.** ISTQB publishes sample questions for its certifications on the member-board and ISTQB downloads pages. Check the AI testing category for CT-AI v2.0 sets. In November 2026 the ISTQB downloads page for AI testing could not be read in full by an automated fetch, so look for it yourself.
6. **Read the questions like a tester.** Exam questions often have two plausible answers. Choose the one that matches the syllabus term, not the one that matches your workplace habit.

### Practising with the QA Shift app

| Syllabus skill | QA Shift activity |
|---|---|
| Confusion matrix metrics (AI-3.3.1) | Recompute the metrics in m2-lab by hand before running the code |
| Statistical approach (AI-4.1.2) | Run the same prompt 20 times in m3-lab and report a rate, not a single result |
| Oracle problem (AI-4.1.3) | Rewrite five exact-match assertions as rule checks and metamorphic checks (m5-l3) |
| Red teaming (AI-4.2.2) | Run m11-lab against the secure tutor with the lab bug flags in the Content guide |
| Dataset constraint testing (AI-5.1.5) | Validate the `batch_dirty` dataset in lesson 2.5 and write one test per constraint kind |
| Label correctness (AI-5.1.6) | Compute Cohen's kappa by hand from the labels audit in lesson 2.6 |
| Metamorphic testing (AI-6.1.5) | Write invariance and directional relations for the triage model in lesson 2.9 |
| Drift (AI-6.1.7) | Recompute PSI in lesson 2.10, then use the monitoring page in m15-lab and the `monitor_stale_baseline` lab bug |
| Back-to-back testing (AI-6.1.10) | Compare the model card's metrics with the serving path's in lesson 2.11 |
| Deployment testing (AI-7.1.2) | Run the release-strategy exercise in m16-lab |

### Common exam traps

- **Confusing the metric with its use.** Precision, recall and accuracy answer different questions. If the question mentions a rare but costly event, expect recall to matter.
- **Treating hands-on work as the exam.** The HO items are not examinable, but they teach what the K2 questions assume.
- **Studying only the tools.** The syllabus tests concepts and terms (locked and adaptive systems, data drift versus concept drift, back-to-back testing). Learn the glossary words.
- **Answering from LLM experience only.** Much of CT-AI is classic ML: classifiers, datasets, labels, neural network coverage. If your experience is only with chatbots, give those chapters extra time.

## Misconceptions

| Belief | Reality |
|---|---|
| "QA Shift prepares me for the CT-AI exam on its own." | It covers or partly covers 47 of the 51 objectives in this map, and 13 of those only in part. Read the syllabus too. |
| "I can say I am ISTQB trained after QA Shift." | No. ISTQB-accredited training comes from an accredited provider. Say you studied independently. |
| "Covered means the exam wording is the same." | Covered means the skill is taught. The exam uses syllabus terms; learn them separately. |
| "The exam is all about generative AI." | Most of the syllabus is classic ML and testing ML models. |

## Interview questions

<details markdown="1">
<summary>An employer asks whether you hold CT-AI. You do not. What do you say?</summary>

Say you have not sat the exam, that you have studied the public syllabus, and name two concrete things you built that map to its objectives, for example a metrics calculation from a confusion matrix and a red-team report. Do not describe a QA Shift certificate as an ISTQB one.
</details>

<details markdown="1">
<summary>Why does the syllabus ask for a statistical approach to testing AI systems?</summary>

The system's output is probabilistic or depends on data, so one passing run proves little. You run enough samples, report rates with a margin of error and set thresholds, instead of asserting one expected value. QA Shift teaches this in m3-l3, m5-l6 and m16-l3.
</details>

<details markdown="1">
<summary>Name one test approach for a model with no test oracle.</summary>

Metamorphic testing: change the input in a controlled way and check that the output changes in a predictable way, for example adding irrelevant whitespace should not change a classification.
</details>

## Key takeaways

- The CT-AI v2.0 syllabus has 7 chapters and 43 examinable learning objectives plus 8 non-examinable hands-on objectives.
- QA Shift covers the testing-of-GenAI parts well and, since module M2B, input data testing, model testing and ML development testing for a classic classifier. Its gaps are neural network content, ML hardware and ML frameworks.
- QA Shift is not accredited. Use the free syllabus and official sample exams as the primary exam source.
- Re-check this map when the syllabus or the course changes.

Further reading: the ISTQB certification page named above and the CT-AI v2.0 syllabus PDF. Both are free to read.

<div class="exercise" markdown="1">
### Exercise R.1 · 35 min

1. Download the CT-AI v2.0 syllabus from the ISTQB page. Open Chapter 5.
2. For each of the six chapter 5 learning objectives (AI-5.1.1 to AI-5.1.6), write one test idea for a spam classifier that you could run if you owned the training data.
3. Pick three objectives from the Partial rows above. For each, open the lesson named in the table and write one sentence on what the lesson teaches and one sentence on what the syllabus objective adds.
4. Make a one-page study plan: which chapters you read first, which QA Shift exercises you rerun, and the date you will take a sample exam.

<details markdown="1">
<summary>Show an example answer for AI-5.1.6 (label correctness)</summary>

Sample 200 labelled emails, have two people relabel them without seeing the original label, and compute the agreement rate. List every disagreement and fix the label guidelines before retraining. Lesson 2.6 (mlt-l2) does this with the QA Shift labels audit, including Cohen's kappa per language, and m5-l5 applies the same idea to human raters of LLM output.
</details>
</div>
