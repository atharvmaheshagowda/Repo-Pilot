
from backend.app.agent.state import RepoPilotState


def route_after_validation(state: RepoPilotState) -> str:
    """
    Decide whether the workflow can continue.
    """

    if state.get("status") == "failed":
        return "failed"

    return "valid"
