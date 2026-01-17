from pydantic import BaseModel
from typing import List, Dict, Optional

class UserPreferenceBase(BaseModel):
    allowed_instances: Optional[List[str]] = []
    allowed_spaces: Optional[Dict[str, List[str]]] = {}
    blocked_instances: Optional[List[str]] = []
    blocked_spaces: Optional[Dict[str, List[str]]] = {}
    max_results: Optional[int] = 10
    default_search_scope: Optional[str] = "all"

class UserPreferenceCreate(UserPreferenceBase):
    pass

class UserPreferenceUpdate(UserPreferenceBase):
    pass

class UserPreference(UserPreferenceBase):
    id: int
    user_id: int

    class Config:
        orm_mode = True
