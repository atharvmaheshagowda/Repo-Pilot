
import io
import json
import zipfile

import pytest

from backend.app.testing.github_runner import (
    GitHubActionsError,
    GitHubActionsRunner,
)
from backend.app.testing.models import TestResult


@pytest.fixture
def runner():
    return GitHubActionsRunner(
        token="test-token",
        timeout=10,
        poll_interval=0,
    )


def test_dispatch_workflow(runner, monkeypatch):
    def fake_request(method, endpoint, payload=None):
        assert method == "POST"
        assert "repository-tests.yml/dispatches" in endpoint
        assert payload["ref"] == "develop"
        assert payload["inputs"]["repository"] == "owner/repo"
        assert payload["inputs"]["ref"] == "main"
        assert "test_command" not in payload["inputs"]

        return json.dumps({
            "workflow_run_id": 12345
        }).encode()

    monkeypatch.setattr(runner, "_request", fake_request)

    run_id = runner.dispatch_workflow(
        repository="owner/repo",
        ref="main",
    )

    assert run_id == 12345


def test_dispatch_rejects_invalid_repository(runner):
    with pytest.raises(GitHubActionsError):
        runner.dispatch_workflow(
            repository="invalid-repository",
            ref="main",
        )


def test_dispatch_rejects_empty_ref(runner):
    with pytest.raises(GitHubActionsError):
        runner.dispatch_workflow(
            repository="owner/repo",
            ref=" ",
        )


def test_dispatch_rejects_invalid_response(runner, monkeypatch):
    monkeypatch.setattr(
        runner,
        "_request",
        lambda *args, **kwargs: b'{"message":"accepted"}',
    )

    with pytest.raises(GitHubActionsError):
        runner.dispatch_workflow(
            repository="owner/repo",
            ref="main",
        )


def test_wait_for_workflow(runner, monkeypatch):
    def fake_request(method, endpoint, payload=None):
        return json.dumps({
            "status": "completed",
            "conclusion": "success",
        }).encode()

    monkeypatch.setattr(runner, "_request", fake_request)

    result = runner.wait_for_workflow(12345)

    assert result["status"] == "completed"
    assert result["conclusion"] == "success"


def create_artifact(passed=True, exit_code=0):
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "result.json",
            json.dumps({
                "passed": passed,
                "exit_code": exit_code,
            }),
        )
        archive.writestr("stdout.log", "5 passed")
        archive.writestr("stderr.log", "")

    return buffer.getvalue()


def test_download_results(runner, monkeypatch):
    zip_data = create_artifact()

    download_url = (
        "https://api.github.com/repos/owner/repo/"
        "actions/artifacts/123/zip"
    )

    def fake_request(method, endpoint, payload=None):
        if endpoint.endswith("/artifacts"):
            return json.dumps({
                "artifacts": [{
                    "name": "repopilot-test-results",
                    "expired": False,
                    "size_in_bytes": len(zip_data),
                    "archive_download_url": download_url,
                }]
            }).encode()

        if endpoint == download_url:
            return zip_data

        raise AssertionError(
            f"Unexpected endpoint: {endpoint}"
        )

    monkeypatch.setattr(runner, "_request", fake_request)

    result = runner.download_results(12345)

    assert result.passed is True
    assert result.exit_code == 0
    assert result.stdout == "5 passed"
    assert result.stderr == ""


def test_download_results_when_artifact_missing(runner, monkeypatch):
    monkeypatch.setattr(
        runner,
        "_request",
        lambda *args, **kwargs: json.dumps(
            {"artifacts": []}
        ).encode(),
    )

    with pytest.raises(GitHubActionsError):
        runner.download_results(12345)


def test_download_rejects_untrusted_artifact_url(runner, monkeypatch):
    def fake_request(method, endpoint, payload=None):
        return json.dumps({
            "artifacts": [{
                "name": "repopilot-test-results",
                "expired": False,
                "size_in_bytes": 100,
                "archive_download_url": (
                    "https://example.com/artifact.zip"
                ),
            }]
        }).encode()

    monkeypatch.setattr(runner, "_request", fake_request)

    with pytest.raises(GitHubActionsError):
        runner.download_results(12345)


def test_download_rejects_inconsistent_result(runner, monkeypatch):
    zip_data = create_artifact(
        passed=True,
        exit_code=1,
    )

    download_url = (
        "https://api.github.com/repos/owner/repo/"
        "actions/artifacts/123/zip"
    )

    def fake_request(method, endpoint, payload=None):
        if endpoint.endswith("/artifacts"):
            return json.dumps({
                "artifacts": [{
                    "name": "repopilot-test-results",
                    "expired": False,
                    "size_in_bytes": len(zip_data),
                    "archive_download_url": download_url,
                }]
            }).encode()

        if endpoint == download_url:
            return zip_data

        raise AssertionError(
            f"Unexpected endpoint: {endpoint}"
        )

    monkeypatch.setattr(runner, "_request", fake_request)

    with pytest.raises(GitHubActionsError):
        runner.download_results(12345)


def test_run_tests(runner, monkeypatch):
    monkeypatch.setattr(
        runner,
        "dispatch_workflow",
        lambda **kwargs: 12345,
    )

    monkeypatch.setattr(
        runner,
        "wait_for_workflow",
        lambda run_id: {
            "status": "completed",
            "conclusion": "success",
        },
    )

    monkeypatch.setattr(
        runner,
        "download_results",
        lambda run_id: TestResult(
            passed=True,
            exit_code=0,
            stdout="All tests passed",
            stderr="",
        ),
    )

    result = runner.run_tests(
        repository="owner/repo",
        ref="main",
    )

    assert result.passed is True
    assert result.exit_code == 0
    assert result.stdout == "All tests passed"
