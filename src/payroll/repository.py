from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.payroll.models import PayrollRun, PayrollItem, PayrollStatus
from src.db.repository import BaseRepository


class PayrollRunRepository(BaseRepository[PayrollRun]):
    model = PayrollRun

    async def list_by_org(self, org_id: UUID, offset: int = 0, limit: int = 50) -> list[PayrollRun]:
        return await self.list(
            PayrollRun.organization_id == org_id,
            offset=offset,
            limit=limit,
            order_by=PayrollRun.created_at.desc(),
        )

    async def get_with_items(self, run_id: UUID) -> PayrollRun | None:
        result = await self.session.execute(
            select(PayrollRun)
            .options(selectinload(PayrollRun.items))
            .where(PayrollRun.id == run_id)
        )
        return result.scalar_one_or_none()


class PayrollItemRepository(BaseRepository[PayrollItem]):
    model = PayrollItem

    async def list_by_run(self, run_id: UUID) -> list[PayrollItem]:
        return await self.list(PayrollItem.payroll_run_id == run_id)
