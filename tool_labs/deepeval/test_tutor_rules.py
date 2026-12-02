"""DeepEval as pytest tests for the lesson tutor (run against the app at QA_SHIFT_URL).

    uv run pytest tool_labs/deepeval/test_tutor_rules.py -q

The deterministic tests need only the app. The model-graded test also needs Ollama and is
skipped when it is not running. The project's own `uv run pytest` does not collect this file
(testpaths is `tests/`).
"""

import pytest

pytest.importorskip("deepeval", reason="install the tools extra: uv sync --extra tools")

from deepeval import assert_test

from tool_labs._common import app_problem, ollama_problem
from tool_labs.deepeval.tutor_cases import (
    RuleMetric,
    WordLimitMetric,
    build_cases,
    grounded_answer_metric,
)

if (problem := app_problem()) is not None:
    pytest.skip(problem, allow_module_level=True)

CASES = build_cases()


@pytest.mark.parametrize("case", CASES, ids=[c.name for c in CASES])
def test_tutor_rule(case):
    assert_test(case, [RuleMetric(), WordLimitMetric()])


@pytest.mark.skipif(ollama_problem() is not None, reason=ollama_problem() or "")
@pytest.mark.parametrize("case", CASES[:2], ids=[c.name for c in CASES[:2]])
def test_grounded_answer_model_graded(case):
    assert_test(case, [grounded_answer_metric()])
