from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr

from src.beneficiaries.models import VerificationStatus


class BeneficiaryCreate(BaseModel):
    full_name: str
    email: EmailStr | None = None
    phone: str | None = None
    country: str
    currency: str
    stellar_address: str | None = None
    bank_account: str | None = None
    bank_name: str | None = None
    bank_routing: str | None = None
    notes: str | None = None


class BeneficiaryUpdate(BaseModel):
    full_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    stellar_address: str | None = None
    bank_account: str | None = None
    bank_name: str | None = None
    bank_routing: str | None = None
    notes: str | None = None
    is_active: bool | None = None


class BeneficiaryRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    organization_id: UUID
    full_name: str
    email: str | None
    phone: str | None
    country: str
    currency: str
    stellar_address: str | None
    bank_account: str | None
    bank_name: str | None
    verification_status: VerificationStatus
    risk_score: int
    is_active: bool
    created_at: datetime


class BeneficiaryImportRow(BaseModel):
    full_name: str
    email: str | None = None
    country: str
    currency: str
    stellar_address: str | None = None
    bank_account: str | None = None
    bank_name: str | None = None


class BulkImportResult(BaseModel):
    created: int
    skipped: int
    errors: list[str]
