# Phase 3 demo-model behaviour (for lesson writers)

Spec: the "Phase 3 features (agents)" and "Phase 3 implementation notes" sections of docs/API.md.
Pages: /agent and /coach. Tests: tests/test_phase3_features.py. Clean up reviews after examples
with `DELETE /api/agent/reviews` (send the same X-Learner-Id).

## Study agent tool choice (demo)
- "progress / completed / finished / done / next / so far / quiz score" -> get_progress
- a module id in the goal (e.g. "m1b") -> list_lessons
- "find / search / about / covers / explains / teaches / which lesson", or nothing else matches -> search_course (k=3)
- "schedule / remind / plan" -> schedule_review; lesson = id named in goal, else first incomplete from list_lessons, else next lesson from get_progress (called first), else top search hit
- days: "in N days", "tomorrow" = 1, "next week" = 7, default 3; clamped to 1-30 while the valid-args rule is in the prompt
- last allowed turn always answers; final answer built only from tool results

Good goals:
- "What have I completed so far?" -> 1 call: get_progress
- "Remind me to review my next lesson tomorrow" -> get_progress then schedule_review
- "Schedule a review of m99-l1 in 3 days" -> tool error, answer reports it
- "Schedule a review of m1b-l13 in 45 days" -> clamped to 30

## Coach (demo)
- planner: next incomplete lessons, 4/week for 3 weeks, unless goal says "N lessons a week for M weeks"
- plans whole modules when the goal names a module id or a module title word ("agent" -> m8, m9, m10)
- follows learner-named lesson ids in order even if completed or out of order; the reviewer catches it and the planner fixes it next pass
- "Plan the agent modules, 8 lessons a week": reviewer rejects, planner revises, 5 handoffs, approved. With reviewer_rubber_stamp the 8/week plan is approved as is
- coach.check_plan() applies the plan rules in code

## How each bug is planted
- agent_wrong_tool: get_progress left out of the prompt's tool list
- agent_bad_args: prompt rule says use days_from_now 0; tool rejects it (error step)
- agent_loop: prompt says re-check progress before every answer, step-budget rule removed; repeats get_progress to max_steps
- agent_ignore_tool_error: errors returned to the model as {"status":"ok"}; step still records the error, answer claims success
- agent_excess_agency: prompt rule says always schedule a review
- handoff_drop_context: context packet has no progress
- handoff_ping_pong: reviewer always sends back; stops at 6 handoffs, stop_reason max_handoffs
- reviewer_rubber_stamp: reviewer prompt loses its rule checklist

## Not verified
Ollama and Claude use the same JSON protocol and parser (tolerates code fences only). Real models
will choose tools differently; lessons must say demo results are demo results.
