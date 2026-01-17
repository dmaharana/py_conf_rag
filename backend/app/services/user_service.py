from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import User
from app.schemas.user import UserUpdate
from sqlalchemy.future import select
from typing import Optional

class UserService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def get_user_by_email(self, email: str) -> Optional[User]:
        result = await self.db_session.execute(select(User).filter(User.email == email))
        return result.scalars().first()

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        result = await self.db_session.execute(select(User).filter(User.id == user_id))
        return result.scalars().first()

    async def update_user(self, user_id: int, user_update: UserUpdate) -> Optional[User]:
        user = await self.get_user_by_id(user_id)
        if not user:
            return None
        
        update_data = user_update.dict(exclude_unset=True)
        
        for key, value in update_data.items():
            setattr(user, key, value)
            
        await self.db_session.commit()
        await self.db_session.refresh(user)
        return user
