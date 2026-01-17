from pydantic import BaseModel
from typing import List, Optional

class ConfluencePage(BaseModel):
    id: str
    title: str
    url: str
    space: str
    excerpt: str

class ConfluenceSearchRequest(BaseModel):
    query: str
    spaces: Optional[List[str]] = None
    max_results: int = 10
