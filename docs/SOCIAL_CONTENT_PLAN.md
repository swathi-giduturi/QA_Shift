# Social content plan: QA Shift on LinkedIn and Instagram

A plan for images and posts that introduce the QA Shift course, built on the existing brand
system ("Swathi Giduturi · AI Quality Brand") and the sample boards already made (the AIQ-000
launch images and the "AI for QA | QA for AI" Instagram carousel). Written 2026-12-02.

This plan covers the course launch only: 6 weeks, 18 posts. It sits beside the 120-episode series
roadmap and does not replace it. Each post here can later be linked from the matching episode.

## 1. Ground rules (from the brand system)

| Rule | What it means for these posts |
|---|---|
| Voice | First person, a practising QA leader talking to testers. Plain words, no hype. |
| One idea per image | The headline states the point in at most eight words. No teasers. |
| Every image has a visual | A hub, comparison, journey map, flow or code card. Never text only. |
| Honest labels | Code and numbers carry "Ran on [date] with [tool]" or "Illustrative". No invented results. |
| No emoji, no exclamation marks | In images and captions. |
| Verdicts as words | PASS, LIMIT, FAIL, NEEDS HUMAN. Never colour alone. |
| Teal on at most three things | `signal` is the brand colour; step and icon hues go signal, indigo, sky, amber, green. |
| Nothing from an employer | Examples come from the QA Shift app, which is your own project. |
| Internal IDs stay internal | The post IDs below (QS-01 and so on) never appear on images or in captions. |

Two facts to keep honest in every post:

- The course has not yet been taken by real learners. Do not claim outcomes, completion rates
  or job results. Say what it teaches and what you measured while building it.
- Real-model numbers were measured on one laptop with small local models. Say so on the image.

## 2. Formats and sizes

| Platform | Format | Size | Structure |
|---|---|---|---|
| LinkedIn | Single image | 1080 × 1350 | Brand header, headline, one visual, footer (as in the AIQ-000 boards) |
| LinkedIn | Document carousel (PDF) | 1080 × 1350 per page | Cover, 3 to 5 content pages, closing page; page counter in the footer |
| Instagram | Carousel | 1080 × 1080 per slide | Cover, problem, 3 to 4 content slides, closing question (as in the 7-slide sample) |
| Instagram | Single image | 1080 × 1080 | Crop of the LinkedIn visual with the headline shortened if needed |

Build each idea once at 1080 × 1350, then make the square version by tightening the gap between
headline and visual. Keep the 80px margins in both.

## 3. Content pillars

| Pillar | Share | Shows | Typical component |
|---|---|---|---|
| A. Why AI changes testing | 3 posts | The mindset shift for a manual or Selenium tester | CompareCards, HubDiagram |
| B. One technique, one bug | 8 posts | A technique from a lesson, shown catching a planted bug in the app | CodeCard with a VerdictStamp, CompareCards |
| C. What I measured | 4 posts | A real number from the build and what it cannot prove | Chart-style card, VerdictStamp LIMIT |
| D. The course and how it was built | 3 posts | The path through the course, who it is for, lessons from building it | JourneyMap, HubDiagram |

## 4. Six-week calendar

Three posts a week: Tuesday (LinkedIn image), Thursday (carousel on both), Saturday (Instagram
single or LinkedIn short post). "Source" is the lesson or doc to draw the facts from.

| ID | Week | Pillar | Platform and format | Headline (on image) | Visual | Source |
|---|---|---|---|---|---|---|
| QS-01 | 1 | D | LinkedIn image | A course for testers moving into AI | JourneyMap: the seven phases, five pins plus list | README, course.yaml |
| QS-02 | 1 | A | Carousel, both | Your test passed. Is the answer right? | Problem slide, then CompareCards: classic assert vs AI check | m0 lessons |
| QS-03 | 1 | D | Instagram single | Who this course is for | HubDiagram: tester at centre; manual, automation, lead, curious | WHO_IS_THIS_FOR.md |
| QS-04 | 2 | B | LinkedIn image | Same prompt, ten runs, different answers | Card of repeated outputs with similarity score; LIMIT stamp | m3 lessons, playground |
| QS-05 | 2 | B | Carousel, both | Six rules, one tutor, how I test them | One slide per rule group with a CodeCard check | m1b Lab 2, tutor rules |
| QS-06 | 2 | A | Instagram single | What Selenium habits still work | CompareCards: keeps working vs needs a new habit | m0, lesson mappings |
| QS-07 | 3 | B | LinkedIn image | An LLM judge can be biased too | CompareCards: verbosity bias and position bias, FAIL stamps | m5 lessons, Lab 6 |
| QS-08 | 3 | B | Carousel, both | Testing retrieval before testing answers | Flow: question, retrieve, answer; which layer failed | m7 lessons, Lab 8 |
| QS-09 | 3 | C | Instagram single | The longest quiz option was usually right | Two bars: 95% before, 4% after; note on the test that now guards it | HOW_THIS_IS_BUILT.md |
| QS-10 | 4 | B | LinkedIn image | Agents fail in ways chatbots do not | HubDiagram: wrong tool, bad arguments, loop, excess agency | m8, m9 lessons |
| QS-11 | 4 | B | Carousel, both | Red teaming a tutor, step by step | Charter, attack families, canary check, report; attack text stays illustrative | m11 lessons, Lab 12 |
| QS-12 | 4 | C | Instagram single | A small local judge contradicts itself | CodeCard with a real judge reply; LIMIT stamp; "Ran on" label | tool labs, docs/API.md |
| QS-13 | 5 | B | LinkedIn image | The average hid the slice that broke | Bars by slice: noisy audio 8% to 84% while overall moved 5.5% to 14.9% | docs/API.md, mmv lessons |
| QS-14 | 5 | B | Carousel, both | Testing a classic ML model like a tester | Leakage, split overlap, slices, drift: one slide each | mlt lessons, Lab 3B |
| QS-15 | 5 | C | Instagram single | Scripted passed ten runs. The model, none. | Two verdict rows; note: one small local model, no stronger model tried | lesson 17.7 |
| QS-16 | 6 | B | LinkedIn image | Monitoring that reports zero errors | CompareCards: real error rate vs dashboard with the bug on; FAIL stamp | m15 lessons, Lab 16 |
| QS-17 | 6 | D | Carousel, both | What building this course taught me | Five learnings from the challenges table, one per slide | HOW_THIS_IS_BUILT.md |
| QS-18 | 6 | D | LinkedIn image | Sixty hours, or the full course | JourneyMap of the core path; tracks listed beneath | course.yaml paths |

Check every number against its source on the day you make the image. The figures above were
correct on 2026-12-02.

## 5. Image recipe

For each post, write this brief before making the image. It is the same shape as the existing
board files, so a design session can build it directly.

```text
Post: <ID, internal only>
Size: 1080 x 1350 (and 1080 x 1080 variant)
Ground: cloud
Header: BrandHeader (mark-light-ground, name, "QA for AI · AI for QA")
Headline (max 8 words): ...
Sub-line (optional, post-body, ink-soft): ...
Visual: <HubDiagram | CompareCards | JourneyMap | CodeCard | flow>
  Content: <labels, steps, code lines, numbers with units>
  Colours: <which items take signal; order of category hues>
  Stamp: <PASS | LIMIT | FAIL | NEEDS HUMAN, with its word>
Label: "Ran on <date> with <tool and version>" or "Illustrative"
Footer: PostFooter (name, LinkedIn handle; page counter if multi-page)
Source checked: <lesson or doc, date>
```

How to produce the images:

1. Open the brand design system in claude.ai and start a new Design from it, as was done for the
   AIQ-000 boards. Paste the brief. One board per image or slide.
2. For carousels, duplicate the closest sample board (the 7-slide Instagram carousel or the
   3-board launch set) and replace the content, so spacing and footers stay identical.
3. Export PNG at 1x. For LinkedIn document posts, export the boards as one PDF in order.
4. Code and output on a CodeCard must be pasted from a real run in the QA Shift app, trimmed, not
   retyped. Keep it to eight lines at `post-code` size.
5. Before posting, run the checklist in section 8.

New icons needed for this set, drawn in the existing line style: route (paths), microphone
(voice), image (vision), gauge (monitoring), bug (planted bug).

## 6. Caption pattern

LinkedIn (about 120 to 200 words):

```text
Line 1: the point, as a plain statement (same idea as the headline, different words).
2 to 4 short paragraphs: what I tried, what happened, what it does not prove.
One line on where it sits in the course (phase and topic, not a sales line).
One question to testers that can be answered from experience.
3 to 5 hashtags on the last line.
```

Instagram (about 60 to 100 words): the first two lines carry the point, then one short paragraph,
then the question. Hashtags in the caption's last line, up to 8.

Hashtag pool: #SoftwareTesting #QualityAssurance #AITesting #LLMEvaluation #TestAutomation
#QAEngineer #RAG #AIQuality #SDET #MachineLearning

Example caption for QS-13 (LinkedIn):

```text
An average can hide the part of your product that just broke.

While building the voice labs for my course, I planted a bug that mutes quiet speech in noisy
recordings. Overall word error rate moved from 5.5% to 14.9%. That looks like a bad week, not an
incident.

Then I split the same clips by condition. Noisy audio went from 8% to 84%. Clean, accented and
long clips did not move at all.

This was measured on 27 short clips with a small local speech model on my laptop, so the exact
numbers mean little. The shape is the lesson: report quality by slice, and alert on the worst
slice, not the mean.

It is part of the multimodal module in QA Shift, the course I built for testers moving into AI QA.

Which slice of your product would an average hide?

#AITesting #SoftwareTesting #QualityAssurance #LLMEvaluation
```

## 7. Calls to action

The repository is private today, so there is nothing public to link to. Until that changes:

| Stage | Call to action |
|---|---|
| Now | "Follow for the next lesson" and a question to answer in comments |
| When a pilot opens | "Comment or message me if you want to be one of the first learners" |
| If the repository or an export is made public | Link in the first comment on LinkedIn, link in bio on Instagram |

Decide before week 1 whether to make the repository public or to publish the Phase 0 HTML export
somewhere readable. Either gives QS-01 something to point at.

## 8. Checklist before each post

- [ ] Headline is eight words or fewer and states the point.
- [ ] The image has a visual, not only text.
- [ ] Teal is on three things or fewer; verdicts carry their word.
- [ ] Every number matches its source today, and has its unit and its "Ran on" or "Illustrative" label.
- [ ] No employer names, tools, data or customers. No real person's data.
- [ ] No claim about learner outcomes, since the course has not been piloted.
- [ ] No attack text that works as copy-paste instructions; red-team examples are described, not listed.
- [ ] No emoji or exclamation marks. No internal ID on the image or in the caption.
- [ ] Alt text written for the image (what the visual shows and the key number).
- [ ] Square variant made for Instagram, margins still 80px.

## 9. Tracking

Keep one row per post in a sheet: ID, date posted, platform, format, impressions, saves,
comments, profile visits, and one line on what the comments asked for. After week 3, keep the
two formats that earned the most saves and comments and drop the weakest one for weeks 4 to 6.
