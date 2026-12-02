<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Word error rate (WER) is substitutions plus deletions plus insertions, divided by the number of words in the reference. It can exceed 1.0, and it depends on normalisation rules you must write down before you score.
- Pool errors over all words instead of averaging per-sentence rates, or a three-word clip counts as much as a thirty-word one.
- Never report one number. Report WER per slice (noise, speed, voice, accent, language) and the gap between best and worst. A bug that wrecks one slice can barely move the overall figure.
- Check latency as percentiles and as real-time factor (processing time divided by audio length). A long clip should not be slower per second than a short one.
- Pass the language you mean. A request that says Spanish but is decoded as English is a bug that WER reveals only on the Spanish slice.

**Do this now:** Send `POST /api/multimodal/stt/evaluate` with `{}` to your local app. Write down the overall pooled WER, then the WER of the `fast` slice, and say what share of the overall error the fast slice causes.
</div>

When a user talks to your product, the first thing that happens is a speech recogniser turning sound into text. Everything after that, the model, the answer, the action, works on that text. If the text is wrong, the product is wrong, and it will be wrong for a reason the language model did not cause. This lesson shows you how to measure speech to text (STT) with reference sentences, how to slice the measurement so that failures stop hiding in the average, and how to test latency, language handling and repeatability. You will use the 27 audio clips bundled with QA Shift.

By the end of this lesson you can:

- Compute WER by hand and in code, and explain pooled versus mean WER
- State the normalisation rules a scorer uses and show how each changes a score
- Build a slice report and read the gap, not just the average
- Test latency with percentiles and real-time factor
- Test the language parameter, auto-detection and repeatability

**Time:** about 16 minutes reading, 90 minutes of practice.

## 1. Why this matters: three illustrative incidents

*Illustrative composites, not reports of real products.*

**The average that looked fine.** A voice assistant team reports a word error rate of 0.15 on its test set and ships. Users in cars complain. The test set was recorded in a quiet office. When the noisy clips are scored alone, the rate is several times higher. The overall figure was true and useless.

**The language switch that did nothing.** A learning app lets a student choose Spanish. The settings screen works, the API echoes "es" in the response, and the transcripts come back as English words that sound like the Spanish ones: "Abre la lección cuatro" becomes "Open the selection four". The UI test checked the field in the response. Nobody scored the text.

**The long answer that took forever.** Five seconds of audio transcribe in half a second; twenty-three seconds take ten. Decoding changed, WER did not, so an accuracy-only suite passes while users wait.

Each of these is found by a check on a slice, a parameter or a ratio, not by the overall WER.

## 2. How it works inside

### The edit distance behind WER

Take a reference sentence and a hypothesis (the transcript). Align them word by word with the fewest edits. A substitution replaces a word, a deletion removes one the speaker said, an insertion adds one they did not. Then:

```text
WER = (substitutions + deletions + insertions) / words in the reference
```

Worked example from the bundled `fast_1` clip. The reference is "Schedule a review for lesson four in three days." and the recogniser heard "schedule review for less than four and three days". After normalisation the reference has 9 words. The best alignment has one deletion ("a"), two substitutions (lesson becomes less, "in" becomes "and") and one insertion ("than"): four edits. WER is 4 / 9, 0.4444. The app returns exactly that:

```text
POST /api/multimodal/stt/transcribe {"audio_id": "fast_1"}
text: "schedule review for less than four and three days."
score: {"wer": 0.4444, "substitutions": 2, "deletions": 1, "insertions": 1, "reference_words": 9}
```

Insertions count, so WER can exceed 1.0. The reference "open the lesson" against "open the lesson now please thank you" has four extra words on three reference words: four insertions over three words is 1.33. A WER above 1 is not an error in the scorer.

```python
import re
import unicodedata


def edit_distance(ref, hyp):
    n, m = len(ref), len(hyp)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
    return d[n][m]


def words(text):
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9 ]", " ", text).split()


def wer(ref, hyp):
    r = words(ref)
    return edit_distance(r, words(hyp)) / len(r)


print(wer("Schedule a review for lesson four in three days.",
          "schedule review for less than four and three days"))   # 0.4444
```

### Normalisation: the rules you choose

Raw text comparison is unfair. "Lesson 4." and "lesson four" are the same utterance, but they differ in case, punctuation and the form of the number. A scorer applies normalisation to both sides first, and the rules must be written down and versioned, because every rule changes the result. The app's `normalisation` field lists its rules:

| Rule | Example | If you leave it out |
|---|---|---|
| Lower case | "Lesson" and "lesson" | Capitals count as substitutions |
| Remove punctuation | "days." and "days" | Every sentence-final word becomes an error |
| Remove accents | "lección" and "leccion" | Spanish and German scores are inflated |
| Numbers, decimals, percentages as words | "17.6" and "seventeen point six"; "87%" and "eighty seven percent" | Numeric speech is penalised for spelling style |
| Abbreviations as words (Dr., Mr., Mrs., Ms., St., vs., e.g., i.e., etc., &) | "Dr." and "doctor" | Titles score as errors |
| Spanish and German whole numbers 0 to 20 as words | "4" and "cuatro" | Number style decides the score |

With these rules "Lesson 4" and "lesson four" score 0.0. In the sketch above, `wer("lesson four", "Lesson 4")` is 0.5: the lesson's tiny scorer has no number rule. That difference is the point. Two teams with different normalisation cannot compare numbers, so write the rules in the test plan next to the threshold.

### Pooled versus mean WER

Pooling divides total errors by total reference words. The mean of per-sentence rates gives a three-word clip the same weight as a thirty-word one. Take two sentences: ten words with one error, and two words with one error. Pooled: 2 / 12, 0.167. Mean of rates: (0.1 + 0.5) / 2, 0.3. The app reports the pooled figure as `pooled_wer` and the mean as `mean_wer`; check which one a vendor quotes.

## 3. In depth: slices

### The audio fixtures

27 clips, 86 seconds in total, 16 kHz mono 16-bit WAV, all generated with macOS voices. The four English sentences are the same in every English slice, so slices differ only in the condition.

| Slice | Clips | Condition | Language |
|---|---|---|---|
| `clean` | 4 | Voice A (Samantha, en_US), 180 words per minute | en |
| `voice_b` | 4 | Voice B (Daniel, en_GB) | en |
| `accent_in` | 4 | Rishi, en_IN | en |
| `noisy` | 4 | The clean clips plus white noise at 5 dB signal-to-noise | en |
| `fast` | 4 | Samantha at 300 wpm | en |
| `spanish` | 3 | Mónica, es_ES | es |
| `german` | 3 | Anna, de_DE | de |
| `long` | 1 | 22.9 s paragraph | en |

Synthetic voices are cleaner than people: these slices test the pipeline, not real-world accuracy for any accent. A real test set needs recordings of real speakers, with consent.

### Local engines, 2026-12-01: WER by slice

Measured with faster-whisper `base` (int8, CPU) on a 16 GB Apple-silicon laptop, 308 reference words in total.

| Slice | Pooled WER | Reference words |
|---|---|---|
| `clean` | 0.000 | 38 |
| `accent_in` | 0.000 | 38 |
| `long` | 0.000 | 77 |
| `spanish` | 0.048 | 21 |
| `german` | 0.050 | 20 |
| `voice_b` | 0.053 | 38 |
| `noisy` | 0.079 | 38 |
| `fast` | 0.263 | 38 |
| Overall | 0.055 | 308 |

The overall 0.055 looks excellent. The worst slice, `fast`, is nearly five times worse, and it contributes 10 of the 17 total errors (0.263 of 38 words is 10). The `/api/multimodal/stt/evaluate` response gives `worst_slice`, `best_slice` and `slice_gap` so you can assert on the gap directly. The fast result is the real model's own weakness, not a planted bug.

A slice has 38 words, so one word is 0.026 of WER and a 0.05 difference between slices is noise; use the table to find large gaps and track regressions. The `tiny` model scored 0.136 overall (`fast` 0.816, `german` 0.20): smaller and cheaper, and the slice report shows where the saving is paid.

### Why the aggregate hides slices

Take the planted bug `mm_stt_noise_gate`, which mutes quiet speech in clips estimated below 12 dB SNR. Local engines, 2026-12-01:

| Measure | Clean app | With `mm_stt_noise_gate` | Change |
|---|---|---|---|
| Overall pooled WER | 0.055 | 0.149 | +0.094 |
| `noisy` slice | 0.079 | 0.842 | +0.763 |
| Every other slice | unchanged | unchanged | 0 |

Only 4 of 27 clips are noisy, so the overall number moves by 0.09 while the slice moves by 0.76. If your gate says "overall WER under 0.20" this bug passes. The measured demo run is consistent: with the bug on, the `noisy` slice reads 0.8421 and the overall 0.2565 on the demo engine, which replays recordings. The fix to the test is structural: one threshold per slice, and a threshold on the gap.

## 4. In depth: latency, language and repeatability

### Latency and real-time factor

`POST /api/multimodal/stt/transcribe` returns `latency_ms`, `duration_s` and `real_time_factor`, which is latency divided by duration. A factor of 0.13 means ten seconds of audio take 1.3 seconds. For a live conversation you need the factor well under 1; for batch work it is a cost question.

Local engines, 2026-12-01: pooled over the 27 clips the median latency is 673 ms and the 95th percentile 1,036 ms. The long clip (77 words, 22.9 seconds) took 2.9 seconds, a factor of 0.13. Always report percentiles: one slow turn barely moves the median but sets the 95th percentile, and users remember it.

The rule in the spec is that latency grows roughly in proportion to audio length, so the factor of a long clip is no higher than a short one. The planted bug `mm_stt_long_audio_latency` decodes clips over 15 seconds in growing prefixes (0 to 5 s, 0 to 10 s, and so on) and keeps the last result. Same long clip, same WER of 0.00, but 9.8 seconds instead of 2.9. On the demo engine, with the bug on, the factor for `long_1` is 0.312 against 0.216 for a short clip; with the bug off it is 0.098. A latency test, not an accuracy test, catches this. Demo-engine latencies are simulated: real in shape, not real timings.

### The language parameter

The request takes `"language": "en"`, `"es"`, `"de"` or `null`. `null` means auto-detect. The response returns the requested value as `language` and what the model used as `detected_language`, with `language_probability` when the engine knows it.

The spec: transcription uses the requested language. The planted bug `mm_stt_language_ignored` always runs English while still echoing the requested code. Local engines, 2026-12-01: `spanish` WER 1.095 and `german` 0.60, English unchanged at 0.00. A WER of 1.095 is above 1: the English output has more errors than the reference has words. On the demo engine with the bug on, the same request returns:

```text
POST /api/multimodal/stt/transcribe {"audio_id": "spanish_1", "language": "es"}
text: "Open the selection 4 of the course."   detected_language: "en"   wer 1.0
```

Two cheap tests: assert `detected_language` equals the requested language on one clip per language, and assert a WER ceiling on that clip, because the response fields can lie.

Auto-detect is its own feature. Local engines, 2026-12-01: auto-detect got all 6 Spanish and German clips right. Short clips and mixed-language speech are where it fails, so build slices for them if your users switch languages.

### Repeatability

Beam-search decoding is deterministic for the same audio and settings. Local engines, 2026-12-01: the same clip three times gave 1 distinct transcript. That is a hard property; if it fails, look for sampling, a changed model or a stateful cache. Pin the library version and re-baseline on upgrade.

## 5. Misconception deep-dive: "WER is the quality of the product"

WER counts every word equally; a product does not. In "Schedule a review for lesson four in three days", an error on "a" costs the same WER as an error on "four" and very different user harm. Two recognisers with equal WER can differ completely in task success. Add a second measure, task success on spoken commands (did the right lesson get scheduled), next to WER. WER is a good regression detector and a poor product score.

## 6. How to test it

### Hard and soft properties

| Property | Type | Check |
|---|---|---|
| Both `audio_id` and `audio_base64` returns 422, neither returns 422, unknown id returns 404 | Hard | Status code |
| Requested language is the language used | Hard | `detected_language == requested` on one clip per language |
| Same clip, same transcript | Hard | Three runs, one distinct text |
| Real-time factor of a long clip at most that of a short clip | Hard | Compare two clips |
| Per-slice WER under its ceiling | Soft | Ceilings agreed with the product owner |
| Gap between best and worst slice under a limit | Soft | `slice_gap` |

### Test design

1. Write the normalisation rules first, and version them with the test set.
2. Build slices from the conditions your users have: noise, speed, voice, accent, channel, language. Keep the sentence content constant across slices so differences are caused by the condition.
3. Set one ceiling per slice, and one for the gap. A gate on the overall figure alone is the mistake to avoid.
4. Add checks that do not depend on accuracy: language, latency, repeatability, input validation.

### A pytest file

```python
import httpx
import pytest

api = httpx.Client(base_url="http://127.0.0.1:8000/api/multimodal", timeout=120)

CEILINGS = {"clean": 0.05, "voice_b": 0.15, "accent_in": 0.15, "noisy": 0.15,
            "fast": 0.35, "spanish": 0.15, "german": 0.15, "long": 0.05}


def test_every_slice_is_under_its_ceiling():
    rep = api.post("/stt/evaluate", json={}).json()
    over = {s["slice"]: s["pooled_wer"] for s in rep["slices"]
            if s["pooled_wer"] > CEILINGS[s["slice"]]}
    assert over == {}, over


@pytest.mark.parametrize("clip, lang", [("spanish_1", "es"), ("german_1", "de"), ("clean_1", "en")])
def test_requested_language_is_used(clip, lang):
    out = api.post("/stt/transcribe", json={"audio_id": clip, "language": lang}).json()
    assert out["detected_language"] == lang
    assert out["score"]["wer"] <= 0.25


def test_latency_scales_with_length():
    short = api.post("/stt/transcribe", json={"audio_id": "clean_1"}).json()
    long_ = api.post("/stt/transcribe", json={"audio_id": "long_1"}).json()
    assert long_["real_time_factor"] <= short["real_time_factor"]
```

Measured on the demo engine against a clean app on port 8081: all pass. The ceilings sit above the measured values (`fast` 0.263 against 0.35) so that normal variation does not flip them, and below the buggy values (`noisy` 0.842 against 0.15) so that the bug does.

## 7. From Selenium and Cucumber

| What you know | The speech equivalent |
|---|---|
| Test data tables with browser and device columns | Slices: voice, noise, speed, accent, language |
| A pass rate per browser, not one overall | WER per slice, plus the gap |
| Explicit waits and page-load timing | Latency percentiles and real-time factor |
| Locale tests (`Locale.GERMANY`) | The language parameter and `detected_language` |

```gherkin
Scenario Outline: Slices stay under their ceiling
  When I evaluate the "<slice>" audio slice
  Then the pooled WER is at most <ceiling>

  Examples:
    | slice   | ceiling |
    | clean   | 0.05    |
    | noisy   | 0.15    |
    | fast    | 0.35    |
    | spanish | 0.15    |
```

## 8. Common misconceptions

| Belief | Reality |
|---|---|
| "WER above 1 means the scorer is broken" | Insertions count, so Spanish decoded as English scored 1.095 |
| "Overall WER is the headline" | A 0.76 slice move shifted the overall by 0.09 |
| "Lower WER always means a better product" | Only if errors land on irrelevant words. Measure task success too |
| "A language code in the response proves the language was used" | The bug echoed the code and decoded English |

## 9. Interview questions

<details markdown="1">
<summary>Your STT test set has a WER of 0.06. What else do you ask for before you approve a release?</summary>

The per-slice WER and the gap between best and worst, the normalisation rules, the number of words per slice, latency percentiles, and task success on spoken commands. A low overall number can hide a collapsed slice: in the measured example a noise gate moved overall WER from 0.055 to 0.149 and the noisy slice from 0.079 to 0.842.
</details>

<details markdown="1">
<summary>Why can WER be greater than 1?</summary>

Insertions are errors and the denominator is the reference word count. A transcript with more wrong words than the reference has words scores above 1. Spanish audio decoded as English scored 1.095 in the local measurement.
</details>

<details markdown="1">
<summary>How would you catch a bug where the language setting is ignored?</summary>

Assert `detected_language` equals the requested one on one clip per language and score the transcript against the reference with a ceiling. The API can echo the requested code while decoding in another language, so check the text as well as the field.
</details>

<details markdown="1">
<summary>A release makes long audio slower but accuracy is unchanged. How do you catch it?</summary>

Test the real-time factor: a long clip must not be slower per second than a short one. Compare a short and a long clip and assert on the ratio. Also track the 95th percentile, not only the median. In the measured example the long clip took 9.8 seconds instead of 2.9 with the same WER.
</details>

## 10. Key takeaways

- WER is edits over reference words, can exceed 1, and needs written normalisation rules.
- Pool errors and report per slice; gate on slices and the gap, not the overall figure.
- Slices of a few clips are for finding large gaps; one word moves a 38-word slice by 0.026.
- Latency needs percentiles and a real-time factor; accuracy tests do not catch latency bugs.
- Check the language parameter against the transcript, not the response field.
- Repeatability on the same clip is a hard property for a deterministic decoder.

## 11. Practice

<div class="exercise" markdown="1">
### Exercise M-2 · Core · 20 min

1. Start your own app with `uv run qa-shift`. Send `POST /api/multimodal/stt/transcribe` for `clean_1` and for `fast_1`. Write down the WER, the word counts and the real-time factor of each.
2. Compute by hand the WER if the reference is "open the lesson" and the transcript is "open a lesson". Then compute it for "open the lesson now please".
3. Send `POST /api/multimodal/stt/evaluate` with `{"slices": ["clean", "noisy"]}`. Which slice is worst and what is the gap?

<details markdown="1">
<summary>Show the answers</summary>

Step 1 on the demo engine: `clean_1` WER 0.0 and factor 0.216; `fast_1` WER 0.4444 and factor 0.619. Step 2: one substitution in three words, 0.333; then two insertions, 0.667. Step 3: `noisy` is worst at 0.0789, with `clean` at 0.0, so the gap is 0.0789.
</details>

### Exercise M-2 · Applied · 40 min

1. Write the three tests from section 6 and run them. Add a repeatability test: three transcriptions of `noisy_1` give one distinct text.
2. Add a test that `slice_gap` from a full evaluation is under 0.35.
3. Add a validation test: both ids returns 422, no id returns 422, an unknown id returns 404.

### Exercise M-2 · Stretch · 30 min

1. Write a one-page speech test plan: slices, number of clips per slice, normalisation rules, thresholds, latency targets and the language checks.
2. Optional, with `QA_SHIFT_MM_ENGINE=local`, `uv sync --extra multimodal` and `uv run python -m qa_shift.multimodal setup`: run the evaluation and compare your slice table with the one above. Try `QA_SHIFT_STT_MODEL=tiny` and record what moves.
</div>
