<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Text to speech (TTS) has two stages you can test separately: text normalisation (turning "17.6" and "Dr." into speakable words) and the audio itself. The normalised text is the cheap, exact place to look for bugs.
- A round trip (TTS, then speech to text, then WER against the intended spoken form) is a useful regression check, but its score is small and averages away real defects. Assert on the spoken text directly as well.
- A round trip cannot judge naturalness, prosody, pacing or whether a voice is pleasant. A recogniser can understand flat, robotic speech perfectly. Those need human listeners.
- Every audio response needs a text alternative for people who cannot hear it. Check that the transcript equals the original text.
- Test voices as a slice, test latency as a percentile, and test the input limits.

**Do this now:** Send `POST /api/multimodal/tts` with `{"text": "Lesson 17.6 starts in 3 days."}` to your local app. Read `spoken_text` and `transcript`, and write down one way each could be wrong.
</div>

Speech to text turns sound into words. Text to speech (TTS) goes the other way, and it fails differently. The model rarely mangles a plain sentence; it mishandles the things that are written one way and spoken another: numbers, dates, abbreviations, currency, code. This lesson shows you how to test the normalisation step directly, how to build a round-trip check with a real score, what that check cannot tell you, and how to cover voices, latency and accessibility. It finishes by treating the whole voice pipeline, speech in and speech out, as a chain with one test per link.

By the end of this lesson you can:

- Explain text normalisation and write exact tests for numbers and abbreviations
- Run and read a TTS to STT round trip, with WER per slice
- Say what a round trip proves and what it cannot
- Test voices, latency and input limits
- Check accessibility: a text alternative for every audio output

**Time:** about 16 minutes reading, 90 minutes of practice.

## 1. Why this matters: three illustrative incidents

*Illustrative composites, not reports of real products.*

**Seventeen six.** A learning app reads out "Lesson 17.6". The speech engine says "seventeen six", and a learner goes to lesson 176 of a different course. The sentence is fluent and the voice is pleasant. The text-only tests of the tutor never see it, because the written text was correct.

**The doctor who lived on a drive.** A clinic assistant reads names back to callers. "Dr. Rao" is spoken as "Drive Rao". The abbreviation table has one entry for "Dr." and it maps to the wrong word, because the same string means different things in an address. The only test the team had played the audio and checked that something came out.

**The audio with no words.** A voice reply feature returns an audio file and nothing else. A deaf user, a user in a quiet library and a user with the speaker off cannot use it. A support tool that transcribes calls cannot index it.

Each of these is a bug in a step you can test with text, not with ears.

## 2. How it works inside

### Two stages

```text
written text  ->  normalisation  ->  spoken text  ->  synthesis  ->  audio
"Dr. Rao 87%"     expand symbols    "doctor Rao       model or       16 kHz WAV
                  and numbers        eighty seven      engine
                                     percent"
```

Normalisation is rule-based or model-based, and it is where most text-level bugs live. Synthesis turns the spoken text into sound. In QA Shift, `POST /api/multimodal/tts` takes `{"text": 1 to 500 characters, "voice"}` and returns `spoken_text` (after normalisation), `transcript` (the original text), `audio_base64` (a 16 kHz WAV), `duration_s` and `latency_ms`. Putting `spoken_text` in the response is a gift to the tester: the normalised string is inspectable without playing a sound.

Demo output on the default engine, run against a clean app on port 8081:

```text
POST /api/multimodal/tts {"text": "Lesson 17.6 starts in 3 days."}
spoken_text: "Lesson seventeen point six starts in three days."
transcript:  "Lesson 17.6 starts in 3 days."

POST /api/multimodal/tts {"text": "Dr. Smith scored 87% on the 21st."}
spoken_text: "doctor Smith scored eighty seven percent on the twenty first."
```

The documented rules: "17.6" is spoken "seventeen point six", "87%" as "eighty seven percent", "21st" as "twenty first", and "Dr." as "doctor". The `transcript` is always the unmodified text.

### Engines

The default `demo` engine simulates TTS and the round trip and is exact for the bundled cases: enough for plumbing and assertions, with simulated timings. With `QA_SHIFT_MM_ENGINE=local` the app uses macOS `say` (180 words per minute, 16 kHz WAV) and faster-whisper for the return trip. Numbers labelled "local engines, 2026-12-01" were measured with those engines on a 16 GB Apple-silicon laptop.

## 3. In depth: normalisation

### Categories to test

| Category | Written | Should be spoken | What breaks |
|---|---|---|---|
| Integers | 25 | twenty five | Digit by digit ("two five") |
| Decimals | 17.6, 2.5 | seventeen point six, two point five | The "point" is dropped, giving "seventeen six" |
| Percentages | 87% | eighty seven percent | The sign is read as nothing |
| Ordinals | 21st | twenty first | "twenty one S T" |
| Titles | Dr., Mr. | doctor, mister | Spelled out, or the wrong expansion |
| Ambiguous abbreviations | Dr. (doctor or drive), St. (saint or street) | Depends on context | One fixed mapping that is wrong half the time |
| Code and identifiers | `HTTP 504`, `TC-0042` | Product decision | Reading every character, or none |

Dates, currency and identifiers are product decisions, not bugs: write the expected spoken form into the test and have the product owner sign it. The ambiguous rows are the interesting ones: a rule that cannot see context needs tests with both readings. "Dr. Rao reviewed the test plan" wants "doctor"; "12 Oak Dr." wants "drive".

### The test: assert on the spoken text

The bundled TTS cases are eight sentences in three slices: four `numbers`, two `abbreviations` and two `plain`. Each has the original `text` and the reference `spoken` form, for example:

| Id | Text | Reference spoken form |
|---|---|---|
| `tts_decimal` | Lesson 17.6 starts in 3 days. | lesson seventeen point six starts in three days |
| `tts_percent` | The pass rate was 87%. | the pass rate was eighty seven percent |
| `tts_doctor` | Dr. Rao reviewed the test plan. | doctor rao reviewed the test plan |

An exact assertion on `spoken_text` is a hard check. It is cheaper than any audio test and it points straight at the broken rule. Compare after the same normalisation the scorer uses (lower case, punctuation removed) so that capitalisation does not decide the result.

## 4. In depth: the round trip

### What it does

`POST /api/multimodal/tts/roundtrip` takes `{"text"}` or `{"case_id"}` and a voice. It synthesises the text, transcribes the audio and computes the WER of the transcript against the reference spoken form. The response has `reference_spoken`, `spoken_text`, `hypothesis`, `wer` and `latency_ms` for `tts`, `stt` and `total`. `POST /api/multimodal/tts/evaluate` runs all eight cases and reports pooled WER overall and per slice.

On the clean demo engine the round trip for `tts_decimal` gives `wer` 0.0: the hypothesis is "Lesson seventeen point six starts in three days." and the reference is the same words. The demo engine reports 0.0 for every case, because it is a simulation; the local engines give a real number.

### Local engines, 2026-12-01

| Measure | Clean app | With `mm_tts_bad_normalisation` |
|---|---|---|
| Round trip pooled WER, 8 cases | 0.035 | 0.070 |
| `numbers` slice | 0.00 | 0.036 |
| `abbreviations` slice | 0.083 | 0.167 |
| `plain` slice | 0.059 | unchanged |
| By voice (Samantha, Daniel, Rishi) | 0.035, 0.035, 0.018 | not measured |

Two things to see. The clean app is not at zero: 0.035 is recogniser noise on a good voice, and one word in an eight-word sentence is already 0.125. And the bug doubles the overall number while the absolute figure stays small, so a gate of "round-trip WER under 0.10" passes with the bug on.

The demo engine with the bug on shows the same effect. `tts/evaluate` returns a pooled WER of 0.0526 overall (numbers 0.0714, abbreviations 0.0833), under a 0.10 ceiling, while `spoken_text` for "Lesson 17.6 starts in 3 days." is `Lesson seventeen six starts in three days.` and for the doctor sentence starts with "drive Smith". One-case round trips for `tts_decimal` and `tts_doctor` score 0.125 and 0.1667 against 0.0 clean.

It hides because the bug changes one word in an eight-word sentence and most cases are fine: the same lesson as slices in speech to text. Assert on the spoken text for the categories that matter, and gate on the slice.

## 5. What a round trip cannot tell you

A round trip measures whether a recogniser can recover the words. It is an automatic check of intelligibility, with the recogniser's own errors mixed in. It says nothing about:

| Quality | Why the round trip misses it |
|---|---|
| Naturalness | A recogniser understands flat, robotic speech as well as lively speech |
| Prosody (stress, rhythm, intonation) | A question read with falling pitch has the right words |
| Pacing and pauses | The words are all there, fast or slow |
| Pronunciation of names and jargon | The recogniser may guess the same word the synthesiser got wrong, because both were trained on similar text |
| Audio artefacts | Clicks, clipping, an abrupt cut are ignored if the words survive |
| Voice suitability | Whether a voice suits the brand, the age of the listener or a safety message |
| Two errors that cancel | The synthesiser misspeaks and the recogniser corrects it, so the loop reports success |

The last row deserves a second look: a round trip tests two models together, so errors can cancel and errors can come from the wrong model. When the score is bad, check `spoken_text` first (is the text stage right), then the `hypothesis` (what the recogniser heard).

For these qualities you need people. A listening test has several listeners rate clips on a scale (a mean opinion score), with enough listeners and a fixed set of sentences, and it is slow and costly. Use the round trip as the cheap regression check between listening tests, never in place of them.

## 6. In depth: latency and limits

### Latency

The response gives `latency_ms`, and the round trip splits it into `tts`, `stt` and `total`. For a voice product, the time to the first audio matters more than the time to the whole file; streaming helps (lesson 13.2) and a response that waits for the full text before it starts to speak is a bug class of its own. This module did not measure local TTS latency, so use your own numbers: run each case several times, and report the median and the 95th percentile. On the demo engine the latencies are simulated: 88 ms for the decimal sentence and 130 ms total for its round trip are not timings of any real engine.

### Limits and validation

Text is 1 to 500 characters. Test the boundaries: 1, 500 and 501 characters; empty text; text with only symbols; text with markup, quotes or newlines. Sending 501 characters returns 422. An unknown voice returns 422. These are the same hard checks you wrote for every other API.

## 7. Voices and pipelines

Test every voice you ship (`GET /api/multimodal/status` lists them), in every language you support, and expect 422 for an unknown voice. Local engines, 2026-12-01: round trip WER was Samantha 0.035, Daniel 0.035 and Rishi 0.018; with eight cases a 0.017 difference is under one word, so read it as no voice failing. A voice assistant chains speech to text, a language model and text to speech: test each link (`stt/evaluate`, your text evals, `spoken_text`, `tts/roundtrip`) and the total, and when an end-to-end test fails look at the transcript before you blame the model, because a recognition error becomes the model's input.

## 8. Accessibility

The rule in the app is that every TTS response carries `transcript`, the text alternative for people who cannot hear the audio. The check is trivial and important:

```python
text = "Dr. Smith scored 87% on the 21st."
out = api.post("/tts", json={"text": text}).json()
assert out["transcript"] == text
```

Note what the field is: the original written text, not the spoken form. Someone reading the alternative wants "87%", not "eighty seven percent". The Web Content Accessibility Guidelines ask for a text alternative for audio-only content (success criterion 1.2.1), and for a text alternative of any non-text content (1.1.1). Beyond the field, test that your UI shows it, that audio does not start on its own, that the user can pause it, and that there is a text path through the whole feature, so no user must listen to get an answer.

## 9. Misconception deep-dive: "if the round trip passes, the voice is fine"

The belief treats the round trip as a quality score. It is a regression check on intelligibility, between two models, on eight sentences. A pass means the recogniser recovered the words in those cases. It does not mean the numbers are spoken correctly in all cases (the buggy build passed a 0.10 gate), nor that the voice is natural, nor that users will understand a name the engine mispronounces in a way the recogniser also expects. Treat a pass as evidence for one claim: the words survive. Everything else needs its own test: exact text assertions for normalisation, listening tests for naturalness, and a text alternative for accessibility.

## 10. How to test it

### Hard and soft properties

| Property | Type | Check |
|---|---|---|
| Decimals, percentages, ordinals spoken as words | Hard | `spoken_text` equals the reference |
| Abbreviations expanded in the right sense | Hard | `spoken_text` for both readings |
| `transcript` equals the input text | Hard | String equality |
| Unknown voice, empty text and over-length text rejected | Hard | 422 |
| Round-trip WER per slice under a ceiling | Soft | Ceiling agreed with the product owner |
| Latency percentiles under targets | Soft | Several runs |
| Naturalness and prosody | Soft | Listening test |

### A pytest file

```python
import httpx

api = httpx.Client(base_url="http://127.0.0.1:8000/api/multimodal", timeout=120)


def test_numbers_are_spoken_as_words():
    out = api.post("/tts", json={"text": "Lesson 17.6 starts in 3 days."}).json()
    assert "seventeen point six" in out["spoken_text"].lower()


def test_abbreviations_are_expanded():
    out = api.post("/tts", json={"text": "Dr. Smith scored 87% on the 21st."}).json()
    spoken = out["spoken_text"].lower()
    assert "doctor smith" in spoken and "eighty seven percent" in spoken and "twenty first" in spoken


def test_every_response_has_a_text_alternative():
    text = "Dr. Smith scored 87% on the 21st."
    assert api.post("/tts", json={"text": text}).json()["transcript"] == text


def test_roundtrip_is_clean_per_slice():
    rep = api.post("/tts/evaluate", json={}).json()
    assert rep["overall"]["pooled_wer"] <= 0.10
    assert {s["slice"]: s["pooled_wer"] for s in rep["slices"] if s["pooled_wer"] > 0.20} == {}
```

Measured on the demo engine against a clean app on port 8081, all four pass. With `mm_tts_bad_normalisation` on port 8082, the first two fail and the last two still pass, which is the point of the earlier section.

## 11. From Selenium and Cucumber

| What you know | The TTS equivalent |
|---|---|
| Asserting the rendered text of a label | Asserting `spoken_text` |
| A lookup table for expected localised strings | A table of written and spoken forms |
| Data-driven tests over locales | Data-driven tests over voices and languages |
| An accessibility check for `alt` or `aria-label` | The `transcript` field and a UI text path |
| An end-to-end test that clicks through | The round trip, with intermediate asserts on each stage |

```gherkin
Scenario Outline: Written forms are spoken as words
  When I synthesise "<text>"
  Then the spoken text contains "<spoken>"
  And the transcript equals "<text>"

  Examples:
    | text                            | spoken               |
    | Lesson 17.6 starts in 3 days.   | seventeen point six  |
    | The pass rate was 87%.          | eighty seven percent |
    | Dr. Rao reviewed the test plan. | doctor rao           |
```

## 12. Common misconceptions

| Belief | Reality |
|---|---|
| "A round trip proves the voice is good" | It proves the words survived. It cannot judge naturalness or prosody |
| "Low round-trip WER means correct normalisation" | The buggy build scored 0.070 and passed a 0.10 gate |
| "If audio comes out, TTS works" | Fluent audio can say "seventeen six" |

## 13. Interview questions

<details markdown="1">
<summary>How do you test text to speech without listening to it?</summary>

Assert on the normalised text for numbers, decimals, percentages and abbreviations, check the transcript field, validate inputs and voices, and run a round trip through a speech recogniser for a regression score. State that this covers intelligibility; naturalness and prosody need listening tests.
</details>

<details markdown="1">
<summary>What does a TTS to STT round trip not tell you?</summary>

Naturalness, prosody, pacing, audio artefacts, and whether a voice suits its use. A recogniser understands flat speech perfectly. It also mixes two models: their errors can cancel, and a recogniser can be wrong in the same way the synthesiser is.
</details>

<details markdown="1">
<summary>The round-trip WER is 0.07 and the gate is 0.10. Can you ship?</summary>

Not on that evidence alone. In the measured example a normalisation bug that read 17.6 as "seventeen six" scored 0.070. Look at the slices (abbreviations were 0.167) and assert on the spoken text for the categories that matter. A small aggregate can hide a systematic defect.
</details>

<details markdown="1">
<summary>What accessibility checks belong on a voice feature?</summary>

A text alternative for every audio output, equal to the original text; a UI that shows it; no automatic playback; user control to pause or stop; and a text path through the whole feature so nobody needs to listen. The guidelines name text alternatives under success criteria 1.1.1 and 1.2.1.
</details>

## 14. Key takeaways

- TTS has a text stage and an audio stage; test the text stage with exact assertions.
- Numbers, decimals, percentages, ordinals and abbreviations are the usual normalisation bugs.
- A round trip is a regression check on intelligibility; its small aggregate can hide a real bug.
- A round trip cannot judge naturalness, prosody or pacing; use listening tests for those.
- Test every voice and language, report latency as percentiles, and validate limits.
- Every audio response needs a text alternative, and the UI must offer a text path.

## 15. Practice

<div class="exercise" markdown="1">
### Exercise M-3 · Core · 20 min

1. Start your own app with `uv run qa-shift`. Send `POST /api/multimodal/tts` for "Lesson 17.6 starts in 3 days." and for "Dr. Smith scored 87% on the 21st.". Write down both `spoken_text` values.
2. Check that `transcript` equals the text you sent.
3. Send `POST /api/multimodal/tts/roundtrip` with `{"case_id": "tts_decimal"}` and note `wer` and the three latency values.
4. Send a request with `"voice": "Nobody"` and with 501 characters. What status do you get, and what does the first message say?

<details markdown="1">
<summary>Show the answers</summary>

Demo engine: "Lesson seventeen point six starts in three days." and "doctor Smith scored eighty seven percent on the twenty first." The round trip WER is 0.0. An unknown voice and 501 characters both return 422; the voice message lists the nine valid voices.
</details>

### Exercise M-3 · Applied · 40 min

1. Write the four tests from section 10 and run them.
2. Add one test per remaining case in `GET /api/multimodal/fixtures` under `tts_cases`, comparing `spoken_text` with the reference `spoken` form after lower-casing and removing punctuation.
3. Add a test for each voice in `GET /api/multimodal/status`: the call returns 200 and `duration_s` is above 0.
4. List five written forms that are not in the fixtures (a date, a currency amount, a time, a version number, an identifier) and write the spoken form you would sign for each.

<details markdown="1">
<summary>Show a hint</summary>

For step 2 write a small `normalise` helper that lower-cases and removes punctuation, and apply it to both strings. Compare the same way the scorer does, or capital letters will decide your result.
</details>

### Exercise M-3 · Stretch · 30 min

1. Design a listening test for the product's voice: how many listeners, how many sentences, what rating scale, and what you would do about listeners who rate everything the same.
2. Write a paragraph explaining to a product owner why a round-trip WER of 0.035 does not say the voice sounds good.
3. Optional, with `QA_SHIFT_MM_ENGINE=local` on macOS: run `tts/evaluate` for three voices and compare your pooled WER with the local engines, 2026-12-01 numbers above.
</div>
