# Financial Analysis Agent

A simple Python agent using LangChain and an MCP graph server for reasoning over financial queries.

## What it does

- uses `langchain` and an LLM (OpenAI by default)
- calls an MCP graph endpoint via REST to fetch structured graph results
- uses the LLM to interpret user queries and decide when to query the graph

## Setup

1. Create a Python environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install UV and project dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install uv
uv install
```

3. Configure environment variables:

```powershell
$env:OPENAI_API_KEY = "your-openai-key"
$env:MCP_API_KEY = "your-mcp-api-key"
$env:MCP_GRAPH_ENDPOINT = "https://your-mcp-server.example.com/graph/query"
$env:MCP_GRAPH_NAME = "financial-analysis"
```

## Run

```powershell
uv run financial-analysis-agent
```

## Notes

- `main.py` creates a LangChain agent with a custom MCP graph tool.
- The agent uses the graph client for structured data retrieval and the LLM for reasoning.
