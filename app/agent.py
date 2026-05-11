# # app/agent.py
# from langgraph.graph import StateGraph
# from app.state import AgentState
# from app.nodes import supervisor, worker, finalize

# def build_graph():
#     graph = StateGraph(AgentState)
#     graph.add_node("supervisor", supervisor.run)
#     graph.add_node("worker", worker.run)
#     graph.add_node("finalize", finalize.run)

#     graph.set_entry_point("supervisor")
#     graph.add_edge("supervisor", "worker")
#     graph.add_edge("worker", "finalize")

#     return graph

# graph = build_graph()

##--------------------------------------------------------------------------------------

# from langgraph.graph import StateGraph, START, END
# from app.state import AgentState
# from app.nodes import supervisor, fundamentals_worker, technicals_worker, news_worker, macro_worker, finalize

# graph = StateGraph(AgentState)

# graph.add_node("supervisor", supervisor.run)
# graph.add_node("fundamentals_worker", fundamentals_worker.run)
# graph.add_node("technicals_worker", technicals_worker.run)
# graph.add_node("news_worker", news_worker.run)
# graph.add_node("macro_worker", macro_worker.run)
# graph.add_node("finalize", finalize.run)

# graph.add_edge(START, "supervisor")

# graph.add_conditional_edges(
#     "supervisor",
#     supervisor.route,
#     {
#         "fundamentals_worker": "fundamentals_worker",
#         "technicals_worker": "technicals_worker",
#         "news_worker": "news_worker",
#         "macro_worker": "macro_worker",
#         "finalize": "finalize",
#     },
# )

# # After any worker, go back to supervisor
# for node in ["fundamentals_worker", "technicals_worker", "news_worker", "macro_worker"]:
#     graph.add_edge(node, "supervisor")

# graph.add_edge("finalize", END)

# app = graph.compile()

##--------------------------------------------------------------------------------------

from typing import Annotated, List, Optional, TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver

from app.nodes import supervisor, supervisor_route
from app.nodes.validate import run as validate_run
from app.nodes.finalize import run as finalize_run
from app.nodes.fundamentals_worker import run as fundamentals_run
from app.nodes.technicals_worker import run as technicals_run
from app.nodes.news_worker import run as news_run
from app.nodes.macro_worker import run as macro_run


# ---------------------------------------------------------------------
# Agent State (minimal fields used across nodes)
# ---------------------------------------------------------------------

class AgentState(TypedDict, total=False):
    # Conversation trace
    messages: Annotated[list, add_messages]

    # User request
    user_input: str

    # Extracted entities & planning hints
    tickers: List[str]
    tasks: List[str]

    # Supervisor routing
    next: str
    last_worker: str

    # Worker outputs
    fundamentals: str
    technicals: str
    news: str
    macro: str

    # Validation outcome
    validation: dict

    # Final output
    final_answer: str


# ---------------------------------------------------------------------
# Build Graph
# ---------------------------------------------------------------------

def build_graph():
    g = StateGraph(AgentState)

    # Nodes
    g.add_node("supervisor", supervisor)
    g.add_node("fundamentals_worker", fundamentals_run)
    g.add_node("technicals_worker", technicals_run)
    g.add_node("news_worker", news_run)
    g.add_node("macro_worker", macro_run)
    g.add_node("validate", validate_run)
    g.add_node("finalize", finalize_run)

    # Entry
    g.add_edge(START, "supervisor")

    # Supervisor routes to a worker or finalize
    g.add_conditional_edges(
        "supervisor",
        supervisor_route,   # returns node name or finalize
        {
            "fundamentals_worker": "fundamentals_worker",
            "technicals_worker": "technicals_worker",
            "news_worker": "news_worker",
            "macro_worker": "macro_worker",
            "finalize": "finalize",
        },
    )

    # After each worker, validate, then return to supervisor
    g.add_edge("fundamentals_worker", "validate")
    g.add_edge("technicals_worker", "validate")
    g.add_edge("news_worker", "validate")
    g.add_edge("macro_worker", "validate")
    g.add_edge("validate", "supervisor")

    # Finalize ends
    g.add_edge("finalize", END)

    return g


# ---------------------------------------------------------------------
# Export compiled app
# ---------------------------------------------------------------------

checkpointer = MemorySaver()
graph = build_graph()
app = graph.compile(checkpointer=checkpointer)