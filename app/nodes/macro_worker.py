
from typing import Dict
import os

from langchain_core.messages import AIMessage, SystemMessage, HumanMessage

from app.state import AgentState
from app.prompts import load_prompt
from app.tools.mcp_client import macro_tools
from app.utils.common import get_llm

_SYSTEM_PROMPT = load_prompt("system.txt")


def run(state: AgentState) -> Dict:
    """
    Macro worker with proper tool-calling agent.

    Scope:
    - Interest rates, inflation, central bank stance
    - Macro indicators (CPI, unemployment, GDP) if available in your MCP tools
    - Cross-asset or sector-level context that may influence the ticker(s)

    Constraints:
    - No forecasts presented as certainty
    - No investment recommendations
    - No routing decisions
    """

    tickers = state.get("tickers", [])
    user_input = state.get("user_input", "")

    # Get LLM and tools
    _llm = get_llm()
    tools_list = macro_tools()

    # Get data from tools directly
    tool_results = []
    for tool in tools_list:
        try:
            result = tool.invoke({})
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
                "You are the macroeconomic context worker.\n\n"
                f"Tickers: {', '.join(tickers) if tickers else '(none)'}\n"
                f"User request: {user_input}\n\n"
                f"Available data:\n{tools_context}\n\n"
                "Based on the data provided, provide macro context and sector analysis.\n"
                "Avoid predictions and trading/investment advice."
            )
        ),
    ]

    response = _llm.invoke(messages)
    final_text = response.content if response.content else "No analysis generated"

    return {
        "macro": final_text,
        "last_worker": "macro_worker",
        "messages": state.get("messages", []) + [AIMessage(content="[macro_worker] completed")],
        "final_answer": final_text,
        "macro": final_text,
    }
