from __future__ import annotations

from typing import Annotated
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.user import User, UserProfile
from app.schemas.user import UserProfileRead, UserProfileUpdate, UserRead


router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserRead)
def get_user(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    return current_user


@router.get("/profile", response_model=Optional[UserProfileRead])
def get_profile(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserProfile | None:
    return db.scalar(select(UserProfile).where(UserProfile.user_id == current_user.id))


@router.put("/profile", response_model=UserProfileRead)
def upsert_profile(
    payload: UserProfileUpdate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> UserProfile:
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == current_user.id))
    if profile is None:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)
    for field, value in payload.model_dump().items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile
