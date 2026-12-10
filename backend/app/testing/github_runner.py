
import io
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from backend.app.testing.models import TestResult


class GitHubActionsError(Exception):
    """Raised when GitHub Actions integration fails."""


class GitHubActionsRunner:
    """Dispatch repository tests to GitHub Actions and retrieve results."""

    API_URL = "https://api.github.com"
    API_VERSION = "2026-03-10"

    WORKFLOW_OWNER = "atharvmaheshagowda"
    WORKFLOW_REPOSITORY = "Repo-Pilot"
    WORKFLOW_FILE = "repository-tests.yml"
    WORKFLOW_BRANCH = "develop"

    ARTIFACT_NAME = "repopilot-test-results"
    MAX_ARTIFACT_SIZE = 50 * 1024 * 1024

    def __init__(
        self,
        token: str | None = None,
        timeout: int = 900,
        poll_interval: int = 5,
    ):
        self.token = token or os.getenv("GITHUB_TOKEN")

        if not self.token:
            raise GitHubActionsError(
                "GitHub token not found. Set the GITHUB_TOKEN environment variable."
            )

        if timeout <= 0:
            raise ValueError("Timeout must be greater than zero.")

        if poll_interval < 0:
            raise ValueError("Poll interval cannot be negative.")

        self.timeout = timeout
        self.poll_interval = poll_interval

    def _request(
        self,
        method: str,
        endpoint: str,
        payload=None,
    ) -> bytes:
        """Send an authenticated request to the GitHub API."""

        url = (
            endpoint
            if endpoint.startswith("https://")
            else f"{self.API_URL}{endpoint}"
        )

        parsed_url = urllib.parse.urlparse(url)

        if (
            parsed_url.scheme != "https"
            or parsed_url.hostname != "api.github.com"
            or parsed_url.port not in (None, 443)
            or parsed_url.username
            or parsed_url.password
        ):
            raise GitHubActionsError(
                "Requests are only allowed to the official GitHub API."
            )

        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self.token}",
            "X-GitHub-Api-Version": self.API_VERSION,
            "User-Agent": "RepoPilot",
        }

        data = None

        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=data,
            headers=headers,
            method=method,
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=30,
            ) as response:
                return response.read()

        except urllib.error.HTTPError as exc:
            error_body = exc.read().decode(
                "utf-8",
                errors="replace",
            )

            try:
                error_message = json.loads(error_body).get(
                    "message",
                    error_body,
                )
            except json.JSONDecodeError:
                error_message = error_body

            raise GitHubActionsError(
                f"GitHub API error ({exc.code}): {error_message}"
            ) from exc

        except urllib.error.URLError as exc:
            raise GitHubActionsError(
                f"Could not connect to GitHub: {exc.reason}"
            ) from exc

        except TimeoutError as exc:
            raise GitHubActionsError(
                "GitHub API request timed out."
            ) from exc

    def dispatch_workflow(
        self,
        repository: str,
        ref: str,
    ) -> int:
        """Dispatch the Python test workflow and return its run ID."""

        if not re.fullmatch(
            r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",
            repository,
        ):
            raise GitHubActionsError(
                "Repository must use the format owner/repository."
            )

        if not ref or not ref.strip():
            raise GitHubActionsError(
                "A target branch or commit is required."
            )

        endpoint = (
            f"/repos/{self.WORKFLOW_OWNER}/"
            f"{self.WORKFLOW_REPOSITORY}/actions/workflows/"
            f"{self.WORKFLOW_FILE}/dispatches"
        )

        payload = {
            "ref": self.WORKFLOW_BRANCH,
            "inputs": {
                "repository": repository,
                "ref": ref,
            },
        }

        response = self._request(
            "POST",
            endpoint,
            payload,
        )

        try:
            result = json.loads(response)
            run_id = int(result["workflow_run_id"])

            if run_id <= 0:
                raise ValueError("Invalid workflow run ID.")

            return run_id

        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise GitHubActionsError(
                "GitHub did not return a valid workflow run ID."
            ) from exc

    def wait_for_workflow(self, run_id: int) -> dict:
        """Wait until the dispatched workflow finishes."""

        if run_id <= 0:
            raise GitHubActionsError("Invalid workflow run ID.")

        endpoint = (
            f"/repos/{self.WORKFLOW_OWNER}/"
            f"{self.WORKFLOW_REPOSITORY}/actions/runs/{run_id}"
        )

        deadline = time.monotonic() + self.timeout

        while time.monotonic() < deadline:
            response = self._request("GET", endpoint)

            try:
                run = json.loads(response)
            except json.JSONDecodeError as exc:
                raise GitHubActionsError(
                    "Invalid workflow status response."
                ) from exc

            if run.get("status") == "completed":
                return run

            time.sleep(self.poll_interval)

        raise GitHubActionsError(
            f"Workflow {run_id} did not finish within "
            f"{self.timeout} seconds."
        )

    def download_results(self, run_id: int) -> TestResult:
        """Download and validate the test-result artifact."""

        endpoint = (
            f"/repos/{self.WORKFLOW_OWNER}/"
            f"{self.WORKFLOW_REPOSITORY}/actions/runs/"
            f"{run_id}/artifacts"
        )

        response = self._request("GET", endpoint)

        try:
            artifacts = json.loads(response).get("artifacts", [])
        except (json.JSONDecodeError, AttributeError) as exc:
            raise GitHubActionsError(
                "Invalid artifact listing returned by GitHub."
            ) from exc

        artifact = next(
            (
                item
                for item in artifacts
                if item.get("name") == self.ARTIFACT_NAME
                and not item.get("expired", False)
            ),
            None,
        )

        if artifact is None:
            raise GitHubActionsError(
                "Test-result artifact was not found."
            )

        size = artifact.get("size_in_bytes")

        if (
            not isinstance(size, int)
            or isinstance(size, bool)
            or size < 0
            or size > self.MAX_ARTIFACT_SIZE
        ):
            raise GitHubActionsError(
                "Test-result artifact has an invalid or excessive size."
            )

        download_url = artifact.get("archive_download_url")

        if not isinstance(download_url, str):
            raise GitHubActionsError(
                "GitHub did not provide an artifact download URL."
            )

        parsed_url = urllib.parse.urlparse(download_url)

        if (
            parsed_url.scheme != "https"
            or parsed_url.hostname != "api.github.com"
            or parsed_url.port not in (None, 443)
            or parsed_url.username
            or parsed_url.password
        ):
            raise GitHubActionsError(
                "Untrusted artifact download URL rejected."
            )

        archive = self._request("GET", download_url)

        if len(archive) > self.MAX_ARTIFACT_SIZE:
            raise GitHubActionsError(
                "Downloaded artifact exceeds the size limit."
            )

        try:
            with zipfile.ZipFile(io.BytesIO(archive)) as zip_file:
                names = zip_file.namelist()

                def read_file(filename: str) -> str:
                    matching_files = [
                        name
                        for name in names
                        if name == filename
                    ]

                    if len(matching_files) != 1:
                        return ""

                    info = zip_file.getinfo(matching_files[0])

                    if info.file_size > self.MAX_ARTIFACT_SIZE:
                        raise GitHubActionsError(
                            f"{filename} exceeds the allowed size."
                        )

                    return zip_file.read(info).decode(
                        "utf-8",
                        errors="replace",
                    )

                result_content = read_file("result.json")
                stdout = read_file("stdout.log")
                stderr = read_file("stderr.log")

                if not result_content:
                    raise GitHubActionsError(
                        "The result.json file is missing from the artifact."
                    )

                result_data = json.loads(result_content)

                passed = result_data["passed"]
                exit_code = result_data["exit_code"]

                if not isinstance(passed, bool):
                    raise ValueError(
                        "The passed field must be a boolean."
                    )

                if (
                    not isinstance(exit_code, int)
                    or isinstance(exit_code, bool)
                ):
                    raise ValueError(
                        "The exit_code field must be an integer."
                    )

                if passed != (exit_code == 0):
                    raise ValueError(
                        "The test result and exit code are inconsistent."
                    )

                return TestResult(
                    passed=passed,
                    exit_code=exit_code,
                    stdout=stdout,
                    stderr=stderr,
                )

        except zipfile.BadZipFile as exc:
            raise GitHubActionsError(
                "GitHub returned an invalid artifact archive."
            ) from exc

        except (
            json.JSONDecodeError,
            KeyError,
            TypeError,
            ValueError,
        ) as exc:
            raise GitHubActionsError(
                f"Could not parse the test-result artifact: {exc}"
            ) from exc

    def run_tests(
        self,
        repository: str,
        ref: str,
    ) -> TestResult:
        """Dispatch tests, wait for completion, and retrieve results."""

        run_id = self.dispatch_workflow(
            repository=repository,
            ref=ref,
        )

        print(
            f"GitHub Actions workflow started. Run ID: {run_id}"
        )

        run = self.wait_for_workflow(run_id)

        conclusion = run.get("conclusion")

        print(
            f"Workflow completed with conclusion: {conclusion}"
        )

        return self.download_results(run_id)
