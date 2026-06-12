from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.compliance.models import AuditAction, AuditLog, ComplianceFlag, RiskLevel
from src.compliance.repository import AuditLogRepository, ComplianceFlagRepository
from src.core.exceptions import NotFoundError


class AuditService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = AuditLogRepository(db)

    async def log(
        self,
        action: AuditAction,
        resource_type: str,
        resource_id: str | None = None,
        user_id: UUID | None = None,
        organization_id: UUID | None = None,
        changes: dict | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> AuditLog:
        return await self.repo.create(
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            user_id=user_id,
            organization_id=organization_id,
            changes=changes,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    async def list_for_org(self, org_id: UUID, offset: int = 0, limit: int = 50) -> list[AuditLog]:
        return await self.repo.list_by_org(org_id, offset=offset, limit=limit)


class ComplianceService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.flags = ComplianceFlagRepository(db)

    async def flag(
        self,
        org_id: UUID,
        resource_type: str,
        resource_id: str,
        risk_level: RiskLevel,
        reason: str,
    ) -> ComplianceFlag:
        return await self.flags.create(
            organization_id=org_id,
            resource_type=resource_type,
            resource_id=resource_id,
            risk_level=risk_level,
            reason=reason,
        )

    async def resolve(self, flag_id: UUID, resolver_id: UUID, notes: str | None = None) -> ComplianceFlag:
        flag = await self.flags.get_or_raise(flag_id)
        return await self.flags.update(flag, resolved=True, resolved_by=resolver_id, notes=notes)

    async def list_unresolved(self, org_id: UUID) -> list[ComplianceFlag]:
        return await self.flags.list_unresolved(org_id)
