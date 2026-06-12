from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_current_user, require_org_admin
from src.auth.models import User
from src.auth.schemas import (
    AcceptInvitation,
    InvitationCreate,
    InvitationRead,
    LoginRequest,
    PasswordChange,
    RefreshRequest,
    TokenResponse,
    UserCreate,
    UserRead,
)
from src.auth.service import AuthService
from src.core.exceptions import to_http_exception, RemitBridgeError
from src.db.base import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


def _ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, request: Request, db: AsyncSession = Depends(get_db)):
    try:
        return await AuthService(db).register(data, _ip(request))
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    try:
        access, refresh = await AuthService(db).login(data, _ip(request))
        return TokenResponse(access_token=access, refresh_token=refresh)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest, db: AsyncSession = Depends(get_db)):
    try:
        access = await AuthService(db).refresh(data.refresh_token)
        return TokenResponse(access_token=access, refresh_token=data.refresh_token)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.get("/me", response_model=UserRead)
async def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        await AuthService(db).change_password(current_user, data)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/invite", response_model=InvitationRead, status_code=status.HTTP_201_CREATED)
async def invite(
    data: InvitationCreate,
    current_user: User = Depends(require_org_admin),
    db: AsyncSession = Depends(get_db),
):
    try:
        inv = await AuthService(db).invite(data, current_user.organization_id, current_user.id)
        return inv
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/accept-invitation", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def accept_invitation(
    data: AcceptInvitation, request: Request, db: AsyncSession = Depends(get_db)
):
    try:
        return await AuthService(db).accept_invitation(data, _ip(request))
    except RemitBridgeError as e:
        raise to_http_exception(e)
