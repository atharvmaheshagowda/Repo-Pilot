
from backend.app.agent.state import RepoPilotState


def validate_issue(state: RepoPilotState) -> dict:
    """
    Validate the GitHub issue information
    before starting repository analysis.
    """

    issue = state.get("issue")

    if issue is None:
        return {
            "status": "failed",
            "errors": ["GitHub issue information is missing."],
        }

    if not issue.title.strip():
        return {
            "status": "failed",
            "errors": ["Issue title cannot be empty."],
        }

    if not issue.description.strip():
        return {
            "status": "failed",
            "errors": ["Issue description cannot be empty."],
        }

    return {
        "status": "analyzing",
        "errors": [],
    }
