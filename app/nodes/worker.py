from typing import Dict, List, Optional
import os

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    AIMessage,
)
from langchain_core.runnables import Runnable

from app.state import AgentState
from app.prompts import load_prompt

from app.utils.common import get_llm


# Each concrete worker should set this in state before calling `run`
# Example: "fundamentals_worker", "technicals_worker", etc.
STATE_OUTPUT_KEY = "worker_result"


# ---------------------------------------------------------------------
# LLM fetch
# ---------------------------------------------------------------------
_llm = get_llm()

_SYSTEM_PROMPT = load_prompt("system.txt")


# ---------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------

def _format_context(
    tickers: List[str],
    tasks: List[str],
    upstream_state: Dict,
) -> str:
    """
    Build a minimal, non-hallucination-prone context block for the worker.
    """
    lines = []

    if tickers:
        lines.append(f"Tickers: {', '.join(tickers)}")

    if tasks:
        lines.append(f"Tasks / focus areas: {', '.join(tasks)}")

    # Include only safe, explicitly-provided upstream context
    for key in ["fundamentals", "technicals", "news", "macro"]:
        if upstream_state.get(key):
            lines.append(f"\nExisting {key} context:\n{upstream_state[key]}")

    return "\n".join(lines) if lines else "No additional context provided."


# ---------------------------------------------------------------------
# LangGraph node
# ---------------------------------------------------------------------

def run(state: AgentState) -> Dict:
    """
    Generic worker node.

    Responsibilities:
    - Perform domain-specific analysis using allowed tools (if any)
    - NEVER decide control flow
    - NEVER make final recommendations
    - ONLY write results into state
    """

    user_input: str = state.get("user_input", "")
    tickers: List[str] = state.get("tickers", [])
    tasks: List[str] = state.get("tasks", [])
    worker_name: Optional[str] = state.get("last_worker")

    if not worker_name:
        raise RuntimeError("Worker invoked without 'last_worker' set in state.")

    # Build execution context
    context_block = _format_context(
        tickers=tickers,
        tasks=tasks,
        upstream_state=state,
    )

    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(
            content=(
                f"You are executing the role: {worker_name}\n\n"
                f"User request:\n{user_input}\n\n"
                f"Context:\n{context_block}\n\n"
                "Produce only domain-specific analysis. "
                "Do not route, do not summarize globally, "
            )
        )
    ]