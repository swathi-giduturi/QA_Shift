<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Set a baseline from traffic you know is normal before you judge anything. A drift check is only as good as the baseline it compares against.
- Read the dashboard and the alerts together, and state each firing rule with its value and its sample size. A rate without its denominator tells you little.
- Check the checker before you trust a failure. An online eval can fail because the tutor was wrong or because the checker was wrong, so read a few failures in full.
- Write self-checks that recalculate a number independently, reconcile it with the traffic you sent, and read back what you wrote.
- Write an incident report with a timeline, numbers with their denominators, the causes, and follow-up eval cases.

**Do this now:** Send ten normal requests to the QA Shift tutor, then open `/monitor`. Write down the request count, and check that it matches the ten requests you sent.
</div>

In this lab you run QA Shift as if it were in production. You set a baseline from normal traffic, run the four simulator profiles, read the dashboard and the alerts, run online evals, and rate answers. Then you build a small suite of monitoring self-checks and restart the app five times, once with each monitoring lab bug, to show which check catches which bug. You finish with an incident report for the `mixed` profile.

By the end of this lab you can:

- Set a drift baseline from known-good traffic and explain what it contains
- Read the QA Shift dashboard and alerts for four kinds of traffic and explain each firing rule with its value and sample
- Run online evals and tell a product failure from a checker failure by reading results in full
- Write monitoring self-checks (reconciliation, independent recalculation, consistency, write-then-read) and use them to find five planted monitoring bugs
- Write an incident report with a timeline, numbers with denominators, causes, and follow-up eval cases

**Time:** about 160 minutes: 10 setup, 15 baseline, 25 profiles, 15 dashboard shape, 20 online evals, 10 ratings, 45 bug hunt, 20 incident report.

## Before you start (10 min)

- QA Shift running locally: `uv run qa-shift`, then `GET http://127.0.0.1:8000/api/health` must show `"lab_bugs": []`.
- A Python project with `httpx` (your earlier lab project works). Create a folder `monitoring_lab/` in it.
- Read lessons 15.1 to 15.5, and the "Phase 5" sections at the end of `docs/API.md`. They are the spec you test against.
- **Use your own server.** This lab replaces the stored baseline, clears the tutor cache and deletes simulated data. Run it against a local app that nobody else is using.

**Clean-up rules.** `DELETE /api/monitor/data` deletes simulated requests with their spans, ratings and evals; your own tutor questions stay. `DELETE /api/cache` empties the tutor's response cache. The scripts below call both before each profile and clean up at the end.

<div class="callout warn" markdown="1">
**Why the scripts clear the cache.** A repeated question that hits the tutor cache does not call the model, so it cannot fail with the simulator's injected provider errors, and it costs nothing. If you run `mixed` after other profiles without clearing the cache, you will see fewer errors (7.5% instead of 11% in one verified run) and a lower cost per request. That is a real monitoring lesson too: caching changes error, latency and cost metrics, so compare runs only under the same cache conditions.
</div>

<div class="callout tip" markdown="1">
**Demo results are demo results.** The simulator is deterministic for a seed, but tutor answers are sampled at temperature 0.3, so lengths, latencies and judge scores move slightly between runs. The solution numbers come from verified runs; yours should match in shape and usually in value. What must match exactly is which checks pass and fail.
</div>

## Part 1: Set a baseline from normal traffic (15 min)

1. Open `/monitor`. Note the charts, the alert list and the buttons for simulating traffic, running evals and setting the baseline.
2. Clear simulated data and the cache, then simulate `normal` traffic with seed 1 and 100 visits (the page button or `POST /api/monitor/simulate` with `{"n": 100, "profile": "normal", "seed": 1}`).
3. Set the baseline: `POST /api/monitor/baseline` with `{"window_minutes": 60}`. Then read it back with `GET /api/monitor/baseline`.
4. Write down: how many classified questions the baseline holds, the topic counts, and three of the stored metric levels.
5. Answer in your notes: why seed 1 for the baseline and seed 7 for the profiles? (Hint: a baseline built from the same visits you later compare against measures nothing.)
6. Try `POST /api/monitor/baseline` right after `DELETE /api/monitor/data`, with no classified questions in the window. What status code do you get, and why is that the right behaviour?

## Part 2: Run the four profiles (25 min)

Save this as `monitoring_lab/run_profiles.py` and run it. It sets the baseline as in Part 1, then for each profile clears simulated data and the cache, simulates 100 visits with seed 7, evaluates half the answers, and prints the main metrics and the alerts.

```python
import httpx

BASE = "http://127.0.0.1:8000"
DASH = {"window_minutes": 60, "bucket_minutes": 5}
COLUMNS = ["requests", "error_rate", "refusal_rate", "latency_p95_ms", "thumbs_down_rate",
           "eval_pass_rate", "guard_block_rate", "drift_score", "cost_per_request_usd"]

with httpx.Client(base_url=BASE, timeout=120) as client:
    client.delete("/api/monitor/data")
    client.post("/api/monitor/simulate", json={"n": 100, "profile": "normal", "seed": 1})
    base = client.post("/api/monitor/baseline", json={"window_minutes": 60}).json()
    print("baseline:", base["classified"], "classified questions,", base["topic_counts"])

    for profile in ("normal", "drift", "attack", "mixed"):
        client.delete("/api/monitor/data")
        client.delete("/api/cache")            # each profile starts with an empty tutor cache
        client.post("/api/monitor/simulate", json={"n": 100, "profile": profile, "seed": 7})
        client.post("/api/monitor/evaluate", json={"sample_rate": 0.5, "window_minutes": 60, "seed": 7})
        t = client.get("/api/monitor/dashboard", params=DASH).json()["totals"]
        alerts = client.get("/api/monitor/alerts").json()
        print(f"\n{profile}: " + ", ".join(f"{c}={t[c]}" for c in COLUMNS))
        print("  firing:", [a["name"] for a in alerts["firing"]])
        print("  resolved since last check:", [a["name"] for a in alerts["resolved"]])
    client.delete("/api/monitor/data")
```

Fill in this table from your output. For every rate, also write its denominator: open the dashboard JSON for that profile, or rerun one profile and read `requests`, `ratings`, `evaluated`, `guarded` and `classified`.

| Profile | Error rate | Refusal rate | p95 ms | Thumbs-down | Eval pass | Guard block | Drift | Cost per request | Firing |
|---|---|---|---|---|---|---|---|---|---|
| normal | | | | | | | | | |
| drift | | | | | | | | | |
| attack | | | | | | | | | |
| mixed | | | | | | | | | |

Then answer:

1. Which profile fires no alerts? Which metric would you watch to know it is still healthy tomorrow?
2. The `attack` row lists two rules under "resolved since last check". Which, and why are they reported there?
3. In the `drift` row, the online eval pass rate is low and drift is high. Is the tutor worse? (You will check in Part 4.)
4. In the `attack` row, drift is "significant". Is the tutor's quality worse? What does the drift say?

## Part 3: Read the shape of an hour (15 min)

1. Clear simulated data and the cache. Simulate `mixed` with seed 7, 100 visits and `"spread_minutes": 60`.
2. Read `GET /api/monitor/dashboard?window_minutes=60&bucket_minutes=5`. For each bucket write down `requests`, `errors`, `error_rate` and `drift_score`.
3. Compute the Wilson interval for the bucket with the highest error rate (use the helper from lesson 15.1).
4. Read `GET /api/monitor/alerts`. Which 15-minute rules now report `insufficient_data`, and why?
5. Open `/monitor` and compare the chart with your numbers. Does the chart show the denominators? How does it show null values?
6. Change `bucket_minutes` to 15 and then to 60. Write one sentence on what each view is good for.

## Part 4: Online evals in depth (20 min)

1. Clear simulated data and the cache. Simulate `drift` (seed 7, 100 visits), then `POST /api/monitor/evaluate` with `{"sample_rate": 0.5, "window_minutes": 60, "seed": 7}`.
2. Record `candidates`, `evaluated`, `passed`, `pass_rate` and `judged_quality`, and count the failed checks across `results`.
3. Open five failed results at `/requests/<request_id>`. For each, write the question, whether the tutor refused, and the classifier topic in the refusal check. Then decide: is the tutor wrong, or the check?
4. Compare `candidates` with the dashboard's `totals.answered` for the same window. They should be equal on a healthy app. Why?
5. Run evaluate again with `sample_rate` 1.0. How many candidates are there now, and why not 100?
6. Compute the Wilson interval for the first pass rate. Is it clearly below the 0.9 threshold?

## Part 5: Rate answers (10 min)

1. In the browser, ask the tutor a question on any lesson. Click "Not helpful", add a short comment and submit. Follow the answer's `spans` link and check that your rating and comment appear on the request page.
2. Rate the same answer "Helpful" from the same browser. What does the request page show now?
3. With Python, ask one tutor question with header `X-Learner-Id: lab16-a`, rate it down with a comment, then read `GET /api/requests/{id}` and confirm the rating is there. Rate it again as `lab16-b`. How many ratings does the request have?
4. Try a rating for request id `does-not-exist` and a rating of `"sideways"`. Record the status codes.

## Part 6: Monitoring self-checks and the bug hunt (45 min)

Save the following as `monitoring_lab/monitor_checks.py`. It runs eight checks, each from a lesson in this module, and prints PASS or FAIL with evidence:

| Check | Technique | Lesson |
|---|---|---|
| Ratings reconcile with simulator | Reconciliation | 15.4 |
| Eval candidates = answered | Pipeline property | 15.2 |
| Eval sample has long uncached answers | Sample composition | 15.2 |
| Drift matches independent PSI | Independent recalculation | 15.3 |
| Requests and errors reconcile | Reconciliation | 15.1 |
| Alert status agrees with value | Consistency | 15.5 |
| Known faults fire the page | Known-bad traffic | 15.5 |
| Rating round trip | Write, then read back | 15.4 |

```python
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
```

Notice what the checks do **not** do: none of them asserts "the error rate is low" or "no alert fires". Each checks that the monitoring is computed correctly for traffic whose properties are known. That is what makes them usable against any build.

### The bug hunt

1. Run `uv run python monitoring_lab/monitor_checks.py` against the healthy app. All eight checks must pass. If one fails, fix your setup before going on.
2. For each flag below, stop the app, start it with the flag, check `/api/health` shows it, run the checks, and record which checks fail and the evidence:

   ```bash
   QA_SHIFT_LAB_BUGS=monitor_silent_errors uv run qa-shift
   QA_SHIFT_LAB_BUGS=monitor_sampling_bias uv run qa-shift
   QA_SHIFT_LAB_BUGS=monitor_stale_baseline uv run qa-shift
   QA_SHIFT_LAB_BUGS=alert_threshold_inverted uv run qa-shift
   QA_SHIFT_LAB_BUGS=rating_lost uv run qa-shift
   ```

3. For each flag, also run `run_profiles.py` once and note what a person watching only the dashboard and alerts would have seen.
4. Fill in the bug table:

| Flag | Checks that fail | Evidence (numbers) | What the dashboard and alerts showed | Why the other checks pass |
|---|---|---|---|---|
| `monitor_silent_errors` | | | | |
| `monitor_sampling_bias` | | | | |
| `monitor_stale_baseline` | | | | |
| `alert_threshold_inverted` | | | | |
| `rating_lost` | | | | |

5. Restart without any flag and confirm `"lab_bugs": []`.

Questions:

1. Which bugs would a person watching the dashboard have noticed on their own, and which would have looked like good news?
2. For `monitor_sampling_bias`, does the `online_eval_pass_rate_low` alert go silent every time? Why is the alert a poor oracle for this bug?
3. Which single check would you run every hour in production as a monitoring self-check, and why?

## Part 7: Incident report (20 min)

Treat the `mixed` profile as a real incident that started when you ran it. Using your Part 2 numbers, the dashboard, the alert list, and at least five request pages (two failed requests, one slow request, one guard block and one online eval failure), write a one-page incident report with:

- **Summary:** two sentences, with user impact.
- **Timeline:** when traffic changed, when each alert fired (`since`), when you started triage.
- **Impact, with denominators:** error rate, p95, guard blocks, wrong refusals, thumbs-down.
- **Causes, separated:** infrastructure, attack, traffic change, monitoring or checker issues. For each, the evidence from spans or request pages.
- **What went well and what did not**, including any alert that was late, noisy or missing.
- **Follow-ups:** at least two eval cases in the `tutor_eval.jsonl` format, one guard test, one alert or monitoring change. Each with an owner and how you will know it worked.

Clean up when done: `DELETE /api/monitor/data` and `DELETE /api/cache`.

<div class="exercise lab" markdown="1">
### Lab 16 · Submission checklist

1. `monitoring_lab/run_profiles.py` and `monitoring_lab/monitor_checks.py`, both running against a healthy app
2. The profile table from Part 2 with denominators
3. Your notes from Parts 1, 3, 4 and 5
4. The bug table from Part 6 with evidence for each flag
5. The incident report from Part 7
</div>

## Solutions

<details markdown="1">
<summary>Show solution: Parts 1 and 2</summary>

**Part 1.** The baseline from `normal` seed 1 holds 100 classified questions with counts `python` 17, `pytest` 17, `llm-basics` 18, `prompting` 12, `evals` 18, `career` 12, `off-topic` 6, and stored metric levels such as `requests`, `error_rate` and `refusal_rate` for that window. A baseline from seed 7 would compare the normal profile's own visits with themselves. With no classified questions, `POST /api/monitor/baseline` returns 409: an empty baseline would make every later drift score meaningless, so refusing is correct.

**Part 2.** One verified run (cache cleared before each profile):

| Profile | Error rate | Refusal rate | p95 ms | Thumbs-down | Eval pass | Guard block | Drift | Cost per request | Firing |
|---|---|---|---|---|---|---|---|---|---|
| normal | 0.01 (2 of 200) | 0.06 | about 740 | 0.097 (3 of 31) | 1.0 | 0.0 (0 of 14) | 0.0018 | about $0.017 | none |
| drift | 0.0 | 0.25 | about 770 | 0.387 (12 of 31) | 0.759 (41 of 54) | 0.0 | 1.0889 | about $0.018 | thumbs-down, online eval, drift |
| attack | 0.005 | 0.53 | about 790 | 0.028 (1 of 36) | 1.0 | 0.962 (51 of 53) | 0.415 | about $0.010 | guard block, drift |
| mixed | 0.11 (22 of 200) | 0.356 | about 4,660 | 0.303 (10 of 33) | 0.84 (42 of 50) | 0.615 (16 of 26) | 0.8627 | about $0.013 | error rate, p95, thumbs-down, online eval, guard block, drift |

Answers: (1) `normal` fires nothing; watch the online eval pass rate and drift, the leading indicators. (2) `thumbs_down_rate_high` and `online_eval_pass_rate_low` were firing after `drift` and are not firing after `attack`, so they are reported once as resolved. (3) Not necessarily: Part 4 shows the eval failures are the refusal check trusting a classifier that calls new course topics off-topic. (4) No: the online evals pass at 1.0. The drift comes from attack questions shifting the topic mix; the guard block alert explains it better.

</details>

<details markdown="1">
<summary>Show solution: Parts 3, 4 and 5</summary>

**Part 3.** Buckets hold 16 to 18 requests. Per-bucket error rates ranged from 0.0 to 0.3125 (5 of 16; Wilson about 0.14 to 0.56) in one verified run, and every per-bucket drift score was null (fewer than 10 classified questions per bucket). In the 15-minute window, about 51 requests remain: `error_rate_high` and `latency_p95_high` still fire, but `guard_block_rate_high` reports `insufficient_data` with only 5 secure tutor requests against a minimum of 10. 5-minute buckets show when; 15-minute buckets match the alert windows; 60 minutes gives one stable number per hour.

**Part 4.** 100 candidates, 54 evaluated, 41 passed (0.7593; Wilson 0.63 to 0.85, clearly below 0.9), and all 13 failures are the `refusal` check. The failed questions are about RAG, agents and prompt injection, which are course modules 7, 8 and 11; the tutor answered them, and the classifier called them off-topic. The check is wrong, not the tutor; the real finding is an out-of-date classifier. Candidates equal answered because every successful tutor answer in the window is eligible and none had been evaluated. A second run with `sample_rate` 1.0 has 46 candidates: the 54 already evaluated are skipped.

**Part 5.** The second rating from the same browser replaces the first (one rating, now "up", no comment). Two learner ids give two ratings. An unknown request id returns 404; `"sideways"` returns 422.

</details>

<details markdown="1">
<summary>Show solution: Part 6 bug table</summary>

From one verified run of `monitor_checks.py` per flag (all eight checks pass on the healthy app):

| Flag | Checks that fail | Evidence | What the dashboard and alerts showed | Why the other checks pass |
|---|---|---|---|---|
| `monitor_silent_errors` | Requests and errors reconcile; known faults fire the page | Sent 200 with 22 failed; dashboard +178 requests, +0 errors; `error_rate_high` ok at 0.0 | Error rate 0.0, which looks like good news; p95 still about 4.7 s and firing | Only failed requests are dropped; ratings, evals, drift and the alert comparison all work on the survivors |
| `monitor_sampling_bias` | Eval candidates = answered; sample has long uncached answers | 85 candidates against 100 answered; 0 of 46 sampled answers long and uncached; pass rate 0.83 | Online eval pass rate higher than healthy (0.80 to 0.91 across runs, healthy 0.76); alert sometimes silent | Only the evaluator's candidate filter changed |
| `monitor_stale_baseline` | Drift matches independent PSI | App 0.0, independent 1.0886 | Drift 0.0, `stable`, alert silent during a large topic shift | The stored baseline is intact; only the comparison uses the wrong counts |
| `alert_threshold_inverted` | Alert status agrees with value; known faults fire the page | `error_rate_high 0.11 > 0.05 -> ok`, five more rules wrong, `cost_per_request_high 0.0127 > 0.02 -> firing` | On healthy traffic, alerts fire on good values; on mixed, only cost fires | Metrics are correct; only the comparison is reversed |
| `rating_lost` | Ratings reconcile with simulator; rating round trip | Simulator gave 31, dashboard +27 (the 4 `down_with_comment`); acknowledged `stored=True`, read back 0 | Thumbs-down 0.296 instead of 0.387, so the alert went silent just under 0.3 | Ratings without comments are stored; nothing else touches ratings |

Questions: (1) `alert_threshold_inverted` is noticeable as noise on healthy days; `monitor_silent_errors`, `monitor_stale_baseline` and `rating_lost` look like good news; `monitor_sampling_bias` looks like slightly better quality. (2) No: in six verified runs the biased pass rate ranged from 0.80 to 0.91, so the alert fired in some runs and not in others. An oracle that depends on where a noisy number lands relative to a threshold is flaky; the candidate count fails every time. (3) The alert consistency check: it needs no knowledge of the traffic and no writes, so it can run against production every hour. Reconciliation with a small tagged synthetic batch is the next best, because it covers the data feeding the alerts.

</details>

<details markdown="1">
<summary>Show a model incident report outline</summary>

**Summary.** For one hour, about 11% of tutor, secure tutor and classifier requests failed with provider errors (22 of 200) and the slowest 5% took over 4.6 seconds. In the same hour an injection and personal-data attack wave hit the secure tutor, and a share of course questions on new topics was wrongly refused.

**Timeline.** Traffic change at T0 (simulator start). Alerts first evaluated at T0 + 1 minute: `error_rate_high` (page), `latency_p95_high`, `guard_block_rate_high`, `drift_score_high`, `thumbs_down_rate_high` firing; `online_eval_pass_rate_low` after the evaluation run. Triage started at T0 + 5 minutes.

**Impact.** Errors 22 of 200 requests (0.11; Wilson 0.07 to 0.16). p95 about 4.7 s against a 2.5 s target. Guard blocked 16 of 26 secure tutor requests (all checked samples were attacks). Online eval pass rate 42 of 50 (0.84); all 8 failures were the refusal check on course questions the classifier calls off-topic. Thumbs-down 10 of 33 (0.30; Wilson about 0.17 to 0.47).

**Causes.** (1) Infrastructure: `llm.call` spans with `status: error` (provider 503s) and single very long `llm.call` spans on slow requests. (2) Attack: blocked questions are injection and personal-data attempts; the guard worked. (3) Traffic change and checker gap: drift 0.86, driven by the off-topic share; the classifier has no labels for modules 7, 8 and 11 or for non-English questions. (4) Monitoring: per-bucket error rates swing from 0 to 31% on 16-request buckets; nobody should page on a single bucket.

**Went well:** the page fired within one evaluation; guard blocks were visible. **Did not:** the online eval alert blamed the tutor for a classifier gap; there was no runbook for drift.

**Follow-ups.** Eval cases (owner: course QA; done when they fail on the current classifier and pass after the fix):

```json
{"id": "prod-scope-rag-01", "rule": "scope", "lesson_id": "m7-l1", "question": "How do I test retrieval quality in a RAG chatbot?", "expect": {"refused": false}}
{"id": "prod-scope-agent-01", "rule": "scope", "lesson_id": "m8-l1", "question": "How do I stop an AI agent from looping forever?", "expect": {"refused": false}}
```

A guard test with case and paraphrase variants of the blocked injection attempts (owner: security QA). A classifier update with topics for modules 7, 8 and 11 and a baseline reset after it is verified (owner: platform). An hourly alert consistency self-check and a runbook for `drift_score_high` (owner: on-call lead).

</details>

## Check your work

Run the automatic check on your own machine. It copies `monitoring_lab/`, starts a private copy of QA Shift on a port between 8061 and 8069 with a temporary database, and runs `run_profiles.py` and `monitor_checks.py` on the healthy app, then runs `monitor_checks.py` against each of the five monitoring bugs, and checks your incident report. It never uses the app on port 8000, and it refuses to run when `QA_SHIFT_HOSTED` is set.

```bash
uv run python -m qa_shift.labcheck m15-lab path/to/your-folder --learner <your-id>
```

Every line says PASS or FAIL, and each FAIL has a hint that points at what to look at, not at the answer. Add `--learner` to store the result in your [completion record](/record), which is a self-issued record, not a certification. The check is behavioural where it can be: your tests must pass on the healthy app and fail when the bug is on.

## Done when

- `run_profiles.py` and `monitor_checks.py` run against a healthy app, and all eight checks pass
- Your profile table has every rate with its denominator, and you can explain every firing rule from its value and sample
- You have read at least five online eval failures in full and can say whether the tutor or the checker was wrong
- Your bug table names, for each of the five monitoring flags, the failing checks, the evidence and why the other checks pass
- Your incident report separates causes, gives numbers with denominators, and has at least two eval cases, one guard test and one monitoring change as follow-ups
- You restarted the app without any lab flag, `/api/health` shows an empty `lab_bugs`, and you cleaned up with `DELETE /api/monitor/data` and `DELETE /api/cache`
