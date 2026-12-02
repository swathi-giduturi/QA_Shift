"""Auto-checked labs: `uv run python -m qa_shift.labcheck <lab-id> <path>`."""

from .core import LabCheckError, Report, Result
from .registry import LABS, resolve, run_lab

__all__ = ["LABS", "LabCheckError", "Report", "Result", "resolve", "run_lab"]
