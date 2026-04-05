from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from app.middleware.auth import get_current_user, require_admin
from app.models.user import User
from app.schemas.user import UserOut, UserUpdate

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    """Any authenticated user can view their own profile."""
    return UserOut.from_doc(current_user)


@router.get("/", response_model=List[UserOut])
async def list_users(_: User = Depends(require_admin)):
    """Admin only: list all users."""
    users = await User.find_all().to_list()
    return [UserOut.from_doc(u) for u in users]


@router.get("/{user_id}", response_model=UserOut)
async def get_user(user_id: str, _: User = Depends(require_admin)):
    """Admin only: get a specific user."""
    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserOut.from_doc(user)


@router.patch("/{user_id}", response_model=UserOut)
async def update_user(user_id: str, payload: UserUpdate, _: User = Depends(require_admin)):
    """Admin only: update user role or status."""
    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    update_data = payload.model_dump(exclude_none=True)
    update_data["updated_at"] = datetime.now(timezone.utc)
    await user.set(update_data)
    return UserOut.from_doc(user)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: str, current_user: User = Depends(require_admin)):
    """Admin only: delete a user."""
    if str(current_user.id) == user_id:
        raise HTTPException(status_code=400, detail="You cannot delete your own account")
    user = await User.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    await user.delete()
