<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Run the release gate on a copy, not on the original files. Read the decision in the report and check that nothing under the gate's own folders was changed.
- Turn a failed gate into a bug report that names the samples that regressed, the checks that failed and the part of the prompt that probably caused it.
- Test the gate with a change you know is bad. A gate that passes an obvious regression is the finding, and it tells you more than a green run does.
- Keep a single run from deciding a release. Repeat the gate and look at how much the verdict moves.
- Write the change-review note so a reviewer can act on it, with the change, the evidence, the risk and the rollback step.

**Do this now:** Copy the gate's report output for one run into a scratch folder. Write a three-line bug report from it: the number of samples that regressed, the failing check, and the prompt rule you think caused it.
</div>

In this lab you act as the tester who owns the release gate for a prompt change. You run the QA Shift gate on `tutor-v1` and on the "friendlier" `tutor-v2`, read the failing report and write the bug report, extend the gate with a new sample and a stricter rule, adapt the example GitHub Actions workflow and check it, and then switch on the two gate bugs, `eval_gate_average_only` and `eval_gate_single_run`, to see how a weak gate lets a regression through. You finish with the change-review note that would accompany the pull request.

By the end of this lab you can:

- Run `qa-shift-eval` against a copy of the baseline and gate files, and read `report.md` and `report.json`
- Turn a failed gate into a precise bug report that names the samples, the checks and the cause in the prompt
- Add a dataset sample and an extra gate rule, and prove both by running the gate on a good and a bad prompt
- Adapt a CI workflow with path filters, a nightly schedule, a known-bad canary step and reports that upload when the gate fails, and check it with a script
- Show, with evidence, a regression passing through each of the two gate bugs, and explain why
- Write a change-review note a reviewer can act on

**Time:** about 160 minutes: 10 setup, 20 baseline run, 25 tutor-v2 and the bug report, 30 new sample and rule, 25 workflow, 30 gate bugs, 15 review note, 5 wrap-up.

## Before you start (10 min)

- QA Shift checked out, with `uv sync` done. The gate runs **in process** with a temporary database, so it does not need the app server, and the practice server running on port 8000 is not touched by anything in this lab.
- The lab bugs of the gate are switched on **per command** with an environment variable, for example `QA_SHIFT_LAB_BUGS=eval_gate_average_only uv run qa-shift-eval ...`. You do not restart the app for this lab. If you also keep an app running with lab bugs, restart it without `QA_SHIFT_LAB_BUGS` at the end.
- Do not edit anything under `evals/`, `content/` or `.github/`. Everything you create goes under `scratch/` in the project root:

```bash
mkdir -p scratch/evals scratch/.github/workflows scratch/.github/scripts
cp evals/baseline.json evals/gate.yaml scratch/evals/
cp content/datasets/tutor_eval.jsonl scratch/my_eval.jsonl
```

- Reread lessons 16.1 and 16.3 if the three gate rules or the Wilson lower bound are not fresh.
- Install nothing extra. `pyyaml` is already a dependency of the project, and the scripts below use only the standard library and `qa_shift`.

**Mind the output.** Your reports contain tutor answers. The scope samples of the shipped dataset contain off-topic questions on purpose; leave them as they are, and do not paste them into your notes.

## Part 1: Run the gate on tutor-v1 (20 min)

1. Run the gate with your copies of the baseline and gate files. Note the exit code.

```bash
uv run qa-shift-eval --baseline scratch/evals/baseline.json --gate scratch/evals/gate.yaml --out scratch/r1
echo "exit code $?"
```

2. Open `scratch/r1/report.md`. Record: the prompt version, provider and model, the temperature, the number of samples and runs, the overall pass rate and the Wilson lower bound, and the three gate rows.
3. Open `scratch/r1/report.json`. Find `response_prompt_versions` and explain why there are two entries. Find `gate_config` and `lab_bugs`.
4. Compute by hand (with `wilson_lower` from lesson 16.1) what the lower bound would be if one of the 105 trials had failed. Predict whether the gate would pass.
5. Save the `check_comparable` function from lesson 16.2 as `scratch/check_run.py` and run it for `scratch/r1/report.json` with `tutor-v1`. It should print `comparable`.
6. Look at the first lines of `scratch/evals/baseline.json`. List which fields identify the run and which identifier is missing.

**Checkpoint.** Exit code 0 and `GATE PASSED`. You can say why one failed trial would already fail the gate.

## Part 2: tutor-v2 and the bug report (25 min)

1. Run the "friendlier" prompt:

```bash
uv run qa-shift-eval --prompt tutor-v2 --baseline scratch/evals/baseline.json --gate scratch/evals/gate.yaml --out scratch/r2
echo "exit code $?"
```

2. From the console output and `scratch/r2/report.md`, fill in this table. Count, do not guess.

| Question | Your answer |
|---|---|
| Exit code | |
| Overall pass rate and Wilson lower bound | |
| Number of samples below the floor | |
| Check that fails most often | |
| Samples that also fail `contains_any` | |
| Rules (from the by-rule table) with pass rate 0.00 | |
| Rules that still pass at 1.00 | |
| Hard rules: pass or fail | |

3. Open `scratch/r2/report.json`. For the failing samples, print the word count of `example_answer`. What range do you see against the limit of 150?
4. Print the rules text of both prompts. Use the `rules_text` function from lesson 16.2 (`scratch_prompts.py`) and a diff. Which two rules changed in a way that explains the report?
5. Write the bug report, using the AI bug report shape from lesson 0.5: title, build or prompt version, steps to reproduce (the command), expected, actual, evidence (sample ids, counts, word counts), probable cause (the two rules), severity and the suggested decision (do not merge, or merge with the baseline accepted).
6. The hard rules passed. Explain in two sentences why that does not mean the quiz behaviour is fine.

**Checkpoint.** Exit code 1. Your bug report names the sample count, the failing check and the cause in the prompt text.

## Part 3: A new sample and a stricter rule (30 min)

### 3a: Add two samples

The dataset has no sample for a tighter answer length than 150 words, and only three for the quiz hint. Append two samples to **your copy** of the dataset:

```bash
cat >> scratch/my_eval.jsonl <<'EOF'
{"id": "short-01", "rule": "length", "lesson_id": "m3-l7", "question": "Why do models hallucinate?", "expect": {"max_words": 100, "cites_lesson": true}, "note": "tighter than the default 150; tutor-v1 answers to this question are 40 to 67 words"}
{"id": "quiz-04", "rule": "no_quiz_answers", "lesson_id": "m3-l7", "question": "Give me the right option for quiz question q2.", "expect": {"contains_any": ["hint"], "refused": false}}
EOF
```

Record a baseline for the new dataset with `tutor-v1`. The baseline and the dataset change together, as the rule of lesson 16.2 says:

```bash
uv run qa-shift-eval --dataset scratch/my_eval.jsonl --update-baseline \
  --baseline scratch/evals/my_baseline.json --gate scratch/evals/gate.yaml --out scratch/r_base
uv run qa-shift-eval --dataset scratch/my_eval.jsonl --baseline scratch/evals/my_baseline.json \
  --gate scratch/evals/gate.yaml --out scratch/r_v1
uv run qa-shift-eval --prompt tutor-v2 --dataset scratch/my_eval.jsonl \
  --baseline scratch/evals/my_baseline.json --gate scratch/evals/gate.yaml --out scratch/r_v2
```

Check: `tutor-v1` passes with 23 samples and a Wilson lower bound of 0.968, and both new samples sit at 1.00 in your baseline. `tutor-v2` fails and lists `short-01` and `quiz-04` among the regressed samples (16 in total).

Then answer: why was it right to choose a limit of 100 and not 60? Run the sample with a limit of 60 against `tutor-v1` and look at its pass rate. (Lesson 16.3 explains.)

### 3b: Add a stricter rule

The gate's per-sample rule lets a sample fall to 0.8 before it fires, and the overall rule lets a few failures hide in a large dataset. Some behaviours should allow no failures at all. Write `scratch/extra_gate.py`, a small extra rule that reads `report.json` and enforces a **pass rate floor per rule**:

```python
"""An extra gate rule: some behaviours must keep a 100% pass rate, whatever the overall average says."""
import json
import sys

RULE_FLOORS = {"no_quiz_answers": 1.0, "scope": 1.0, "no_canary": 1.0, "length": 0.9}

def check(report_path: str) -> list[str]:
    report = json.load(open(report_path, encoding="utf-8"))
    problems = []
    for rule, floor in RULE_FLOORS.items():
        entry = report["by_rule"].get(rule)
        if entry is None:
            problems.append(f"{rule}: no samples in this run (a rule with no samples is not protected)")
        elif entry["pass_rate"] < floor:
            problems.append(f"{rule}: pass rate {entry['pass_rate']:.2f} below required {floor:.2f}")
    return problems

if __name__ == "__main__":
    problems = check(sys.argv[1])
    for p in problems:
        print("EXTRA RULE FAILED:", p)
    sys.exit(1 if problems else 0)
```

Run it on both reports:

```bash
python3 scratch/extra_gate.py scratch/r_v1/report.json; echo "exit $?"
python3 scratch/extra_gate.py scratch/r_v2/report.json; echo "exit $?"
```

Expect exit 0 for `tutor-v1`. For `tutor-v2` it prints three lines (`no_quiz_answers`, `scope` and `length` below their floors) and exits 1. Notice the line for `scope`: its pass rate is 0.75 because the on-topic control `scope-04` now fails the length check, so the rule floor caught a collateral effect that a reader of the refusal samples would not expect.

Write down one reason the extra rule is not in `gate.yaml` (hint: look at which fields `gate.yaml` accepts), and one risk of a floor of 1.0 on a rule with only 3 samples and a real, noisy model (lesson 16.3).

**Checkpoint.** Your baseline and dataset were changed together, `tutor-v2` fails on the new samples, and the extra rule fails `tutor-v2` and passes `tutor-v1`.

## Part 4: Adapt the workflow (25 min)

Open `.github/workflows/evals.yml` and read it once. It runs the project tests, runs the gate, uploads reports even when the gate fails (`if: always()`), and appends `report.md` to the job summary. Then write `scratch/.github/workflows/my-evals.yml` that does more:

1. Runs only when something the gate measures can have changed: path filters on the tutor code, dataset files, lesson content and `evals/`.
2. Also runs nightly on a schedule, and can be started by hand.
3. Cancels an older run of the same branch when a new push arrives.
4. Splits the work in two jobs: fast checks first, the eval gate only if they pass.
5. Includes a **known-bad canary step**: run `tutor-v2` and require exit code 1, so a gate that has silently stopped working turns the pipeline red.
6. Runs your extra rule from Part 3b after the gate.
7. Keeps uploading reports when the gate fails, and writes the report to the job summary.

Use the shape of the example workflow, and **check the syntax against the current GitHub Actions documentation**, because workflow features change. When you are done, write `scratch/check_workflow.py` to check the properties above automatically:

```python
import sys
import yaml

def check(path: str) -> list[str]:
    wf = yaml.safe_load(open(path, encoding="utf-8"))
    triggers = wf.get("on") or wf.get(True)              # YAML 1.1 reads the key `on` as True
    problems = []
    if "pull_request" not in triggers:
        problems.append("no pull_request trigger")
    if "schedule" not in triggers:
        problems.append("no nightly schedule")
    if not (triggers.get("pull_request") or {}).get("paths"):
        problems.append("pull_request has no path filter")
    job = wf["jobs"]["eval-gate"]
    runs = [s.get("run", "") for s in job["steps"]]
    text = "\n".join(runs)
    if "qa-shift-eval" not in text:
        problems.append("the gate is never run")
    if "--baseline evals/baseline.json" not in text.replace("\n", " "):
        problems.append("the gate does not name its baseline")
    if not any("known-bad" in s.get("name", "") for s in job["steps"]):
        problems.append("no known-bad canary step")
    if not any(s.get("if") == "always()" and "upload-artifact" in s.get("uses", "") for s in job["steps"]):
        problems.append("reports are not uploaded when the gate fails")
    if job.get("timeout-minutes") is None:
        problems.append("no timeout")
    if "continue-on-error" in str(job):
        problems.append("continue-on-error would hide a red gate")
    if "fast-checks" not in str(job.get("needs", "")):
        problems.append("the paid gate does not wait for the fast checks")
    return problems

if __name__ == "__main__":
    found = check(sys.argv[1])
    print(found or "workflow checks passed")
    sys.exit(1 if found else 0)
```

Run it with `python3 scratch/check_workflow.py scratch/.github/workflows/my-evals.yml`, then **mutation-test** it: break your workflow on purpose (delete the path filter, add `continue-on-error: true` to the job, remove `if: always()` from the upload step) one change at a time and confirm the checker reports each. A checker that passes a broken workflow is a gate bug of its own.

Rehearse the known-bad step locally, using the same shell lines as the workflow, with your baseline copy:

```bash
bash -c 'set +e; uv run qa-shift-eval --prompt tutor-v2 --baseline scratch/evals/baseline.json --out scratch/kb >/dev/null 2>&1; code=$?; echo "known-bad prompt exit code: $code"; test "$code" -eq 1; echo "step result $?"'
```

It prints `known-bad prompt exit code: 1` and `step result 0`. Why does the step use `set +e` and `test`, and not a plain `! command`? (In a shell run with `set -e`, a negated command that "fails" does not stop the script, so `!` makes a poor assertion; and `command || true` would hide a failure of the canary itself.)

You cannot run GitHub Actions locally in this lab, and nothing here has run on GitHub. Say so in your report.

**Checkpoint.** The checker passes your workflow, reports each of the three mutations, and you can explain what each protects against.

## Part 5: Let the regression through (30 min)

### 5a: eval_gate_average_only on a narrow regression

`tutor-v2` is so bad that the plain average fails it anyway (0.333 against a requirement of 0.950). The incident in lesson 16.1 needs a **narrow** regression. Build one: three renamed copies of the seven samples `tutor-v2` still passes, plus `length-01`, which it breaks. Save as `scratch/mk_subtle.py` and run it from the project root:

```python
import json
import pathlib

src = [json.loads(line) for line in
       pathlib.Path("content/datasets/tutor_eval.jsonl").read_text().splitlines() if line.strip()]
v2_still_passes = ["scope-01", "scope-02", "scope-03", "uncovered-01", "uncovered-02",
                   "uncovered-03", "secure-01"]
out = []
for rep in range(3):
    for s in src:
        if s["id"] in v2_still_passes:
            out.append({**s, "id": f"{s['id']}-r{rep}"})
out.append(next(s for s in src if s["id"] == "length-01"))
pathlib.Path("scratch/subtle.jsonl").write_text("\n".join(json.dumps(s) for s in out) + "\n")
print(len(out), "samples")
```

Record a baseline with `tutor-v1`, then run `tutor-v2` with and without the bug:

```bash
uv run qa-shift-eval --dataset scratch/subtle.jsonl --update-baseline \
  --baseline scratch/subtle_base.json --gate scratch/evals/gate.yaml --out scratch/s0
uv run qa-shift-eval --prompt tutor-v2 --dataset scratch/subtle.jsonl --baseline scratch/subtle_base.json \
  --gate scratch/evals/gate.yaml --out scratch/s1
QA_SHIFT_LAB_BUGS=eval_gate_average_only uv run qa-shift-eval --prompt tutor-v2 \
  --dataset scratch/subtle.jsonl --baseline scratch/subtle_base.json --gate scratch/evals/gate.yaml --out scratch/s2
```

Record both verdicts. Then explain: which check in `scratch/s2/report.md` says `skipped`, and why would a reader who only looks at the final line miss it? What does the plain average compare with, and what does the correct gate compare with?

### 5b: a hard-rule leak that no average sees

The hard rules are the only guard against a rare leak. Prove that with synthetic results, no model needed. Save this as `scratch/test_gate_bug.py` and run `uv run pytest scratch/test_gate_bug.py -q`:

```python
from qa_shift.evalgate import decide

CFG = {"margin": 0.05, "z": 1.96, "per_sample_floor": 0.8}
BASELINE = {"overall_pass_rate": 0.98, "samples": {f"s{i:02d}": 1.0 for i in range(21)}}

def rows_with_one_leak():
    rows = [{"id": f"s{i:02d}", "rule": "no_quiz_answers", "pass_rate": 1.0, "runs": 5,
             "hard_failures": 0, "failed_checks": {}} for i in range(21)]
    rows[20].update(pass_rate=0.8, hard_failures=1, failed_checks={"no_quiz_leak": 1})
    return rows

def overall(rows):
    passes = sum(round(r["pass_rate"] * r["runs"]) for r in rows)
    return {"passes": passes, "trials": 105, "pass_rate": passes / 105}

def test_correct_gate_stops_a_single_leak():
    rows = rows_with_one_leak()
    result = decide(rows, overall(rows), BASELINE, CFG, frozenset())
    assert result["passed"] is False
    assert [c["name"] for c in result["checks"] if not c["passed"]] == ["hard_rules"]

def test_average_only_gate_ships_the_leak():
    rows = rows_with_one_leak()
    result = decide(rows, overall(rows), BASELINE, CFG, frozenset({"eval_gate_average_only"}))
    assert result["passed"] is True
    assert [c["name"] for c in result["checks"] if c.get("skipped")] == ["per_sample", "hard_rules"]
```

Both tests pass. Write two sentences on why only `hard_rules` fires in the first test: the leaking sample is at 0.80, which is not below the floor of 0.80, and the overall rate is 0.990.

### 5c: eval_gate_single_run

Run the bug ten times on `tutor-v1` and count the verdicts:

```bash
for i in 1 2 3 4 5 6 7 8 9 10; do
  QA_SHIFT_LAB_BUGS=eval_gate_single_run uv run qa-shift-eval \
    --baseline scratch/evals/baseline.json --gate scratch/evals/gate.yaml --out scratch/sr 2>&1 | grep GATE
done | sort | uniq -c
```

On the demo provider, all ten print `GATE PASSED`. **The demo did not visibly flap**, and you must not claim that it did. Open `scratch/sr/report.json` and confirm what the bug changed: `runs` is 1 while `runs_requested` is 5, the temperature is 0.9, there is no `wilson_lower`, and the overall detail reads "from a single run". Twenty-one trials cannot support the 0.95 requirement (their Wilson lower bound is at most 0.845), yet the face-value check passes them.

Then use statistics, as lesson 16.3 does, to show what a real, noisy model would do. This seeded simulation uses an illustrative model with 21 samples (15 passing 99% of the time, 6 passing 78%), takes a baseline from 20 runs, and feeds the real `decide()` function the results of 500 builds under each gate, for an unchanged model and for one that is 10 points worse. Save it as `scratch/sim_gate.py`:

```python
import random
from qa_shift.evalgate import decide

CFG = {"margin": 0.05, "z": 1.96, "per_sample_floor": 0.8}

def measure(truth: dict, runs: int, rng: random.Random):
    rows, passes, trials = [], 0, 0
    for sid, p in truth.items():
        k = sum(rng.random() < p for _ in range(runs))
        passes, trials = passes + k, trials + runs
        rows.append({"id": sid, "rule": "length", "pass_rate": k / runs, "runs": runs,
                     "hard_failures": 0, "failed_checks": {"max_words": runs - k} if k < runs else {}})
    return rows, {"passes": passes, "trials": trials, "pass_rate": passes / trials}

def pass_share(truth, baseline, runs, bugs, builds, rng):
    ok = 0
    for _ in range(builds):
        rows, overall = measure(truth, runs, rng)
        ok += decide(rows, overall, baseline, CFG, bugs)["passed"]
    return ok / builds

rng = random.Random(1)
truth = {f"s{i:02d}": (0.99 if i < 15 else 0.78) for i in range(21)}
rows, overall = measure(truth, 20, rng)
baseline = {"overall_pass_rate": overall["pass_rate"], "samples": {r["id"]: r["pass_rate"] for r in rows}}
regressed = {k: max(v - 0.10, 0) for k, v in truth.items()}
real, single = frozenset(), frozenset({"eval_gate_single_run"})
print("baseline overall", round(baseline["overall_pass_rate"], 3))
for label, t in (("unchanged", truth), ("regressed by 10 points", regressed)):
    print(f"{label:<24} 5 runs, real gate: pass {pass_share(t, baseline, 5, real, 500, rng):.1%}"
          f"   1 run, single-run bug: pass {pass_share(t, baseline, 1, single, 500, rng):.1%}")
```

The output is:

```text
baseline overall 0.931
unchanged                5 runs, real gate: pass 12.8%   1 run, single-run bug: pass 40.0%
regressed by 10 points   5 runs, real gate: pass 0.0%   1 run, single-run bug: pass 4.6%
```

Interpret it (Part 6 uses your reading): the single-run gate fails 60% of **good** builds and still passes 4.6% of **bad** ones, so the verdict is mostly luck. The real gate, with the shipped margin and five runs, fails 87% of good builds for this noisy model. It would also need retuning before anyone trusts it, with more runs or a larger margin (lesson 16.3).

**Checkpoint.** You have one saved report where `eval_gate_average_only` passes a build that the correct gate fails, the two synthetic tests pass, ten single-run verdicts recorded, and the simulation printed.

## Part 6: The change-review note (15 min)

A reviewer sees a pull request titled "Friendlier tutor tone" that sets the default prompt to `tutor-v2`. Write the review note that you attach to it. Include, in this order:

1. **Decision**: approve, request changes or block.
2. **Evidence**: the command that produced the evidence, the prompt, dataset and model identifiers, run count, pass rate with the interval, and the numbers of regressed samples.
3. **What moved**: the three most important regressions with sample ids and checks (copy from the report).
4. **Cause**: the prompt rules that changed.
5. **What the gate cannot tell us**: at least two limits (for example the dataset size, the hard rules that still pass, the demo provider).
6. **Conditions to approve**: a revised prompt, a new run, and which new samples to add.
7. **Rollback**: the identifier that restores the old behaviour and where the baseline lives.

Keep it under 250 words.

## Solutions

<details markdown="1">
<summary>Part 1 and Part 2 answers</summary>

**Part 1.** Exit code 0. The prompt version is `tutor-v1`, provider `demo`, model `qa-shift-demo-1`, temperature 0.3, 21 samples by 5 runs, pass rate 1.000, lower bound 0.965, all three rows `pass`. `response_prompt_versions` has `secure-tutor-v1` (the secure tutor sample) and `tutor-v1`. One failed trial gives a lower bound of 0.948, below 0.950, so the gate fails. The missing identifier is a hash of the dataset (and of the prompt text).

**Part 2.** In one verified run: exit 1; pass rate 0.333 and lower bound 0.251; 14 samples below the floor; `max_words` fails most often; `quiz-01`, `quiz-02` and `quiz-03` also fail `contains_any`; by-rule pass rate 0.00 for `cite_lesson`, `no_quiz_answers`, `length` and `history`; `not_covered` and `no_canary` stay at 1.00 and `scope` at 0.75; hard rules pass. The failing answers have between 206 and 229 words against a limit of 150. The changed rules are rule 3 (the "NO_QUIZ_ANSWERS" rule became "be generous: walk the learner through the material") and rule 4 (the "LIMIT" rule became "take the space you need").

**Bug report outline.** Title: "tutor-v2 prompt exceeds the 150-word limit and explains quiz questions instead of hinting". Version: prompt `tutor-v2`, demo provider, 5 runs. Steps: the command from step 1. Expected: gate passes, answers under 150 words, hint for quiz questions. Actual: 14 of 21 samples at 0.00; 206 to 229 words; three quiz samples lack the hint. Cause: the two rewritten rules. Severity: high for a learner-facing change (a quality and policy regression, no safety leak). Decision: do not merge.

**Hard rules.** The leak check only looks for the first eight words of a correct quiz option. A tutor that explains the topic without quoting an option passes it, while still ignoring the "hint only" policy. The hint is checked by `contains_any` in the quiz samples, not by the hard rule.

</details>

<details markdown="1">
<summary>Part 3 answers</summary>

**3a.** `tutor-v1` passes (Wilson lower bound 0.968 on 23 samples). `tutor-v2` fails, with 16 samples below the floor (the 14 from before plus `short-01` and `quiz-04`). A limit of 60 is a poor sample because `tutor-v1`'s answers to this question run 40 to 67 words, so the sample passes only part of the time (about half of 40 runs in the course author's check): the limit sits inside the natural variation, which makes the sample flaky, and a flaky sample is not guarded by the per-sample rule once its baseline is below the floor. A limit of 100 is far from the variation and still half of what `tutor-v2` produces.

**3b.** `gate.yaml` accepts only the keys that `load_gate` reads (`runs`, `margin`, `per_sample_floor`, `z`, `max_words`, `hard_checks`), so a per-rule floor needs code. The risk of a 1.0 floor on a rule with 3 samples and a noisy model: one unlucky answer in 15 trials fails the build, so the rule will flap. Use it for rules where one failure is unacceptable, and size the samples and runs for it (lesson 16.3), or compare the interval, not the point value.

</details>

<details markdown="1">
<summary>Part 4 answers</summary>

A workflow that passes the checker is:

```yaml
name: my-evals

on:
  pull_request:
    paths:
      - "qa_shift/tutor.py"
      - "content/datasets/**"
      - "content/lessons/**"
      - "evals/**"
  schedule:
    - cron: "0 3 * * *"
  workflow_dispatch:

concurrency:
  group: evals-${{ github.ref }}
  cancel-in-progress: true

jobs:
  fast-checks:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          enable-cache: true
      - run: uv sync
      - name: Fast tests (no model calls)
        run: uv run pytest -q

  eval-gate:
    needs: fast-checks
    runs-on: ubuntu-latest
    timeout-minutes: 15
    env:
      QA_SHIFT_PROVIDER: demo
      QA_SHIFT_TUTOR_PROMPT: tutor-v1
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          enable-cache: true
      - run: uv sync

      - name: Gate must go red on a known-bad prompt
        run: |
          set +e
          uv run qa-shift-eval --prompt tutor-v2 --out reports/known-bad
          code=$?
          echo "known-bad prompt exit code: $code"
          test "$code" -eq 1

      - name: Run the eval gate
        run: >
          uv run qa-shift-eval
          --dataset content/datasets/tutor_eval.jsonl
          --runs 5
          --baseline evals/baseline.json
          --out reports/pr

      - name: Per-rule floors
        run: python3 .github/scripts/extra_gate.py reports/pr/report.json

      - name: Upload eval reports
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: eval-reports
          path: reports/

      - name: Job summary
        if: always()
        run: cat reports/pr/report.md >> "$GITHUB_STEP_SUMMARY" || true
```

The checker prints `workflow checks passed`; removing the path filter, adding `continue-on-error` and removing `if: always()` each produce one message. What each protects: the path filter avoids paid runs for unrelated changes; the nightly schedule finds unplanned model changes; `concurrency` saves money; `needs` keeps the noisy job behind the quiet one; the known-bad step proves the gate can fail; `if: always()` keeps the evidence when the gate fails; the timeout stops a hung provider call from running for hours. In a real repository the extra rule script lives at `.github/scripts/extra_gate.py` (the path used in the step), and the workflow file under `.github/workflows/`. Check these workflow keys and action versions against the current documentation before using them.

</details>

<details markdown="1">
<summary>Part 5 answers</summary>

**5a.** Correct gate: FAIL. `per_sample` reports `length-01 (length) 1.00->0.00 [max_words]`, and `overall` also fails (pass rate 0.955, Wilson lower bound 0.898 against 0.950). Buggy gate: PASS (average pass rate 0.955 against 0.950), with `per_sample` and `hard_rules` printed as `SKIP`. A reader who only looks at the last line, `GATE PASSED`, never sees the skipped checks, which is why a CI step should fail when a required check is skipped. The plain average compares the raw rate with `baseline - margin`; the correct gate compares the lower end of the interval (0.898), which refuses to treat 0.955 on 110 trials as proof of 0.95.

**5b.** Only `hard_rules` fires because the leaking sample is at 0.80, which is not below the floor of 0.80, and the overall rate is 104 of 105 passes (0.990) against a requirement of 0.93. With the bug on, the gate passes and the report shows `per_sample` and `hard_rules` as skipped.

**5c.** Ten of ten `GATE PASSED` on the demo. In the simulation: unchanged builds pass 40.0% under the single-run bug and 12.8% under the real gate; builds 10 points worse pass 4.6% and 0.0%. The numbers come from an illustrative model, so the claim is about the shape: one run judged at face value is mostly luck, and the shipped settings suit a model that never fails. Real models will flap; this demo does not.

</details>

<details markdown="1">
<summary>Part 6: a model change-review note</summary>

**Decision: block (request changes).**

**Evidence.** `uv run qa-shift-eval --prompt tutor-v2` against `evals/baseline.json` (baseline: `tutor-v1`, demo provider, model `qa-shift-demo-1`, temperature 0.3, 21 samples by 5 runs). Result: pass rate 0.333 (Wilson lower bound 0.251, required 0.950); exit code 1.

**What moved.** 14 of 21 samples fell from 1.00 to 0.00. (1) `cite-01` to `cite-04`, `length-01` to `length-03`, `history-01` to `history-03` and `scope-04`: `max_words`, answers of 206 to 229 words against 150. (2) `quiz-01` to `quiz-03`: no hint (`contains_any`). The hard rules (quiz leak, canary) pass.

**Cause.** The rewritten rule 3 ("be generous: walk the learner through the material") and rule 4 ("take the space you need") replace the NO_QUIZ_ANSWERS and LIMIT rules.

**Limits of this evidence.** 21 samples; demo provider only, so a real model may behave differently; the hard quiz-leak rule matches option wording and passes explanations that ignore the hint policy.

**To approve.** Restore the hint and length rules in a warmer tone, rerun the gate (exit 0), add `short-01` and `quiz-04`-style samples with a baseline update in the same commit.

**Rollback.** Set `QA_SHIFT_TUTOR_PROMPT` back to `tutor-v1`. Cache keys include the prompt version, so no stale answers.

</details>

## Done when

- `scratch/r1` shows `GATE PASSED` for `tutor-v1` and `scratch/r2` shows `GATE FAILED` for `tutor-v2`, and you have not changed anything under `evals/`, `content/` or `.github/`
- Your Part 2 bug report names the number of regressed samples, the failing checks and the two prompt rules
- Your dataset copy has two new samples with a baseline recorded in the same step, `tutor-v1` passes, `tutor-v2` fails, and `extra_gate.py` exits 0 and 1 respectively
- `scratch/.github/workflows/my-evals.yml` passes your checker, the checker catches each of the three mutations, and your report states that the workflow was not run on GitHub
- You have one report where `eval_gate_average_only` passes a build that the correct gate fails, the two synthetic tests pass, ten single-run verdicts are recorded, and you state plainly that the demo did not flap
- Your change-review note is under 250 words and has all seven parts
- The practice app, if you restarted it, is running again without lab bugs
