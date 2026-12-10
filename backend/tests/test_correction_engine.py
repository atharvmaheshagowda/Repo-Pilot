
import pytest

from backend.app.coding.models import CodePatch
from backend.app.testing.correction_engine import (
    CorrectionWorkflowError,
    run_correction_workflow,
)
from backend.app.testing.models import TestResult


def create_patch():
    return CodePatch(
        unified_diff=(
            "--- a/login.py\n"
            "+++ b/login.py\n"
            "@@ -1 +1 @@\n"
            "-return True\n"
            "+return False\n"
        ),
        explanation="Updated login validation.",
        changed_files=["login.py"],
    )


def successful_test():
    return TestResult(
        passed=True,
        exit_code=0,
        stdout="All tests passed.",
        stderr="",
    )


def failed_test():
    return TestResult(
        passed=False,
        exit_code=1,
        stdout="",
        stderr="AssertionError: Login test failed.",
    )


def successful_publisher(files, explanation):
    return "abc123"


def empty_context_refresher():
    return {"relevant_files": []}


def test_workflow_succeeds_on_first_attempt():
    published_refs = []
    tested_refs = []

    def publisher(files, explanation):
        published_refs.append(files)
        return "commit-001"

    def runner(ref):
        tested_refs.append(ref)
        return successful_test()

    result = run_correction_workflow(
        issue_data={
            "title": "Fix login",
            "description": "Fix validation",
        },
        repository_context={"relevant_files": []},
        patch_generator=lambda *args: create_patch(),
        patch_applier=lambda diff: ["login.py"],
        publish_patch=publisher,
        test_runner=runner,
        context_refresher=empty_context_refresher,
    )

    assert result.success is True
    assert result.attempts == 1
    assert result.changed_files == ["login.py"]
    assert published_refs == [["login.py"]]
    assert tested_refs == ["commit-001"]


def test_workflow_corrects_failed_patch():
    generator_calls = []
    test_calls = []
    published_refs = []
    refreshed_contexts = []

    def fake_generator(issue, context):
        generator_calls.append(issue["description"])
        return create_patch()

    def fake_runner(ref):
        test_calls.append(ref)

        if len(test_calls) == 1:
            return failed_test()

        return successful_test()

    def fake_publisher(files, explanation):
        commit_ref = f"commit-{len(published_refs) + 1:03d}"
        published_refs.append(commit_ref)
        return commit_ref

    def fake_context_refresher():
        refreshed_contexts.append(True)
        return {"relevant_files": [{"path": "login.py"}]}

    result = run_correction_workflow(
        issue_data={
            "title": "Fix login",
            "description": "Fix validation",
        },
        repository_context={"relevant_files": []},
        patch_generator=fake_generator,
        patch_applier=lambda diff: ["login.py"],
        publish_patch=fake_publisher,
        test_runner=fake_runner,
        context_refresher=fake_context_refresher,
    )

    assert result.success is True
    assert result.attempts == 2
    assert len(generator_calls) == 2
    assert len(test_calls) == 2
    assert len(refreshed_contexts) == 1

    assert "TEST FAILURE OUTPUT" in generator_calls[1]
    assert published_refs == ["commit-001", "commit-002"]
    assert test_calls == ["commit-001", "commit-002"]


def test_workflow_stops_after_three_corrections():
    generator_calls = []
    test_calls = []
    publish_calls = []
    refresh_calls = []

    def fake_generator(issue, context):
        generator_calls.append(True)
        return create_patch()

    def fake_runner(ref):
        test_calls.append(ref)
        return failed_test()

    def fake_publisher(files, explanation):
        publish_calls.append(files)
        return f"commit-{len(publish_calls)}"

    def fake_refresher():
        refresh_calls.append(True)
        return {"relevant_files": []}

    result = run_correction_workflow(
        issue_data={
            "title": "Fix login",
            "description": "Fix validation",
        },
        repository_context={"relevant_files": []},
        patch_generator=fake_generator,
        patch_applier=lambda diff: ["login.py"],
        publish_patch=fake_publisher,
        test_runner=fake_runner,
        context_refresher=fake_refresher,
        max_attempts=3,
    )

    # One initial generation plus three corrections.
    assert result.success is False
    assert result.attempts == 4
    assert len(generator_calls) == 4
    assert len(test_calls) == 4
    assert len(publish_calls) == 4

    # No refresh is needed after the final failed attempt.
    assert len(refresh_calls) == 3


def test_workflow_rejects_more_than_three_corrections():
    with pytest.raises(ValueError):
        run_correction_workflow(
            issue_data={
                "title": "Fix login",
                "description": "Fix validation",
            },
            repository_context={"relevant_files": []},
            patch_applier=lambda diff: ["login.py"],
            publish_patch=successful_publisher,
            test_runner=lambda ref: successful_test(),
            context_refresher=empty_context_refresher,
            max_attempts=4,
        )


def test_workflow_rejects_patch_application_failure():
    def failing_applier(diff):
        raise RuntimeError("Patch could not be applied")

    publish_calls = []

    def publisher(files, explanation):
        publish_calls.append(True)
        return "commit-001"

    with pytest.raises(CorrectionWorkflowError):
        run_correction_workflow(
            issue_data={
                "title": "Fix login",
                "description": "Fix validation",
            },
            repository_context={"relevant_files": []},
            patch_generator=lambda *args: create_patch(),
            patch_applier=failing_applier,
            publish_patch=publisher,
            test_runner=lambda ref: successful_test(),
            context_refresher=empty_context_refresher,
        )

    assert publish_calls == []


def test_workflow_rejects_publish_failure():
    def failing_publisher(files, explanation):
        raise RuntimeError("Could not publish patch")

    with pytest.raises(CorrectionWorkflowError):
        run_correction_workflow(
            issue_data={
                "title": "Fix login",
                "description": "Fix validation",
            },
            repository_context={"relevant_files": []},
            patch_generator=lambda *args: create_patch(),
            patch_applier=lambda diff: ["login.py"],
            publish_patch=failing_publisher,
            test_runner=lambda ref: successful_test(),
            context_refresher=empty_context_refresher,
        )
