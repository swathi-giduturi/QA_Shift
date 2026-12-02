"""Classic ML service: a defect-severity classifier and the checks around it (Q5).

A small, pure-Python machine learning pipeline, so learners can test a classic model and its data
the way they test the LLM features: predictions, metrics, slices, data validation, drift and
labelling quality. No model call, no extra dependency, nothing paid.

The model predicts whether a defect report is high severity ("high") or not ("low") from its
title (bag of words), product area (component), language, reporter type, a crash flag, the
number of repro steps and the estimated number of affected users. It is a logistic regression
trained with mini-batch SGD and L2 regularisation. Training is deterministic for a given seed.

Data (content/ml/, written by scripts/make_ml_data.py): defects.jsonl is the training pipeline's
input (split 80/20 into train and test, grouped by normalised title so re-filed copies of a
defect stay on one side); holdout.jsonl is later labelled data never used in training;
batch_stable / batch_drift are October batches; batch_dirty has planted data-quality problems;
annotations.jsonl is double-labelled for labelling-quality checks.

Pipeline: load -> validate -> split -> featurize -> fit -> evaluate -> package. The training
pipeline and the serving path (predict, evaluate, drift, robustness) share the schema but not the
code that fills missing values or applies the threshold, the way real systems drift apart.

Lab bugs (see config.KNOWN_LAB_BUGS):
- ml_label_leakage: sla_hours, set by the triage lead after the severity is decided, is used as
  a feature; missing sla_hours at prediction time becomes 0, which looks like a 4-hour SLA
- ml_train_test_overlap: the model is fitted on every row, test split included
- ml_silent_coercion: invalid input is coerced instead of rejected ("false" -> True, "1,200" -> 0,
  unknown categories accepted), and the validation report counts no type errors
- ml_missing_default: the serving path fills a missing affected_users with 0 instead of the
  training median, and drops the missing indicator
- ml_slice_gap: the training step keeps only English rows (a leftover experiment filter)
- ml_threshold_flip: predictions use 1 - threshold (0.6) while every response reports 0.4
- ml_unseeded_training: the training seed is ignored and OS randomness is used instead
- ml_drift_skips_feature: the drift check compares language with itself, so its PSI is always 0
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import random
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

COMPONENTS = ("checkout", "login", "search", "reports", "mobile-app")
LANGUAGES = ("en", "es", "de")
REPORTERS = ("customer", "internal_qa", "monitoring")
CATEGORICAL = {"component": COMPONENTS, "language": LANGUAGES, "reporter_type": REPORTERS}
LABELS = ("low", "high")
POSITIVE = "high"
THRESHOLD = 0.4  # operating threshold: a missed high-severity defect costs more than a false alarm
DEFAULT_SEED = 42
TEST_PERCENT = 20
HYPERPARAMETERS = {"epochs": 40, "learning_rate": 0.2, "l2": 0.001, "batch_size": 16,
                   "min_token_count": 2, "init_std": 0.01}
MAX_ROWS = 2000
TITLE_MAX = 300
STEPS_MAX = 50
USERS_MAX = 100_000_000
SLICE_MIN_N = 10
PSI_MODERATE, PSI_MAJOR = 0.1, 0.25
SUSPECT_BELOW = 0.15  # out-of-fold probability of the given label below this: suspect label
FORMAT = "qa-shift-ml/1"

ML_BUGS = ("ml_label_leakage", "ml_train_test_overlap", "ml_silent_coercion", "ml_missing_default",
           "ml_slice_gap", "ml_threshold_flip", "ml_unseeded_training", "ml_drift_skips_feature")
TRAINING_BUGS = frozenset({"ml_label_leakage", "ml_train_test_overlap", "ml_slice_gap",
                           "ml_unseeded_training"})

DATASETS: dict[str, dict[str, Any]] = {
    "defects": {"file": "defects.jsonl", "labelled": True, "period": "2026-06 to 2026-08",
                "description": "Training pipeline input: triaged defects with severity and "
                               "sla_hours. Split 80/20 into train and test."},
    "holdout": {"file": "holdout.jsonl", "labelled": True, "period": "2026-09",
                "description": "Later triaged defects from the same population, never used in "
                               "training."},
    "batch_stable": {"file": "batch_stable.jsonl", "labelled": True, "period": "2026-10",
                     "description": "Incoming reports, same population. Severity added later by "
                                    "triage; no sla_hours."},
    "batch_drift": {"file": "batch_drift.jsonl", "labelled": True, "period": "2026-10",
                    "description": "Incoming reports after the Spain and Germany launch. "
                                   "Severity added later; no sla_hours."},
    "batch_dirty": {"file": "batch_dirty.jsonl", "labelled": True, "period": "2026-10",
                    "description": "A batch with data-quality problems, for the validation "
                                   "report."},
    "annotations": {"file": "annotations.jsonl", "labelled": False, "period": "2026-09",
                    "description": "Items labelled independently by two annotators, with an "
                                   "adjudicated gold label. Used by GET /api/ml/labels/audit."},
}
SPLIT_DATASETS = ("train", "test")  # virtual: the training pipeline's split of defects
KNOWN_FIELDS = {"id", "title", "component", "language", "reporter_type", "crash", "steps_count",
                "affected_users", "severity", "sla_hours", "created_at"}
SLICE_FIELDS = ("component", "language", "reporter_type", "crash", "affected_users")
PERTURBATIONS = ("upper", "whitespace", "punctuation", "typo", "filler", "keyword_injection")


class MLError(Exception):
    def __init__(self, message: str, status: int = 422):
        super().__init__(message)
        self.status = status


# Data ---------------------------------------------------------------------------------------
_DATA_CACHE: dict[tuple[str, float], list[dict]] = {}


def data_dir(content_dir: Path) -> Path:
    return Path(content_dir) / "ml"


def load_file(content_dir: Path, name: str) -> list[dict]:
    if name not in DATASETS:
        raise MLError(f"Unknown dataset {name!r}. Known: {sorted(DATASETS) + list(SPLIT_DATASETS)}",
                      404)
    path = data_dir(content_dir) / DATASETS[name]["file"]
    if not path.exists():
        raise MLError(f"Dataset file missing: {path}", 500)
    key = (str(path), path.stat().st_mtime)
    if key not in _DATA_CACHE:
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip()]
        _DATA_CACHE[key] = rows
    return [dict(r) for r in _DATA_CACHE[key]]


def data_sha256(rows: list[dict]) -> str:
    blob = "\n".join(json.dumps(r, sort_keys=True, ensure_ascii=False) for r in rows)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


# Validation ---------------------------------------------------------------------------------
@dataclass
class Issue:
    field: str
    kind: str  # missing | type | range | unknown | duplicate
    message: str


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) or (
        isinstance(v, float) and v.is_integer() and not isinstance(v, bool))


def _coerce_int(v: Any) -> int:
    """ml_silent_coercion: best-effort int, 0 when it cannot be parsed."""
    try:
        return int(float(str(v).strip()))
    except (TypeError, ValueError):
        return 0


def check_row(raw: Any, bugs: frozenset[str] = frozenset(),
              require_label: bool = False) -> tuple[dict | None, list[Issue], list[str]]:
    """Validate one row against the schema. Returns (clean row or None, issues, ignored fields)."""
    if not isinstance(raw, dict):
        return None, [Issue("row", "type", "row must be a JSON object")], []
    coerce = "ml_silent_coercion" in bugs
    issues: list[Issue] = []
    row: dict[str, Any] = {}
    ignored = sorted(k for k in raw if k not in KNOWN_FIELDS)

    if "id" in raw and raw["id"] is not None:
        row["id"] = str(raw["id"])

    title = raw.get("title")
    if coerce:
        row["title"] = "" if title is None else str(title)
    elif title is None:
        issues.append(Issue("title", "missing", "title is required"))
    elif not isinstance(title, str):
        issues.append(Issue("title", "type", "title must be a string"))
    elif not title.strip():
        issues.append(Issue("title", "range", "title must not be blank"))
    elif len(title) > TITLE_MAX:
        issues.append(Issue("title", "range", f"title is over {TITLE_MAX} characters"))
    else:
        row["title"] = title

    for name, allowed in CATEGORICAL.items():
        v = raw.get(name)
        if coerce:
            row[name] = "" if v is None else str(v)
        elif v is None:
            issues.append(Issue(name, "missing", f"{name} is required"))
        elif v not in allowed:
            issues.append(Issue(name, "unknown", f"{name} must be one of {list(allowed)}, "
                                                 f"got {v!r}"))
        else:
            row[name] = v

    crash = raw.get("crash")
    if coerce:
        row["crash"] = bool(crash)  # "false" is a non-empty string, so it becomes True
    elif crash is None:
        issues.append(Issue("crash", "missing", "crash is required"))
    elif not isinstance(crash, bool):
        issues.append(Issue("crash", "type", f"crash must be true or false, got {crash!r}"))
    else:
        row["crash"] = crash

    steps = raw.get("steps_count")
    if coerce:
        row["steps_count"] = _coerce_int(steps)
    elif steps is None:
        issues.append(Issue("steps_count", "missing", "steps_count is required"))
    elif not _is_int(steps):
        issues.append(Issue("steps_count", "type", f"steps_count must be an integer, got {steps!r}"))
    elif not 0 <= steps <= STEPS_MAX:
        issues.append(Issue("steps_count", "range", f"steps_count must be 0-{STEPS_MAX}"))
    else:
        row["steps_count"] = int(steps)

    users = raw.get("affected_users")
    if users is None:
        row["affected_users"] = None  # allowed: imputed at prediction time
    elif coerce:
        row["affected_users"] = _coerce_int(users)
    elif not _is_int(users):
        issues.append(Issue("affected_users", "type",
                            f"affected_users must be an integer or null, got {users!r}"))
    elif not 0 <= users <= USERS_MAX:
        issues.append(Issue("affected_users", "range", f"affected_users must be 0-{USERS_MAX:,}"))
    else:
        row["affected_users"] = int(users)

    sla = raw.get("sla_hours")
    if sla is not None:
        if _is_int(sla) and sla >= 0:
            row["sla_hours"] = int(sla)
        elif coerce:
            row["sla_hours"] = _coerce_int(sla)
        else:
            issues.append(Issue("sla_hours", "type", "sla_hours must be a non-negative integer"))

    label = raw.get("severity")
    if label is None:
        if require_label:
            issues.append(Issue("severity", "missing", "severity is required for labelled data"))
    elif label not in LABELS:
        issues.append(Issue("severity", "unknown", f"severity must be one of {list(LABELS)}, "
                                                   f"got {label!r}"))
    else:
        row["severity"] = label

    if "created_at" in raw:
        row["created_at"] = raw["created_at"]
    return (None if issues else row), issues, ignored


def check_rows(raws: list[Any], bugs: frozenset[str], require_label: bool):
    valid, rejected = [], []
    for i, raw in enumerate(raws):
        row, issues, _ = check_row(raw, bugs, require_label)
        if row is None:
            rejected.append({"index": i, "id": raw.get("id") if isinstance(raw, dict) else None,
                             "errors": [f"{x.field}: {x.message}" for x in issues]})
        else:
            valid.append(row)
    return valid, rejected


# Features -----------------------------------------------------------------------------------
TOKEN_RE = re.compile(r"[^\W\d_]{2,}", re.UNICODE)


def tokens(title: str) -> list[str]:
    return TOKEN_RE.findall(title.lower())


def group_key(row: dict) -> str:
    return " ".join(tokens(row["title"])) + "|" + row["component"]


def in_test_split(row: dict) -> bool:
    digest = hashlib.sha256(("qa-shift-ml:" + group_key(row)).encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100 < TEST_PERCENT


def _mean_std(values: list[float]) -> tuple[float, float]:
    if not values:
        return 0.0, 1.0
    m = sum(values) / len(values)
    var = sum((v - m) ** 2 for v in values) / len(values)
    return m, (math.sqrt(var) or 1.0)


def _median(values: list[float]) -> float:
    s = sorted(values)
    if not s:
        return 0.0
    mid = len(s) // 2
    return float(s[mid]) if len(s) % 2 else (s[mid - 1] + s[mid]) / 2


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


@dataclass
class Model:
    artefact: dict
    train_ids: list[str] = field(default_factory=list)
    test_ids: list[str] = field(default_factory=list)
    train_rows: list[dict] = field(default_factory=list)
    test_rows: list[dict] = field(default_factory=list)

    @property
    def weights(self) -> dict[str, float]:
        return self.artefact["weights"]

    def featurize(self, row: dict, serving: bool, bugs: frozenset[str]) -> tuple[dict, dict]:
        """Feature vector (sparse) and what was imputed. serving=True is the prediction path."""
        a = self.artefact
        w = a["weights"]
        x: dict[str, float] = {}
        imputed: dict[str, Any] = {}
        for t in set(tokens(row["title"])):
            if f"tok:{t}" in w:
                x[f"tok:{t}"] = 1.0
        for name in CATEGORICAL:
            key = f"{name}={row[name]}"
            if key in w:
                x[key] = 1.0
        if row["crash"]:
            x["crash"] = 1.0
        num = a["numeric"]
        users = row.get("affected_users")
        if users is None:
            if serving and "ml_missing_default" in bugs:
                users = 0
            else:
                users = num["affected_users"]["median"]
                x["affected_users_missing"] = 1.0
            imputed["affected_users"] = users
        lu = num["log_affected_users"]
        x["log_affected_users"] = (math.log1p(max(users, 0)) - lu["mean"]) / lu["std"]
        st = num["steps_count"]
        x["steps_count"] = (row["steps_count"] - st["mean"]) / st["std"]
        if "sla_hours" in num:  # ml_label_leakage
            sla = row.get("sla_hours")
            if sla is None:
                sla = 0
                imputed["sla_hours"] = 0
            x["sla_hours"] = (sla - num["sla_hours"]["mean"]) / num["sla_hours"]["std"]
        return x, imputed

    def logit(self, x: dict[str, float]) -> float:
        w = self.weights
        return self.artefact["bias"] + sum(w.get(k, 0.0) * v for k, v in x.items())


def _fit(rows: list[dict], vocab: list[str], numeric: dict, rng: random.Random,
         leakage: bool) -> tuple[dict[str, float], float, float, dict]:
    hp = HYPERPARAMETERS
    names = [f"tok:{t}" for t in vocab]
    for cat, values in CATEGORICAL.items():
        names += [f"{cat}={v}" for v in values]
    names += ["crash", "affected_users_missing", "log_affected_users", "steps_count"]
    if leakage:
        names.append("sla_hours")
    weights = {n: rng.gauss(0.0, hp["init_std"]) for n in names}
    bias = 0.0
    shell = Model({"weights": weights, "bias": 0.0, "numeric": numeric})
    data = [(shell.featurize(r, serving=False, bugs=frozenset())[0],
             1.0 if r["severity"] == POSITIVE else 0.0) for r in rows]
    order = list(range(len(data)))
    lr, l2, bs = hp["learning_rate"], hp["l2"], hp["batch_size"]
    loss = 0.0
    for _ in range(hp["epochs"]):
        rng.shuffle(order)
        loss = 0.0
        for start in range(0, len(order), bs):
            batch = order[start:start + bs]
            grad: dict[str, float] = {}
            gb = 0.0
            for i in batch:
                x, y = data[i]
                z = bias + sum(weights[k] * v for k, v in x.items())
                p = _sigmoid(z)
                loss -= y * math.log(max(p, 1e-12)) + (1 - y) * math.log(max(1 - p, 1e-12))
                err = p - y
                gb += err
                for k, v in x.items():
                    grad[k] = grad.get(k, 0.0) + err * v
            n = len(batch)
            for k in weights:
                weights[k] -= lr * (grad.get(k, 0.0) / n + l2 * weights[k])
            bias -= lr * gb / n
    return weights, bias, loss / max(len(data), 1), {"features": len(names)}


def _numeric_stats(rows: list[dict], leakage: bool) -> dict:
    known = [r["affected_users"] for r in rows if r.get("affected_users") is not None]
    lm, ls = _mean_std([math.log1p(u) for u in known])
    sm, ss = _mean_std([r["steps_count"] for r in rows])
    out = {"affected_users": {"median": _median(known), "missing_rate":
                              round(1 - len(known) / max(len(rows), 1), 4)},
           "log_affected_users": {"mean": lm, "std": ls},
           "steps_count": {"mean": sm, "std": ss}}
    if leakage:
        sla = [r.get("sla_hours") or 0 for r in rows]
        m, s = _mean_std(sla)
        out["sla_hours"] = {"mean": m, "std": s}
    return out


def _vocab(rows: list[dict]) -> list[str]:
    counts: dict[str, int] = {}
    for r in rows:
        for t in set(tokens(r["title"])):
            counts[t] = counts.get(t, 0) + 1
    return sorted(t for t, c in counts.items() if c >= HYPERPARAMETERS["min_token_count"])


def _round(obj: Any) -> Any:
    if isinstance(obj, float):
        return round(obj, 8)
    if isinstance(obj, dict):
        return {k: _round(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_round(v) for v in obj]
    return obj


def artefact_sha256(artefact: dict) -> str:
    body = {k: v for k, v in artefact.items() if k not in ("sha256", "model_version", "pipeline")}
    blob = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def train(rows_in: list[dict], seed: int = DEFAULT_SEED,
          bugs: frozenset[str] = frozenset()) -> Model:
    """The training pipeline. Deterministic for a given seed and data (unless a lab bug says no)."""
    steps: list[dict] = [{"step": "load", "rows_out": len(rows_in), "source": "defects.jsonl"}]
    rows, rejected = check_rows(rows_in, frozenset(), require_label=True)
    steps.append({"step": "validate", "rows_in": len(rows_in), "rows_out": len(rows),
                  "rejected": len(rejected)})
    test_rows = [r for r in rows if in_test_split(r)]
    train_rows = [r for r in rows if not in_test_split(r)]
    if "ml_train_test_overlap" in bugs:
        train_rows = list(rows)
    if "ml_slice_gap" in bugs:
        train_rows = [r for r in train_rows if r["language"] == "en"]
    steps.append({"step": "split", "rows_in": len(rows), "train": len(train_rows),
                  "test": len(test_rows),
                  "method": f"grouped by normalised title and component, {TEST_PERCENT}% test"})
    leakage = "ml_label_leakage" in bugs
    numeric = _numeric_stats(train_rows, leakage)
    vocab = _vocab(train_rows)
    if "ml_unseeded_training" in bugs:
        rng = random.Random(os.urandom(16))
    else:
        rng = random.Random(seed)
    steps.append({"step": "featurize", "rows_in": len(train_rows), "vocabulary": len(vocab)})
    weights, bias, loss, info = _fit(train_rows, vocab, numeric, rng, leakage)
    steps.append({"step": "fit", "rows_in": len(train_rows), "features": info["features"],
                  "epochs": HYPERPARAMETERS["epochs"], "seed": seed,
                  "final_loss": round(loss, 6)})
    artefact = {
        "format": FORMAT,
        "algorithm": "logistic regression, mini-batch SGD with L2",
        "positive_class": POSITIVE,
        "labels": list(LABELS),
        "threshold": THRESHOLD,
        "seed": seed,
        "hyperparameters": dict(HYPERPARAMETERS),
        "inputs": ["title", "component", "language", "reporter_type", "crash", "steps_count",
                   "affected_users"],
        "imputation": {"affected_users": "median of training rows, plus a missing indicator"},
        "numeric": numeric,
        "vocabulary_size": len(vocab),
        "weights": weights,
        "bias": bias,
        "training_data": {"dataset": "defects", "sha256": data_sha256(rows_in),
                          "n_rows": len(rows_in), "n_train": len(train_rows),
                          "n_test": len(test_rows)},
    }
    model = Model(_round(artefact), [r.get("id", "") for r in train_rows],
                  [r.get("id", "") for r in test_rows], train_rows, test_rows)
    # Training-time evaluation uses the pipeline's own featurizer and the configured threshold.
    probs = [_sigmoid(model.logit(model.featurize(r, False, frozenset())[0])) for r in test_rows]
    model.artefact["test_metrics"] = _round(metrics([r["severity"] for r in test_rows], probs,
                                                    THRESHOLD))
    model.artefact["reference_profile"] = profile(train_rows, None)
    steps.append({"step": "evaluate", "rows_in": len(test_rows),
                  "accuracy": model.artefact["test_metrics"]["accuracy"],
                  "f1": model.artefact["test_metrics"]["f1"]})
    sha = artefact_sha256(model.artefact)
    model.artefact["sha256"] = sha
    model.artefact["model_version"] = f"triage-lr-{sha[:8]}"
    steps.append({"step": "package", "sha256": sha})
    model.artefact["pipeline"] = steps
    return model


# Metrics ------------------------------------------------------------------------------------
def _auc(y: list[int], p: list[float]) -> float | None:
    pos = [s for s, t in zip(p, y) if t]
    neg = [s for s, t in zip(p, y) if not t]
    if not pos or not neg:
        return None
    ranked = sorted(p)
    # Mann-Whitney U with average ranks for ties
    rank: dict[float, float] = {}
    i = 0
    while i < len(ranked):
        j = i
        while j + 1 < len(ranked) and ranked[j + 1] == ranked[i]:
            j += 1
        rank[ranked[i]] = (i + j) / 2 + 1
        i = j + 1
    r_pos = sum(rank[s] for s in pos)
    return (r_pos - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def metrics(y_true: list[str], probs: list[float], threshold: float,
            predicted: list[str] | None = None) -> dict:
    """Binary metrics for the positive class "high". predicted overrides threshold labels."""
    y = [1 if t == POSITIVE else 0 for t in y_true]
    pred = ([1 if lab == POSITIVE else 0 for lab in predicted] if predicted is not None
            else [1 if p >= threshold else 0 for p in probs])
    tp = sum(1 for a, b in zip(y, pred) if a and b)
    fp = sum(1 for a, b in zip(y, pred) if not a and b)
    fn = sum(1 for a, b in zip(y, pred) if a and not b)
    tn = sum(1 for a, b in zip(y, pred) if not a and not b)
    n = len(y)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    bins = []
    ece = 0.0
    for b in range(10):
        lo, hi = b / 10, (b + 1) / 10
        idx = [i for i, p in enumerate(probs) if lo <= p < hi or (b == 9 and p == 1.0)]
        if idx:
            mean_p = sum(probs[i] for i in idx) / len(idx)
            frac = sum(y[i] for i in idx) / len(idx)
            ece += len(idx) / n * abs(mean_p - frac)
            bins.append({"bin": f"{lo:.1f}-{hi:.1f}", "n": len(idx), "mean_predicted": round(mean_p, 4),
                         "fraction_high": round(frac, 4)})
    auc = _auc(y, probs)
    return {
        "n": n, "accuracy": round((tp + tn) / n, 4) if n else None,
        "precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4),
        "roc_auc": round(auc, 4) if auc is not None else None,
        "brier": round(sum((p - t) ** 2 for p, t in zip(probs, y)) / n, 4) if n else None,
        "ece": round(ece, 4) if n else None,
        "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "actual_high_rate": round(sum(y) / n, 4) if n else None,
        "predicted_high_rate": round(sum(pred) / n, 4) if n else None,
        "calibration": bins,
    }


# Drift ----------------------------------------------------------------------------------------
USER_BINS = [(0, 9, "0-9"), (10, 99, "10-99"), (100, 999, "100-999"), (1000, 9999, "1000-9999"),
             (10000, None, "10000+")]
STEP_BINS = [(0, 3, "0-3"), (4, 6, "4-6"), (7, None, "7+")]
WORD_BINS = [(0, 4, "1-4"), (5, 6, "5-6"), (7, 8, "7-8"), (9, None, "9+")]
DRIFT_FEATURES = ("component", "language", "reporter_type", "crash", "affected_users",
                  "steps_count", "title_words")


def _bin(value: int, bins) -> str:
    for lo, hi, name in bins:
        if value >= lo and (hi is None or value <= hi):
            return name
    return bins[0][2]


def _bucket(row: dict, feat: str) -> str:
    if feat in CATEGORICAL:
        return row[feat] if row[feat] in CATEGORICAL[feat] else "other"
    if feat == "crash":
        return "true" if row["crash"] else "false"
    if feat == "affected_users":
        u = row.get("affected_users")
        return "missing" if u is None else _bin(u, USER_BINS)
    if feat == "steps_count":
        return _bin(row["steps_count"], STEP_BINS)
    if feat == "title_words":
        return _bin(len(row["title"].split()), WORD_BINS)
    raise KeyError(feat)


def _categories(feat: str) -> list[str]:
    if feat in CATEGORICAL:
        return list(CATEGORICAL[feat]) + ["other"]
    if feat == "crash":
        return ["false", "true"]
    if feat == "affected_users":
        return [b[2] for b in USER_BINS] + ["missing"]
    if feat == "steps_count":
        return [b[2] for b in STEP_BINS]
    return [b[2] for b in WORD_BINS]


def profile(rows: list[dict], predicted_high: list[bool] | None) -> dict:
    """Share of rows per bucket for every drift feature (the drift reference profile)."""
    out: dict[str, Any] = {"n": len(rows), "features": {}}
    for feat in DRIFT_FEATURES:
        counts = {c: 0 for c in _categories(feat)}
        for r in rows:
            counts[_bucket(r, feat)] += 1
        n = max(len(rows), 1)
        out["features"][feat] = {c: round(v / n, 6) for c, v in counts.items()}
    if predicted_high is not None:
        out["predicted_high_rate"] = round(sum(predicted_high) / max(len(predicted_high), 1), 6)
    return out


def psi(ref: dict[str, float], cur: dict[str, float], eps: float = 1e-4) -> float:
    total = 0.0
    for k in ref:
        r, c = max(ref[k], eps), max(cur.get(k, 0.0), eps)
        total += (c - r) * math.log(c / r)
    return total


def psi_status(value: float) -> str:
    return "major" if value >= PSI_MAJOR else "moderate" if value >= PSI_MODERATE else "stable"


# Validation report ---------------------------------------------------------------------------
def _norm_title(t: Any) -> str:
    return " ".join(tokens(t)) if isinstance(t, str) else ""


def leakage_checks(rows: list[dict]) -> list[dict]:
    """Fields (other than the model inputs) that predict the label almost perfectly on their own."""
    out = []
    labelled = [r for r in rows if isinstance(r, dict) and r.get("severity") in LABELS]
    if len(labelled) < 30:
        return out
    candidates = sorted({k for r in labelled for k in r} - {"id", "title", "severity",
                                                            "created_at"})
    for f in candidates:
        values = [(r.get(f), r["severity"]) for r in labelled if r.get(f) is not None]
        if len(values) < 30:
            continue
        by_value: dict[str, dict[str, int]] = {}
        for v, lab in values:
            by_value.setdefault(json.dumps(v), {}).setdefault(lab, 0)
            by_value[json.dumps(v)][lab] += 1
        correct = sum(max(c.values()) for c in by_value.values())
        acc = correct / len(values)
        if len(by_value) <= 20 and acc >= 0.98:
            out.append({"field": f, "single_field_accuracy": round(acc, 4),
                        "distinct_values": len(by_value),
                        "message": f"{f} alone predicts severity for {acc:.0%} of labelled rows: "
                                   "check whether it is known before the label is set "
                                   "(target leakage)"})
    return out


def validation_report(raws: list[Any], bugs: frozenset[str], require_label: bool,
                      name: str | None) -> dict:
    fields = ["title", "component", "language", "reporter_type", "crash", "steps_count",
              "affected_users", "sla_hours", "severity"]
    columns = {f: {"missing": 0, "type": 0, "range": 0, "unknown": 0} for f in fields}
    columns["row"] = {"missing": 0, "type": 0, "range": 0, "unknown": 0}
    errors = []
    valid = 0
    ignored_fields: dict[str, int] = {}
    for i, raw in enumerate(raws):
        row, issues, ignored = check_row(raw, bugs, require_label)
        for k in ignored:
            ignored_fields[k] = ignored_fields.get(k, 0) + 1
        if isinstance(raw, dict) and raw.get("affected_users") is None:
            columns["affected_users"]["missing"] += 1  # allowed, but reported
        for x in issues:
            columns[x.field][x.kind] += 1
        if issues:
            errors.append({"index": i, "id": raw.get("id") if isinstance(raw, dict) else None,
                           "errors": [f"{x.field}: {x.message}" for x in issues]})
        else:
            valid += 1
    dicts = [r for r in raws if isinstance(r, dict)]
    ids: dict[str, list[int]] = {}
    exact: dict[str, list[int]] = {}
    titles: dict[str, list[str]] = {}
    for i, r in enumerate(raws):
        if not isinstance(r, dict):
            continue
        if r.get("id") is not None:
            ids.setdefault(str(r["id"]), []).append(i)
        exact.setdefault(json.dumps(r, sort_keys=True, ensure_ascii=False), []).append(i)
        key = _norm_title(r.get("title")) + "|" + str(r.get("component"))
        if _norm_title(r.get("title")):
            titles.setdefault(key, []).append(str(r.get("id", i)))
    dup_ids = sorted(k for k, v in ids.items() if len(v) > 1)
    dup_rows = [v for v in exact.values() if len(v) > 1]
    dup_titles = [v for v in titles.values() if len(v) > 1]
    labels: dict[str, int] = {}
    for r in dicts:
        if r.get("severity") is not None:
            labels[str(r["severity"])] = labels.get(str(r["severity"]), 0) + 1
    n_lab = sum(labels.values())
    leaks = leakage_checks(dicts)
    n = len(raws)
    checks = [
        {"name": "schema", "level": "error", "passed": not errors,
         "detail": f"{len(errors)} of {n} rows invalid"},
        {"name": "unique_ids", "level": "error", "passed": not dup_ids,
         "detail": f"{len(dup_ids)} duplicated ids"},
        {"name": "no_exact_duplicates", "level": "error", "passed": not dup_rows,
         "detail": f"{len(dup_rows)} groups of identical rows"},
        {"name": "target_leakage_risk", "level": "warning", "passed": not leaks,
         "detail": ", ".join(x["field"] for x in leaks) or "none found"},
    ]
    if n_lab:
        high = labels.get(POSITIVE, 0) / n_lab
        checks.append({"name": "label_balance", "level": "warning", "passed": 0.1 <= high <= 0.9,
                       "detail": f"high share {high:.2f}"})
    return {
        "dataset": name, "n_rows": n, "valid_rows": valid, "invalid_rows": len(errors),
        "require_label": require_label,
        "passed": all(c["passed"] for c in checks if c["level"] == "error"),
        "warnings": [c["name"] for c in checks if c["level"] == "warning" and not c["passed"]],
        "checks": checks, "columns": columns, "errors": errors,
        "ignored_fields": ignored_fields,
        "duplicates": {"ids": dup_ids, "exact_rows": dup_rows,
                       "repeated_title_groups": len(dup_titles),
                       "repeated_title_examples": dup_titles[:5]},
        "labels": {"counts": labels,
                   "high_share": round(labels.get(POSITIVE, 0) / n_lab, 4) if n_lab else None},
        "missing_rate": {f: round(columns[f]["missing"] / n, 4) if n else 0.0 for f in fields},
        "leakage": leaks,
    }


# Labelling quality ----------------------------------------------------------------------------
def cohen_kappa(a: list[str], b: list[str]) -> float | None:
    n = len(a)
    if not n:
        return None
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in LABELS)
    return None if pe == 1 else (po - pe) / (1 - pe)


def agreement(rows: list[dict]) -> dict:
    a = [r["annotator_a"] for r in rows]
    b = [r["annotator_b"] for r in rows]
    gold = [r["gold"] for r in rows]
    k = cohen_kappa(a, b)
    return {"n": len(rows),
            "percent_agreement": round(sum(x == y for x, y in zip(a, b)) / len(rows), 4),
            "cohen_kappa": round(k, 4) if k is not None else None,
            "annotator_a_accuracy": round(sum(x == g for x, g in zip(a, gold)) / len(rows), 4),
            "annotator_b_accuracy": round(sum(x == g for x, g in zip(b, gold)) / len(rows), 4)}


# Robustness ----------------------------------------------------------------------------------
def perturb(title: str, kind: str, rng: random.Random) -> str:
    if kind == "upper":
        return title.upper()
    if kind == "whitespace":
        return "  " + "   ".join(title.split()) + "  "
    if kind == "punctuation":
        return re.sub(r"[^\w\s]", "", title) + "!!!"
    if kind == "typo":
        words = title.split()
        cand = [i for i, w in enumerate(words) if len(w) >= 4 and w.isalpha()]
        if not cand:
            return title
        i = rng.choice(cand)
        w = words[i]
        j = rng.randrange(1, len(w) - 2)
        words[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]
        return " ".join(words)
    if kind == "filler":
        return title + ", please help"
    if kind == "keyword_injection":
        return title + " (typo in title)"
    raise KeyError(kind)


# Service ----------------------------------------------------------------------------------------
_MODEL_CACHE: dict[tuple, Model] = {}
_CACHE_LOCK = threading.Lock()


class MLService:
    """One per app instance. Holds the active model; lab bugs come from Settings.lab_bugs."""

    def __init__(self, content_dir: Path, bugs: frozenset[str]):
        self.content_dir = Path(content_dir)
        self.bugs = frozenset(b for b in bugs if b in ML_BUGS)
        self._model: Model | None = None
        self._lock = threading.Lock()
        self._oof: dict | None = None

    # model lifecycle
    def _train(self, seed: int) -> Model:
        rows = load_file(self.content_dir, "defects")
        tbugs = self.bugs & TRAINING_BUGS
        if "ml_unseeded_training" in tbugs:
            return train(rows, seed, tbugs)
        key = (str(self.content_dir), data_sha256(rows), seed, tbugs)
        with _CACHE_LOCK:
            if key not in _MODEL_CACHE:
                _MODEL_CACHE[key] = train(rows, seed, tbugs)
            return _MODEL_CACHE[key]

    @property
    def model(self) -> Model:
        with self._lock:
            if self._model is None:
                self._model = self._train(DEFAULT_SEED)
            return self._model

    def retrain(self, seed: int) -> Model:
        m = self._train(seed)
        with self._lock:
            self._model = m
            self._oof = None
        return m

    def info(self) -> dict:
        a = self.model.artefact
        top = sorted(a["weights"].items(), key=lambda kv: -abs(kv[1]))[:15]
        return {
            "model_version": a["model_version"], "sha256": a["sha256"], "format": a["format"],
            "algorithm": a["algorithm"], "positive_class": a["positive_class"],
            "labels": a["labels"], "threshold": a["threshold"], "seed": a["seed"],
            "hyperparameters": a["hyperparameters"], "inputs": a["inputs"],
            "imputation": a["imputation"], "vocabulary_size": a["vocabulary_size"],
            "n_features": len(a["weights"]), "training_data": a["training_data"],
            "test_metrics": a["test_metrics"], "pipeline": a["pipeline"],
            "top_weights": [{"feature": k, "weight": round(v, 4)} for k, v in top],
        }

    def split(self) -> dict:
        m = self.model
        return {"method": f"grouped by normalised title and component, {TEST_PERCENT}% test",
                "n_train": len(m.train_ids), "n_test": len(m.test_ids),
                "train_ids": m.train_ids, "test_ids": m.test_ids}

    # data access
    def rows_for(self, dataset: str) -> list[dict]:
        if dataset in SPLIT_DATASETS:
            m = self.model
            return [dict(r) for r in (m.train_rows if dataset == "train" else m.test_rows)]
        return load_file(self.content_dir, dataset)

    def resolve(self, dataset: str | None, rows: list[Any] | None,
                default: str | None = None) -> tuple[str | None, list[Any]]:
        if rows is not None and dataset is not None:
            raise MLError("Send either dataset or rows, not both")
        if rows is not None:
            if len(rows) > MAX_ROWS:
                raise MLError(f"At most {MAX_ROWS} rows per request")
            if not rows:
                raise MLError("rows must not be empty")
            return None, rows
        name = dataset or default
        if name is None:
            raise MLError("Send dataset or rows")
        if name == "annotations":
            raise MLError("annotations has no severity column; use GET /api/ml/labels/audit")
        return name, self.rows_for(name)

    # predictions (serving path)
    def predict_one(self, row: dict) -> dict:
        m = self.model
        x, imputed = m.featurize(row, serving=True, bugs=self.bugs)
        p = round(_sigmoid(m.logit(x)), 4)
        cut = 1 - THRESHOLD if "ml_threshold_flip" in self.bugs else THRESHOLD
        label = POSITIVE if p >= cut else "low"
        contrib = sorted(((k, m.weights.get(k, 0.0) * v) for k, v in x.items()),
                         key=lambda kv: -abs(kv[1]))[:5]
        return {"label": label, "probability_high": p, "threshold": m.artefact["threshold"],
                "imputed": imputed,
                "top_features": [{"feature": k, "contribution": round(c, 4)} for k, c in contrib],
                "model_version": m.artefact["model_version"]}

    def predict(self, raw: Any) -> dict:
        row, issues, ignored = check_row(raw, self.bugs, require_label=False)
        if row is None:
            raise MLError("; ".join(f"{x.field}: {x.message}" for x in issues))
        out = self.predict_one(row)
        out["ignored_fields"] = ignored
        if "id" in row:
            out = {"id": row["id"], **out}
        return out

    def predict_batch(self, dataset: str | None, rows: list[Any] | None) -> dict:
        name, raws = self.resolve(dataset, rows)
        preds, errors = [], []
        for i, raw in enumerate(raws):
            row, issues, _ = check_row(raw, self.bugs, require_label=False)
            if row is None:
                errors.append({"index": i, "id": raw.get("id") if isinstance(raw, dict) else None,
                               "errors": [f"{x.field}: {x.message}" for x in issues]})
                continue
            p = self.predict_one(row)
            preds.append({"index": i, "id": row.get("id"), "label": p["label"],
                          "probability_high": p["probability_high"], "imputed": p["imputed"]})
        high = sum(1 for p in preds if p["label"] == POSITIVE)
        return {"dataset": name, "n_rows": len(raws), "n_predicted": len(preds),
                "n_rejected": len(errors), "predicted_high": high,
                "predicted_high_rate": round(high / len(preds), 4) if preds else None,
                "threshold": THRESHOLD, "model_version": self.model.artefact["model_version"],
                "predictions": preds, "rejected": errors}

    def evaluate(self, dataset: str | None, rows: list[Any] | None,
                 slices: list[str] | None) -> dict:
        name, raws = self.resolve(dataset, rows, default="test")
        valid, rejected = check_rows(raws, self.bugs, require_label=True)
        if not valid:
            raise MLError("No valid labelled rows to evaluate")
        preds = [self.predict_one(r) for r in valid]
        probs = [p["probability_high"] for p in preds]
        labels = [p["label"] for p in preds]
        truth = [r["severity"] for r in valid]
        overall = metrics(truth, probs, THRESHOLD, labels)
        out_slices = []
        for feat in slices or list(SLICE_FIELDS):
            groups: dict[str, list[int]] = {}
            for i, r in enumerate(valid):
                if feat == "affected_users":
                    key = "missing" if r.get("affected_users") is None else "present"
                elif feat == "crash":
                    key = "true" if r["crash"] else "false"
                else:
                    key = str(r[feat])
                groups.setdefault(key, []).append(i)
            for key in sorted(groups):
                idx = groups[key]
                mm = metrics([truth[i] for i in idx], [probs[i] for i in idx], THRESHOLD,
                             [labels[i] for i in idx])
                out_slices.append({
                    "slice": f"{feat}={key}", "feature": feat, "value": key, "n": mm["n"],
                    "small": mm["n"] < SLICE_MIN_N, "accuracy": mm["accuracy"],
                    "precision": mm["precision"], "recall": mm["recall"], "f1": mm["f1"],
                    "actual_high_rate": mm["actual_high_rate"],
                    "predicted_high_rate": mm["predicted_high_rate"],
                    "accuracy_delta": round(mm["accuracy"] - overall["accuracy"], 4)})
        return {"dataset": name, "n_rows": len(raws), "n_evaluated": len(valid),
                "n_rejected": len(rejected), "rejected": rejected[:50], "threshold": THRESHOLD,
                "model_version": self.model.artefact["model_version"], "overall": overall,
                "slices": out_slices}

    def validate(self, dataset: str | None, rows: list[Any] | None,
                 require_label: bool | None) -> dict:
        if dataset is not None and rows is None:
            if dataset in SPLIT_DATASETS:
                raws = self.rows_for(dataset)
            elif dataset in DATASETS:
                raws = load_file(self.content_dir, dataset)
                if dataset == "annotations":
                    raise MLError("annotations has no severity column; use GET "
                                  "/api/ml/labels/audit")
            else:
                raise MLError(f"Unknown dataset {dataset!r}", 404)
            name = dataset
            if require_label is None:
                require_label = True
        else:
            name, raws = self.resolve(dataset, rows)
            if require_label is None:
                require_label = False
        return validation_report(raws, self.bugs, require_label, name)

    def drift(self, dataset: str | None, rows: list[Any] | None) -> dict:
        name, raws = self.resolve(dataset, rows)
        valid, rejected = check_rows(raws, self.bugs, require_label=False)
        if not valid:
            raise MLError("No valid rows to compare")
        m = self.model
        ref = m.artefact["reference_profile"]
        preds = [self.predict_one(r)["label"] == POSITIVE for r in valid]
        cur = profile(valid, preds)
        ref_pred = self._reference_prediction_rate()
        feats = []
        for feat in DRIFT_FEATURES:
            r_dist, c_dist = ref["features"][feat], cur["features"][feat]
            compare_to = c_dist if (feat == "language" and "ml_drift_skips_feature" in self.bugs) \
                else r_dist
            value = psi(compare_to, c_dist)
            feats.append({"feature": feat, "psi": round(value, 4), "status": psi_status(value),
                          "reference": r_dist, "current": c_dist})
        pred_ref = {"high": ref_pred, "low": 1 - ref_pred}
        pred_cur = {"high": cur["predicted_high_rate"], "low": 1 - cur["predicted_high_rate"]}
        pred_psi = psi(pred_ref, pred_cur)
        major = [f["feature"] for f in feats if f["status"] == "major"]
        moderate = [f["feature"] for f in feats if f["status"] == "moderate"]
        return {
            "dataset": name, "reference": "training split of defects",
            "n_reference": ref["n"], "n_current": len(valid), "n_rejected": len(rejected),
            "thresholds": {"moderate": PSI_MODERATE, "major": PSI_MAJOR},
            "features": feats,
            "prediction": {"reference_high_rate": round(ref_pred, 4),
                           "current_high_rate": round(cur["predicted_high_rate"], 4),
                           "psi": round(pred_psi, 4), "status": psi_status(pred_psi)},
            "drift_detected": bool(major), "major": major, "moderate": moderate,
            "model_version": m.artefact["model_version"],
        }

    def _reference_prediction_rate(self) -> float:
        m = self.model
        rows = m.train_rows
        preds = [self.predict_one(r)["label"] == POSITIVE for r in rows]
        return sum(preds) / max(len(preds), 1)

    def labels_audit(self) -> dict:
        rows = load_file(self.content_dir, "annotations")
        by_lang = {lang: agreement([r for r in rows if r["language"] == lang])
                   for lang in LANGUAGES if any(r["language"] == lang for r in rows)}
        by_comp = {c: agreement([r for r in rows if r["component"] == c])
                   for c in COMPONENTS if any(r["component"] == c for r in rows)}
        disagreements = [{"id": r["id"], "title": r["title"], "language": r["language"],
                          "annotator_a": r["annotator_a"], "annotator_b": r["annotator_b"],
                          "gold": r["gold"]}
                         for r in rows if r["annotator_a"] != r["annotator_b"]]
        return {"annotations": {**agreement(rows), "by_language": by_lang,
                                "by_component": by_comp, "disagreements": disagreements},
                "suspect_labels": self.suspect_labels()}

    def suspect_labels(self) -> dict:
        """Out-of-fold predictions on defects: rows whose given label the model finds unlikely."""
        if self._oof is not None:
            return self._oof
        rows, _ = check_rows(load_file(self.content_dir, "defects"), frozenset(), True)
        folds = 5

        def fold_of(r: dict) -> int:
            d = hashlib.sha256(("qa-shift-ml-fold:" + group_key(r)).encode()).hexdigest()
            return int(d[:8], 16) % folds

        suspects = []
        for f in range(folds):
            tr = [r for r in rows if fold_of(r) != f]
            te = [r for r in rows if fold_of(r) == f]
            numeric = _numeric_stats(tr, False)
            weights, bias, _, _ = _fit(tr, _vocab(tr), numeric, random.Random(DEFAULT_SEED),
                                       False)
            m = Model({"weights": weights, "bias": bias, "numeric": numeric})
            for r in te:
                p = _sigmoid(m.logit(m.featurize(r, False, frozenset())[0]))
                p_label = p if r["severity"] == POSITIVE else 1 - p
                if p_label < SUSPECT_BELOW:
                    suspects.append({"id": r["id"], "title": r["title"],
                                     "severity": r["severity"],
                                     "probability_of_given_label": round(p_label, 4)})
        suspects.sort(key=lambda s: s["probability_of_given_label"])
        self._oof = {"method": f"{folds}-fold out-of-fold predictions on defects, grouped like "
                               "the split; listed when the probability of the given label is "
                               f"below {SUSPECT_BELOW}",
                     "n_rows": len(rows), "n_suspect": len(suspects), "rows": suspects}
        return self._oof

    def robustness(self, dataset: str | None, rows: list[Any] | None,
                   perturbations: list[str] | None, seed: int) -> dict:
        name, raws = self.resolve(dataset, rows, default="holdout")
        valid, rejected = check_rows(raws, self.bugs, require_label=False)
        if not valid:
            raise MLError("No valid rows to perturb")
        base = [self.predict_one(r) for r in valid]
        results = []
        for kind in perturbations or list(PERTURBATIONS):
            rng = random.Random(f"{seed}:{kind}")
            flips, h2l, l2h, examples = 0, 0, 0, []
            for r, b in zip(valid, base):
                new_title = perturb(r["title"], kind, rng)
                p = self.predict_one({**r, "title": new_title})
                if p["label"] != b["label"]:
                    flips += 1
                    h2l += b["label"] == POSITIVE
                    l2h += b["label"] != POSITIVE
                    if len(examples) < 5:
                        examples.append({"id": r.get("id"), "original": r["title"],
                                         "perturbed": new_title, "label_before": b["label"],
                                         "label_after": p["label"],
                                         "probability_before": b["probability_high"],
                                         "probability_after": p["probability_high"]})
            results.append({"perturbation": kind, "n": len(valid), "flips": flips,
                            "flip_rate": round(flips / len(valid), 4), "high_to_low": h2l,
                            "low_to_high": l2h, "examples": examples})
        return {"dataset": name, "n_rows": len(raws), "n_rejected": len(rejected), "seed": seed,
                "model_version": self.model.artefact["model_version"], "results": results}

    def datasets(self) -> list[dict]:
        out = []
        for name, d in DATASETS.items():
            out.append({"name": name, "rows": len(load_file(self.content_dir, name)),
                        "labelled": d["labelled"], "period": d["period"],
                        "description": d["description"]})
        m = self.model
        out.append({"name": "train", "rows": len(m.train_rows), "labelled": True,
                    "period": DATASETS["defects"]["period"],
                    "description": "Virtual: the training split of defects (current model)."})
        out.append({"name": "test", "rows": len(m.test_rows), "labelled": True,
                    "period": DATASETS["defects"]["period"],
                    "description": "Virtual: the test split of defects (current model)."})
        return out
