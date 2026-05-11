from typing import Dict
import os

from langchain_core.messages import AIMessage, SystemMessage, HumanMessage

from app.state import AgentState
from app.prompts import load_prompt
from app.tools.mcp_client import news_tools
from app.utils.common import get_llm


MODEL = os.getenv("WORKER_MODEL", "claude-3-5-sonnet")
TEMPERATURE = float(os.getenv("WORKER_TEMPERATURE", "0"))

_SYSTEM_PROMPT = load_prompt("system.txt")


def run(state: AgentState) -> Dict:
    """
    News / Events / Sentiment worker with proper tool-calling agent.

    Scope:
    - Recent headlines and events impacting the ticker(s)
    - Earnings releases, guidance changes, regulatory items
    - Sentiment signals (if your MCP server provides them)
    - Qualitative risk drivers

    Constraints:
    - Do not predict prices or returns
    - Do not issue investment recommendations
    - Do not decide routing
    """

    tickers = state.get("tickers", [])
    user_input = state.get("user_input", "")

    # Get LLM and tools
    _llm = get_llm()
    tools_list = news_tools()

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
                "You are the news/events analysis worker.\n\n"
                f"Tickers: {', '.join(tickers) if tickers else '(none)'}\n"
                f"User request: {user_input}\n\n"
                f"Available data:\n{tools_context}\n\n"
                "Based on the data provided, produce a concise, evidence-based summary.\n"
                "Avoid predictions and trading/investment advice."
            )
        ),
    ]

    response = _llm.invoke(messages)
    final_text = response.content if response.content else "No analysis generated"

    return {
        "news": final_text,
        "last_worker": "news_worker",
        "messages": state.get("messages", []) + [AIMessage(content="[news_worker] completed")],
        "final_answer": final_text,
        "news": final_text,
    }