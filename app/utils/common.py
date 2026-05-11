import os
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
import json
import re

from dotenv import load_dotenv
load_dotenv(override=True)

def get_llm():
    # ---------------------------------------------------------------------
    # Configuration
    # ---------------------------------------------------------------------
    WORKER_MODEL_LOCAL = os.getenv("WORKER_MODEL_LOCAL", os.getenv("WORKER_MODEL_DEFAULT_LOCAL", None))
    WORKER_MODEL_OPENAPI = os.getenv("WORKER_MODEL_OPENAPI", os.getenv("WORKER_MODEL_DEFAULT_OPENAPI", None))
    TEMPERATURE = float(os.getenv("WORKER_TEMPERATURE", "0"))
    
    # ---------------------------------------------------------------------
    # LLM setup
    # ---------------------------------------------------------------------
    use_local_llm = os.getenv("USE_LOCAL_LLM")
    if use_local_llm and use_local_llm.lower() in {"true", "1", "yes"}:
        _llm = ChatOllama(
            model=WORKER_MODEL_LOCAL,
            temperature=TEMPERATURE,
            metadata={"ls_model_name":WORKER_MODEL_LOCAL, "ls_provider": "ollama"}
        )
    else:
        _llm = ChatOpenAI(
            model=WORKER_MODEL_OPENAPI,
            temperature=TEMPERATURE,
            api_key=os.environ.get("OPENAI_API_KEY")
        )

    return _llm  

def get_response_content(raw:str):
    # Extract the data: line (SSE framing)
    match = re.search(r"data:\s*(\{.*\})\s*$", raw, re.S)
    if not match:
        raise ValueError("No JSON data found")

    data_json = match.group(1)

    # Parse outer JSON (JSON‑RPC)
    outer = json.loads(data_json)

    # Extract inner JSON string
    inner_str = outer["result"]["content"][0]["text"]

    # Parse inner JSON (financial data)
    final_json = json.loads(inner_str)

    # Done
    print(final_json.keys())

    return final_json  
