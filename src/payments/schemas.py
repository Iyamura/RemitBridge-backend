from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from src.payments.models import PaymentStatus, PaymentType, TransactionStatus


class PaymentRequestCreate(BaseModel):
    beneficiary_id: UUID
    amount: Decimal
    asset_code: str = "USDC"
    asset_issuer: str | None = None
    destination_address: str
    payment_type: PaymentType
    scheduled_at: datetime | None = None
    memo: str | None = None


class PaymentRequestRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    organization_id: UUID
    beneficiary_id: UUID
    amount: Decimal
    asset_code: str
    destination_address: str
    payment_type: PaymentType
    status: PaymentStatus
    retry_count: int
    scheduled_at: datetime | None
    processed_at: datetime | None
    memo: str | None
    error_message: str | None
    created_at: datetime


class TransactionRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    payment_request_id: UUID
    stellar_tx_hash: str | None
    stellar_ledger: int | None
    status: TransactionStatus
    amount: Decimal
    asset_code: str
    fee: Decimal
    source_account: str
    destination_account: str
    error_message: str | None
    confirmed_at: datetime | None
    created_at: datetime


class BatchPaymentRequest(BaseModel):
    payment_ids: list[UUID]


class BatchPaymentResult(BaseModel):
    queued: int
    failed: list[str]
