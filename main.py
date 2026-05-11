import os
import uuid
from typing import Any, Optional
from langchain_core.messages import HumanMessage
from dotenv import load_dotenv

from app.agent import app

load_dotenv(override=True)


def main():
    print("Financial Analysis Agent")
    print("Type a question about corporate finance, cash flow, KPIs, or risk assessment.")
    print("(Type 'exit' to quit)\n")
    
    # Generate unique session ID for this run
    session_id = str(uuid.uuid4())

    while True:
        query = input("Your question: ").strip()
        if not query or query.lower() in {"exit", "quit"}:
            break

        try:
            # Invoke the compiled graph with user input
            initial_state = {
                "messages": [HumanMessage(content=query)],
                "user_input": query,
                "final_answer": None,   
                "tickers": [],
                "tasks": [],
                "last_worker": "",
            }
            
            result = app.invoke(initial_state,
                                config={"configurable": {"thread_id": session_id}}
                               )
            
            # Extract final answer from graph output
            answer = result.get("final_answer", "No response generated")
            print(f"\nAnswer: {answer}\n")
            
        except Exception as error:
            print(f"Error: {error}\n")


if __name__ == "__main__":
    main()
