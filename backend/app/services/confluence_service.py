from sqlalchemy.ext.asyncio import AsyncSession
from app.confluence.search import EnhancedConfluenceSearchService
from app.schemas.chat import ChatRequest
from typing import List, Dict, Any, Optional
from app.db.models import UserPreference, User
from app.services.preference_service import PreferenceService

class ConfluenceService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session
        self.search_service = EnhancedConfluenceSearchService(db_session)
        self.preference_service = PreferenceService(db_session)

    async def search(self, user: User, request: ChatRequest) -> List[Dict[str, Any]]:
        user_preferences = await self.preference_service.get_preferences_by_user_id(user.id)
        
        # TODO: Get user tokens
        user_tokens = {}

        return await self.search_service.smart_search(
            query=request.query,
            user_id=user.id,
            user_preferences=user_preferences,
            user_tokens=user_tokens,
            max_results=request.max_results,
            use_query_expansion=request.use_query_expansion,
            boost_recent=request.boost_recent,
            max_age_days=request.max_age_days,
        )
