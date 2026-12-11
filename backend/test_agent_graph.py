from backend.app.schemas import IssueData
from backend.app.agent.graph import repo_pilot_graph


def test_valid_issue():
    issue = IssueData(
        repository_url="https://github.com/example/app",
        issue_number=1,
        title="Fix login validation",
        description="The login API accepts empty email addresses.",
        issue_url="https://github.com/example/app/issues/1",
    )

    result = repo_pilot_graph.invoke({
        "issue": issue,
        "status": "pending",
        "errors": [],
    })

    assert result["status"] == "analyzing"
    assert result["errors"] == []


def test_missing_issue():
    result = repo_pilot_graph.invoke({
        "status": "pending",
        "errors": [],
    })

    assert result["status"] == "failed"
    assert len(result["errors"]) > 0


if __name__ == "__main__":
    test_valid_issue()
    test_missing_issue()
    print("Both workflow tests passed!")

