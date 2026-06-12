from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_current_user, require_finance
from src.auth.models import User
from src.core.exceptions import RemitBridgeError, to_http_exception
from src.db.base import get_db
from src.payments.schemas import (
    BatchPaymentRequest,
    BatchPaymentResult,
    PaymentRequestCreate,
    PaymentRequestRead,
    TransactionRead,
)
from src.payments.service import PaymentService

router = APIRouter(prefix="/organizations/{org_id}/payments", tags=["payments"])


@router.post("", response_model=PaymentRequestRead, status_code=status.HTTP_201_CREATED)
async def create_payment(
    org_id: UUID,
    data: PaymentRequestCreate,
    current_user: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await PaymentService(db).create(org_id, data, current_user.id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.get("", response_model=list[PaymentRequestRead])
async def list_payments(
    org_id: UUID,
    offset: int = 0,
    limit: int = 50,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await PaymentService(db).list(org_id, offset=offset, limit=limit)


@router.get("/{payment_id}", response_model=PaymentRequestRead)
async def get_payment(
    org_id: UUID,
    payment_id: UUID,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await PaymentService(db).get(payment_id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/{payment_id}/cancel", response_model=PaymentRequestRead)
async def cancel_payment(
    org_id: UUID,
    payment_id: UUID,
    current_user: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await PaymentService(db).cancel(payment_id, current_user.id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/batch", response_model=BatchPaymentResult)
async def batch_queue(
    org_id: UUID,
    data: BatchPaymentRequest,
    current_user: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    return await PaymentService(db).queue_batch(org_id, data.payment_ids, current_user.id)


@router.get("/{payment_id}/transactions", response_model=list[TransactionRead])
async def list_transactions(
    org_id: UUID,
    payment_id: UUID,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await PaymentService(db).list_transactions(payment_id)
