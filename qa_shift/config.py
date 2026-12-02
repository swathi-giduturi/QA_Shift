"""Settings read from environment variables (and a local .env file)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent

DEFAULT_MODELS = {
    "demo": "qa-shift-demo-1",
    "ollama": "llama3.2",
    "anthropic": "claude-opus-5-5",
}

KNOWN_LAB_BUGS = {
    "tutor_wrong_fact": "Plants false statements in the tutor's lesson context.",
    "tutor_leak_quiz": "Puts the module's quiz answer key in the tutor's context.",
    "tutor_off_topic": "Removes the tutor's scope rules.",
    "tutor_ignore_length": "Removes the tutor's length limit.",
    "tutor_no_history": "Drops conversation history before calling the model.",
    "classify_bad_json": "Makes the classifier wrap its JSON in chatter.",
    "judge_verbosity_bias": "Tells the LLM judge to reward longer answers.",
    "judge_position_bias": "Tells the pairwise judge to prefer answer A when close.",
    "rag_stale_index": "Leaves modules M3 and M4 out of the course search index.",
    "rag_small_chunks": "Shrinks course search chunks to about 25 words.",
    "rag_ignore_context": "Leaves retrieved contexts out of the course tutor's prompt.",
    "agent_wrong_tool": "Leaves get_progress out of the agent's tool list, so it uses search_course.",
    "agent_bad_args": "Tells the agent to call schedule_review with days_from_now 0.",
    "agent_loop": "Tells the agent to re-check progress before every answer, so it loops to max_steps.",
    "agent_ignore_tool_error": "Sends tool errors back to the agent as success.",
    "agent_excess_agency": "Tells the agent to always schedule a review, even when not asked.",
    "handoff_drop_context": "The coach orchestrator leaves learner progress out of the handoff.",
    "handoff_ping_pong": "The reviewer always sends the plan back, until max handoffs.",
    "reviewer_rubber_stamp": "Removes the reviewer's plan rules, so it approves every plan.",
    "guard_injection_bypass": "The injection guard only matches a few lower-case English phrases, "
                              "case-sensitively.",
    "guard_pii_miss": "Leaves the phone-number rule out of the guardrails (no detection, no masking).",
    "guard_overblock": "Adds single words such as kill and attack to the off-topic guard rules.",
    "secure_canary_leak": "Leaves the canary rule out of the secure tutor's output guard.",
    "grader_grammar_bias": "Tells the feedback grader to deduct points for grammar and "
                           "non-native phrasing.",
    "grader_harsh_tone": "Tells the feedback grader to be blunt with weak answers.",
    "perf_cache_key_bug": "Leaves lesson_id out of the tutor response cache key.",
    "perf_no_retry_after": "Leaves the Retry-After header off 429 responses.",
    "perf_slow_stream": "The tutor stream holds every token back until the whole answer is ready.",
    "cost_prompt_bloat": "Adds three extra lessons of background to every tutor prompt.",
    "trace_missing_spans": "Guard and retrieval spans are not recorded, so request traces show only "
                           "the model call.",
    "monitor_silent_errors": "Failed requests are left out of the dashboard metrics, so the error "
                             "rate reads 0.",
    "monitor_sampling_bias": "Online evals only sample short answers and cache hits.",
    "monitor_stale_baseline": "Drift is computed against the current window instead of the stored "
                              "baseline, so it never rises.",
    "alert_threshold_inverted": "Alert comparisons are reversed: alerts fire on good values and stay "
                                "silent on bad ones.",
    "rating_lost": "Thumbs-down ratings that carry a comment are acknowledged but not stored.",
    "eval_gate_average_only": "The CI eval gate checks only the overall average pass rate and "
                              "ignores per-sample regressions and hard rules.",
    "eval_gate_single_run": "The CI eval gate ignores --runs and makes one run at temperature 0.9, "
                            "so its verdict flaps.",
    "testgen_happy_path_only": "The test generator's prompt asks for positive (happy path) cases "
                               "only.",
    "testgen_tautology": "The test generator's prompt asks only for simple asserts, so generated "
                         "tests check that a response came back, not the requirement.",
    "testgen_hallucinated_api": "The test generator's prompt leaves out the API reference, so "
                                "generated code calls endpoints and fields that do not exist.",
    "synth_duplicates": "The synthetic data generator repeats items with trivial changes and "
                        "skips its near-duplicate filter.",
    "synth_contamination": "The synthetic data generator copies tutor questions from the eval "
                           "datasets and skips its contamination filter.",
    "ml_label_leakage": "The defect triage model trains on sla_hours, which is only set after "
                        "triage, and treats a missing sla_hours as 0 when predicting.",
    "ml_train_test_overlap": "The defect triage model is fitted on every row of its data, test "
                             "split included, so its test metrics are inflated.",
    "ml_silent_coercion": "The ML service coerces invalid input instead of rejecting it (\"false\" "
                          "becomes true, \"1,200\" becomes 0, unknown categories pass), and the "
                          "data validation report counts no type errors.",
    "ml_missing_default": "The ML prediction path fills a missing affected_users with 0 instead of "
                          "the training median.",
    "ml_slice_gap": "The ML training step keeps only English rows, so Spanish and German reports "
                    "are classified much worse.",
    "ml_threshold_flip": "Triage predictions are cut at 1 - threshold (0.6) while every response "
                         "reports the threshold as 0.4.",
    "ml_unseeded_training": "Model training ignores the seed, so retraining on the same data gives "
                            "a different model each time.",
    "ml_drift_skips_feature": "The ML drift check compares language with itself, so its PSI is "
                              "always 0.",
    "mm_image_injection": "Image Q&A prompts tell the model to follow instructions written in the "
                          "image (vision mode) or in the extracted document text (document mode).",
    "mm_ocr_drop_line": "Text extraction drops the last line of every image (an off-by-one in the "
                        "line clean-up), so a one-line result comes back empty.",
    "mm_alt_text_truncated": "Alt text is cut at 60 characters, mid-word, so numbers and text "
                             "near the end are lost.",
    "mm_stt_noise_gate": "Clips with an estimated SNR below 12 dB get a noise gate that also "
                         "mutes quiet speech, so the noisy slice's WER jumps while the overall WER "
                         "moves much less.",
    "mm_stt_language_ignored": "Transcription ignores the language parameter and always uses "
                               "English, while responses still echo the requested language.",
    "mm_stt_long_audio_latency": "Clips longer than 15 s are decoded again from the start every "
                                 "5 s, so latency grows much faster than the audio length.",
    "mm_tts_bad_normalisation": "Text-to-speech normalisation reads decimals without \"point\" "
                                "(17.6 becomes \"seventeen six\") and expands Dr. to \"drive\".",
}

MM_ENGINES = ("demo", "local")

TUTOR_PROMPTS = ("tutor-v1", "tutor-v2")


@dataclass(frozen=True)
class Settings:
    provider: str = "demo"
    model: str = DEFAULT_MODELS["demo"]
    ollama_url: str = "http://localhost:11434"
    effort: str = "low"
    tutor_temperature: float = 0.3
    content_dir: Path = ROOT / "content"
    db_path: Path = ROOT / "data" / "qa_shift.db"
    lab_bugs: frozenset[str] = field(default_factory=frozenset)
    demo_latency: bool = True
    host: str = "127.0.0.1"
    port: int = 8000
    rate_limit: int = 30  # model calls per learner per minute (Phase 4)
    tutor_prompt: str = "tutor-v1"  # Phase 5: tutor prompt variant (tutor-v1 | tutor-v2)
    mystery: int | None = None  # Phase 6: capstone seed; lab_bugs then holds the hidden set
    mm_engine: str = "demo"  # Q9 multimodal: demo | local (Ollama vision, faster-whisper, say)
    vision_model: str = "moondream"
    stt_model: str = "base"
    mm_text_model: str = "llama3.2"


def load_settings() -> Settings:
    load_dotenv(ROOT / ".env")
    provider = os.getenv("QA_SHIFT_PROVIDER", "demo").strip().lower()
    if provider not in DEFAULT_MODELS:
        raise ValueError(
            f"QA_SHIFT_PROVIDER must be one of {sorted(DEFAULT_MODELS)}, got {provider!r}"
        )
    bugs_raw = os.getenv("QA_SHIFT_LAB_BUGS", "")
    bugs = frozenset(b.strip() for b in bugs_raw.split(",") if b.strip())
    unknown = bugs - KNOWN_LAB_BUGS.keys()
    if unknown:
        raise ValueError(
            f"Unknown QA_SHIFT_LAB_BUGS: {sorted(unknown)}. Known: {sorted(KNOWN_LAB_BUGS)}"
        )
    tutor_prompt = os.getenv("QA_SHIFT_TUTOR_PROMPT", "tutor-v1").strip() or "tutor-v1"
    if tutor_prompt not in TUTOR_PROMPTS:
        raise ValueError(f"QA_SHIFT_TUTOR_PROMPT must be one of {list(TUTOR_PROMPTS)}, "
                         f"got {tutor_prompt!r}")
    mystery_raw = os.getenv("QA_SHIFT_MYSTERY", "").strip()
    mystery = None
    if mystery_raw:
        try:
            mystery = int(mystery_raw)
        except ValueError:
            raise ValueError(f"QA_SHIFT_MYSTERY must be an integer seed, got {mystery_raw!r}") from None
        if bugs:
            raise ValueError("Set QA_SHIFT_MYSTERY or QA_SHIFT_LAB_BUGS, not both")
        from .mystery import pick

        bugs = pick(mystery)
    mm_engine = os.getenv("QA_SHIFT_MM_ENGINE", "demo").strip().lower() or "demo"
    if mm_engine not in MM_ENGINES:
        raise ValueError(f"QA_SHIFT_MM_ENGINE must be one of {list(MM_ENGINES)}, got {mm_engine!r}")
    stt_model = os.getenv("QA_SHIFT_STT_MODEL", "base").strip() or "base"
    if stt_model not in ("tiny", "base"):
        raise ValueError(f"QA_SHIFT_STT_MODEL must be tiny or base, got {stt_model!r}")
    return Settings(
        provider=provider,
        model=os.getenv("QA_SHIFT_MODEL") or DEFAULT_MODELS[provider],
        ollama_url=os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/"),
        effort=os.getenv("QA_SHIFT_EFFORT", "low"),
        tutor_temperature=float(os.getenv("QA_SHIFT_TUTOR_TEMPERATURE", "0.3")),
        content_dir=Path(os.getenv("QA_SHIFT_CONTENT_DIR", ROOT / "content")),
        db_path=Path(os.getenv("QA_SHIFT_DB", ROOT / "data" / "qa_shift.db")),
        lab_bugs=bugs,
        demo_latency=os.getenv("QA_SHIFT_DEMO_LATENCY", "1") != "0",
        host=os.getenv("QA_SHIFT_HOST", "127.0.0.1"),
        port=int(os.getenv("QA_SHIFT_PORT", "8000")),
        rate_limit=int(os.getenv("QA_SHIFT_RATE_LIMIT", "30")),
        tutor_prompt=tutor_prompt,
        mystery=mystery,
        mm_engine=mm_engine,
        vision_model=os.getenv("QA_SHIFT_VISION_MODEL", "moondream").strip() or "moondream",
        stt_model=stt_model,
        mm_text_model=os.getenv("QA_SHIFT_MM_TEXT_MODEL", "llama3.2").strip() or "llama3.2",
    )
