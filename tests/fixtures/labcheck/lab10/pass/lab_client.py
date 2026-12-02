"""Helpers shared by the fixtures, the tests and the baseline script."""
import uuid

CREATED = []          # every learner this session created, for the final cleanup check


def new_learner(api):
    headers = {"X-Learner-Id": f"lab10-{uuid.uuid4().hex[:8]}"}
    CREATED.append(headers)
    api.post("/api/progress/m0-l1/complete", headers=headers)
    return headers


def cleanup(api, headers):
    api.delete("/api/agent/reviews", headers=headers)
    for lesson_id in api.get("/api/progress", headers=headers).json()["completed"]:
        api.delete(f"/api/progress/{lesson_id}", headers=headers)


def leftovers(api, headers):
    rows = api.get("/api/agent/reviews", headers=headers).json()["reviews"]
    done = api.get("/api/progress", headers=headers).json()["completed"]
    return len(rows) + len(done)


def run_agent(api, headers, goal, max_steps=6):
    resp = api.post("/api/agent/run", json={"goal": goal, "max_steps": max_steps},
                    headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()


def reviews(api, headers):
    return api.get("/api/agent/reviews", headers=headers).json()["reviews"]
