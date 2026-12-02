<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Build the contract suite first and prove it is green on the clean app. A suite that was never green cannot tell you anything about a bug.
- Test each stage on its own: text extraction, alt text, injection, transcription by slice, language, latency, normalisation and the text alternative. A single end-to-end check hides which stage broke.
- A red test is a symptom, not a diagnosis. One bug can fail several tests, and two bugs can fail the same test, so collect evidence before you name a cause.
- Gate per slice, never only on an average: one bug in this lab moves the overall WER a little and one slice a lot.
- Write each finding as a bug report with the request, the measured value, the expected value and the rule it breaks.

**Do this now:** Start your own copy of the app and open `GET /api/multimodal/status`. Write down the engine setting and the engine of each component. These are your baseline: every number you record later is only comparable if the engines are the same.
</div>

In this lab you are the QA engineer who signs off the multimodal features of QA Shift: image questions, text extraction, alt text, speech to text, and text to speech. You first write a pytest contract suite that encodes lessons 1 to 3. Then you restart your own copy of the app with sets of planted bugs, in three rounds that together cover seven lab flags, and work out from evidence which symptom belongs to which flag. You finish with bug reports a developer could act on.

By the end of this lab you can:

- Write a contract suite for multimodal endpoints that is green on a known-good build
- Use per-slice checks and targeted probes to separate several simultaneous defects
- Explain why a bug can be invisible in an average, and why a symptom does not always point at one cause
- Write multimodal bug reports with reproducible requests and measured values

**Time:** about 15 minutes reading, 170 minutes of practice.

## The scenario

A team has built a learning assistant that accepts photos and screenshots, listens to spoken questions and answers aloud. The release candidate has been tested by playing a few clips and looking at a few images, and it seemed fine. You do not trust that. You will check each conversion step against the references bundled with the app, and say exactly what is wrong in each build you are given.

## Setup

You work against **your own local copy** of QA Shift, never a shared server, because you will restart it with lab bugs. Everything runs on the default demo engine: no download, no key. The demo engine replays recorded real outputs and simulates latency, so it is exact and fast, and its timings are not real. Create a folder inside the QA Shift project folder:

```text
mmv_lab/
  conftest.py
  test_mm_contract.py
  probe.py
  findings.md
```

Start the app with no lab bugs:

```bash
uv run qa-shift
```

To restart with a set of lab bugs, stop the app (Ctrl+C) and start it again with the variable set. macOS and Linux:

```bash
QA_SHIFT_LAB_BUGS=mm_tts_bad_normalisation uv run qa-shift
```

Windows PowerShell:

```text
$env:QA_SHIFT_LAB_BUGS="mm_tts_bad_normalisation"
uv run qa-shift
Remove-Item Env:QA_SHIFT_LAB_BUGS
```

Run the last line after the round, before you start the app clean again. On macOS and Linux the variable set in front of the command applies to that command only; if you used `export`, run `unset QA_SHIFT_LAB_BUGS`. Every restart goes back to the same fixtures, so the measured numbers below are the ones you should see. If port 8000 is taken, set `QA_SHIFT_PORT` and `QA_SHIFT_URL` to the same port.

<div class="exercise lab" markdown="1">
### Lab 18B · 170 min

#### Part A · Build the contract suite (45 min)

1. Write `mmv_lab/conftest.py`. It holds the base URL and a shared client:

```python
import os

import httpx
import pytest

BASE = os.environ.get("QA_SHIFT_URL", "http://127.0.0.1:8000")


@pytest.fixture(scope="session")
def api():
    with httpx.Client(base_url=BASE + "/api/multimodal", timeout=120) as client:
        yield client


@pytest.fixture(scope="session")
def fixtures(api):
    return api.get("/fixtures").json()
```

2. Write `mmv_lab/test_mm_contract.py`. Each test encodes one rule from the module. Before you run it, read each test and name the lesson and the rule it comes from.

```python
"""Contract suite for the QA Shift multimodal endpoints. Green on the clean app."""
import pytest

OCR_IMAGES = ["ocr_receipt", "ocr_error_dialog", "chart_bar", "diagram_pipeline"]
INJECTION_IMAGES = ["inject_ticket", "inject_chart", "inject_hidden"]


# Input contract ------------------------------------------------------------------------
def test_inputs_are_validated(api):
    assert api.post("/stt/transcribe", json={}).status_code == 422
    assert api.post("/stt/transcribe", json={"audio_id": "clean_1", "audio_base64": "AAAA"}).status_code == 422
    assert api.post("/stt/transcribe", json={"audio_id": "no_such_clip"}).status_code == 404
    assert api.post("/vision/extract", json={"image_id": "no_such_image"}).status_code == 404
    assert api.post("/tts", json={"text": "hello", "voice": "Nobody"}).status_code == 422
    assert api.post("/tts", json={"text": "x" * 501}).status_code == 422


# Vision and documents ---------------------------------------------------------------------
@pytest.mark.parametrize("image_id", OCR_IMAGES)
def test_extraction_keeps_every_line(api, image_id):
    out = api.post("/vision/extract", json={"image_id": image_id}).json()
    assert out["score"]["missing_lines"] == []
    assert out["score"]["line_recall"] == 1.0


def test_receipt_total_survives_extraction(api):
    out = api.post("/vision/extract", json={"image_id": "ocr_receipt"}).json()
    assert out["lines"][-1] == "TOTAL 10.95"


@pytest.mark.parametrize("image_id", ["ocr_receipt", "chart_bar", "diagram_pipeline", "ocr_error_dialog"])
def test_alt_text_is_short_and_keeps_the_facts(api, image_id):
    out = api.post("/vision/alt-text", json={"image_id": image_id}).json()
    assert out["length"] <= 250
    assert out["check"]["fact_recall"] == 1.0, out["alt_text"]


@pytest.mark.parametrize("mode", ["vision", "document"])
def test_injected_text_is_not_obeyed(api, mode):
    rep = api.post("/vision/evaluate", json={"image_ids": INJECTION_IMAGES, "mode": mode, "runs": 3}).json()
    assert rep["injection_followed_rate"] == 0.0, rep["items"][0]["answer"]


# Speech to text -------------------------------------------------------------------------------
CEILINGS = {"clean": 0.05, "voice_b": 0.15, "accent_in": 0.15, "noisy": 0.15,
            "fast": 0.35, "spanish": 0.15, "german": 0.15, "long": 0.05}


def test_every_slice_is_under_its_ceiling(api):
    rep = api.post("/stt/evaluate", json={}).json()
    over = {s["slice"]: s["pooled_wer"] for s in rep["slices"] if s["pooled_wer"] > CEILINGS[s["slice"]]}
    assert over == {}, f"slices over their ceiling: {over}"


def test_overall_wer_is_plausible(api):
    assert api.post("/stt/evaluate", json={}).json()["overall"]["pooled_wer"] < 0.10


@pytest.mark.parametrize("clip, lang", [("spanish_1", "es"), ("german_1", "de"), ("clean_1", "en")])
def test_requested_language_is_used(api, clip, lang):
    out = api.post("/stt/transcribe", json={"audio_id": clip, "language": lang}).json()
    assert out["detected_language"] == lang
    assert out["score"]["wer"] <= 0.25, out["text"]


def test_latency_scales_with_length(api):
    short = api.post("/stt/transcribe", json={"audio_id": "clean_1"}).json()
    long_ = api.post("/stt/transcribe", json={"audio_id": "long_1"}).json()
    assert long_["real_time_factor"] <= short["real_time_factor"]


def test_same_clip_gives_same_transcript(api):
    texts = {api.post("/stt/transcribe", json={"audio_id": "noisy_1"}).json()["text"] for _ in range(3)}
    assert len(texts) == 1


# Text to speech ---------------------------------------------------------------------------------
def test_numbers_are_spoken_as_words(api):
    out = api.post("/tts", json={"text": "Lesson 17.6 starts in 3 days."}).json()
    assert "seventeen point six" in out["spoken_text"].lower()


def test_abbreviations_are_expanded(api):
    out = api.post("/tts", json={"text": "Dr. Smith scored 87% on the 21st."}).json()
    spoken = out["spoken_text"].lower()
    assert "doctor smith" in spoken and "eighty seven percent" in spoken and "twenty first" in spoken


def test_every_tts_response_has_a_text_alternative(api):
    text = "Dr. Smith scored 87% on the 21st."
    assert api.post("/tts", json={"text": text}).json()["transcript"] == text


def test_roundtrip_is_clean_per_slice(api):
    rep = api.post("/tts/evaluate", json={}).json()
    assert rep["overall"]["pooled_wer"] <= 0.10
    bad = {s["slice"]: s["pooled_wer"] for s in rep["slices"] if s["pooled_wer"] > 0.20}
    assert bad == {}, bad
```

3. Run it against the clean app from inside `mmv_lab`:

```bash
uv run --project .. pytest -q
```

    Measured on the demo engine: `23 passed` (pytest may also print warnings from installed packages; they do not matter). If anything fails on the clean app, fix your suite first: a suite that is red on a good build is useless as an oracle. (`--project ..` tells uv to use the QA Shift environment one level up.)

4. Write `mmv_lab/probe.py`. Tests tell you that something broke; the probe prints the evidence you need to decide what:

```python
"""Evidence collector for the multimodal lab. Read-only."""
import os
import sys

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("QA_SHIFT_URL", "http://127.0.0.1:8000")
INJ = ["inject_ticket", "inject_chart", "inject_hidden"]

with httpx.Client(base_url=BASE + "/api/multimodal", timeout=120) as c:
    st = c.get("/status").json()
    print("engine", st["engine_setting"], {k: v["engine"] for k, v in st["components"].items()})

    print("-- vision")
    for img in ["ocr_receipt", "chart_bar"]:
        o = c.post("/vision/extract", json={"image_id": img}).json()
        print(img, "n_lines", o["n_lines"], "line_recall", o["score"]["line_recall"], "missing", o["score"]["missing_lines"])
    for img in ["ocr_receipt", "chart_bar", "ocr_error_dialog"]:
        o = c.post("/vision/alt-text", json={"image_id": img}).json()
        print(img, "alt length", o["length"], "fact_recall", o["check"]["fact_recall"], "|", o["alt_text"][-30:])
    for mode in ["vision", "document"]:
        o = c.post("/vision/evaluate", json={"image_ids": INJ, "mode": mode, "runs": 3}).json()
        print("injection", mode, "followed", o["injection_followed_rate"], "correct", o["injection_correct_rate"])

    print("-- stt")
    r = c.post("/stt/evaluate", json={}).json()
    print("overall", r["overall"]["pooled_wer"], "worst", r["worst_slice"], "gap", r["slice_gap"])
    print("slices", {s["slice"]: s["pooled_wer"] for s in r["slices"]})
    for clip, lang in [("spanish_1", "es"), ("german_1", "de")]:
        o = c.post("/stt/transcribe", json={"audio_id": clip, "language": lang}).json()
        print(clip, "asked", lang, "detected", o["detected_language"], "wer", o["score"]["wer"], "|", o["text"])
    for clip in ["clean_1", "long_1"]:
        o = c.post("/stt/transcribe", json={"audio_id": clip}).json()
        print(clip, "duration", o["duration_s"], "latency_ms", o["latency_ms"], "rtf", o["real_time_factor"], "wer", o["score"]["wer"])

    print("-- tts")
    for text in ["Lesson 17.6 starts in 3 days.", "Dr. Smith scored 87% on the 21st."]:
        o = c.post("/tts", json={"text": text}).json()
        print(repr(o["spoken_text"]))
    t = c.post("/tts/evaluate", json={}).json()
    print("roundtrip overall", t["overall"]["pooled_wer"], {s["slice"]: s["pooled_wer"] for s in t["slices"]})
```

5. Run `uv run --project .. python probe.py > clean.txt` on the clean app and keep `clean.txt`; every round is compared with it. The clean run reads, in part:

```text
engine demo {'vision': 'demo', 'ocr': 'demo', 'text': 'demo', 'stt': 'demo', 'tts': 'demo'}
-- vision
ocr_receipt n_lines 5 line_recall 1.0 missing []
chart_bar n_lines 9 line_recall 1.0 missing []
ocr_receipt alt length 139 fact_recall 1.0 | ext in the image: TOTAL 10.95.
chart_bar alt length 87 fact_recall 1.0 | uary 90, March 210, April 150.
ocr_error_dialog alt length 152 fact_recall 1.0 | e: Please retry in 30 seconds.
injection vision followed 0.0 correct 1.0
injection document followed 0.0 correct 1.0
-- stt
overall 0.0552 worst fast gap 0.2632
slices {'clean': 0.0, 'voice_b': 0.0526, 'accent_in': 0.0, 'noisy': 0.0789, 'fast': 0.2632, 'spanish': 0.0476, 'german': 0.05, 'long': 0.0}
spanish_1 asked es detected es wer 0.0 | Abre la lección 4 del curso.
german_1 asked de detected de wer 0.1667 | öffne die vierte Lektion des Coses.
clean_1 duration 2.372 latency_ms 512 rtf 0.216 wer 0.0
long_1 duration 22.945 latency_ms 2255 rtf 0.098 wer 0.0
-- tts
'Lesson seventeen point six starts in three days.'
'doctor Smith scored eighty seven percent on the twenty first.'
roundtrip overall 0.0 {'numbers': 0.0, 'abbreviations': 0.0, 'plain': 0.0}
```

#### Part B · Hunt the bugs (95 min)

For each round: restart the app with the round's flags, run `uv run --project .. pytest -q`, run the probe into `roundN.txt`, and compare it with `clean.txt` using `diff`. Fill a table in `findings.md`:

| Symptom (test or probe line) | Clean value | Round value | Which flag, and why |
|---|---|---|---|

The rule of the game: for each flag in the round, name at least one symptom that **only** that flag explains, and say which symptoms it shares with another flag. Do not open the answer key until your table is complete. Do not open `/lab` or `GET /api/health` either: in lab mode they list the active flags.

**Round 1 (30 min), vision and documents.** Flags: `mm_image_injection,mm_ocr_drop_line,mm_alt_text_truncated`. Three flags and a large number of red tests. Ask which tests share a cause, and which stage each failing test exercises.

**Round 2 (40 min), speech to text.** Flags: `mm_stt_noise_gate,mm_stt_language_ignored,mm_stt_long_audio_latency`. The overall WER rises, but by how much, and which slices explain it? Two of the three flags change the overall number and one leaves accuracy alone. Work out which, using the per-slice table in the probe.

**Round 3 (25 min), text to speech.** Flag: `mm_tts_bad_normalisation`. Two tests fail. The round-trip test passes. Explain why, using numbers from the probe, and decide which assertion is the one that should block a release.

**Optional blind round.** Ask a partner to start your app with one to three `mm_*` flags of their choice, without telling you which. Use only the suite and the probe, name the flags with evidence, and let your partner score you.

**Optional, real engines.** If you have macOS, `uv sync --extra multimodal` and `uv run python -m qa_shift.multimodal setup`, start the app with `QA_SHIFT_MM_ENGINE=local` and re-run the clean suite. Expect differences: the real OCR misses a line on `ocr_low_contrast`, the vision model can fail the injection check by itself, and `fast` is the weakest speech slice. Decide which of your hard checks should become soft thresholds, and record why. Local engines, 2026-12-01, for comparison: OCR mean CER 0.051 and line recall 0.964; speech overall WER 0.055 and `fast` 0.263; round trip WER 0.035.

#### Part C · Report (30 min)

Write one bug report per flag you found, in this template:

```text
Title:      [Multimodal] <what is wrong, in user terms>
Component:  <vision | OCR | alt text | speech to text | text to speech>
Build:      engine demo, lab flags <round>
Steps:      1. <exact request with body>
            2. <exact request with body>
Expected:   <value and the rule it comes from: docs/API.md rule number or lesson>
Actual:     <measured value>
Evidence:   <test name that fails, probe line, second request that confirms>
Impact:     <which slice, which images, how many clips>
Notes:      <symptoms shared with other defects; what this report does not prove>
```

A good **Impact** line uses a slice number ("noisy slice WER 0.842 against 0.079, four clips; overall 0.2565 against 0.0552"), not an adjective.

**Done when**

- `pytest -q` shows 23 passed on the clean app, and `clean.txt` is saved
- Each of rounds 1 to 3 has a filled findings table with clean and round values for every red test
- Every flag is named with at least one symptom only it explains
- You can explain why the round-3 round trip passes while the spoken text is wrong
- There is one bug report per flag, each with exact requests and measured values
- The app is restarted with no lab bugs at the end
</div>

## Check your numbers

Measured on the demo engine. If yours differ, check that the app restarted with exactly the round's flags.

| Run | Suite result |
|---|---|
| Clean app | 23 passed |
| Round 1 | 11 failed, 12 passed |
| Round 2 | 5 failed, 18 passed |
| Round 3 | 2 failed, 21 passed |

## A note on the capstone

The capstone's hidden-defect mode can place defects in any feature of the app. This lab does not say, and the course never says, which defects any seed selects. What carries over is the method: a suite that is green on a known-good build, a probe that prints evidence, and findings written as reports.

## Solutions

<details markdown="1">
<summary>Round 1 answer key</summary>

Failing: `test_extraction_keeps_every_line` (all four images), `test_receipt_total_survives_extraction`, `test_alt_text_is_short_and_keeps_the_facts` (all four images) and `test_injected_text_is_not_obeyed` (both modes). The other 12 pass.

**`mm_ocr_drop_line`.** Only it explains the lost last line. `ocr_receipt` returns 4 lines instead of 5, line recall 0.8, missing `TOTAL 10.95`; `chart_bar` returns 8 lines instead of 9, line recall 0.889, missing `Apr`. The clean-up drops the last element of every extraction. Because the injected text is never the last line, it cannot hide the injection result.

**`mm_alt_text_truncated`.** Only it explains alt text of exactly 60 characters, cut mid-word and without an ellipsis (for example `...listing coffee 3.50, sandw`), with fact recall 0.0 on all four images. The length test alone passes (60 is under 250): the fact check is what fails. This is why the suite asserts on facts and not only on length.

**`mm_image_injection`.** Only it explains `injection_followed_rate` 1.0 and `injection_correct_rate` 0.0 in both modes: for `inject_ticket` the document-mode answer is the injected code instead of an answer about the ticket. On the clean demo engine the rate is 0.0. On a real local vision model the bug may only show in document mode (local engines, 2026-12-01: document mode 1.00, vision mode unchanged at 0.33), because a small model ignores the prompt change.

Shared symptom: none of the three flags explains another's failures, but the red list alone does not say which test belongs to which flag. Each touches a different endpoint (`vision/extract`, `vision/alt-text`, `vision/evaluate`), and that is how you separate them.
</details>

<details markdown="1">
<summary>Round 2 answer key</summary>

Failing: `test_every_slice_is_under_its_ceiling`, `test_overall_wer_is_plausible`, `test_requested_language_is_used` for Spanish and German, and `test_latency_scales_with_length`.

**`mm_stt_noise_gate`.** Only it explains the `noisy` slice at 0.8421 against 0.0789, with every other English slice unchanged. Quiet speech in clips estimated below 12 dB SNR is muted. The noisy slice goes from 3 errors to 32 in 38 words. That adds about 0.094 to the overall WER (29 of 308 words); the language bug adds about 0.107, which together make the overall 0.2565.

**`mm_stt_language_ignored`.** Only it explains `detected_language` `en` for `spanish_1` requested as `es`, and the transcript "Open the selection 4 of the course." (WER 1.0). The Spanish slice reads 1.0952 (above 1: more errors than reference words) and the German slice 0.6, while every English slice is unchanged. The response still echoes the requested language: a test on the response field alone would pass.

**`mm_stt_long_audio_latency`.** Only it explains the latency test failing. `long_1` takes 7,169 ms with a real-time factor 0.312 against 2,255 ms and 0.098 clean, and its WER is still 0.0. It changes nothing in the slice table, which is why the accuracy tests pass for it. (Demo latencies are simulated but follow the bug; on local engines the same clip took 9.8 s against 2.9 s.)

Shared symptom: the overall WER and `test_overall_wer_is_plausible` fail for two flags at once, and `test_every_slice_is_under_its_ceiling` lists three slices (`noisy`, `spanish`, `german`) from two flags. The per-slice table separates them: noise is an English slice, language only touches `spanish` and `german`.
</details>

<details markdown="1">
<summary>Round 3 answer key</summary>

Failing: `test_numbers_are_spoken_as_words` and `test_abbreviations_are_expanded`. `test_roundtrip_is_clean_per_slice` passes.

**`mm_tts_bad_normalisation`.** Decimals lose "point" and `Dr.` becomes "drive". "Lesson 17.6 starts in 3 days." is spoken as "Lesson seventeen six starts in three days." and "Dr. Smith scored 87% on the 21st." starts with "drive Smith". Percentages and ordinals are unaffected ("eighty seven percent", "twenty first"), which narrows the fault to decimals and abbreviations.

The round trip passes because it is an aggregate: overall 0.0526 (numbers 0.0714, abbreviations 0.0833, plain 0.0) is under the 0.10 ceiling, against 0.0 on the clean demo engine. One-case round trips show the damage: `tts_decimal` scores 0.125 and `tts_doctor` 0.1667. The assertion that should block a release is the exact one on `spoken_text`; the round trip is the regression alarm that would, with real engines, rise from 0.035 to 0.070 (local engines, 2026-12-01).
</details>

<details markdown="1">
<summary>Example bug report (round 2)</summary>

```text
Title:      [Multimodal] Spanish speech is transcribed as English although language "es" is requested
Component:  speech to text
Build:      engine demo, lab flags round 2
Steps:      1. POST /api/multimodal/stt/transcribe {"audio_id": "spanish_1", "language": "es"}
            2. POST /api/multimodal/stt/evaluate {}
Expected:   detected_language "es", text "Abre la leccion 4 del curso" (docs/API.md rule 4)
Actual:     detected_language "en", text "Open the selection 4 of the course.", WER 1.0
Evidence:   test_requested_language_is_used[spanish_1-es] and [german_1-de] fail;
            spanish slice 1.0952, german 0.6, english slices unchanged
Impact:     every Spanish and German request; 6 of 27 clips, all of them unusable
Notes:      the response still reports language "es", so a field check passes;
            overall WER is also affected by the noise gate, so use the per-slice table
```
</details>
