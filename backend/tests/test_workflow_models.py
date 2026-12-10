import pytest
from pydantic import ValidationError

from backend.app.coding.models import CodePatch
from backend.app.testing.models import TestResult
from backend.app.testing.workflow_models import (
    CorrectionWorkflowResult,
)


def test_successful_workflow_result():
    result = CorrectionWorkflowResult(
        success=True,
        attempts=1,
        final_patch=CodePatch(
            unified_diff="sample diff",
            explanation="Fixed login validation",
            changed_files=["login.py"],
        ),
        test_result=TestResult(
            passed=True,
            exit_code=0,
            stdout="5 passed",
            stderr="",
        ),
        explanation="Code generation and testing succeeded.",
        changed_files=["login.py"],
    )

    assert result.success is True
    assert result.attempts == 1
    assert result.changed_files == ["login.py"]


def test_failed_workflow_result():
    result = CorrectionWorkflowResult(
        success=False,
        attempts=3,
        explanation="Maximum correction attempts reached.",
    )

    assert result.success is False
    assert result.attempts == 3
    assert result.final_patch is None


def test_negative_attempts_rejected():
    with pytest.raises(ValidationError):
        CorrectionWorkflowResult(
            success=False,
            attempts=-1,
            explanation="Invalid result",
        )