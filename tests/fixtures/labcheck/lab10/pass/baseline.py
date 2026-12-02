import httpx

from agent_rules import CASES
from lab_client import cleanup, new_learner, run_agent

REPEATS = 5
with httpx.Client(base_url="http://127.0.0.1:8000", timeout=60) as api:
    print(f"{'case':<9} {'steps':>6} {'min tok':>8} {'max tok':>8} {'max ms':>7}")
    for name, case in CASES.items():
        tokens, steps, millis = [], set(), []
        for _ in range(REPEATS):
            headers = new_learner(api)
            try:
                run = run_agent(api, headers, case["goal"])
            finally:
                cleanup(api, headers)
            tokens.append(run["meta"]["total_tokens"])
            steps.add(len(run["steps"]))
            millis.append(run["meta"]["latency_ms"])
        print(f"{name:<9} {str(sorted(steps)):>6} {min(tokens):>8} {max(tokens):>8} {max(millis):>7}")
