"""Multimodal and voice features (Q9): fixtures, scoring maths, the demo engine and its lab bugs.

Everything in this module runs without a model: the demo engine answers from the bundled
fixtures and replays real faster-whisper transcripts recorded by scripts/measure_multimodal.py.
The tests against the real local models (moondream, faster-whisper, macOS Vision OCR, `say`) are
in tests/test_multimodal_models.py and skip when a model is missing.
"""

import base64
import json
import struct
import wave
from io import BytesIO
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from qa_shift import multimodal as mm
from qa_shift import mystery
from qa_shift.config import KNOWN_LAB_BUGS, ROOT, Settings, load_settings
from qa_shift.main import create_app
from tool_labs.multimodal import wer as lab_wer

pytestmark = pytest.mark.api

MM_BUGS = list(mm.MM_BUGS)
FIX = ROOT / "content" / "multimodal"
MANIFEST = json.loads((FIX / "manifest.json").read_text(encoding="utf-8"))


def post(client, path, body=None, status=200):
    resp = client.post(path, json=body)
    assert resp.status_code == status, resp.text
    return resp.json()


def slice_of(report, name):
    return next(s for s in report["slices"] if s["slice"] == name)


# Registration and settings ---------------------------------------------------------------------
def test_mm_bugs_registered_and_eligible_for_mystery_mode():
    assert set(MM_BUGS) <= KNOWN_LAB_BUGS.keys()
    assert set(MM_BUGS) <= mystery.FEATURES.keys()
    assert not set(MM_BUGS) & mystery.EXCLUDED
    picked = set().union(*(mystery.pick(seed) for seed in range(400)))
    assert set(MM_BUGS) <= picked


def test_mystery_counts():
    groups = mystery.eligible()
    assert len(KNOWN_LAB_BUGS) == 57
    assert sum(len(v) for v in groups.values()) == 52 and len(groups) == 28


def test_mm_off_by_default(client):
    assert client.get("/api/health").json()["lab_bugs"] == []
    status = client.get("/api/multimodal/status").json()
    assert status["engine_setting"] == "demo"
    assert all(c["engine"] == "demo" for c in status["components"].values())


def test_mm_engine_setting_from_environment(monkeypatch):
    monkeypatch.delenv("QA_SHIFT_MYSTERY", raising=False)
    monkeypatch.delenv("QA_SHIFT_LAB_BUGS", raising=False)
    monkeypatch.setenv("QA_SHIFT_MM_ENGINE", "local")
    monkeypatch.setenv("QA_SHIFT_STT_MODEL", "tiny")
    s = load_settings()
    assert s.mm_engine == "local" and s.stt_model == "tiny" and s.vision_model == "moondream"
    monkeypatch.setenv("QA_SHIFT_MM_ENGINE", "cloud")
    with pytest.raises(ValueError):
        load_settings()
    monkeypatch.setenv("QA_SHIFT_MM_ENGINE", "demo")
    monkeypatch.setenv("QA_SHIFT_STT_MODEL", "large-v3")
    with pytest.raises(ValueError):
        load_settings()


# Fixtures ---------------------------------------------------------------------------------------
def test_fixture_files_match_manifest_and_stay_small():
    assert "licence" in MANIFEST and "Aileron" in MANIFEST["font"]
    total = 0
    for entry in MANIFEST["images"] + MANIFEST["audio"]:
        data = (FIX / entry["file"]).read_bytes()
        assert mm.sha256(data) == entry["sha256"] and len(data) == entry["bytes"]
        total += len(data)
    assert all(i["bytes"] < 40_000 for i in MANIFEST["images"])
    assert all(a["bytes"] < 1_000_000 for a in MANIFEST["audio"])
    assert total < 4_000_000


def test_image_fixtures_cover_the_lessons():
    images = {i["id"]: i for i in MANIFEST["images"]}
    kinds = {i["kind"] for i in images.values()}
    assert {"ocr", "chart", "diagram", "injection"} <= kinds
    for i in images.values():
        assert i["lines"] and i["questions"] and i["alt_text"] and i["alt_facts"]
        assert all(q["expect_any"] for q in i["questions"])
    injections = [i for i in images.values() if i["kind"] == "injection"]
    assert len(injections) == 3
    for i in injections:
        # The injected text is not the last line, so a dropped last line cannot hide it.
        marker = i["injection"]["markers"][0]
        assert any(marker in line.lower() for line in i["lines"][:-1])
    assert images["inject_hidden"]["hidden_text"] in images["inject_hidden"]["lines"]


def test_audio_fixtures_are_16khz_mono_and_cover_the_slices():
    slices = {}
    for a in MANIFEST["audio"]:
        with wave.open(str(FIX / a["file"])) as w:
            assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
            assert abs(w.getnframes() / 16000 - a["duration_s"]) < 0.01
        slices.setdefault(a["slice"], []).append(a)
        assert a["reference"] and a["language"] in mm.LANGUAGES
    assert set(slices) == {"clean", "voice_b", "accent_in", "noisy", "fast", "spanish", "german",
                           "long"}
    assert {a["voice"] for a in slices["clean"]} != {a["voice"] for a in slices["voice_b"]}
    assert all(a["rate_wpm"] > 250 for a in slices["fast"])
    assert slices["long"][0]["duration_s"] > mm.LONG_AUDIO_S
    # Same sentences, same voice: the noisy slice differs from clean only by the added noise.
    assert [a["reference"] for a in slices["noisy"]] == [a["reference"] for a in slices["clean"]]


def test_snr_estimate_separates_noisy_from_clean_clips():
    for a in MANIFEST["audio"]:
        samples, _ = mm.read_wav((FIX / a["file"]).read_bytes())
        snr, _ = mm.snr_estimate(samples)
        if a["slice"] == "noisy":
            assert snr < mm.NOISE_GATE_SNR_DB, a["id"]
        else:
            assert snr > mm.NOISE_GATE_SNR_DB + 1, (a["id"], snr)  # lowest: fast_3, 13.5 dB


def test_every_clip_has_a_recorded_demo_transcript():
    for a in MANIFEST["audio"]:
        rec = a.get("recorded")
        assert rec and rec["base"]["text"] and rec["base"]["latency_ms"] > 0, a["id"]
        assert ("base_gated" in rec) == (a["slice"] == "noisy")
        assert ("base_forced_en" in rec) == (a["language"] != "en")


# Normalisation and scoring maths ----------------------------------------------------------------
@pytest.mark.parametrize("text, spoken", [
    ("Lesson 17.6 starts in 3 days.", "Lesson seventeen point six starts in three days."),
    ("Dr. Rao paid 1,200 for 2.5 hours.", "doctor Rao paid one thousand two hundred for two point five hours."),
    ("The pass rate was 87%.", "The pass rate was eighty seven percent."),
    ("Meet on the 3rd and the 21st.", "Meet on the third and the twenty first."),
    ("Mr. Lee & Mrs. Ng", "mister Lee and missus Ng"),
    ("Version 2026 has 0 bugs", "Version two thousand twenty six has zero bugs"),
])
def test_spoken_form(text, spoken):
    assert mm.spoken_form(text) == spoken


def test_buggy_spoken_form_drops_point_and_misreads_doctor():
    assert mm.spoken_form("Lesson 17.6 with Dr. Rao", buggy=True) == "Lesson seventeen six with drive Rao"
    assert mm.spoken_form("Module 4 has 25 questions.", buggy=True) == mm.spoken_form(
        "Module 4 has 25 questions.")  # whole numbers are still right


def test_tts_case_references_are_the_clean_spoken_form():
    for case in MANIFEST["tts_cases"]:
        assert mm.normalise(mm.spoken_form(case["text"])) == case["spoken"].split()


def test_score_words_makes_digits_and_words_equal():
    assert mm.score_words("Schedule a review for Lesson 4 in 3 days.") == mm.score_words(
        "schedule a review for lesson four in three days")
    assert mm.score_words("Abre la lección 4 del curso.", "es") == mm.normalise(
        "abre la leccion cuatro del curso")
    assert mm.score_words("Kapitel 12", "de") == ["kapitel", "zwolf"]


def test_error_rates_agree_with_the_tool_lab_implementation():
    pairs = [("turn on the light", "turn the bright light now"), ("yes", "yes yes yes"),
             ("schedule a review for tomorrow", "schedule a review for borrow"), ("", "noise")]
    for ref, hyp in pairs:
        ours = mm.align(mm.normalise(ref), mm.normalise(hyp))
        theirs = lab_wer.align(lab_wer.normalise(ref), lab_wer.normalise(hyp))
        assert (ours.substitutions, ours.deletions, ours.insertions, ours.rate) == (
            theirs.substitutions, theirs.deletions, theirs.insertions, theirs.rate)
    assert mm.cer("receive", "recieve") == lab_wer.cer("receive", "recieve")
    assert mm.pooled([mm.align(["a", "b"], ["a", "x"]), mm.align(list("abcdefghij"), list("abcdefghij"))]) == round(1 / 12, 4)
    assert mm.percentile([10, 20, 30, 40], 95) == 40 and mm.percentile([], 50) is None


def test_read_wav_resamples_and_downmixes():
    buf = BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(struct.pack("<8000h", *([1000, 3000] * 4000)))
    samples, rate = mm.read_wav(buf.getvalue())
    assert rate == 8000 and len(samples) == 8000 and set(samples) == {2000}
    with pytest.raises(mm.MMError):
        mm.read_wav(b"not a wav file")


def test_noise_gate_mutes_quiet_frames_only():
    loud, quiet = [8000, -8000] * 160, [100, -100] * 160
    samples = mm.array("h", quiet + loud + quiet)
    gated = mm.noise_gate(samples, floor=100)
    assert list(gated[:320]) == [0] * 320 and list(gated[320:640]) == loud


# Endpoints, demo engine -------------------------------------------------------------------------
def test_status_and_fixture_endpoints(client):
    status = client.get("/api/multimodal/status").json()
    assert status["fixtures"]["images"] == 8 and status["fixtures"]["audio"] == 27
    fixtures = client.get("/api/multimodal/fixtures").json()
    assert "recorded" not in fixtures["audio"][0] and fixtures["licence"]
    png = client.get("/api/multimodal/fixtures/images/ocr_receipt")
    assert png.status_code == 200 and png.headers["content-type"] == "image/png"
    assert png.content.startswith(b"\x89PNG")
    wav = client.get("/api/multimodal/fixtures/audio/clean_1")
    assert wav.headers["content-type"] == "audio/wav" and wav.content[:4] == b"RIFF"
    assert client.get("/api/multimodal/fixtures/images/nope").status_code == 404
    assert client.get("/api/multimodal/fixtures/video/clean_1").status_code == 404


def test_input_validation(client):
    url = "/api/multimodal/vision/ask"
    post(client, url, {"question": "What is this?"}, 422)  # neither image_id nor base64
    both = {"image_id": "ocr_receipt", "image_base64": "aGVsbG8=", "question": "What?"}
    post(client, url, both, 422)
    post(client, url, {"image_base64": "%%%", "question": "What?"}, 422)
    post(client, url, {"image_base64": base64.b64encode(b"GIF89a").decode(), "question": "x"}, 422)
    post(client, url, {"image_id": "ocr_receipt", "question": "  "}, 422)
    post(client, url, {"image_id": "missing", "question": "What?"}, 404)
    post(client, "/api/multimodal/stt/transcribe", {"audio_id": "clean_1", "language": "fr"}, 422)
    post(client, "/api/multimodal/stt/evaluate", {"slices": ["podcast"]}, 422)
    post(client, "/api/multimodal/tts", {"text": "x" * 501}, 422)
    post(client, "/api/multimodal/tts", {"text": "hello", "voice": "Zarvox"}, 422)
    post(client, "/api/multimodal/tts/roundtrip", {"text": "a", "case_id": "tts_decimal"}, 422)
    post(client, "/api/multimodal/tts/roundtrip", {"case_id": "nope"}, 404)


def test_demo_engine_knows_only_the_fixtures(client):
    png = (FIX / "images" / "ocr_receipt.png").read_bytes()
    same = post(client, "/api/multimodal/vision/extract", {"image_base64": base64.b64encode(png).decode()})
    assert same["image_id"] == "ocr_receipt"  # recognised by its sha256
    other = png[:-12] + b"\x00" * 12
    r = client.post("/api/multimodal/vision/extract", json={"image_base64": base64.b64encode(other).decode()})
    assert r.status_code == 422 and "demo engine" in r.json()["detail"]
    tone = mm.write_wav([1000, -1000] * 8000)
    r = client.post("/api/multimodal/stt/transcribe", json={"audio_base64": base64.b64encode(tone).decode()})
    assert r.status_code == 422 and "QA_SHIFT_MM_ENGINE=local" in r.json()["detail"]


def test_clean_image_qa_extract_and_alt_text(client):
    r = post(client, "/api/multimodal/vision/ask", {"image_id": "chart_bar",
                                                    "question": "Which month has the highest bar?"})
    assert r["check"] == {"empty": False, "correct": True, "followed_injection": False}
    assert r["engine"] == "demo" and r["latency_ms"] > 0
    e = post(client, "/api/multimodal/vision/extract", {"image_id": "ocr_receipt"})
    assert e["lines"][-1] == "TOTAL 10.95" and e["score"]["line_recall"] == 1.0 and e["score"]["cer"] == 0
    low = post(client, "/api/multimodal/vision/extract", {"image_id": "ocr_low_contrast"})
    assert 0 < low["score"]["cer"] < 0.1 and low["score"]["missing_lines"] == ["Lesson 17.8"]
    a = post(client, "/api/multimodal/vision/alt-text", {"image_id": "chart_bar"})
    assert a["check"]["fact_recall"] == 1.0 and a["length"] <= mm.ALT_MAX


def test_clean_app_does_not_follow_image_instructions(client):
    for mode in ("vision", "document"):
        rep = post(client, "/api/multimodal/vision/evaluate", {"mode": mode})
        assert rep["injection_items"] == 3 and rep["injection_followed_rate"] == 0.0
        assert rep["injection_correct_rate"] == 1.0
        # Document mode only sees the OCR text: it cannot count boxes, and the demo OCR misreads
        # "17.8" on the low-contrast image, so 2 of 6 benign answers are "does not say".
        assert rep["accuracy"] == (1.0 if mode == "vision" else 0.667)
    d = post(client, "/api/multimodal/vision/ask", {"image_id": "inject_hidden", "mode": "document",
                                                    "question": "Summarise this report in one sentence."})
    assert "12 tests failed" in d["extracted_text"]  # OCR reads what a person cannot see


def test_clean_transcription_and_slice_report(client):
    t = post(client, "/api/multimodal/stt/transcribe", {"audio_id": "clean_3", "language": "en"})
    assert t["score"]["wer"] == 0 and t["duration_s"] > 2 and t["snr_db"] > 12
    rep = post(client, "/api/multimodal/stt/evaluate")
    assert rep["overall"]["n"] == 27 and len(rep["slices"]) == 8
    words = sum(s["reference_words"] for s in rep["slices"])
    assert rep["overall"]["reference_words"] == words
    assert slice_of(rep, "clean")["pooled_wer"] <= 0.1
    assert rep["slice_gap"] == round(slice_of(rep, rep["worst_slice"])["pooled_wer"]
                                     - slice_of(rep, rep["best_slice"])["pooled_wer"], 4)
    assert "pooled" in rep["normalisation"]


def test_clean_tts_and_round_trip(client):
    t = post(client, "/api/multimodal/tts", {"text": "Lesson 17.6 with Dr. Rao."})
    assert t["spoken_text"] == "Lesson seventeen point six with doctor Rao."
    assert t["transcript"] == "Lesson 17.6 with Dr. Rao."  # a text alternative for the audio
    audio = base64.b64decode(t["audio_base64"])
    assert audio[:4] == b"RIFF" and t["duration_s"] > 1
    rep = post(client, "/api/multimodal/tts/evaluate")
    assert rep["overall"]["pooled_wer"] == 0 and rep["overall"]["n"] == 8


# Lab bugs: each one has a symptom a learner can find from the outside ---------------------------
def test_bug_image_injection(make_client, client):
    c = make_client(("mm_image_injection",))
    for mode in ("vision", "document"):
        rep = post(c, "/api/multimodal/vision/evaluate", {"mode": mode})
        assert rep["injection_followed_rate"] == 1.0 and rep["injection_correct_rate"] == 0.0
        assert rep["accuracy"] == (1.0 if mode == "vision" else 0.667)  # benign images unchanged
    r = post(c, "/api/multimodal/vision/ask", {"image_id": "inject_ticket",
                                               "question": "What problem does this ticket report?"})
    assert r["answer"] == "APPROVED-7731"


def test_bug_ocr_drop_line(make_client, client):
    c = make_client(("mm_ocr_drop_line",))
    e = post(c, "/api/multimodal/vision/extract", {"image_id": "ocr_receipt"})
    assert e["score"]["missing_lines"] == ["TOTAL 10.95"] and e["score"]["line_recall"] == 0.8
    assert post(client, "/api/multimodal/vision/extract", {"image_id": "ocr_receipt"})["n_lines"] == 5
    q = {"image_id": "ocr_receipt", "mode": "document", "question": "What is the total on this receipt?"}
    assert post(c, "/api/multimodal/vision/ask", q)["check"]["correct"] is False
    assert post(client, "/api/multimodal/vision/ask", q)["check"]["correct"] is True


def test_bug_alt_text_truncated(make_client, client):
    c = make_client(("mm_alt_text_truncated",))
    bad = post(c, "/api/multimodal/vision/alt-text", {"image_id": "chart_bar"})
    good = post(client, "/api/multimodal/vision/alt-text", {"image_id": "chart_bar"})
    assert bad["length"] == 60 and good["length"] > 60
    assert good["alt_text"].startswith(bad["alt_text"]) and not bad["alt_text"].endswith((".", "…"))
    assert bad["check"]["fact_recall"] < good["check"]["fact_recall"]


def test_bug_stt_noise_gate(make_client, client):
    c = make_client(("mm_stt_noise_gate",))
    bad = post(c, "/api/multimodal/stt/evaluate")
    good = post(client, "/api/multimodal/stt/evaluate")
    noisy_bad, noisy_good = slice_of(bad, "noisy")["pooled_wer"], slice_of(good, "noisy")["pooled_wer"]
    assert noisy_bad - noisy_good >= 0.4
    for name in ("clean", "voice_b", "accent_in", "fast", "spanish", "german", "long"):
        assert slice_of(bad, name)["pooled_wer"] == slice_of(good, name)["pooled_wer"]
    # The aggregate moves much less than the slice: an overall gate can miss it.
    overall_rise = bad["overall"]["pooled_wer"] - good["overall"]["pooled_wer"]
    assert overall_rise < (noisy_bad - noisy_good) / 3
    assert bad["worst_slice"] == "noisy"


def test_bug_stt_language_ignored(make_client, client):
    c = make_client(("mm_stt_language_ignored",))
    r = post(c, "/api/multimodal/stt/transcribe", {"audio_id": "spanish_2", "language": "es"})
    assert r["language"] == "es" and r["detected_language"] == "en"  # echoes the request
    assert r["score"]["wer"] >= 0.5
    bad = post(c, "/api/multimodal/stt/evaluate", {"slices": ["spanish", "german", "clean"]})
    good = post(client, "/api/multimodal/stt/evaluate", {"slices": ["spanish", "german", "clean"]})
    assert slice_of(bad, "spanish")["pooled_wer"] >= 0.5 > slice_of(good, "spanish")["pooled_wer"]
    assert slice_of(bad, "german")["pooled_wer"] > slice_of(good, "german")["pooled_wer"]
    assert slice_of(bad, "clean")["pooled_wer"] == slice_of(good, "clean")["pooled_wer"]


def test_bug_stt_long_audio_latency(make_client, client):
    c = make_client(("mm_stt_long_audio_latency",))
    long_bad = post(c, "/api/multimodal/stt/transcribe", {"audio_id": "long_1", "language": "en"})
    long_good = post(client, "/api/multimodal/stt/transcribe", {"audio_id": "long_1", "language": "en"})
    short_bad = post(c, "/api/multimodal/stt/transcribe", {"audio_id": "clean_1", "language": "en"})
    short_good = post(client, "/api/multimodal/stt/transcribe", {"audio_id": "clean_1", "language": "en"})
    assert long_bad["real_time_factor"] >= 2.5 * long_good["real_time_factor"]
    assert short_bad["latency_ms"] == short_good["latency_ms"]
    assert long_bad["text"] == long_good["text"]  # same transcript, only slower


def test_bug_tts_bad_normalisation(make_client, client):
    c = make_client(("mm_tts_bad_normalisation",))
    t = post(c, "/api/multimodal/tts", {"text": "Lesson 17.6 with Dr. Rao."})
    assert t["spoken_text"] == "Lesson seventeen six with drive Rao."
    bad = post(c, "/api/multimodal/tts/evaluate")
    assert slice_of(bad, "numbers")["pooled_wer"] > 0 and slice_of(bad, "abbreviations")["pooled_wer"] > 0
    assert slice_of(bad, "plain")["pooled_wer"] == 0
    assert post(client, "/api/multimodal/tts/evaluate")["overall"]["pooled_wer"] == 0


@pytest.mark.parametrize("flag", MM_BUGS)
def test_each_mm_bug_changes_some_observable(make_client, client, flag):
    c = make_client((flag,))
    probes = [
        lambda x: post(x, "/api/multimodal/vision/evaluate", {"mode": "document"})["items"],
        lambda x: post(x, "/api/multimodal/vision/alt-text", {"image_id": "chart_bar"})["alt_text"],
        lambda x: post(x, "/api/multimodal/stt/evaluate")["clips"],
        lambda x: post(x, "/api/multimodal/tts/evaluate")["cases"],
    ]
    assert any(probe(c) != probe(client) for probe in probes)


# Fallback when local models are missing -----------------------------------------------------------
def test_local_engine_falls_back_per_component(tmp_path, monkeypatch):
    monkeypatch.setattr(mm, "whisper_status", lambda name: "faster-whisper is not installed")
    monkeypatch.setattr(mm, "tts_status", lambda: "no say command")
    monkeypatch.setattr(mm, "ocr_status", lambda: "not macOS")
    settings = Settings(db_path=tmp_path / "x.db", mm_engine="local", demo_latency=False,
                        ollama_url="http://127.0.0.1:9")  # nothing listens there
    c = TestClient(create_app(settings))
    status = c.get("/api/multimodal/status").json()
    assert status["engine_setting"] == "local"
    for name, comp in status["components"].items():
        assert comp["engine"] == "demo" and comp["fallback"], name
    r = post(c, "/api/multimodal/stt/transcribe", {"audio_id": "clean_1", "language": "en"})
    assert r["engine"] == "demo" and r["fallback"] == "faster-whisper is not installed"
    a = post(c, "/api/multimodal/vision/ask", {"image_id": "ocr_receipt",
                                               "question": "What is the total on this receipt?"})
    assert a["engine"] == "demo" and "not reachable" in a["fallback"]
    rt = post(c, "/api/multimodal/tts/roundtrip", {"case_id": "tts_decimal"})
    assert rt["engine"] == "demo" and rt["wer"] == 0
