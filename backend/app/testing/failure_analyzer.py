
from pydantic import BaseModel, Field

from backend.app.testing.models import TestResult


class FailureAnalysis(BaseModel):
    """Structured analysis of a failed test execution."""

    has_failures: bool
    summary: str
    error_details: list[str] = Field(default_factory=list)
    correction_context: str = ""


MAX_ERROR_LINES = 30
MAX_ERROR_OUTPUT_LENGTH = 6000


def analyze_test_failure(test_result: TestResult) -> FailureAnalysis:
    """Analyze failed test output and prepare correction context."""

    if test_result.passed and test_result.exit_code == 0:
        return FailureAnalysis(
            has_failures=False,
            summary="All tests passed successfully.",
        )

    output = "\n".join(
        part
        for part in [test_result.stderr, test_result.stdout]
        if part.strip()
    )

    if not output:
        output = (
            f"Tests failed with exit code {test_result.exit_code}, "
            "but no error output was captured."
        )

    # Limit total output before extracting useful lines.
    output = output[-MAX_ERROR_OUTPUT_LENGTH:]

    lines = [
        line.strip()
        for line in output.splitlines()
        if line.strip()
    ]

    error_details = lines[-MAX_ERROR_LINES:]

    correction_context = (
        "The generated code patch did not pass the tests.\n\n"
        f"Exit code: {test_result.exit_code}\n\n"
        "TEST FAILURE OUTPUT:\n"
        + "\n".join(error_details)
        + "\n\n"
        "Analyze the failure and correct the existing code. "
        "Preserve functionality and avoid unrelated changes."
    )

    return FailureAnalysis(
        has_failures=True,
        summary="Test execution failed.",
        error_details=error_details,
        correction_context=correction_context,
    )
