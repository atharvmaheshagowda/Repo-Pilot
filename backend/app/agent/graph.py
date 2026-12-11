from langgraph.graph import StateGraph, START, END

from backend.app.agent.state import RepoPilotState
from backend.app.agent.nodes.issue_validator import validate_issue
from backend.app.agent.routing import route_after_validation

def build_graph():
    """
    Build and compile the RepoPilot workflow.
    """

    workflow = StateGraph(RepoPilotState)

    # Register workflow nodes
    workflow.add_node("validate_issue", validate_issue)

    # Connect the nodes
    workflow.add_edge(START, "validate_issue")

    # Add conditional routing
    workflow.add_conditional_edges(
        "validate_issue",
        route_after_validation,
        {
            "valid": END,
            "failed": END,
        },
    )

    return workflow.compile()


# Compiled workflow
repo_pilot_graph = build_graph()
