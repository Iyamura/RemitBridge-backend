from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from src.grants.models import GrantStatus, RecipientStatus


class GrantProgramCreate(BaseModel):
    name: str
    description: str | None = None
    total_budget: Decimal
    currency: str
    asset_code: str = "USDC"
    start_date: datetime | None = None
    end_date: datetime | None = None


class GrantProgramUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    total_budget: Decimal | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None


class GrantRecipientCreate(BaseModel):
    beneficiary_id: UUID
    amount: Decimal
    notes: str | None = None


class GrantRecipientRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    grant_program_id: UUID
    beneficiary_id: UUID
    amount: Decimal
    status: RecipientStatus
    payment_request_id: UUID | None
    notes: str | None
    created_at: datetime


class GrantProgramRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    organization_id: UUID
    name: str
    description: str | None
    status: GrantStatus
    total_budget: Decimal
    disbursed_amount: Decimal
    currency: str
    asset_code: str
    start_date: datetime | None
    end_date: datetime | None
    created_at: datetime


class GrantProgramDetail(GrantProgramRead):
    recipients: list[GrantRecipientRead] = []
