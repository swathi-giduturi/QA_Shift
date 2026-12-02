"""Classic ML service (Q5): the defect triage model, its data checks and its lab bugs.

Clean tests state the contract (docs/API.md, "Classic ML service"). Each lab-bug test shows the
symptom a learner can find from the outside, and checks the clean app does not show it.
"""

import pytest

from qa_shift import ml, mystery
from qa_shift.config import KNOWN_LAB_BUGS

pytestmark = pytest.mark.api

ML_BUGS = list(ml.ML_BUGS)

GOOD = {"title": "Payment fails with error 500 at checkout", "component": "checkout",
        "language": "en", "reporter_type": "customer", "crash": True, "steps_count": 3,
        "affected_users": 1200}
COSMETIC = {"title": "Typo in checkout button label", "component": "checkout", "language": "en",
            "reporter_type": "internal_qa", "crash": False, "steps_count": 2,
            "affected_users": 3}


def post(client, path, body=None, status=200):
    resp = client.post(path, json=body)
    assert resp.status_code == status, resp.text
    return resp.json()


def get(client, path, status=200, **params):
    resp = client.get(path, params=params)
    assert resp.status_code == status, resp.text
    return resp.json()


def slice_of(report, name):
    return next(s for s in report["slices"] if s["slice"] == name)


def feature_of(report, name):
    return next(f for f in report["features"] if f["feature"] == name)


# Registration ---------------------------------------------------------------------------------
def test_ml_bugs_registered_and_eligible_for_mystery_mode():
    assert set(ML_BUGS) <= KNOWN_LAB_BUGS.keys()
    assert set(ML_BUGS) <= mystery.FEATURES.keys()
    assert not set(ML_BUGS) & mystery.EXCLUDED
    picked = set().union(*(mystery.pick(seed) for seed in range(400)))
    assert set(ML_BUGS) <= picked  # every ML bug can be selected by some seed


def test_ml_bugs_off_by_default(client):
    assert get(client, "/api/health")["lab_bugs"] == []
    info = get(client, "/api/ml/model")
    assert "sla_hours" not in [w["feature"] for w in info["top_weights"]]


# Model, training, artefact -----------------------------------------------------------------------
def test_model_info_and_pipeline(client):
    info = get(client, "/api/ml/model")
    assert info["threshold"] == 0.4 and info["positive_class"] == "high" and info["seed"] == 42
    assert info["model_version"] == f"triage-lr-{info['sha256'][:8]}"
    td = info["training_data"]
    assert td["n_rows"] == 600 and td["n_train"] + td["n_test"] == td["n_rows"]
    assert [s["step"] for s in info["pipeline"]] == ["load", "validate", "split", "featurize",
                                                     "fit", "evaluate", "package"]
    assert info["test_metrics"]["accuracy"] >= 0.75
    assert "sla_hours" not in info["inputs"]


def test_training_is_deterministic_for_a_seed(client):
    first = post(client, "/api/ml/train", {"seed": 42})
    again = post(client, "/api/ml/train", {"seed": 42})
    assert first["sha256"] == again["sha256"] == get(client, "/api/ml/model")["sha256"]
    other = post(client, "/api/ml/train", {"seed": 7})
    assert other["sha256"] != first["sha256"] and other["seed"] == 7
    assert post(client, "/api/ml/train", {"seed": -1}, status=422)


def test_split_is_disjoint_and_complete(client):
    split = get(client, "/api/ml/split")
    train, test = set(split["train_ids"]), set(split["test_ids"])
    assert not train & test
    assert len(train | test) == 600 and split["n_test"] == len(test)


def test_artefact_carries_weights_and_reference_profile(client):
    art = get(client, "/api/ml/model/artefact")
    assert art["format"] == "qa-shift-ml/1" and art["sha256"] == ml.artefact_sha256(art)
    assert "sla_hours" not in art["weights"]
    assert set(art["reference_profile"]["features"]) == set(ml.DRIFT_FEATURES)


# Prediction ------------------------------------------------------------------------------------
def test_predict_contract(client):
    p = post(client, "/api/ml/predict", GOOD)
    assert p["label"] == "high" and p["probability_high"] >= p["threshold"] == 0.4
    low = post(client, "/api/ml/predict", COSMETIC)
    assert low["label"] == "low" and low["probability_high"] < 0.4
    missing = post(client, "/api/ml/predict", {**COSMETIC, "affected_users": None})
    info = get(client, "/api/ml/model/artefact")
    assert missing["imputed"] == {"affected_users": info["numeric"]["affected_users"]["median"]}
    extra = post(client, "/api/ml/predict", {**GOOD, "priority": "P1"})
    assert extra["ignored_fields"] == ["priority"]


@pytest.mark.parametrize("change", [
    {"crash": "false"}, {"crash": "yes"}, {"affected_users": "1,200"}, {"affected_users": -5},
    {"steps_count": 3.5}, {"component": "payments"}, {"language": "EN"}, {"title": "  "},
    {"title": None}, {"reporter_type": None},
])
def test_predict_rejects_invalid_input(client, change):
    row = {**GOOD, **change}
    resp = client.post("/api/ml/predict", json=row)
    assert resp.status_code == 422, resp.text


def test_predict_body_must_be_an_object(client):
    assert client.post("/api/ml/predict", json=[GOOD]).status_code == 422


def test_batch_reports_rejected_rows_inline(client):
    out = post(client, "/api/ml/predict/batch", {"rows": [GOOD, {**GOOD, "crash": "no"}, COSMETIC]})
    assert out["n_predicted"] == 2 and out["n_rejected"] == 1
    assert out["rejected"][0]["index"] == 1
    stable = post(client, "/api/ml/predict/batch", {"dataset": "batch_stable"})
    assert stable["n_predicted"] == 200 and 0.25 <= stable["predicted_high_rate"] <= 0.55
    assert post(client, "/api/ml/predict/batch", {"dataset": "batch_stable", "rows": [GOOD]},
                status=422)
    assert post(client, "/api/ml/predict/batch", {"dataset": "nope"}, status=404)
    assert post(client, "/api/ml/predict/batch", {"rows": [GOOD] * 2001}, status=422)


def label_matches_threshold(preds):
    return all((p["label"] == "high") == (p["probability_high"] >= 0.4) for p in preds)


def test_labels_follow_the_reported_threshold(client):
    preds = post(client, "/api/ml/predict/batch", {"dataset": "holdout"})["predictions"]
    assert label_matches_threshold(preds)


# Evaluation and slices ---------------------------------------------------------------------------
def test_evaluate_overall_and_slices(client):
    rep = post(client, "/api/ml/evaluate", {"dataset": "holdout"})
    o = rep["overall"]
    assert rep["n_evaluated"] == 200 and o["accuracy"] >= 0.8 and o["recall"] >= 0.75
    assert sum(o["confusion"].values()) == 200
    slices = {s["slice"] for s in rep["slices"]}
    assert {"language=en", "language=es", "language=de", "affected_users=missing",
            "component=checkout", "crash=true"} <= slices
    langs = [slice_of(rep, f"language={x}")["accuracy"] for x in ("en", "es", "de")]
    assert max(langs) - min(langs) < 0.15
    assert slice_of(rep, "affected_users=missing")["recall"] >= 0.75
    default = post(client, "/api/ml/evaluate")
    assert default["dataset"] == "test"
    only = post(client, "/api/ml/evaluate", {"dataset": "holdout", "slices": ["crash"]})
    assert {s["feature"] for s in only["slices"]} == {"crash"}


def test_evaluate_needs_labels(client):
    unlabelled = {k: v for k, v in GOOD.items()}
    assert post(client, "/api/ml/evaluate", {"rows": [unlabelled]}, status=422)
    out = post(client, "/api/ml/evaluate", {"rows": [{**GOOD, "severity": "high"},
                                                     {**COSMETIC, "severity": "low"}]})
    assert out["overall"]["accuracy"] == 1.0


# Data validation ----------------------------------------------------------------------------------
def test_validation_report_on_dirty_batch(client):
    rep = post(client, "/api/ml/validate", {"dataset": "batch_dirty"})
    assert rep["n_rows"] == 40 and rep["invalid_rows"] == 16 and rep["passed"] is False
    cols = rep["columns"]
    assert cols["crash"]["type"] == 2 and cols["affected_users"]["type"] == 2
    assert cols["affected_users"]["range"] == 2 and cols["steps_count"]["type"] == 1
    assert cols["component"]["unknown"] == 1 and cols["language"]["unknown"] == 2
    assert cols["severity"]["unknown"] == 1 and cols["severity"]["missing"] == 1
    assert rep["duplicates"]["ids"] and rep["duplicates"]["exact_rows"]


def test_validation_flags_leakage_risk_in_training_data(client):
    rep = post(client, "/api/ml/validate", {"dataset": "defects"})
    assert rep["passed"] is True and rep["invalid_rows"] == 0
    assert rep["warnings"] == ["target_leakage_risk"]
    assert rep["leakage"][0]["field"] == "sla_hours"
    stable = post(client, "/api/ml/validate", {"dataset": "batch_stable"})
    assert stable["passed"] is True and stable["warnings"] == []


def test_validation_of_posted_rows(client):
    rep = post(client, "/api/ml/validate", {"rows": [GOOD, {**GOOD, "crash": "false"}, "x"]})
    assert rep["valid_rows"] == 1 and rep["invalid_rows"] == 2 and rep["require_label"] is False
    assert post(client, "/api/ml/validate", {"dataset": "annotations"}, status=422)


# Drift ------------------------------------------------------------------------------------------
def test_drift_stable_and_shifted_batches(client):
    stable = post(client, "/api/ml/drift", {"dataset": "batch_stable"})
    assert stable["drift_detected"] is False
    assert all(f["psi"] < 0.1 for f in stable["features"])
    shifted = post(client, "/api/ml/drift", {"dataset": "batch_drift"})
    lang = feature_of(shifted, "language")
    assert shifted["drift_detected"] is True and lang["status"] == "major"
    assert ml.psi(lang["reference"], lang["current"]) == pytest.approx(lang["psi"], abs=1e-3)


# Labelling quality and robustness ---------------------------------------------------------------
def test_labels_audit(client):
    audit = get(client, "/api/ml/labels/audit")
    a = audit["annotations"]
    assert a["n"] == 90 and 0.6 <= a["cohen_kappa"] <= 0.85
    assert a["by_language"]["de"]["cohen_kappa"] < a["by_language"]["en"]["cohen_kappa"] - 0.2
    assert len(a["disagreements"]) == round(90 * (1 - a["percent_agreement"]))
    assert audit["suspect_labels"]["n_suspect"] >= 5


def test_robustness_report(client):
    rep = post(client, "/api/ml/robustness", {"dataset": "holdout"})
    rates = {r["perturbation"]: r["flip_rate"] for r in rep["results"]}
    assert rates["upper"] == 0 and rates["whitespace"] == 0
    assert rates["keyword_injection"] > 0.1


def test_datasets_listing_and_paging(client):
    names = {d["name"]: d["rows"] for d in get(client, "/api/ml/datasets")["datasets"]}
    assert names["defects"] == 600 and names["holdout"] == 200 and names["batch_dirty"] == 40
    assert names["train"] + names["test"] == 600
    page = get(client, "/api/ml/datasets/holdout", offset=10, limit=5)
    assert page["total"] == 200 and len(page["rows"]) == 5 and page["rows"][0]["id"] == "H-0011"
    get(client, "/api/ml/datasets/nope", status=404)
    get(client, "/api/ml/datasets/holdout", status=422, limit=0)


def test_ml_page_and_nav(client):
    html = client.get("/ml").text
    for tid in ("ml-model-info", "ml-predict-form", "ml-report-form", "ml-report-results",
                "ml-dataset", "ml-train"):
        assert f'data-testid="{tid}"' in html
    assert 'data-testid="nav-ml"' in client.get("/").text


# Lab bugs: each one has a symptom a learner can find ---------------------------------------------
def test_bug_label_leakage(make_client, client):
    c = make_client(("ml_label_leakage",))
    info = get(c, "/api/ml/model")
    assert info["top_weights"][0]["feature"] == "sla_hours"
    assert info["test_metrics"]["accuracy"] >= 0.97  # too good to be true
    # Live reports carry no sla_hours: almost everything is predicted high.
    assert post(c, "/api/ml/predict/batch", {"dataset": "batch_stable"})["predicted_high_rate"] >= 0.9
    assert post(c, "/api/ml/predict", COSMETIC)["label"] == "high"
    assert post(client, "/api/ml/predict", COSMETIC)["label"] == "low"


def test_bug_train_test_overlap(make_client, client):
    c = make_client(("ml_train_test_overlap",))
    split = get(c, "/api/ml/split")
    assert set(split["train_ids"]) & set(split["test_ids"])
    td = get(c, "/api/ml/model")["training_data"]
    assert td["n_train"] + td["n_test"] > td["n_rows"]
    # The model has seen its test rows, so its test metrics jump (0.80 clean, 0.90 here).
    test_acc = get(c, "/api/ml/model")["test_metrics"]["accuracy"]
    clean_test = get(client, "/api/ml/model")["test_metrics"]["accuracy"]
    assert test_acc - clean_test >= 0.05


def test_bug_silent_coercion(make_client):
    c = make_client(("ml_silent_coercion",))
    as_string = post(c, "/api/ml/predict", {**COSMETIC, "crash": "false"})
    as_true = post(c, "/api/ml/predict", {**COSMETIC, "crash": True})
    assert as_string["probability_high"] == as_true["probability_high"]  # "false" became True
    post(c, "/api/ml/predict", {**GOOD, "affected_users": "1,200", "component": "payments"})
    rep = post(c, "/api/ml/validate", {"dataset": "batch_dirty"})
    assert rep["invalid_rows"] == 2  # only the two label problems; clean finds 16
    assert all(col["type"] == 0 for col in rep["columns"].values())


def test_bug_missing_default(make_client, client):
    c = make_client(("ml_missing_default",))
    p = post(c, "/api/ml/predict", {**GOOD, "affected_users": None})
    assert p["imputed"] == {"affected_users": 0}
    bad = slice_of(post(c, "/api/ml/evaluate", {"dataset": "holdout"}), "affected_users=missing")
    good = slice_of(post(client, "/api/ml/evaluate", {"dataset": "holdout"}),
                    "affected_users=missing")
    assert bad["recall"] < 0.4 and good["recall"] >= 0.75
    # The training pipeline still imputes the median, so the test metrics in model info hide it.
    assert get(c, "/api/ml/model")["test_metrics"] == get(client, "/api/ml/model")["test_metrics"]


def test_bug_slice_gap(make_client):
    c = make_client(("ml_slice_gap",))
    td = get(c, "/api/ml/model")["training_data"]
    assert td["n_train"] + td["n_test"] < td["n_rows"]  # rows went missing between steps
    rep = post(c, "/api/ml/evaluate", {"dataset": "holdout"})
    en = slice_of(rep, "language=en")["accuracy"]
    assert en - slice_of(rep, "language=de")["accuracy"] >= 0.2
    assert en - slice_of(rep, "language=es")["accuracy"] >= 0.2
    assert rep["overall"]["accuracy"] >= 0.75  # the overall number still looks acceptable


def test_bug_threshold_flip(make_client):
    c = make_client(("ml_threshold_flip",))
    preds = post(c, "/api/ml/predict/batch", {"dataset": "holdout"})["predictions"]
    wrong = [p for p in preds if 0.4 <= p["probability_high"] < 0.6 and p["label"] == "low"]
    assert wrong and not label_matches_threshold(preds)
    assert get(c, "/api/ml/model")["threshold"] == 0.4  # still reported as 0.4


def test_bug_unseeded_training(make_client):
    c = make_client(("ml_unseeded_training",))
    a = post(c, "/api/ml/train", {"seed": 42})
    b = post(c, "/api/ml/train", {"seed": 42})
    assert a["seed"] == b["seed"] == 42 and a["sha256"] != b["sha256"]


def test_bug_drift_skips_feature(make_client):
    c = make_client(("ml_drift_skips_feature",))
    rep = post(c, "/api/ml/drift", {"dataset": "batch_drift"})
    lang = feature_of(rep, "language")
    assert lang["psi"] == 0 and lang["status"] == "stable"
    assert lang["reference"] != lang["current"]  # the shown distributions clearly differ
    assert ml.psi(lang["reference"], lang["current"]) >= 0.25
    assert rep["drift_detected"] is False


@pytest.mark.parametrize("flag", ML_BUGS)
def test_each_ml_bug_changes_some_observable(make_client, client, flag):
    """Mutation-style check: every flag changes at least one ML response."""
    c = make_client((flag,))
    probes = [
        lambda x: get(x, "/api/ml/model")["sha256"],
        lambda x: x.post("/api/ml/predict", json={**COSMETIC, "crash": "false"}).status_code,
        lambda x: post(x, "/api/ml/predict/batch", {"dataset": "holdout"})["predictions"],
        lambda x: feature_of(post(x, "/api/ml/drift", {"dataset": "batch_drift"}), "language")["psi"],
    ]
    if flag == "ml_unseeded_training":
        assert post(c, "/api/ml/train", {"seed": 42})["sha256"] != \
            post(c, "/api/ml/train", {"seed": 42})["sha256"]
        return
    assert any(probe(c) != probe(client) for probe in probes)
