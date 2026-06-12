from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_current_user, require_auditor, require_finance
from src.auth.models import User
from src.compliance.schemas import AuditLogRead, ComplianceFlagCreate, ComplianceFlagRead, ResolveFlag
from src.compliance.service import AuditService, ComplianceService
from src.core.exceptions import RemitBridgeError, to_http_exception
from src.db.base import get_db

router = APIRouter(prefix="/organizations/{org_id}/compliance", tags=["compliance"])


@router.get("/audit-logs", response_model=list[AuditLogRead])
async def list_audit_logs(
    org_id: UUID,
    offset: int = 0,
    limit: int = 50,
    _: User = Depends(require_auditor),
    db: AsyncSession = Depends(get_db),
):
    return await AuditService(db).list_for_org(org_id, offset=offset, limit=limit)


@router.post("/flags", response_model=ComplianceFlagRead, status_code=status.HTTP_201_CREATED)
async def create_flag(
    org_id: UUID,
    data: ComplianceFlagCreate,
    _: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    return await ComplianceService(db).flag(
        org_id, data.resource_type, data.resource_id, data.risk_level, data.reason
    )


@router.get("/flags", response_model=list[ComplianceFlagRead])
async def list_flags(
    org_id: UUID,
    _: User = Depends(require_auditor),
    db: AsyncSession = Depends(get_db),
):
    return await ComplianceService(db).list_unresolved(org_id)


@router.post("/flags/{flag_id}/resolve", response_model=ComplianceFlagRead)
async def resolve_flag(
    org_id: UUID,
    flag_id: UUID,
    data: ResolveFlag,
    current_user: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await ComplianceService(db).resolve(flag_id, current_user.id, data.notes)
    except RemitBridgeError as e:
        raise to_http_exception(e)
