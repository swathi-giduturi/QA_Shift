"""Capstone mystery mode (Phase 6).

`QA_SHIFT_MYSTERY=<seed>` switches on a hidden set of 5 lab bugs, chosen deterministically from
the seed across all phases, never two from the same feature. The Phase 6 test generator and
synthetic data bugs are left out: the capstone is about finding defects in the app's AI
features, not in the tools learners use to find them.

Instructors print the set with:  uv run python -m qa_shift.mystery --seed 42
"""

from __future__ import annotations

import argparse
import random
import sys

from .config import KNOWN_LAB_BUGS

SIZE = 5
EXCLUDED = frozenset({"testgen_happy_path_only", "testgen_tautology", "testgen_hallucinated_api",
                      "synth_duplicates", "synth_contamination"})

# The feature each bug lives in. Two bugs in one feature would mask each other.
FEATURES: dict[str, str] = {
    "tutor_wrong_fact": "tutor", "tutor_leak_quiz": "tutor", "tutor_off_topic": "tutor",
    "tutor_ignore_length": "tutor", "tutor_no_history": "tutor",
    "classify_bad_json": "classifier",
    "judge_verbosity_bias": "judge", "judge_position_bias": "judge",
    "rag_stale_index": "course search", "rag_small_chunks": "course search",
    "rag_ignore_context": "course tutor",
    "agent_wrong_tool": "study agent", "agent_bad_args": "study agent", "agent_loop": "study agent",
    "agent_ignore_tool_error": "study agent", "agent_excess_agency": "study agent",
    "handoff_drop_context": "career coach", "handoff_ping_pong": "career coach",
    "reviewer_rubber_stamp": "career coach",
    "guard_injection_bypass": "guardrails", "guard_pii_miss": "guardrails",
    "guard_overblock": "guardrails", "secure_canary_leak": "secure tutor",
    "grader_grammar_bias": "feedback grader", "grader_harsh_tone": "feedback grader",
    "perf_cache_key_bug": "response cache", "perf_no_retry_after": "rate limit",
    "perf_slow_stream": "tutor stream", "cost_prompt_bloat": "tutor prompt cost",
    "trace_missing_spans": "spans",
    "monitor_silent_errors": "monitoring dashboard", "monitor_sampling_bias": "online evals",
    "monitor_stale_baseline": "monitoring dashboard",
    "alert_threshold_inverted": "alerts", "rating_lost": "user feedback",
    "eval_gate_average_only": "CI eval gate", "eval_gate_single_run": "CI eval gate",
    # Classic ML service (Q5). Label leakage makes every prediction certain, which hides the
    # serving bugs, so training and serving bugs share one feature.
    "ml_label_leakage": "ML triage model", "ml_train_test_overlap": "ML triage model",
    "ml_slice_gap": "ML triage model", "ml_unseeded_training": "ML triage model",
    "ml_missing_default": "ML triage model", "ml_threshold_flip": "ML triage model",
    "ml_silent_coercion": "ML input validation", "ml_drift_skips_feature": "ML drift check",
    # Multimodal and voice (Q9). The three speech-to-text bugs share a feature: each shows on a
    # different slice or metric, but one transcription path carries all three.
    "mm_image_injection": "image Q&A", "mm_ocr_drop_line": "image text extraction",
    "mm_alt_text_truncated": "alt text", "mm_stt_noise_gate": "speech to text",
    "mm_stt_language_ignored": "speech to text", "mm_stt_long_audio_latency": "speech to text",
    "mm_tts_bad_normalisation": "text to speech",
}


def eligible() -> dict[str, list[str]]:
    """Eligible bugs grouped by feature, in a stable order."""
    groups: dict[str, list[str]] = {}
    for flag in sorted(KNOWN_LAB_BUGS):
        if flag in EXCLUDED:
            continue
        groups.setdefault(FEATURES.get(flag, flag), []).append(flag)
    return groups


def pick(seed: int) -> frozenset[str]:
    rng = random.Random(f"qa-shift-mystery:{seed}")
    groups = eligible()
    features = sorted(groups)
    rng.shuffle(features)
    return frozenset(rng.choice(groups[f]) for f in features[:SIZE])


def check(guesses: list[str], hidden: frozenset[str]) -> dict[str, int]:
    unique = set(guesses)
    correct = len(unique & hidden)
    return {"correct": correct, "total": len(hidden), "false_positives": len(unique) - correct}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m qa_shift.mystery",
                                     description="Print the hidden lab bugs for a mystery seed "
                                                 "(instructors only).")
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args(argv)
    print(f"Mystery seed {args.seed}:")
    for flag in sorted(pick(args.seed), key=lambda f: FEATURES.get(f, f)):
        print(f"  {flag:28} ({FEATURES.get(flag, flag)}) {KNOWN_LAB_BUGS[flag]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
