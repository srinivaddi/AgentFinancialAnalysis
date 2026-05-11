from typing import Dict
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from app.state import AgentState
from app.prompts import load_prompt
from app.utils.common import get_llm

_SYSTEM_PROMPT = load_prompt("supervisor.txt")


def run(state: AgentState) -> Dict:
    """
    Supervisor node that analyzes user queries and routes to appropriate workers.

    Analyzes the user input to determine:
    - Which analysis type is needed (fundamentals, technicals, news, macro)
    - Extracts relevant tickers/companies mentioned
    - Routes to the appropriate worker node
    """

    user_input = state.get("user_input", "")
    messages = state.get("messages", [])

    # ---------------------------------------------------------------------
    # LLM analysis for routing decision
    # ---------------------------------------------------------------------
    llm = get_llm()

    routing_messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(
            content=(
                f"Analyze this user query and determine the appropriate analysis type:\n\n"
                f"Query: {user_input}\n\n"
                "Available analysis types:\n"
                "- fundamentals: financial statements, valuation, ratios, balance sheet\n"
                "- technicals: price charts, indicators, trading signals\n"
                "- news: company news, sentiment, market updates\n"
                "- macro: economic indicators, sector analysis, market trends\n\n"
                "Also extract any company tickers or names mentioned.\n\n"
                "Respond with JSON format:\n"
                "{\n"
                '  "analysis_type": "fundamentals|technicals|news|macro",\n'
                '  "tickers": ["TICKER1", "TICKER2"],\n'
                '  "confidence": 0.0-1.0\n'
                "}"
            )
        ),
    ]

    response = llm.invoke(routing_messages)

    # Parse the routing decision (simplified for now)
    analysis_type = "fundamentals"  # Default fallback

    # Simple keyword-based routing for now
    query_lower = user_input.lower()
    if any(word in query_lower for word in ["price", "chart", "technical", "rsi", "macd", "volume"]):
        analysis_type = "technicals"
    elif any(word in query_lower for word in ["news", "sentiment", "article", "press"]):
        analysis_type = "news"
    elif any(word in query_lower for word in ["economy", "gdp", "inflation", "sector", "macro"]):
        analysis_type = "macro"
    else:
        analysis_type = "fundamentals"

    # Extract tickers (very basic extraction)
    import re
    STOPWORDS = {"THE", "FOR", "AND", "WITH", "WHAT", "THIS","THAT", "FROM", "HAVE", "WILL", "IS", "ARE", "IN", "ON", "AT", "BY", "TO", "OF", "A", "AN", "AS", "IT", "THEY", "THEM", "HE", "SHE", "WE", "YOU", "I", "ME", "MY", "YOUR", "HIS", "HER", "OUR", "THEIR", "BE", "DO", "HAS", "HAVE", "WILL", "SHALL", "CAN", "MAY", "MUST", "WOULD", "COULD", "SHOULD", "MIGHT", "ABOUT", "ABOVE", "AFTER", "AGAINST", "ALONG", "AMONG", "AROUND", "BEFORE", "BEHIND", "BELOW", "BENEATH", "BESIDE", "BETWEEN", "BEYOND", "BUT", "BY", "DURING", "EXCEPT", "FOR", "FROM", "INTO", "LIKE", "NEAR", "OF", "OFF", "ON", "ONTO", "OUTSIDE", "OVER", "PAST", "SINCE", "THROUGHOUT", "TOWARD", "UNDERNEATH", "UNTIL", "UPON", "WITHIN", "WITHOUT", "AND", "OR", "IF", "THEN", "ELSE", "WHEN", "WHILE", "WHERE", "HOW", "WHY", "ALL", "ANY", "BOTH", "EACH", "FEW", "MORE", "MOST", "OTHER", "SOME", "SUCH", "NO", "NOR", "NOT", "ONLY", "OWN", "SAME", "SO", "THAN", "TOO", "VERY", "JUST", "EVEN", "ALSO", "HOWEVER", "THEREFORE", "FURTHERMORE", "MOREOVER", "NEVERTHELESS", "NONETHELESS", "INSTEAD", "OTHERWISE", "MEANWHILE", "CONSEQUENTLY", "AS WELL AS", "IN ADDITION TO", "ON THE OTHER HAND", "IN CONTRAST TO"}

    ticker_pattern = r'\b[A-Z]{1,5}\b'  # Simple uppercase word pattern
    normalized_user_input = user_input.upper()
    potential_tickers = re.findall(ticker_pattern, normalized_user_input)
    # Filter for likely tickers after removing stop words
    tickers = [t for t in potential_tickers if t not in STOPWORDS]

    # Update state
    return {
        "messages": messages + [AIMessage(content=f"Routing to {analysis_type} analysis for tickers: {tickers}")],
        "tickers": tickers,
        "current_task": analysis_type,
        "next_node": f"{analysis_type}_worker"
    }


def route(state: AgentState) -> str:
    """
    Route function for conditional edges in the graph.
    Returns the next node name based on the current state.
    
    Termination rule: If a worker has already executed (last_worker is set),
    move to finalize. Otherwise, route to the appropriate worker based on current_task.
    """
    # Termination: If a worker has already executed, go to finalize
    last_worker = state.get("last_worker")
    if last_worker:
        return "finalize"
    
    # Otherwise route to appropriate worker based on analysis type
    worker_map = {
        "fundamentals": "fundamentals_worker",
        "technicals": "technicals_worker",
        "news": "news_worker",
        "macro": "macro_worker"
    }

    analysis_type = state.get("current_task", "")
    if analysis_type in worker_map:
        return worker_map[analysis_type]

    return "finalize"