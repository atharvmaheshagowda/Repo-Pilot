
from backend.app.testing.models import TestResult
from backend.app.testing.failure_analyzer import (
    analyze_test_failure,
)


def test_analyze_successful_tests():
    result = TestResult(
        passed=True,
        exit_code=0,
        stdout="5 passed",
        stderr="",
    )

    analysis = analyze_test_failure(result)

    assert analysis.has_failures is False
    assert analysis.summary == "All tests passed successfully."


def test_analyze_failed_tests():
    result = TestResult(
        passed=False,
        exit_code=1,
        stdout="1 failed, 4 passed",
        stderr="AssertionError: Expected 10 but got 5",
    )

    analysis = analyze_test_failure(result)

    assert analysis.has_failures is True
    assert analysis.summary == "Test execution failed."
    assert len(analysis.error_details) > 0
    assert "AssertionError" in analysis.correction_context


def test_analyze_failure_without_output():
    result = TestResult(
        passed=False,
        exit_code=1,
        stdout="",
        stderr="",
    )

    analysis = analyze_test_failure(result)

    assert analysis.has_failures is True
    assert "no error output was captured" in analysis.correction_context


def test_correction_context_contains_exit_code():
    result = TestResult(
        passed=False,
        exit_code=2,
        stdout="Collection error",
        stderr="",
    )

    analysis = analyze_test_failure(result)

    assert "Exit code: 2" in analysis.correction_context


def test_failure_output_is_limited_to_30_lines():
    output = "\n".join(f"Error line {i}" for i in range(1, 51))

    result = TestResult(
        passed=False,
        exit_code=1,
        stdout=output,
        stderr="",
    )

    analysis = analyze_test_failure(result)

    assert len(analysis.error_details) <= 30
    assert "Error line 50" in analysis.correction_context


def test_failure_output_is_limited_to_6000_characters():
    output = "A" * 10000

    result = TestResult(
        passed=False,
        exit_code=1,
        stdout=output,
        stderr="",
    )

    analysis = analyze_test_failure(result)

    assert len(analysis.error_details) <= 30
    assert len("\n".join(analysis.error_details)) <= 6000
