from fastapi import APIRouter, Depends
from app.core.deps import get_current_user
from app.schemas.user import User
from app.db.models import User as UserModel

router = APIRouter()

@router.get("/me", response_model=User)
def read_users_me(
    current_user: UserModel = Depends(get_current_user),
):
    """
    Get current user.
    """
    return current_user
