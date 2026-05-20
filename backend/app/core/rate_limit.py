from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

import redis
from fastapi import Depends, HTTPException, Request, status

from app.core.config import get_settings
from app.core.security import get_current_user
from app.models.user import User


def get_redis_client() -> redis.Redis:
    settings = get_settings()
    return redis.Redis.from_url(settings.redis_url, decode_responses=True)


def rate_limit(limit: int | None = None, window_seconds: int = 60) -> Callable:
    def dependency(
        request: Request,
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> None:
        settings = get_settings()
        redis_client = get_redis_client()
        max_requests = limit or settings.rate_limit_per_minute
        key = f"rate:{current_user.id}:{request.url.path}"
        count = redis_client.incr(key)
        if count == 1:
            redis_client.expire(key, window_seconds)
        if count > max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
            )

    return dependency
