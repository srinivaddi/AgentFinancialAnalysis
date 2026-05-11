from typing import Dict
from langchain_core.messages import AIMessage, SystemMessage, HumanMessage

from app.state import AgentState
from app.tools.mcp_client import technicals_tools
from app.prompts import load_prompt
from app.utils.common import get_llm


_SYSTEM_PROMPT = load_prompt("system.txt")


def run(state: AgentState) -> Dict:
    """
    Technicals worker with proper tool-calling agent.

    Scope:
    - Price trends
    - Momentum indicators
    - Support / resistance
    - Volatility observations

    This worker does NOT:
    - Predict future prices
    - Issue buy/sell signals
    - Decide routing
    """

    tickers = state.get("tickers", [])
    user_input = state.get("user_input", "")

    # Get LLM and tools
    _llm = get_llm()
    tools_list = technicals_tools()

    # Get data from tools directly
    tool_results = []
    for tool in tools_list:
        try:
            result = tool.invoke({"ticker": tickers[0] if tickers else "AAPL"})
            tool_results.append(f"{tool.name}: {result}")
        except Exception as e:
            tool_results.append(f"{tool.name}: Error - {str(e)}")

    # Prepare context from tool results
    tools_context = "\n".join(tool_results) if tool_results else "No tool data retrieved"

    # Use LLM to synthesize analysis
    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(
            content=(
                "You are the technical analysis worker.\n\n"
                f"Tickers: {', '.join(tickers)}\n"
                f"User request: {user_input}\n\n"
                f"Available data:\n{tools_context}\n\n"
                "Based on the data provided, describe observed technical patterns.\n"
                "Avoid predictions and trading advice."
            )
        ),
    ]

    response = _llm.invoke(messages)
    final_text = response.content if response.content else "No analysis generated"

    return {
        "technicals": final_text,
        "last_worker": "technicals_worker",
        "messages": state.get("messages", []) + [
            AIMessage(content="[technicals_worker] completed")
        ],
        "final_answer": final_text,
        "technicals": final_text,
    }