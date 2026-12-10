
from pydantic import BaseModel, Field

from backend.app.testing.models import TestResult


class FailureAnalysis(BaseModel):
    """Structured analysis of a failed test execution."""

    has_failures: bool
    summary: str
    error_details: list[str] = Field(default_factory=list)
    correction_context: str = ""


def analyze_test_failure(
    test_result: TestResult,
) -> FailureAnalysis:
    """
    Analyze test output and prepare useful context
    for the code correction process.
    """

    if test_result.passed and test_result.exit_code == 0:
        return FailureAnalysis(
            has_failures=False,
            summary="All tests passed successfully.",
        )

    output = "\n".join(
        part
        for part in [
            test_result.stderr,
            test_result.stdout,
        ]
        if part.strip()
    )

    if not output:
        output = (
            f"Tests failed with exit code "
            f"{test_result.exit_code}, but no error output was captured."
        )

    lines = [
        line.strip()
        for line in output.splitlines()
        if line.strip()
    ]

    error_details = lines[-30:]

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
