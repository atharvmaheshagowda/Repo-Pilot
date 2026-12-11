
from typing import TypedDict, Literal

from backend.app.schemas import (
    IssueData,
    RepositoryContext,
    CodePatch,
    TestResult,
)


class RepoPilotState(TypedDict, total=False):

    # GitHub issue
    issue: IssueData

    # Repository analysis
    repository_path: str
    repository_context: RepositoryContext

    # Generated code
    code_patch: CodePatch

    # Testing
    test_result: TestResult

    # Retry management
    retry_count: int
    max_retries: int

    # Human approval
    approval_required: bool
    approved: bool

    # Pull request
    pull_request_url: str

    # Workflow status
    status: Literal[
        "pending",
        "analyzing",
        "generating",
        "testing",
        "awaiting_approval",
        "completed",
        "failed",
    ]

    # Error tracking
    errors: list[str]
