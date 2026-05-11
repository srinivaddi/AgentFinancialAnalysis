"""
MCP HTTP Client for calling FastMCP tools over Streamable HTTP.
Replaces graph-query REST calls with MCP JSON-RPC lifecycle + tools/call.

This client:
- Initializes an MCP session (initialize + notifications/initialized)
- Caches Mcp-Session-Id
- Calls tools via method="tools/call" params={name, arguments}

Env vars:
- MCP_HTTP_ENDPOINT: e.g. http://127.0.0.1:8000/mcp
- MCP_API_KEY: optional Bearer token
- FastMCP HTTP server exposes tools via MCP JSON‑RPC over Streamable HTTP so 
-       to access them we need this code 
"""

import os
import time
import requests
from typing import Dict, Any, Optional
from dataclasses import dataclass
from app.utils.common import get_response_content

@dataclass
class GraphQueryResult:
    """Structured result from MCP tool call."""
    success: bool
    data: Any
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class MCPGraphClient:
    """
    Client for querying FastMCP servers via Streamable HTTP.
    Uses MCP JSON-RPC methods: initialize, notifications/initialized, tools/list, tools/call.
    """

    def __init__(
        self,
        endpoint: Optional[str] = None,
        api_key: Optional[str] = None,
        client_name: str = "mcp-graph-client",
        client_version: str = "1.0.0",
        timeout: int = 30,
    ):
        self.endpoint = endpoint or os.environ.get("MCP_HTTP_ENDPOINT") or os.environ.get("MCP_GRAPH_ENDPOINT")
        self.api_key = api_key or os.environ.get("MCP_API_KEY")
        self.client_name = client_name
        self.client_version = client_version
        self.timeout = timeout

        self._session = requests.Session()
        self._mcp_session_id: Optional[str] = None
        self._mcp_session_ts: float = 0.0

        # # Postman/REST clients can hang if server chooses SSE streaming.
        # # Force JSON response by default.
        # self._accept_header = "application/json"

    # ---------------------------------------------------------------------
    # Public "domain" queries (map to your FastMCP tools)
    # ---------------------------------------------------------------------

    def query_fundamentals(self, ticker: str) -> GraphQueryResult:
        """
        Fundamentals: pull key fundamentals using your FastMCP tools.
        Maps to tools you already defined: get_stock_info, get_income_stmt, get_balance_sheet, get_cashflow, get_recommendations
        """
        meta = {"analysis_type": "fundamentals", "ticker": ticker.upper()}
        try:
            info = self.call_tool("get_stock_info", {"ticker": ticker})
            income = self.call_tool("get_income_stmt", {"ticker": ticker, "as_dict": True})
            balance = self.call_tool("get_balance_sheet", {"ticker": ticker, "as_dict": True})
            cashflow = self.call_tool("get_cashflow", {"ticker": ticker, "as_dict": True})
            recs = self.call_tool("get_recommendations", {"ticker": ticker, "as_dict": True})

            if not (info.success and income.success and balance.success and cashflow.success and recs.success):
                errors = [r.error for r in [info, income, balance, cashflow, recs] if not r.success]
                return GraphQueryResult(False, None, error="; ".join(errors), metadata=meta)

            return GraphQueryResult(
                True,
                data={
                    "stock_info": info.data,
                    "income_statement": income.data,
                    "balance_sheet": balance.data,
                    "cashflow": cashflow.data,
                    "recommendations": recs.data,
                },
                metadata=meta,
            )
        except Exception as e:
            return GraphQueryResult(False, None, error=str(e), metadata=meta)

    def query_technicals(self, ticker: str) -> GraphQueryResult:
        """
        Technicals: uses your FastMCP differentiator tool.
        Maps to: get_technical_indicators and optionally history
        """
        meta = {"analysis_type": "technicals", "ticker": ticker.upper()}
        tech = self.call_tool("get_technical_indicators", {"ticker": ticker, "period": "3mo"})
        if not tech.success:
            return GraphQueryResult(False, None, error=tech.error, metadata=meta)
        return GraphQueryResult(True, tech.data, metadata=meta)

    def query_news(self, ticker: str) -> GraphQueryResult:
        """
        News: maps to get_news_wrapper
        """
        meta = {"analysis_type": "news", "ticker": ticker.upper()}
        news = self.call_tool("get_news_wrapper", {"ticker": ticker, "count": 10})
        if not news.success:
            return GraphQueryResult(False, None, error=news.error, metadata=meta)
        return GraphQueryResult(True, news.data, metadata=meta)

    def query_macro(self, market: str = "US") -> GraphQueryResult:
        """
        Macro: maps to get_market_summary or get_market_status
        """
        meta = {"analysis_type": "macro", "market": market}
        summary = self.call_tool("get_market_summary", {"market": market})
        if not summary.success:
            return GraphQueryResult(False, None, error=summary.error, metadata=meta)
        return GraphQueryResult(True, summary.data, metadata=meta)

    # ---------------------------------------------------------------------
    # Core MCP operations
    # ---------------------------------------------------------------------

    def call_tool(self, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> GraphQueryResult:
        """
        Call an MCP tool via method=tools/call params={name, arguments}.
        """
        if not self.endpoint:
            return GraphQueryResult(False, None, error="MCP_HTTP_ENDPOINT not configured.", metadata={"tool": tool_name})

        # Ensure handshake completed
        ok = self._ensure_initialized()
        if not ok.success:
            return ok

        payload = {
            "jsonrpc": "2.0",
            "id": int(time.time() * 1000),
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments or {}
            }
        }

        try:
            t0 = time.time()
            resp = self._post(payload, include_session=True)
            elapsed = time.time() - t0

            # MCP JSON-RPC error
            if "error" in resp.decode("utf-8"):
                return GraphQueryResult(
                    False,
                    None,
                    error=f"{resp['error'].get('message', 'MCP error')}",
                    metadata={"tool": tool_name, "seconds": elapsed, "mcp_error": resp["error"]},
                )

            # MCP result shape typically includes content blocks
            # result = resp.get("result")
            # resp_dict = json.loads(resp.decode("utf-8"))
            # result = resp_dict.get("result")
            result = get_response_content(resp.decode("utf-8"))

            return GraphQueryResult(
                True,
                data=result,
                metadata={"tool": tool_name, "seconds": elapsed},
            )
        except requests.RequestException as e:
            return GraphQueryResult(False, None, error=str(e), metadata={"tool": tool_name})
        except Exception as e:
            return GraphQueryResult(False, None, error=str(e), metadata={"tool": tool_name})

    def list_tools(self) -> GraphQueryResult:
        """
        List available tools via method=tools/list.
        """
        ok = self._ensure_initialized()
        if not ok.success:
            return ok

        payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
        try:
            resp = self._post(payload, include_session=True)
            if "error" in resp:
                return GraphQueryResult(False, None, error=resp["error"].get("message"), metadata={"op": "tools/list"})
            return GraphQueryResult(True, resp.get("result"), metadata={"op": "tools/list"})
        except Exception as e:
            return GraphQueryResult(False, None, error=str(e), metadata={"op": "tools/list"})

    # ---------------------------------------------------------------------
    # Handshake helpers
    # ---------------------------------------------------------------------

    def _ensure_initialized(self) -> GraphQueryResult:
        """
        Ensure we have a valid session ID by performing initialize + notifications/initialized.
        """
        # Reuse existing session id (simple cache)
        if self._mcp_session_id and (time.time() - self._mcp_session_ts) < 3600:
            return GraphQueryResult(True, {"session": self._mcp_session_id}, metadata={"op": "reuse_session"})

        # 1) initialize must include params (protocolVersion, capabilities, clientInfo) [1](https://www.msn.com/en-us/news/other/mastering-llm-grounding-for-accurate-ai-answers/gm-GM6D46ADDE)
        init_payload = {
            "jsonrpc": "2.0",
            "id": 0,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-03-26",
                "capabilities": {
                    "tools": {},
                    "resources": {},
                    "prompts": {}
                },
                "clientInfo": {
                    "name": self.client_name,
                    "version": self.client_version
                }
            }
        }

        try:
            resp, headers = self._post_with_headers(init_payload, include_session=False)
            if "error" in resp.decode("utf-8"):
                # Fallback: some servers expect older protocol version; try one more commonly used version.
                init_payload["params"]["protocolVersion"] = "2024-11-05"
                resp, headers = self._post_with_headers(init_payload, include_session=False)
                if "error" in resp:
                    return GraphQueryResult(False, None, error=resp["error"].get("message", "initialize failed"),
                                           metadata={"op": "initialize", "error": resp["error"]})

            # session id is returned in header on stateful servers
            session_id = (
                headers.get("Mcp-Session-Id")
                or headers.get("mcp-session-id")
                or headers.get("MCP-SESSION-ID")
            )
            if not session_id:
                return GraphQueryResult(False, None, error="Initialize succeeded but no Mcp-Session-Id header returned.",
                                       metadata={"op": "initialize"})

            self._mcp_session_id = session_id
            self._mcp_session_ts = time.time()

            # 2) notifications/initialized is required after initialize [1](https://www.msn.com/en-us/news/other/mastering-llm-grounding-for-accurate-ai-answers/gm-GM6D46ADDE)
            init_done = {"jsonrpc": "2.0", "method": "notifications/initialized"}
            resp2 = self._post(init_done, include_session=True)
            if "error" in resp2.decode("utf-8"):
                return GraphQueryResult(False, None, error=resp2["error"].get("message", "initialized notification failed"),
                                       metadata={"op": "notifications/initialized", "error": resp2["error"]})

            return GraphQueryResult(True, {"session": session_id}, metadata={"op": "initialize_ok"})

        except Exception as e:
            return GraphQueryResult(False, None, error=str(e), metadata={"op": "initialize_exception"})

    # ---------------------------------------------------------------------
    # HTTP helpers
    # ---------------------------------------------------------------------

    def _base_headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            # "Accept": self._accept_header,
            # "Accept": "*/*",  # Accept any response type
            "Accept": "application/json, text/event-stream",
            "User-Agent": "mcp-financial-client/1.0"
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _post(self, payload: Dict[str, Any], include_session: bool) -> Dict[str, Any]:
        resp, _headers = self._post_with_headers(payload, include_session=include_session)
        return resp

    def _post_with_headers(self, payload: Dict[str, Any], include_session: bool):
        headers = self._base_headers()
        if include_session and self._mcp_session_id:
            headers["Mcp-Session-Id"] = self._mcp_session_id

        r = self._session.post(self.endpoint, json=payload, headers=headers, timeout=self.timeout)
        r.raise_for_status()
        # return r.json(), r.headers
        return r.content, r.headers

    def _format_response(self, data: Any) -> str:
        """Format graph response into readable text."""
        if not data:
            return "No graph data returned."

        if isinstance(data, dict):
            # Format structured data
            formatted = []
            for key, value in data.items():
                if isinstance(value, list) and value:
                    formatted.append(f"{key}: {len(value)} items")
                    # Show first few items as examples
                    for i, item in enumerate(value[:3]):
                        if isinstance(item, dict):
                            formatted.append(f"  {i+1}. {item.get('name', item.get('ticker', str(item)))}")
                else:
                    formatted.append(f"{key}: {value}")
            return "\n".join(formatted)

        return str(data)

# Singleton instance for use across nodes
_default_client: Optional[MCPGraphClient] = None


def get_mcp_client() -> MCPGraphClient:
    global _default_client
    if _default_client is None:
        _default_client = MCPGraphClient()
    return _default_client