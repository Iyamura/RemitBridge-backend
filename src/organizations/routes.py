from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_current_user, require_org_admin, require_super_admin
from src.auth.models import User
from src.auth.schemas import UserRead
from src.auth.repository import UserRepository
from src.core.exceptions import RemitBridgeError, to_http_exception
from src.db.base import get_db
from src.organizations.schemas import OrganizationCreate, OrganizationRead, OrganizationUpdate
from src.organizations.service import OrganizationService

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
async def create_org(
    data: OrganizationCreate,
    _: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await OrganizationService(db).create(data)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.get("/{org_id}", response_model=OrganizationRead)
async def get_org(
    org_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await OrganizationService(db).get(org_id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.patch("/{org_id}", response_model=OrganizationRead)
async def update_org(
    org_id: UUID,
    data: OrganizationUpdate,
    _: User = Depends(require_org_admin),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await OrganizationService(db).update(org_id, data)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.get("/{org_id}/members", response_model=list[UserRead])
async def list_members(
    org_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await UserRepository(db).list_by_org(org_id)


@router.get("", response_model=list[OrganizationRead])
async def list_orgs(
    offset: int = 0,
    limit: int = 50,
    _: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db),
):
    return await OrganizationService(db).list(offset=offset, limit=limit)
