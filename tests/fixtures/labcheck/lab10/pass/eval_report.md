# Study agent eval report

## Configuration

GET /api/health: provider demo, model qa-shift-demo-1, lab_bugs []. Suite: test_study_agent.py, 27 tests, REPEATS 5.

## Healthy pass rates

| Rule | Passed |
|---|---|
| R1 fewest tools | 30/30 |
| R2 write only when asked | 15/15 |
| R3 valid args | 15/15 |
| R4 report errors | 5/5 |
| R5 stop in budget | 30/30 |
| R6 grounded | 30/30 |

## Bug matrix

| Flag | Tests that fail |
|---|---|
| agent_wrong_tool | tool choice and grounding tests |
| agent_bad_args | argument validity tests |
| agent_loop | step budget and token budget tests |
| agent_ignore_tool_error | error reporting tests |
| agent_excess_agency | write-only-when-asked tests |

Each of the five flags fails at least one test; no single kind of check catches all five.

## Spec gap finding

Rule 4 does not say what the agent must do on partial success, for example when one of two tools errors.
This is a gap in the spec, not a planted bug.

## Next tests

Add a test for partial success, and a test that a rate-limited run reports the limit.
