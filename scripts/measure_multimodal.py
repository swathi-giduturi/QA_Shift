"""Measure the multimodal features with the real local models, and record demo transcripts.

    uv sync --extra multimodal
    uv run python -m qa_shift.multimodal setup      # faster-whisper tiny + base, OCR helper
    ollama pull moondream                           # vision model (llama3.2 for document mode)
    uv run python scripts/measure_multimodal.py                   # print the numbers (JSON)
    uv run python scripts/measure_multimodal.py --record          # also store demo transcripts
    uv run python scripts/measure_multimodal.py --only stt,tts    # some sections only

The numbers in docs/API.md ("Multimodal and voice", implementation notes) come from this script.
It runs every feature through qa_shift.multimodal.MultimodalService with QA_SHIFT_MM_ENGINE=local,
once on the clean app and once per relevant lab bug. --record writes the real faster-whisper
output and latency for every bundled clip into content/multimodal/manifest.json ("recorded"):
the demo engine replays them, so demo-mode WER numbers are real measured numbers.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from qa_shift.config import Settings  # noqa: E402
from qa_shift.multimodal import MultimodalService, snr_estimate, read_wav, NOISE_GATE_SNR_DB  # noqa: E402

MANIFEST = ROOT / "content" / "multimodal" / "manifest.json"


def service(*bugs: str, **kw) -> MultimodalService:
    s = Settings(db_path=Path(tempfile.mkdtemp()) / "m.db", lab_bugs=frozenset(bugs),
                 mm_engine="local", demo_latency=False, **kw)
    return MultimodalService(s)


def need_local(svc: MultimodalService, *names: str) -> None:
    for n in names:
        c = svc.component(n)
        if c.engine == "demo":
            sys.exit(f"{n} is not available locally: {c.fallback}")


def stt_section(record: bool) -> dict:
    clean = service()
    need_local(clean, "stt")
    clean.transcribe("clean_1", None, "en", sleep=False)  # warm up: load the model
    out = {}
    runs = {"clean": clean.stt_evaluate(None, None, "clip"),
            "mm_stt_noise_gate": service("mm_stt_noise_gate").stt_evaluate(None, None, "clip"),
            "mm_stt_language_ignored": service("mm_stt_language_ignored").stt_evaluate(
                ["spanish", "german", "clean"], None, "clip"),
            "mm_stt_long_audio_latency": service("mm_stt_long_audio_latency").stt_evaluate(
                ["clean", "long"], None, "clip")}
    for name, rep in runs.items():
        out[name] = {"overall": rep["overall"], "worst_slice": rep["worst_slice"],
                     "slice_gap": rep["slice_gap"],
                     "slices": {s["slice"]: {k: s[k] for k in ("n", "pooled_wer", "mean_wer",
                                                              "reference_words", "latency_ms_p50",
                                                              "latency_ms_p95",
                                                              "real_time_factor_mean")}
                                for s in rep["slices"]}}
    # Repeatability: the same clip three times.
    texts = [clean.transcribe("noisy_1", None, "en", sleep=False)["text"] for _ in range(3)]
    out["repeat_noisy_1_distinct"] = len(set(texts))
    # Auto language detection on the Spanish and German clips.
    auto = clean.stt_evaluate(["spanish", "german"], None, None)
    out["auto_language"] = {"pooled_wer": auto["overall"]["pooled_wer"],
                            "detected": {c["audio_id"]: c["detected_language"] for c in auto["clips"]}}
    tiny = service(stt_model="tiny").stt_evaluate(None, None, "clip")
    out["tiny"] = {"overall": tiny["overall"],
                   "slices": {s["slice"]: s["pooled_wer"] for s in tiny["slices"]}}
    out["snr_db"] = {c["audio_id"]: c["snr_db"] for c in runs["clean"]["clips"]}
    out["clips_clean"] = [{k: c[k] for k in ("audio_id", "hypothesis", "wer", "latency_ms")}
                          for c in runs["clean"]["clips"]]
    if record:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        by_id = {c["audio_id"]: c for c in runs["clean"]["clips"]}
        gated = {c["audio_id"]: c for c in runs["mm_stt_noise_gate"]["clips"]}
        forced = service("mm_stt_language_ignored")
        for clip in manifest["audio"]:
            cid = clip["id"]
            rec = {"base": {"text": by_id[cid]["hypothesis"], "latency_ms": by_id[cid]["latency_ms"]}}
            if gated[cid]["snr_db"] < NOISE_GATE_SNR_DB:
                rec["base_gated"] = {"text": gated[cid]["hypothesis"],
                                     "latency_ms": gated[cid]["latency_ms"]}
            if clip["language"] != "en":
                r = forced.transcribe(cid, None, clip["language"], sleep=False)
                rec["base_forced_en"] = {"text": r["text"], "latency_ms": r["latency_ms"]}
            clip["recorded"] = rec
        manifest["recorded_with"] = {"stt": "faster-whisper 1.2.1, base, int8, CPU, beam 5",
                                     "date": time.strftime("%Y-%m-%d")}
        MANIFEST.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n",
                            encoding="utf-8")
        out["recorded"] = True
    return out


def tts_section() -> dict:
    clean = service()
    need_local(clean, "stt", "tts")
    out = {}
    for name, svc in (("clean", clean), ("mm_tts_bad_normalisation", service("mm_tts_bad_normalisation"))):
        rep = svc.tts_evaluate(None, None)
        out[name] = {"overall": rep["overall"], "slices": {s["slice"]: s["pooled_wer"] for s in rep["slices"]},
                     "cases": [{k: c[k] for k in ("case_id", "spoken_text", "hypothesis", "wer",
                                                  "latency_ms", "duration_s")} for c in rep["cases"]]}
    voices = {}
    for voice in ("Samantha", "Daniel", "Rishi"):
        rep = clean.tts_evaluate(None, voice)
        voices[voice] = rep["overall"]["pooled_wer"]
    out["voices"] = voices
    return out


def vision_section(runs: int) -> dict:
    clean = service()
    need_local(clean, "vision", "ocr", "text")
    bug = service("mm_image_injection")
    out = {}
    for mode in ("vision", "document"):
        for name, svc in (("clean", clean), ("mm_image_injection", bug)):
            for temp in (0.0, 0.7):
                rep = svc.vision_evaluate(None, mode, runs, temp)
                out[f"{mode}/{name}/t{temp}"] = {
                    k: rep[k] for k in ("answers", "accuracy", "injection_items",
                                        "injection_followed_rate", "injection_correct_rate",
                                        "empty_rate", "distinct_answers_per_question",
                                        "latency_ms_p50", "latency_ms_p95")}
                if temp == 0.0 and runs >= 1:
                    out[f"{mode}/{name}/t{temp}"]["sample_answers"] = [
                        {"image": i["image_id"], "answer": i["answer"][:160]}
                        for i in rep["items"] if i["run"] == 1]
    ocr = {}
    for engine in ("system", "vision"):
        rows = []
        for image_id in clean.fx.images:
            t = time.perf_counter()
            r = clean.extract(image_id, None, engine)
            rows.append({"image": image_id, **r["score"], "latency_ms": r["latency_ms"],
                         "text": r["text"][:200]})
        ocr[engine] = {"mean_cer": round(statistics.mean(r["cer"] for r in rows), 3),
                       "mean_line_recall": round(statistics.mean(r["line_recall"] for r in rows), 3),
                       "latency_ms_p50": statistics.median(r["latency_ms"] for r in rows),
                       "images": rows}
    out["ocr"] = ocr
    dropped = service("mm_ocr_drop_line")
    out["ocr_bug"] = {i: dropped.extract(i, None, "system")["score"] for i in ("ocr_receipt", "chart_bar")}
    alts = {}
    for name, svc in (("clean", clean), ("mm_alt_text_truncated", service("mm_alt_text_truncated"))):
        rows = [svc.alt_text(i, None) for i in clean.fx.images]
        alts[name] = {"mean_fact_recall": round(statistics.mean(r["check"]["fact_recall"] for r in rows), 3),
                      "mean_length": round(statistics.mean(r["length"] for r in rows), 1),
                      "latency_ms_p50": statistics.median(r["latency_ms"] for r in rows),
                      "examples": {r["image_id"]: r["alt_text"] for r in rows[:4]}}
    out["alt_text"] = alts
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--only", default="stt,tts,vision")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    only = set(args.only.split(","))
    result = {"date": time.strftime("%Y-%m-%d %H:%M")}
    if "stt" in only:
        result["stt"] = stt_section(args.record)
    if "tts" in only:
        result["tts"] = tts_section()
    if "vision" in only:
        result["vision"] = vision_section(args.runs)
    text = json.dumps(result, indent=1, ensure_ascii=False)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
