from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from src.payroll.models import PayrollStatus, PayrollItemStatus


class PayrollRunCreate(BaseModel):
    name: str
    description: str | None = None
    currency: str
    asset_code: str = "USDC"
    scheduled_at: datetime | None = None


class PayrollRunUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    scheduled_at: datetime | None = None


class PayrollItemCreate(BaseModel):
    beneficiary_id: UUID
    amount: Decimal
    currency: str
    notes: str | None = None


class PayrollItemRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    payroll_run_id: UUID
    beneficiary_id: UUID
    amount: Decimal
    currency: str
    status: PayrollItemStatus
    payment_request_id: UUID | None
    notes: str | None
    error_message: str | None
    created_at: datetime


class PayrollRunRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    organization_id: UUID
    name: str
    description: str | None
    status: PayrollStatus
    total_amount: Decimal
    currency: str
    asset_code: str
    scheduled_at: datetime | None
    executed_at: datetime | None
    created_by: UUID | None
    approved_by: UUID | None
    created_at: datetime


class PayrollRunDetail(PayrollRunRead):
    items: list[PayrollItemRead] = []
