
from typing import Callable

from backend.app.coding.code_generator import generate_code_patch
from backend.app.coding.models import CodePatch
from backend.app.testing.failure_analyzer import analyze_test_failure
from backend.app.testing.models import TestResult
from backend.app.testing.workflow_models import CorrectionWorkflowResult


class CorrectionWorkflowError(Exception):
    """Raised when the correction workflow cannot continue."""


MAX_CORRECTION_ATTEMPTS = 3


def _append_failure_context(issue_data, failure_context: str):
    """Create updated issue data containing the latest test failure."""

    if isinstance(issue_data, dict):
        updated_issue = issue_data.copy()
        updated_issue["description"] = (
            updated_issue.get("description", "")
            + "\n\n"
            + failure_context
        )
        return updated_issue

    if hasattr(issue_data, "model_copy"):
        updated_issue = issue_data.model_copy(deep=True)
    elif hasattr(issue_data, "copy"):
        updated_issue = issue_data.copy(deep=True)
    else:
        raise CorrectionWorkflowError(
            "Issue data must be a dictionary or a copyable model."
        )

    if not hasattr(updated_issue, "description"):
        raise CorrectionWorkflowError(
            "Issue data must contain a description field."
        )

    updated_issue.description = (
        updated_issue.description
        + "\n\n"
        + failure_context
    )

    return updated_issue


def run_correction_workflow(
    issue_data,
    repository_context,
    patch_applier: Callable[[str], list[str]],
    publish_patch: Callable[[list[str], str], str],
    test_runner: Callable[[str], TestResult],
    context_refresher: Callable[[], object],
    patch_generator: Callable = generate_code_patch,
    max_attempts: int = MAX_CORRECTION_ATTEMPTS,
) -> CorrectionWorkflowResult:
    """
    Generate, publish, and test code patches.

    There is one initial generation followed by at most
    max_attempts correction generations.

    Each generated patch is:
    1. Applied to the working repository.
    2. Published to an issue-specific working branch.
    3. Tested against the exact published commit.

    After a failed test, the issue description is updated with
    failure details and repository context is refreshed.

    The callbacks are supplied by the integration layer.
    """

    if not 0 <= max_attempts <= MAX_CORRECTION_ATTEMPTS:
        raise ValueError(
            f"max_attempts must be between 0 and "
            f"{MAX_CORRECTION_ATTEMPTS}."
        )

    current_issue = issue_data
    current_context = repository_context

    final_patch = None
    final_test_result = None
    changed_files = []
    generation_attempts = 0

    for attempt in range(max_attempts + 1):
        try:
            # Generate the initial patch or a correction.
            patch: CodePatch = patch_generator(
                current_issue,
                current_context,
            )
            generation_attempts += 1

            if not isinstance(patch, CodePatch):
                raise CorrectionWorkflowError(
                    "The code generator must return a CodePatch."
                )

            if not patch.unified_diff.strip():
                raise CorrectionWorkflowError(
                    "The code generator returned an empty patch."
                )

            # Apply the patch to the local working repository.
            applied_files = patch_applier(patch.unified_diff)

            if not applied_files:
                raise CorrectionWorkflowError(
                    "The patch did not report any changed files."
                )

            # Publish only the files changed by this patch.
            # The publisher must commit and push the working tree
            # and return the exact commit SHA or tested Git ref.
            tested_ref = publish_patch(
                applied_files,
                patch.explanation,
            )

            if not isinstance(tested_ref, str) or not tested_ref.strip():
                raise CorrectionWorkflowError(
                    "The publisher did not return a valid commit reference."
                )

            final_patch = patch

            for path in applied_files:
                if path not in changed_files:
                    changed_files.append(path)

            # Test the exact commit that was just published.
            final_test_result = test_runner(tested_ref)

        except Exception as exc:
            raise CorrectionWorkflowError(
                f"Correction workflow failed on generation attempt "
                f"{generation_attempts}: {exc}"
            ) from exc

        # Stop immediately when all tests pass.
        if (
            final_test_result.passed
            and final_test_result.exit_code == 0
        ):
            return CorrectionWorkflowResult(
                success=True,
                attempts=generation_attempts,
                final_patch=final_patch,
                test_result=final_test_result,
                explanation=(
                    "Code generation, publishing, and testing "
                    "completed successfully."
                ),
                changed_files=changed_files,
            )

        # No more correction attempts are allowed.
        if attempt == max_attempts:
            break

        # Analyze the failed test execution.
        failure_analysis = analyze_test_failure(
            final_test_result
        )

        if not failure_analysis.has_failures:
            break

        try:
            # Give the next generation the previous failure details.
            current_issue = _append_failure_context(
                current_issue,
                failure_analysis.correction_context,
            )

            # Refresh context after the published correction commit.
            current_context = context_refresher()

        except Exception as exc:
            raise CorrectionWorkflowError(
                f"Could not prepare the next correction attempt: {exc}"
            ) from exc

    return CorrectionWorkflowResult(
        success=False,
        attempts=generation_attempts,
        final_patch=final_patch,
        test_result=final_test_result,
        explanation=(
            f"Tests did not pass after {generation_attempts} "
            "generation attempts."
        ),
        changed_files=changed_files,
    )
