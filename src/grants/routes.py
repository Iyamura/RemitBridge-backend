from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_current_user, require_finance
from src.auth.models import User
from src.core.exceptions import RemitBridgeError, to_http_exception
from src.db.base import get_db
from src.grants.schemas import (
    GrantProgramCreate,
    GrantProgramDetail,
    GrantProgramRead,
    GrantProgramUpdate,
    GrantRecipientCreate,
    GrantRecipientRead,
)
from src.grants.service import GrantService

router = APIRouter(prefix="/organizations/{org_id}/grants", tags=["grants"])


@router.post("/programs", response_model=GrantProgramRead, status_code=status.HTTP_201_CREATED)
async def create_program(
    org_id: UUID,
    data: GrantProgramCreate,
    current_user: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await GrantService(db).create_program(org_id, data, current_user.id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.get("/programs", response_model=list[GrantProgramRead])
async def list_programs(
    org_id: UUID,
    offset: int = 0,
    limit: int = 50,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await GrantService(db).list_programs(org_id, offset=offset, limit=limit)


@router.get("/programs/{program_id}", response_model=GrantProgramDetail)
async def get_program(
    org_id: UUID,
    program_id: UUID,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await GrantService(db).get_program(program_id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.patch("/programs/{program_id}", response_model=GrantProgramRead)
async def update_program(
    org_id: UUID,
    program_id: UUID,
    data: GrantProgramUpdate,
    current_user: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await GrantService(db).update_program(program_id, data, current_user.id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/programs/{program_id}/activate", response_model=GrantProgramRead)
async def activate(
    org_id: UUID,
    program_id: UUID,
    current_user: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await GrantService(db).activate(program_id, current_user.id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/programs/{program_id}/recipients", response_model=GrantRecipientRead, status_code=status.HTTP_201_CREATED)
async def add_recipient(
    org_id: UUID,
    program_id: UUID,
    data: GrantRecipientCreate,
    _: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await GrantService(db).add_recipient(program_id, data)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/recipients/{recipient_id}/approve", response_model=GrantRecipientRead)
async def approve_recipient(
    org_id: UUID,
    recipient_id: UUID,
    current_user: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await GrantService(db).approve_recipient(recipient_id, current_user.id)
    except RemitBridgeError as e:
        raise to_http_exception(e)
