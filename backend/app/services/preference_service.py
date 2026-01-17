from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import UserPreference
from app.schemas.preferences import UserPreferenceCreate, UserPreferenceUpdate
from sqlalchemy.future import select
from typing import Optional

class PreferenceService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def get_preferences_by_user_id(self, user_id: int) -> Optional[UserPreference]:
        result = await self.db_session.execute(select(UserPreference).filter(UserPreference.user_id == user_id))
        return result.scalars().first()

    async def create_preferences(self, user_id: int, preferences: UserPreferenceCreate) -> UserPreference:
        db_preferences = UserPreference(**preferences.dict(), user_id=user_id)
        self.db_session.add(db_preferences)
        await self.db_session.commit()
        await self.db_session.refresh(db_preferences)
        return db_preferences

    async def update_preferences(self, user_id: int, preferences: UserPreferenceUpdate) -> Optional[UserPreference]:
        db_preferences = await self.get_preferences_by_user_id(user_id)
        if not db_preferences:
            return None
        
        update_data = preferences.dict(exclude_unset=True)
        
        for key, value in update_data.items():
            setattr(db_preferences, key, value)
            
        await self.db_session.commit()
        await self.db_session.refresh(db_preferences)
        return db_preferences
