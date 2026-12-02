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
