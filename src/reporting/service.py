import csv
import io
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.beneficiaries.models import Beneficiary
from src.grants.models import GrantProgram, GrantRecipient, GrantStatus
from src.payments.models import PaymentRequest, PaymentStatus, Transaction
from src.payroll.models import PayrollRun, PayrollStatus


class DashboardStats(BaseModel):
    total_beneficiaries: int
    total_payment_requests: int
    total_completed_payments: int
    total_disbursed: Decimal
    active_payroll_runs: int
    active_grant_programs: int


class PaymentSummaryRow(BaseModel):
    payment_id: UUID
    beneficiary_name: str
    amount: Decimal
    asset_code: str
    status: str
    created_at: datetime


class ReportingService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def dashboard_stats(self, org_id: UUID) -> DashboardStats:
        async def count(model, *filters):
            r = await self.db.execute(select(func.count()).select_from(model).where(*filters))
            return r.scalar_one()

        async def sum_amount(*filters):
            r = await self.db.execute(
                select(func.coalesce(func.sum(PaymentRequest.amount), 0))
                .select_from(PaymentRequest)
                .where(*filters)
            )
            return Decimal(str(r.scalar_one()))

        total_beneficiaries = await count(Beneficiary, Beneficiary.organization_id == org_id)
        total_payment_requests = await count(PaymentRequest, PaymentRequest.organization_id == org_id)
        total_completed = await count(
            PaymentRequest,
            PaymentRequest.organization_id == org_id,
            PaymentRequest.status == PaymentStatus.COMPLETED,
        )
        total_disbursed = await sum_amount(
            PaymentRequest.organization_id == org_id,
            PaymentRequest.status == PaymentStatus.COMPLETED,
        )
        active_payroll = await count(
            PayrollRun,
            PayrollRun.organization_id == org_id,
            PayrollRun.status.in_([PayrollStatus.PENDING_APPROVAL, PayrollStatus.APPROVED, PayrollStatus.PROCESSING]),
        )
        active_grants = await count(
            GrantProgram,
            GrantProgram.organization_id == org_id,
            GrantProgram.status == GrantStatus.ACTIVE,
        )

        return DashboardStats(
            total_beneficiaries=total_beneficiaries,
            total_payment_requests=total_payment_requests,
            total_completed_payments=total_completed,
            total_disbursed=total_disbursed,
            active_payroll_runs=active_payroll,
            active_grant_programs=active_grants,
        )

    async def payment_summary_csv(self, org_id: UUID) -> bytes:
        result = await self.db.execute(
            select(PaymentRequest, Beneficiary.full_name)
            .join(Beneficiary, PaymentRequest.beneficiary_id == Beneficiary.id)
            .where(PaymentRequest.organization_id == org_id)
            .order_by(PaymentRequest.created_at.desc())
        )
        rows = result.all()

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["payment_id", "beneficiary", "amount", "asset", "status", "created_at"])
        for payment, name in rows:
            writer.writerow([
                str(payment.id), name, payment.amount,
                payment.asset_code, payment.status.value, payment.created_at.isoformat(),
            ])
        return output.getvalue().encode()
