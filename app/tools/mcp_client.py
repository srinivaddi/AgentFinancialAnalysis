from langchain.tools import tool
from mcp_graph_client import MCPGraphClient

# Global client instance
_mcp_client = MCPGraphClient()


@tool
def get_fundamentals_data(ticker: str) -> str:
    """Get fundamental financial data for a company ticker."""
    result = _mcp_client.query_fundamentals(ticker)
    if result.success:
        return _mcp_client._format_response(result.data)
    else:
        return f"Error fetching fundamentals: {result.error}"


@tool
def get_technical_data(ticker: str) -> str:
    """Get technical indicators and price data for a ticker."""
    result = _mcp_client.query_technicals(ticker)
    if result.success:
        return _mcp_client._format_response(result.data)
    else:
        return f"Error fetching technicals: {result.error}"


@tool
def get_news_data(ticker: str) -> str:
    """Get news and sentiment data for a company ticker."""
    result = _mcp_client.query_news(ticker)
    if result.success:
        return _mcp_client._format_response(result.data)
    else:
        return f"Error fetching news: {result.error}"


@tool
def get_macro_data(sector: str = "") -> str:
    """Get macroeconomic indicators and data."""
    result = _mcp_client.query_macro(sector if sector else None)
    if result.success:
        return _mcp_client._format_response(result.data)
    else:
        return f"Error fetching macro data: {result.error}"


def fundamentals_tools():
    """Return tools for fundamental analysis."""
    return [get_fundamentals_data]


def technicals_tools():
    """Return tools for technical analysis."""
    return [get_technical_data]


def news_tools():
    """Return tools for news analysis."""
    return [get_news_data]


def macro_tools():
    """Return tools for macroeconomic analysis."""
    return [get_macro_data]