from collections.abc import Callable
from functools import wraps
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.auth.models import User, UserRole
from src.auth.repository import UserRepository
from src.auth.security import decode_token
from src.db.base import get_db
from sqlalchemy.ext.asyncio import AsyncSession

bearer = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    try:
        payload = decode_token(credentials.credentials)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    if payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

    user = await UserRepository(db).get_by_email(payload["sub"])
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")
    return user


def require_roles(*roles: UserRole) -> Callable:
    async def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles and current_user.role != UserRole.SUPER_ADMIN:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return current_user
    return dependency


require_super_admin = require_roles(UserRole.SUPER_ADMIN)
require_org_admin = require_roles(UserRole.SUPER_ADMIN, UserRole.ORG_ADMIN)
require_finance = require_roles(UserRole.SUPER_ADMIN, UserRole.ORG_ADMIN, UserRole.FINANCE_MANAGER)
require_payroll = require_roles(UserRole.SUPER_ADMIN, UserRole.ORG_ADMIN, UserRole.PAYROLL_MANAGER)
require_auditor = require_roles(
    UserRole.SUPER_ADMIN, UserRole.ORG_ADMIN, UserRole.FINANCE_MANAGER,
    UserRole.PAYROLL_MANAGER, UserRole.AUDITOR
)
