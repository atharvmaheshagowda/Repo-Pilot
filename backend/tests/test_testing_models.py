
import pytest
from pydantic import ValidationError

from backend.app.testing.models import TestResult


def test_create_successful_test_result():
    result = TestResult(
        passed=True,
        exit_code=0,
        stdout="3 passed",
        stderr="",
    )

    assert result.passed is True
    assert result.exit_code == 0
    assert result.stdout == "3 passed"


def test_create_failed_test_result():
    result = TestResult(
        passed=False,
        exit_code=1,
        stdout="1 failed",
        stderr="AssertionError",
    )

    assert result.passed is False
    assert result.exit_code == 1
    assert result.stderr == "AssertionError"


def test_reject_invalid_test_result():
    with pytest.raises(ValidationError):
        TestResult(
            passed="not-a-boolean",
            exit_code=1,
        )
