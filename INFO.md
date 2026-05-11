## Project Architecture Overview

This is a **LangGraph-based financial analysis agent** with a multi-worker architecture. Here's how everything fits together:

### 🏗️ **Core Architecture**

**StateGraph Flow:**
```
User Input → Supervisor → Worker Nodes → Validation → Supervisor → Finalize → Answer
```

### 📁 **Key Components**

#### **1. Entry Point (main.py)**
- **Purpose**: CLI interface that collects user questions and invokes the compiled graph
- **Flow**: Takes user input → calls `app.invoke()` → displays final answer
- **State**: Passes initial state with `messages`, `user_input`, `tickers`, `tasks`

#### **2. Graph Definition (agent.py)**
- **Purpose**: Defines the LangGraph workflow with nodes and edges
- **Nodes**: `supervisor`, `fundamentals_worker`, `technicals_worker`, `news_worker`, `macro_worker`, `validate`, `finalize`
- **Flow**: Supervisor routes to appropriate workers, workers validate, loop back to supervisor, then finalize
- **State**: Uses `AgentState` TypedDict with conversation history, extracted entities, and worker outputs

#### **3. Supervisor Node (supervisor.py)**
- **Purpose**: Orchestrates the workflow - analyzes user input, extracts tickers, plans tasks, routes to workers
- **Logic**: Uses LLM to understand queries and decide which analysis type is needed
- **Routing**: Returns node names like `"fundamentals_worker"`, `"technicals_worker"`, etc.

#### **4. Worker Nodes (nodes directory)**
- **fundamentals_worker.py**: Financial statements, valuation metrics, ratios
- **`technicals_worker.py`**: Price charts, technical indicators, patterns  
- **`news_worker.py`**: Market news, sentiment analysis
- **`macro_worker.py`**: Economic indicators, market trends
- **Purpose**: Each specializes in one analysis domain using MCP tools

#### **5. Validation Node (validate.py)**
- **Purpose**: Checks worker outputs for completeness and quality before returning to supervisor

#### **6. Finalize Node (finalize.py)**
- **Purpose**: Synthesizes all worker outputs into final answer for user

#### **7. State Management (state.py)**
- **Purpose**: Defines `AgentState` TypedDict with all fields used across nodes
- **Fields**: `messages`, `user_input`, `tickers`, `tasks`, `next`, worker outputs, `final_answer`

#### **8. Tools & Utils**
- **mcp_client.py**: MCP server connections for data retrieval
- **common.py**: LLM configuration (OpenAI/Ollama)
- **logging.py**: Logging utilities

### 🚀 **How to Run**

#### **Prerequisites**
```powershell
# Install UV package manager
pip install uv

# Install dependencies
uv sync
```

#### **Environment Variables**
Create .env file or set variables:
```powershell
# LLM Configuration
OPENAI_API_KEY=your-openai-key
USE_LOCAL_LLM=false  # or true for Ollama
WORKER_MODEL_OPENAPI=gpt-4o-mini
WORKER_MODEL_LOCAL=mistral-nemo:latest
WORKER_TEMPERATURE=0

# MCP Server Configuration (if using external data)
MCP_GRAPH_ENDPOINT=https://your-mcp-server.example.com/graph/query
MCP_API_KEY=your-mcp-key
MCP_GRAPH_NAME=financial-analysis

# Agent Configuration
MAX_TICKERS=5
```

#### **Run the Agent**
```powershell
uv run financial-analysis-agent
```

**Example Interaction:**
```
Financial Analysis Agent
Type a question about corporate finance, cash flow, KPIs, or risk assessment.
(Type 'exit' to quit)

Your question: Analyze AAPL fundamentals and technicals

Answer: [Comprehensive analysis combining fundamentals and technicals]
```

### 🧪 **How to Test**

#### **Unit Tests (unit)**
```powershell
# Test individual components
uv run python -m pytest tests/unit/ -v

# Example test files to create:
# - test_state.py: Test AgentState structure
# - test_supervisor.py: Test routing logic
# - test_workers.py: Test individual worker outputs
```

#### **Integration Tests (integration)**
```powershell
# Test full graph execution
uv run python -m pytest tests/integration/ -v

# Example test files to create:
# - test_graph.py: Test complete agent workflow
# - test_mcp_integration.py: Test MCP server connections
```

#### **Manual Testing**
```powershell
# Test with sample queries
uv run financial-analysis-agent

# Test specific components
uv run python -c "from app.agent import app; result = app.invoke({'messages': [], 'user_input': 'test'}); print(result)"
```

### 🔧 **Development Workflow**

1. **Modify Nodes**: Edit worker logic in nodes
2. **Update State**: Add fields to `AgentState` in state.py  
3. **Change Flow**: Modify graph edges in agent.py
4. **Add Tools**: Extend MCP tools in mcp_client.py
5. **Test Changes**: Run tests and manual verification

### 📊 **Data Flow**

1. **User Query** → main.py → Initial state
2. **Supervisor** → Analyzes query → Extracts tickers/tasks → Routes to worker
3. **Worker** → Uses MCP tools → Produces analysis → Returns to supervisor
4. **Validation** → Checks quality → Back to supervisor if needed
5. **Loop** → Supervisor decides next step or finalizes
6. **Finalize** → Synthesizes all outputs → Final answer to user

### 🎯 **Key Features**

- **Multi-worker architecture**: Specialized analysis domains
- **MCP integration**: External data sources via REST/stdio
- **LLM flexibility**: OpenAI or local Ollama models
- **State persistence**: MemorySaver for conversation history
- **Modular design**: Easy to extend with new workers/tools
- **Validation loop**: Ensures quality before finalizing

The project is well-structured for complex financial analysis workflows with proper separation of concerns and extensibility! 🎉