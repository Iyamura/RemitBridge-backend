from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.compliance.models import AuditAction
from src.compliance.service import AuditService
from src.core.exceptions import ConflictError, ValidationError
from src.payroll.models import PayrollItem, PayrollItemStatus, PayrollRun, PayrollStatus
from src.payroll.repository import PayrollItemRepository, PayrollRunRepository
from src.payroll.schemas import PayrollItemCreate, PayrollRunCreate, PayrollRunUpdate


class PayrollService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.runs = PayrollRunRepository(db)
        self.items = PayrollItemRepository(db)

    async def create_run(self, org_id: UUID, data: PayrollRunCreate, user_id: UUID) -> PayrollRun:
        run = await self.runs.create(
            organization_id=org_id,
            created_by=user_id,
            **data.model_dump(),
        )
        await AuditService(self.db).log(
            AuditAction.CREATE, "PayrollRun", str(run.id), user_id, org_id
        )
        return run

    async def get_run(self, run_id: UUID) -> PayrollRun:
        run = await self.runs.get_with_items(run_id)
        if run is None:
            from src.core.exceptions import NotFoundError
            raise NotFoundError("PayrollRun", str(run_id))
        return run

    async def list_runs(self, org_id: UUID, offset: int = 0, limit: int = 50) -> list[PayrollRun]:
        return await self.runs.list_by_org(org_id, offset=offset, limit=limit)

    async def update_run(self, run_id: UUID, data: PayrollRunUpdate, user_id: UUID) -> PayrollRun:
        run = await self.runs.get_or_raise(run_id)
        if run.status not in (PayrollStatus.DRAFT,):
            raise ValidationError("Only draft payroll runs can be updated")
        return await self.runs.update(run, **{k: v for k, v in data.model_dump().items() if v is not None})

    async def add_item(self, run_id: UUID, data: PayrollItemCreate) -> PayrollItem:
        run = await self.runs.get_or_raise(run_id)
        if run.status != PayrollStatus.DRAFT:
            raise ValidationError("Cannot add items to a non-draft payroll run")
        item = await self.items.create(payroll_run_id=run_id, **data.model_dump())
        new_total = run.total_amount + data.amount
        await self.runs.update(run, total_amount=new_total)
        return item

    async def submit_for_approval(self, run_id: UUID, user_id: UUID) -> PayrollRun:
        run = await self.runs.get_or_raise(run_id)
        if run.status != PayrollStatus.DRAFT:
            raise ValidationError("Only draft runs can be submitted")
        run = await self.runs.update(run, status=PayrollStatus.PENDING_APPROVAL)
        await AuditService(self.db).log(AuditAction.UPDATE, "PayrollRun", str(run_id), user_id)
        return run

    async def approve(self, run_id: UUID, approver_id: UUID) -> PayrollRun:
        run = await self.runs.get_or_raise(run_id)
        if run.status != PayrollStatus.PENDING_APPROVAL:
            raise ValidationError("Run is not pending approval")
        run = await self.runs.update(run, status=PayrollStatus.APPROVED, approved_by=approver_id)
        await AuditService(self.db).log(AuditAction.APPROVE, "PayrollRun", str(run_id), approver_id)
        return run

    async def cancel(self, run_id: UUID, user_id: UUID) -> PayrollRun:
        run = await self.runs.get_or_raise(run_id)
        if run.status in (PayrollStatus.COMPLETED, PayrollStatus.PROCESSING):
            raise ValidationError("Cannot cancel a completed or processing run")
        run = await self.runs.update(run, status=PayrollStatus.CANCELLED)
        await AuditService(self.db).log(AuditAction.UPDATE, "PayrollRun", str(run_id), user_id)
        return run
