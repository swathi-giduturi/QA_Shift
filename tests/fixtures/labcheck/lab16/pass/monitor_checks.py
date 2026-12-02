# file: monitor_checks.py
"""Self-checks for QA Shift's monitoring. Each check returns (name, passed, detail)."""
import math
import operator
import uuid

import httpx

BASE = "http://127.0.0.1:8000"
DASH = {"window_minutes": 60, "bucket_minutes": 60}
OPS = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le}


def totals(client):
    return client.get("/api/monitor/dashboard", params=DASH).json()["totals"]


def psi(current, baseline, smoothing=0.5):
    topics = sorted(set(current) | set(baseline))
    def shares(c):
        total = sum(c.get(t, 0) for t in topics) + smoothing * len(topics)
        return {t: (c.get(t, 0) + smoothing) / total for t in topics}
    cur, base = shares(current), shares(baseline)
    return sum((cur[t] - base[t]) * math.log(cur[t] / base[t]) for t in topics)


def set_baseline(client):
    client.delete("/api/monitor/data")
    client.post("/api/monitor/simulate", json={"n": 100, "profile": "normal", "seed": 1})
    stored = client.post("/api/monitor/baseline", json={"window_minutes": 60}).json()
    client.delete("/api/monitor/data")
    return stored


def drift_phase(client, baseline):
    """Drift traffic: ratings with comments, online evals, a planted topic shift."""
    results = []
    client.delete("/api/cache")                # cache hits would change what the profile produces
    before = totals(client)
    sim = client.post("/api/monitor/simulate", json={"n": 100, "profile": "drift", "seed": 7}).json()
    after = totals(client)
    given = sim["ratings"]["up"] + sim["ratings"]["down"]
    got = after["ratings"] - before["ratings"]
    results.append(("ratings reconcile with simulator", got == given,
                    f"simulator gave {given} ({sim['ratings']}), dashboard +{got}"))

    ev = client.post("/api/monitor/evaluate",
                     json={"sample_rate": 0.5, "window_minutes": 60, "seed": 7}).json()
    results.append(("eval candidates = answered", ev["candidates"] == after["answered"],
                     f"candidates {ev['candidates']}, answered {after['answered']}"))
    rows = [client.get(f"/api/requests/{r['request_id']}").json()["request"] for r in ev["results"]]
    long_fresh = sum((r["answer_words"] or 0) >= 60 and not r["cached"] for r in rows)
    results.append(("eval sample has long uncached answers", long_fresh > 0,
                    f"{long_fresh} of {len(rows)} sampled; pass rate {ev['pass_rate']}"))

    dash = client.get("/api/monitor/dashboard", params=DASH).json()
    mine = psi(dash["totals"]["topics"], baseline["topic_counts"])
    app = dash["drift"]["score"]
    results.append(("drift matches independent PSI", app is not None and abs(app - mine) < 0.01,
                    f"app {app}, independent {mine:.4f}"))
    return results


def mixed_phase(client):
    """Mixed traffic: injected failures, slow calls, attacks."""
    results = []
    client.delete("/api/monitor/data")
    client.delete("/api/cache")
    before = totals(client)
    sim = client.post("/api/monitor/simulate", json={"n": 100, "profile": "mixed", "seed": 7}).json()
    after = totals(client)
    sent, failed = sum(sim["requests"].values()), sum(sim["errors"].values())
    d_req, d_err = after["requests"] - before["requests"], after["errors"] - before["errors"]
    results.append(("requests and errors reconcile", (d_req, d_err) == (sent, failed),
                    f"sent {sent} with {failed} failed; dashboard +{d_req} requests, +{d_err} errors"))

    rules = client.get("/api/monitor/alerts").json()["rules"]
    wrong = []
    for r in rules:
        if r["value"] is None or r["samples"] < r["min_samples"]:
            expected = "insufficient_data"
        else:
            expected = "firing" if OPS[r["comparison"]](r["value"], r["threshold"]) else "ok"
        if r["status"] != expected:
            wrong.append(f"{r['name']} {r['value']} {r['comparison']} {r['threshold']} -> {r['status']}")
    results.append(("alert status agrees with value", not wrong, "; ".join(wrong) or "all rules consistent"))
    page = next(r for r in rules if r["name"] == "error_rate_high")
    results.append(("known faults fire the page", page["status"] == "firing",
                    f"error_rate_high {page['status']} at {page['value']} on {page['samples']} requests"))
    return results


def rating_round_trip(client):
    who = {"X-Learner-Id": f"lab16-{uuid.uuid4().hex[:8]}"}
    ask = client.post("/api/tutor/ask", headers=who,
                      json={"lesson_id": "m3-l3", "question": "What does top_p do?"}).json()
    rid = ask["meta"]["request_id"]
    ack = client.post("/api/rating", headers=who,
                      json={"request_id": rid, "rating": "down", "comment": "Lab 16 check"}).json()
    stored = [g for g in client.get(f"/api/requests/{rid}").json()["ratings"]
              if g["learner_id"] == who["X-Learner-Id"] and g["comment"] == "Lab 16 check"]
    return [("rating round trip", ack.get("stored") is True and len(stored) == 1,
             f"ack stored={ack.get('stored')}, read back {len(stored)}")]


def run_all(client):
    baseline = set_baseline(client)
    results = drift_phase(client, baseline) + mixed_phase(client) + rating_round_trip(client)
    client.delete("/api/monitor/data")
    return results


if __name__ == "__main__":
    lab_bugs = httpx.get(f"{BASE}/api/health").json()["lab_bugs"]
    print("lab_bugs:", lab_bugs)
    with httpx.Client(base_url=BASE, timeout=120) as client:
        for name, passed, detail in run_all(client):
            print(f"{'PASS' if passed else 'FAIL'}  {name:40} {detail}")
