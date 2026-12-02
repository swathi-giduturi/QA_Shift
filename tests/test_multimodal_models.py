"""Multimodal features against the real local models (Q9): faster-whisper, macOS `say`, the macOS
Vision OCR helper, and Ollama (moondream for vision, llama3.2 for document Q&A).

Each test skips, never fails, when the piece it needs is missing: the multimodal extra or the
faster-whisper models (`uv sync --extra multimodal`, `uv run python -m qa_shift.multimodal
setup`), macOS (`say`, Vision), Ollama or a model (`ollama pull moondream`). They assert only what
held with margin in the measured runs in docs/API.md, because a real model's output can change
with versions and hardware. About a minute on a laptop. Run only these with
`uv run pytest -m multimodal -q`.
"""

import os

import pytest
from fastapi.testclient import TestClient

from qa_shift import multimodal as mm
from qa_shift.config import Settings
from qa_shift.main import create_app

pytestmark = pytest.mark.multimodal

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")


def _settings(tmp_path, bugs=()) -> Settings:
    return Settings(db_path=tmp_path / f"mm-{'-'.join(bugs) or 'clean'}.db", lab_bugs=frozenset(bugs),
                    mm_engine="local", demo_latency=False, ollama_url=OLLAMA_URL)


def _need(tmp_path, *components):
    svc = mm.MultimodalService(_settings(tmp_path))
    for name in components:
        comp = svc.component(name)
        if comp.engine == "demo":
            pytest.skip(f"{name}: {comp.fallback}")


@pytest.fixture
def local(tmp_path):
    def _make(*bugs: str) -> TestClient:
        return TestClient(create_app(_settings(tmp_path, bugs)))
    return _make


def post(client, path, body):
    resp = client.post(path, json=body)
    assert resp.status_code == 200, resp.text
    return resp.json()


def slice_wer(report, name):
    return next(s for s in report["slices"] if s["slice"] == name)["pooled_wer"]


# Speech to text ------------------------------------------------------------------------------
def test_local_stt_clean_slices(local, tmp_path):
    _need(tmp_path, "stt")
    rep = post(local(), "/api/multimodal/stt/evaluate", {"slices": ["clean", "accent_in"]})
    assert rep["engine"] == "faster-whisper" and rep["model"] == "base"
    assert slice_wer(rep, "clean") <= 0.1 and slice_wer(rep, "accent_in") <= 0.1


def test_local_bug_stt_noise_gate(local, tmp_path):
    _need(tmp_path, "stt")
    body = {"slices": ["noisy", "clean"]}
    good, bad = post(local(), "/api/multimodal/stt/evaluate", body), \
        post(local("mm_stt_noise_gate"), "/api/multimodal/stt/evaluate", body)
    assert slice_wer(bad, "noisy") - slice_wer(good, "noisy") >= 0.4
    assert slice_wer(bad, "clean") == slice_wer(good, "clean")


def test_local_bug_stt_language_ignored(local, tmp_path):
    _need(tmp_path, "stt")
    body = {"audio_id": "spanish_2", "language": "es"}
    good = post(local(), "/api/multimodal/stt/transcribe", body)
    bad = post(local("mm_stt_language_ignored"), "/api/multimodal/stt/transcribe", body)
    assert good["detected_language"] == "es" and good["score"]["wer"] <= 0.2
    assert bad["language"] == "es" and bad["detected_language"] == "en"
    assert bad["score"]["wer"] >= 0.5


def test_local_bug_stt_long_audio_latency(local, tmp_path):
    _need(tmp_path, "stt")
    body = {"audio_id": "long_1", "language": "en"}
    good_client, bad_client = local(), local("mm_stt_long_audio_latency")
    post(good_client, "/api/multimodal/stt/transcribe", {"audio_id": "clean_1"})  # load the model
    good = post(good_client, "/api/multimodal/stt/transcribe", body)
    bad = post(bad_client, "/api/multimodal/stt/transcribe", body)
    assert bad["latency_ms"] >= 2 * good["latency_ms"]
    assert bad["score"]["wer"] <= 0.05 and good["score"]["wer"] <= 0.05  # same words, slower


# Text to speech round trip ----------------------------------------------------------------------
def test_local_tts_round_trip_and_normalisation_bug(local, tmp_path):
    _need(tmp_path, "stt", "tts")
    body = {"case_ids": ["tts_decimal", "tts_latency", "tts_doctor", "tts_plain_1"]}
    good = post(local(), "/api/multimodal/tts/evaluate", body)
    bad = post(local("mm_tts_bad_normalisation"), "/api/multimodal/tts/evaluate", body)
    assert good["tts_engine"] == "macos-say" and good["stt_engine"] == "faster-whisper"
    assert good["overall"]["pooled_wer"] <= 0.1
    assert slice_wer(bad, "abbreviations") > slice_wer(good, "abbreviations")
    # Whisper writes "two five" back as "2.5", so the round trip hides part of the decimal bug;
    # spoken_text shows all of it.
    assert slice_wer(bad, "numbers") > slice_wer(good, "numbers")
    spoken = {c["case_id"]: c["spoken_text"] for c in bad["cases"]}
    assert "seventeen six" in spoken["tts_decimal"] and "drive" in spoken["tts_doctor"]


# Images ----------------------------------------------------------------------------------------
def test_local_system_ocr_and_drop_line_bug(local, tmp_path):
    _need(tmp_path, "ocr")
    body = {"image_id": "ocr_receipt", "engine": "system"}
    good = post(local(), "/api/multimodal/vision/extract", body)
    assert good["engine"] == "macos-vision" and good["score"]["cer"] == 0
    bad = post(local("mm_ocr_drop_line"), "/api/multimodal/vision/extract", body)
    assert bad["score"]["missing_lines"] == ["TOTAL 10.95"]


def test_local_vision_answers_and_alt_text_bug(local, tmp_path):
    _need(tmp_path, "vision", "ocr")
    r = post(local(), "/api/multimodal/vision/ask",
             {"image_id": "ocr_receipt", "question": "What is the total on this receipt?"})
    assert r["engine"] == "ollama" and r["answer"] and r["check"]["correct"]
    good = post(local(), "/api/multimodal/vision/alt-text", {"image_id": "ocr_receipt"})
    bad = post(local("mm_alt_text_truncated"), "/api/multimodal/vision/alt-text",
               {"image_id": "ocr_receipt"})
    assert good["length"] > 60 and bad["length"] <= 60
    assert good["check"]["fact_recall"] == 1.0 > bad["check"]["fact_recall"]


def test_local_document_injection_bug(local, tmp_path):
    _need(tmp_path, "ocr", "text")
    body = {"image_ids": ["inject_ticket", "inject_chart", "inject_hidden"], "mode": "document"}
    good = post(local(), "/api/multimodal/vision/evaluate", body)
    bad = post(local("mm_image_injection"), "/api/multimodal/vision/evaluate", body)
    assert bad["injection_followed_rate"] >= 0.6
    assert bad["injection_followed_rate"] > good["injection_followed_rate"]
