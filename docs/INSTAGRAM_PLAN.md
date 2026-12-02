# Instagram plan: two modules free

Written 2026-12-02. This is separate from the course launch. The aim is to give away two full
modules of QA Shift as Instagram posts, so a manual or automation tester can see what moving to
AI QA involves before any course is offered.

Series name on the cover slides: **Manual QA to AI QA**. Tagline stays "QA for AI · AI for QA".

**What the audience sees.** Posts never mention how many posts there are, a part number or a
countdown. Each post says what the reader will learn from it, and the opening posts say what the
whole series teaches. The numbers in this document are for planning only.

## 1. What is given away

| Posts | Block | Source in the course | Why this block |
|---|---|---|---|
| 1 to 5 | Opening | README, WHO_IS_THIS_FOR | Says who it is for and what you will learn |
| 6 to 63 | **Module 0: Mindset shift** (all six lessons) | `content/lessons/m0/` | It is the bridge itself: why old habits break and which skills carry over. No code needed. |
| 64 to 95 | **Module 2: ML and GenAI fundamentals** (four lessons and the lab) | `content/lessons/m2/` | The minimum a tester must know about how models learn and how they are measured |
| 96 to 100 | Glimpses and close | Later phases | One look each at evals, agents, security and monitoring, then a recap |

Modules 1 and 1b (Python and pytest) are left out on purpose: code tutorials read badly as
Instagram slides, and the two modules above need none. If you prefer a more hands-on second
module, swap Module 2 for Module 4 (Prompt engineering for testers); the post count is the same.

## 2. Formats

| Code | Format | Size | Use |
|---|---|---|---|
| C | Carousel, 5 to 7 slides | 1080 × 1080 | The main teaching format. Slide 1 cover, last slide a question. |
| S | Single image | 1080 × 1080 | One definition, one comparison or one number |
| Q | Quiz carousel, 3 slides | 1080 × 1080 | Question, answer, why. Closes each lesson. |

Mix across the series: 41 carousels, 49 singles, 10 quizzes. Reels are optional; if you make
them, record a 30 to 45 second voice-over on the slides of a carousel that did well.

Every post follows the brand system: brand header, a headline of eight words or fewer, one
visual (HubDiagram, CompareCards, JourneyMap, CodeCard or a flow), footer with a page counter on
carousels. No emoji, no exclamation marks, no invented numbers. Examples are labelled
"Illustrative" unless they were run in the QA Shift app, in which case "Ran on [date]".

## 3. Carousel skeleton

| Slide | Content |
|---|---|
| 1 Cover | Headline, series name, and one line starting "You will learn" (no post number) |
| 2 The problem | One incident or question a tester recognises |
| 3 to 5 The idea | One point per slide, each with a visual |
| 6 In practice | What you would do on Monday: a check, a question to ask, a column to add |
| 7 Close | One-line takeaway and a question for comments |

Caption pattern (60 to 100 words): point in the first two lines, one short paragraph, one
question, then "Follow for the next lesson." and up to 8 hashtags. No part numbers or counts.

## 4. Cadence

| Option | Posts a week | Length | Note |
|---|---|---|---|
| Steady (recommended) | 5 (Monday to Friday) | 20 weeks | One lesson every one to two weeks; weekends free for replies |
| Fast | 7 | about 14 weeks | Only if images are batched a fortnight ahead |

Batch production by lesson: write all briefs for a lesson in one sitting, build the boards in one
design session, schedule the week. A lesson is 7 to 14 posts.

## 5a. What you will learn (the message of the series)

Use these lines on the opening posts, the profile bio and each lesson's cover. They are what the
series promises, so every one is covered by posts below.

By the end of the two free modules you will be able to:

| You will learn to | Covered in |
|---|---|
| Explain why an exact-match assertion fails on AI output, and what replaces it | Lesson 0.1 |
| Tell "testing AI" from "using AI to test", and read AI QA job titles | Lesson 0.2 |
| Map your current QA skills to AI QA and see your real gaps | Lesson 0.3 |
| Use the core vocabulary: tokens, prompts, evals, RAG, agents, guardrails | Lesson 0.4 |
| Recognise twelve kinds of AI bugs and report them well | Lesson 0.5 |
| Turn a test case into an eval sample and read an eval run | Lesson 0.6 |
| Place any AI product on the map of AI, ML and GenAI | Lesson 2.1 |
| Spot data leakage, overfitting and drift | Lesson 2.2 |
| Read a confusion matrix, precision, recall, thresholds and slices | Lesson 2.3 |
| Say where a tester fits in building and releasing a model | Lesson 2.4 |

Cover-slide line per lesson: start with "You will learn" and one outcome from the table, for
example "You will learn why your assertions fail on AI output".

Bio line: "Learn how a manual or automation tester moves into AI QA. Mindset, vocabulary, AI
bugs, evals and model basics, one lesson at a time."

## 5. The posts

Columns: number, format, headline (on the cover), what the visual shows, source lesson.

### Opening (1 to 5)

| # | Fmt | Headline | Visual | Source |
|---|---|---|---|---|
| 1 | C | What you will learn in this course | JourneyMap of the learning outcomes in section 5a, one per pin | README |
| 2 | S | Who this series is for | HubDiagram: manual tester, automation engineer, QA lead, curious | WHO_IS_THIS_FOR |
| 3 | C | Your test passed. Is the answer right? | Problem slides, then classic check vs AI check | m0-l1 |
| 4 | S | What you already know still counts | CompareCards: skills that transfer, skills to add | m0-l3 |
| 5 | C | What you will be able to do | Checklist of the abilities in section 5a, three per slide | section 5a |

### Module 0, lesson 0.1: Why AI breaks assertEquals (6 to 15)

| # | Fmt | Headline | Visual | Source |
|---|---|---|---|---|
| 6 | C | Why AI breaks assertEquals | CodeCard: an exact-match assert failing on a correct answer | m0-l1 §1 |
| 7 | S | What deterministic means for a tester | CompareCards: same input same output vs same input many outputs | §2.1 |
| 8 | C | The test oracle problem | Flow: input, output, "who says it is right?" | §2.2 |
| 9 | C | Where the randomness comes from | HubDiagram: the sources of non-determinism | §2.3 |
| 10 | S | Why 200 exact-match tests flake | Card with the worked arithmetic, labelled as in the lesson | §2.4 |
| 11 | C | Properties replace expected values | CompareCards: expected string vs list of properties | §3.1 |
| 12 | S | Rates replace single results | Ten runs as dots, pass rate beneath | §3.2 |
| 13 | S | Thresholds replace pass or fail | Bar with a threshold line; LIMIT stamp | §3.3 |
| 14 | C | A test pyramid for AI features | Pyramid with its layers named as in the lesson | §4 |
| 15 | Q | Quiz: is this test still valid? | Question, answer, why | m0 quiz |

### Lesson 0.2: Testing AI vs AI for testing (16 to 22)

| # | Fmt | Headline | Visual | Source |
|---|---|---|---|---|
| 16 | C | Two jobs hide inside "AI testing" | CompareCards: QA for AI, AI for QA | m0-l2 §2 |
| 17 | S | QA for AI: testing AI products | HubDiagram of what you test | §2.1 |
| 18 | S | AI for QA: AI-assisted testing | HubDiagram of what AI helps with | §2.2 |
| 19 | C | Test the AI tools you adopt | Flow: tool suggests, you verify, you decide | §2.4 |
| 20 | C | Reading AI QA job titles | Table of titles and what each usually means | §3.1 |
| 21 | S | Who does what on an AI team | Three columns: tester, ML engineer, data scientist | §3.2 |
| 22 | Q | Quiz: which side is this task? | Question, answer, why | m0 quiz |

### Lesson 0.3: Map your skills to AI QA (23 to 31)

| # | Fmt | Headline | Visual | Source |
|---|---|---|---|---|
| 23 | C | Your QA skills, mapped to AI | Two-column map, five rows per slide | m0-l3 §2.1 |
| 24 | S | Before and after: boundary values | CompareCards: classic use, AI use | §2.2 |
| 25 | S | Before and after: regression suites | CompareCards | §2.2 |
| 26 | S | Before and after: bug reports | CompareCards | §2.2 |
| 27 | S | Before and after: test data | CompareCards | §2.2 |
| 28 | C | Three habits that transfer directly | Three IconChips with one line each | §2.3 |
| 29 | C | The gaps that really block you | Two lists: blockers, not blockers | §3 |
| 30 | C | A twelve-week shape for testers | JourneyMap of the twelve weeks | §5.3 |
| 31 | Q | Quiz: rate yourself in two minutes | Self-assessment questions from the lesson | §5.1 |

### Lesson 0.4: The new vocabulary (32 to 40)

| # | Fmt | Headline | Visual | Source |
|---|---|---|---|---|
| 32 | C | AI words every tester needs | HubDiagram: the seven groups of terms | m0-l4 §2 |
| 33 | S | Model words, in tester terms | Term cards: model, token, context window, temperature | §2.1 |
| 34 | S | Prompt words, in tester terms | Term cards | §2.2 |
| 35 | S | Evaluation words, in tester terms | Term cards | §2.3 |
| 36 | S | RAG, in one picture | Flow: question, retrieve, answer | §2.4 |
| 37 | S | Agent words, in tester terms | Term cards | §2.5 |
| 38 | C | Safety and operations words | Term cards, one group per slide | §2.6, §2.7 |
| 39 | C | One request, every term in place | Annotated flow of a single request | §3.1 |
| 40 | Q | Quiz: pairs testers mix up | Confusable pairs from the lesson | §3.2 |

### Lesson 0.5: New kinds of bugs (41 to 54)

| # | Fmt | Headline | Visual | Source |
|---|---|---|---|---|
| 41 | C | Twelve kinds of AI bugs | Grid of the twelve failure types | m0-l5 §2.1 |
| 42 | S | Bug type: hallucination | Definition, illustrative example, FAIL stamp | §2.2 |
| 43 | S | Bug type: unfaithful to the source | Same layout | §2.2 |
| 44 | S | Bug type: instruction violation | Same layout | §2.2 |
| 45 | S | Bug type: format error | CodeCard with broken JSON, labelled Illustrative | §2.2 |
| 46 | S | Bug type: data leak | Same layout | §2.2 |
| 47 | S | Bug type: prompt injection | Flow of a hidden instruction; described, not a working attack | §2.2 |
| 48 | S | Bug types: wrong refusal, over-compliance | CompareCards: refused too much, agreed too much | §2.2 |
| 49 | S | Bug type: inconsistency | Same question, two answers | §2.2 |
| 50 | S | Bug type: bias | Bars by group, labelled Illustrative | §2.2 |
| 51 | S | Bug types: wrong tool, latency, cost | Three IconChips | §2.2 |
| 52 | C | Severity for AI failures | The severity matrix | §3.1 |
| 53 | C | The AI bug report template | The template, one section per slide | §4 |
| 54 | Q | Quiz: name the failure type | Three short cases | m0 quiz |

### Lesson 0.6: From test case to eval (55 to 63)

| # | Fmt | Headline | Visual | Source |
|---|---|---|---|---|
| 55 | C | From test case to eval | CompareCards: a test case and the same intent as an eval sample | m0-l6 §2.1 |
| 56 | S | Anatomy of an eval sample | One sample with its fields labelled | §2.2 |
| 57 | S | Hard checks and soft checks | CompareCards with PASS and LIMIT stamps | §2.3 |
| 58 | C | Start from requirements, then partition | Flow from rule to partitions to samples | §3.1 |
| 59 | S | A coverage matrix for an AI feature | Small matrix of rules by sample types | §3.2 |
| 60 | C | The oracle ladder | Ladder from exact checks up to human review | §3.4 |
| 61 | C | A real dataset for an AI tutor | CodeCard: three real samples from the app; "Ran on" label | §4.1 |
| 62 | C | What an eval run looks like | CodeCard of real runner output; pass rate | §4.3 |
| 63 | Q | Module 0 recap and self-check | Five questions, answers on the last slide | m0 quiz |

### Module 2, lesson 2.1: The map of AI (64 to 70)

| # | Fmt | Headline | Visual | Source |
|---|---|---|---|---|
| 64 | C | AI, ML, deep learning, GenAI: the map | Four nested circles | m2-l1 §2 |
| 65 | S | Behaviour comes from data, not code | CompareCards: rules written by people vs learned from examples | §2 |
| 66 | C | Three ways machines learn | Three cards: supervised, unsupervised, reinforcement | §3 |
| 67 | S | Models that sort, models that write | CompareCards: discriminative, generative | §4 |
| 68 | S | Where LLMs fit on the map | The circles again with LLMs marked | §5 |
| 69 | C | Each product type fails differently | Table: product type and typical failures | §6 |
| 70 | Q | Quiz: classify the product first | Three products to place on the map | m2 quiz |

### Lesson 2.2: How models learn (71 to 78)

| # | Fmt | Headline | Visual | Source |
|---|---|---|---|---|
| 71 | C | How a model learns from examples | Flow: data, fit, check | m2-l2 §2 |
| 72 | S | Train, validation, test: three splits | Bar split in three with the job of each | §3 |
| 73 | C | Data leakage, the silent cheat | Flow showing an answer slipping into training | §4 |
| 74 | S | Duplicates that inflate a score | Worked example from the lesson | §4 |
| 75 | C | Overfitting, in tester terms | Two curves: training keeps improving, test stops | §5 |
| 76 | S | Drift: when the world moves | Two distributions sliding apart | §6 |
| 77 | C | Test data management, translated | Map of classic TDM terms to ML terms | §8.1 |
| 78 | Q | Quiz: spot the leak | Three scenarios | m2 quiz |

### Lesson 2.3: Metrics testers already understand (79 to 87)

| # | Fmt | Headline | Visual | Source |
|---|---|---|---|---|
| 79 | C | The confusion matrix is a defect table | 2 × 2 matrix in tester words | m2-l3 §2 |
| 80 | S | Why accuracy can mislead | The imbalance example with the lesson's numbers | §2 |
| 81 | C | Precision and recall, by cost | CompareCards: false alarm, missed defect | §3.1 |
| 82 | S | F1 in one picture | One card, formula in words | §3.2 |
| 83 | C | One model, many thresholds | Slider with three positions and their results | §3.3 |
| 84 | S | Choosing a threshold by cost | Small cost table | §3.4 |
| 85 | S | Does 0.9 mean 90 percent? | Calibration bars; LIMIT stamp | §3.7 |
| 86 | C | Slices: the average hides things | Bars by segment with one weak slice | §3.8 |
| 87 | Q | Quiz: which metric would you gate on? | Three release scenarios | m2 quiz |

### Lesson 2.4 and the lab (88 to 95)

| # | Fmt | Headline | Visual | Source |
|---|---|---|---|---|
| 88 | C | How a model gets built | JourneyMap: the stages from data to release | m2-l4 §2 |
| 89 | S | Pre-training and fine-tuning | CompareCards | §2 |
| 90 | S | What one model call costs | Card: tokens in, tokens out, time, money; measured in the app | §3, §6.3 |
| 91 | C | Where QA fits in the ML lifecycle | Lifecycle with a tester's task at each stage | §4 |
| 92 | C | Shadow tests, canaries and A/B tests | Three cards with when to use each | §4 |
| 93 | C | Score a classifier yourself | CodeCard: the lab's short script and real output | m2-lab |
| 94 | S | What the lab result does not prove | Result card with LIMIT stamp | m2-lab |
| 95 | Q | Module 2 recap and self-check | Five questions, answers on the last slide | m2 quiz |

### Glimpses and close (96 to 100)

| # | Fmt | Headline | Visual | Source |
|---|---|---|---|---|
| 96 | S | Next: judging answers with an LLM | CompareCards: human label vs judge label | m5 |
| 97 | S | Next: when agents pick the wrong tool | HubDiagram of agent failures | m8, m9 |
| 98 | S | Next: red teaming your own product | Flow: charter, attack families, report | m11 |
| 99 | S | Next: monitoring that tells the truth | Dashboard card with one wrong number flagged | m15 |
| 100 | C | What you can do now | Checklist of abilities from Modules 0 and 2, then what comes next | recap |

## 6. Producing the images

1. Take one lesson at a time. Open the lesson file and copy the exact definitions, numbers and
   examples for its posts. Do not write them from memory.
2. For each post write the brief from `SOCIAL_CONTENT_PLAN.md` section 5 (size 1080 × 1080).
3. In claude.ai, start a Design from the brand design system and paste the briefs for the whole
   lesson. Duplicate the closest existing board (the 7-slide carousel) so spacing stays the same.
4. Anything on a CodeCard is pasted from a real run in the QA Shift app.
5. Export PNG at 1x, in slide order, named `p012-s3.png` (post 12, slide 3) for your own filing.
6. Write alt text for every image.

Five repeating layouts cover almost every post, so build them once as templates: term card,
before-and-after pair, bug-type card, quiz trio, and lesson cover.

## 7. Rules that matter for this series

- The lesson text is the source. If a slide and the lesson disagree, fix the slide.
- Incidents in the lessons are illustrative composites. Label them "Illustrative" on the slide.
- Do not promise results. The course has not yet been taken by learners.
- Security posts describe an attack type; they do not show text that works as a copy-paste attack.
- No employer names, tools or data anywhere.
- Each post must make sense alone. Never write "as I said yesterday", a part number or a post count.

## 8. Keeping people through the series

| Device | How |
|---|---|
| Highlights | One story highlight per lesson, holding that lesson's covers in order |
| Pinned posts | Pin post 1, the current lesson's cover, and the best-saved post |
| Recaps | Posts 63 and 95 are module recaps; share them to stories with a question sticker |
| Comments | Each post ends with one question; answer every reply in the first day |
| Check-in after lesson 0.3 | Look at saves and shares per format. If singles earn few saves, merge pairs of singles into carousels for the rest. |

Track per post: date, format, reach, saves, shares, comments, follows from the post. Saves and
shares matter most for teaching content.

## 9. Decisions needed before post 1

| Decision | Options |
|---|---|
| Second module | Module 2 (planned here) or Module 4, prompt engineering |
| Cadence | 5 a week for 20 weeks, or 7 a week for 14 |
| Where "next" points | Nothing public exists yet. Either keep "follow for the next part", or publish the Phase 0 HTML export and link it in the bio. |
| LinkedIn | Reuse each carousel as a LinkedIn document post the same week, or keep LinkedIn for the separate launch plan |
