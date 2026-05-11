from typing import Dict
from langchain_core.messages import AIMessage, SystemMessage, HumanMessage

from app.state import AgentState
from app.tools.mcp_client import fundamentals_tools
from app.prompts import load_prompt
from app.utils.common import get_llm

_SYSTEM_PROMPT = load_prompt("system.txt")


def run(state: AgentState) -> Dict:
    """
    Fundamentals worker with proper tool-calling agent.

    Scope:
    - Financial statements
    - Valuation metrics
    - Balance sheet / cash flow analysis
    - Ratio interpretation

    This worker does NOT:
    - Predict prices
    - Make investment recommendations
    - Decide control flow
    """

    tickers = state.get("tickers", [])
    user_input = state.get("user_input", "")

    # Get LLM and tools
    _llm = get_llm()
    tools_list = fundamentals_tools()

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
                "You are the fundamentals analysis worker.\n\n"
                f"Tickers: {', '.join(tickers)}\n"
                f"User request: {user_input}\n\n"
                f"Available data:\n{tools_context}\n\n"
                "Based on the data provided, produce a descriptive fundamental analysis.\n"
                "No forecasts, no recommendations."
            )
        ),
    ]

    response = _llm.invoke(messages)
    final_text = response.content if response.content else "No analysis generated"

    return {
        "fundamentals": final_text,
        "last_worker": "fundamentals_worker",
        "messages": state.get("messages", []) + [
            AIMessage(content=f"[fundamentals_worker] completed")
        ],
        "final_answer": final_text,
        "fundamentals": final_text,
    }