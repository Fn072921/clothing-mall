from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph


class AgentState(TypedDict, total=False):
    history: list[dict[str, str]]
    messages: list[dict[str, Any]]
    pending_calls: list[Any]
    tool_rounds: int
    outcome: str


def build_workflow(runner: Any):
    """Compile the per-run graph around the existing streaming model and tools.

    The graph is intentionally stateless across requests: MySQL owns the
    conversation, and no checkpointer or retry policy is involved.
    """
    graph = StateGraph(AgentState)
    graph.add_node("prepare", runner.prepare_node)
    graph.add_node("agent", runner.agent_node)
    graph.add_node("tools", runner.tools_node)
    graph.add_node("finalize", runner.finalize_node)

    graph.add_edge(START, "prepare")
    graph.add_edge("prepare", "agent")
    graph.add_conditional_edges(
        "agent",
        runner.route_after_agent,
        {"tools": "tools", "finalize": "finalize"},
    )
    graph.add_edge("tools", "agent")
    graph.add_edge("finalize", END)
    return graph.compile()
