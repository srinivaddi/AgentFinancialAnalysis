from typing import Dict
from app.state import AgentState
from langchain_core.messages import AIMessage

def run(state: AgentState) -> Dict:
    """
    Final synthesis node.

    Responsibilities:
    - Combine worker outputs into a coherent, neutral summary
    - Clearly separate facts from interpretation
    - Avoid speculation, forecasts, or recommendations
    - Produce a professional, audit-friendly explanation

    This node must NOT:
    - Call tools
    - Introduce new facts
    - Change control flow
    """

    fundamentals = state.get("fundamentals")
    technicals = state.get("technicals")
    news = state.get("news")
    macro = state.get("macro")

    sections = []

    if fundamentals:
        sections.append(
            "Fundamental Overview:\n"
            f"{fundamentals}"
        )

    if technicals:
        sections.append(
            "Technical Snapshot:\n"
            f"{technicals}"
        )

    if news:
        sections.append(
            "Recent Developments:\n"
            f"{news}"
        )

    if macro:
        sections.append(
            "Macro Context:\n"
            f"{macro}"
        )

    if not sections:
        final_text = (
            "No sufficient data was available to provide a meaningful analysis. "
            "Additional information is required."
        )
    else:
        final_text = (
            "Summary\n"
            "----------------\n"
            + "\n\n".join(sections)
            + "\n\n"
            "Notes:\n"
            "- This summary is descriptive and based only on available inputs.\n"
            "- No predictions or investment recommendations are made.\n"
            "- Interpretations may change as new data becomes available."
        )

    return {
        "final_answer": final_text,
        "messages": [AIMessage(content=final_text)]
    }