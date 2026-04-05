from typing import List, Optional

from fastapi import HTTPException, status

from app.models.user import User, Role
from app.schemas.user import UserCreate, UserUpdate, UserResponse
from app.core.security import hash_password


async def create_user(data: UserCreate) -> UserResponse:
    existing = await User.find_one(User.email == data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists",
        )
    user = User(
        name=data.name,
        email=data.email,
        hashed_password=hash_password(data.password),
        role=data.role,
    )
    await user.insert()
    return UserResponse.from_doc(user)


async def get_all_users(skip: int = 0, limit: int = 50) -> List[UserResponse]:
    users = await User.find_all().skip(skip).limit(limit).to_list()
    return [UserResponse.from_doc(u) for u in users]


async def get_user_by_id(user_id: str) -> UserResponse:
    user = await _get_or_404(user_id)
    return UserResponse.from_doc(user)


async def update_user(user_id: str, data: UserUpdate) -> UserResponse:
    user = await _get_or_404(user_id)
    updates = data.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")
    for field, value in updates.items():
        setattr(user, field, value)
    user.update_timestamp()
    await user.save()
    return UserResponse.from_doc(user)


async def delete_user(user_id: str) -> dict:
    user = await _get_or_404(user_id)
    await user.delete()
    return {"message": "User deleted successfully"}


# ---------- Internal helpers ----------

async def _get_or_404(user_id: str) -> User:
    try:
        user = await User.get(user_id)
    except Exception:
        user = None
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user
