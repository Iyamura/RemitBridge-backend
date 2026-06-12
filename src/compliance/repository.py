from uuid import UUID

from sqlalchemy import select

from src.compliance.models import AuditLog, ComplianceFlag, Notification, NotificationStatus
from src.db.repository import BaseRepository


class AuditLogRepository(BaseRepository[AuditLog]):
    model = AuditLog

    async def list_by_org(self, org_id: UUID, offset: int = 0, limit: int = 50) -> list[AuditLog]:
        return await self.list(
            AuditLog.organization_id == org_id,
            offset=offset,
            limit=limit,
            order_by=AuditLog.created_at.desc(),
        )

    async def list_by_resource(self, resource_type: str, resource_id: str) -> list[AuditLog]:
        return await self.list(
            AuditLog.resource_type == resource_type,
            AuditLog.resource_id == resource_id,
            order_by=AuditLog.created_at.desc(),
        )


class ComplianceFlagRepository(BaseRepository[ComplianceFlag]):
    model = ComplianceFlag

    async def list_unresolved(self, org_id: UUID) -> list[ComplianceFlag]:
        return await self.list(
            ComplianceFlag.organization_id == org_id,
            ComplianceFlag.resolved == False,
        )


class NotificationRepository(BaseRepository[Notification]):
    model = Notification

    async def list_pending(self, limit: int = 100) -> list[Notification]:
        return await self.list(
            Notification.status == NotificationStatus.PENDING,
            limit=limit,
        )
