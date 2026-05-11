from typing import Dict, List
from langchain_core.messages import AIMessage

from app.state import AgentState


# ---------------------------------------------------------------------
# Validation rules (simple, explicit, auditable)
# ---------------------------------------------------------------------

REQUIRED_KEYS = {
    "fundamentals_worker": ["fundamentals"],
    "technicals_worker": ["technicals"],
    "news_worker": ["news"],
    "macro_worker": ["macro"],
}


def _missing_keys(state: AgentState, keys: List[str]) -> List[str]:
    return [k for k in keys if not state.get(k)]


# ---------------------------------------------------------------------
# LangGraph node
# ---------------------------------------------------------------------

def run(state: AgentState) -> Dict:
    """
    Validation node.

    Purpose:
    - Ensure worker outputs exist and are non-empty
    - Prevent invalid or partial state from advancing
    - Attach structured validation notes to state
    - NEVER call tools or LLMs

    Control flow decisions are made by the supervisor.
    This node only annotates state.
    """

    last_worker = state.get("last_worker")
    issues: List[str] = []

    if last_worker in REQUIRED_KEYS:
        missing = _missing_keys(state, REQUIRED_KEYS[last_worker])
        if missing:
            issues.append(
                f"Worker '{last_worker}' did not produce required data: {missing}"
            )

    # Additional generic sanity checks
    if not state.get("tickers"):
        issues.append("No tickers identified in state")

    if len(str(state.get("user_input", ""))) < 3:
        issues.append("User input is too short to validate")

    # Build validation outcome
    if issues:
        validation_status = "failed"
        note = "Validation failed. Additional information or retries may be required."
    else:
        validation_status = "passed"
        note = "Validation passed. State appears consistent."

    validation_message = AIMessage(
        content=(
            "[validation]\n"
            f"status: {validation_status}\n"
            f"issues: {issues if issues else 'none'}\n"
            f"note: {note}"
        )
    )

    return {
        "validation": {
            "status": validation_status,
            "issues": issues,
        },
        "messages": state.get("messages", []) + [validation_message],
    }