from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.db.database import get_db
from app.repositories.user_repository import UserRepository


bearer_scheme = HTTPBearer(
    auto_error=False,
)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    session: AsyncSession = Depends(get_db),
):
    """
    Resolve and validate the currently authenticated user.

    The JWT is used only to identify the user. The database remains
    the authoritative source for the user's current account status
    and role.
    """

    unauthorized_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise unauthorized_exception

    if credentials.scheme.lower() != "bearer":
        raise unauthorized_exception

    token = credentials.credentials

    try:
        payload = decode_access_token(token)
    except jwt.InvalidTokenError:
        raise unauthorized_exception from None

    if payload.get("type") != "access":
        raise unauthorized_exception

    subject = payload.get("sub")

    if not subject:
        raise unauthorized_exception

    try:
        user_id = UUID(subject)
    except (ValueError, TypeError, AttributeError):
        raise unauthorized_exception from None

    user = await UserRepository.get_by_id(
        session,
        user_id,
    )

    if user is None:
        raise unauthorized_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    return user