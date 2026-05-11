from typing import TypedDict, Optional, List

class AgentState(TypedDict):
    user_input: str
    plan: Optional[str]
    intermediate: Optional[dict]
    final_answer: Optional[str]
    fundamentals: Optional[str]
    technicals: Optional[str]
    macro: Optional[str]
    news: Optional[str]
    current_task: str
    tickers: List[str]
    last_worker: str  
    