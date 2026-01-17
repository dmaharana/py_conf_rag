from pydantic import BaseModel
from typing import List, Dict, Any

class ChatRequest(BaseModel):
    query: str
    max_results: int = 10
    use_query_expansion: bool = False
    boost_recent: bool = True
    max_age_days: int = 365

class ChatResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]]
    metadata: Dict[str, Any]
