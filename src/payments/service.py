from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.compliance.models import AuditAction
from src.compliance.service import AuditService
from src.core.config import get_settings
from src.core.exceptions import PaymentError, ValidationError
from src.core.logging import logger
from src.payments.models import PaymentRequest, PaymentStatus, PaymentType, Transaction, TransactionStatus
from src.payments.repository import PaymentRequestRepository, TransactionRepository
from src.payments.schemas import BatchPaymentResult, PaymentRequestCreate
from src.stellar.service import stellar_service

settings = get_settings()


class PaymentService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.payments = PaymentRequestRepository(db)
        self.txns = TransactionRepository(db)

    async def create(self, org_id: UUID, data: PaymentRequestCreate, user_id: UUID) -> PaymentRequest:
        payment = await self.payments.create(
            organization_id=org_id,
            created_by=user_id,
            **data.model_dump(),
        )
        await AuditService(self.db).log(
            AuditAction.CREATE, "PaymentRequest", str(payment.id), user_id, org_id
        )
        return payment

    async def get(self, payment_id: UUID) -> PaymentRequest:
        return await self.payments.get_or_raise(payment_id)

    async def list(self, org_id: UUID, offset: int = 0, limit: int = 50) -> list[PaymentRequest]:
        return await self.payments.list_by_org(org_id, offset=offset, limit=limit)

    async def cancel(self, payment_id: UUID, user_id: UUID) -> PaymentRequest:
        payment = await self.payments.get_or_raise(payment_id)
        if payment.status not in (PaymentStatus.PENDING, PaymentStatus.QUEUED):
            raise ValidationError("Only pending or queued payments can be cancelled")
        payment = await self.payments.update(payment, status=PaymentStatus.CANCELLED)
        await AuditService(self.db).log(AuditAction.UPDATE, "PaymentRequest", str(payment_id), user_id)
        return payment

    async def process_payment(self, payment_id: UUID) -> Transaction:
        """Execute a single payment against Stellar. Called by Celery worker."""
        payment = await self.payments.get_or_raise(payment_id)
        if payment.status not in (PaymentStatus.PENDING, PaymentStatus.QUEUED, PaymentStatus.RETRYING):
            raise ValidationError(f"Payment {payment_id} is not processable (status={payment.status})")

        await self.payments.update(payment, status=PaymentStatus.PROCESSING)

        source_secret = settings.stellar_master_secret
        if not source_secret:
            raise PaymentError("Stellar master secret not configured")

        from stellar_sdk import Keypair
        source_account = Keypair.from_secret(source_secret).public_key

        try:
            submitted = await stellar_service.submit_payment(
                source_secret=source_secret,
                destination=payment.destination_address,
                amount=payment.amount,
                asset_code=payment.asset_code,
                asset_issuer=payment.asset_issuer,
                memo=payment.memo,
            )
            txn = await self.txns.create(
                payment_request_id=payment_id,
                stellar_tx_hash=submitted.hash,
                stellar_ledger=submitted.ledger,
                status=TransactionStatus.SUCCESS,
                amount=payment.amount,
                asset_code=payment.asset_code,
                fee=submitted.fee,
                source_account=source_account,
                destination_account=payment.destination_address,
                confirmed_at=datetime.now(timezone.utc),
            )
            await self.payments.update(
                payment,
                status=PaymentStatus.COMPLETED,
                processed_at=datetime.now(timezone.utc),
            )
            await AuditService(self.db).log(
                AuditAction.PAYMENT_COMPLETE, "PaymentRequest", str(payment_id)
            )
            return txn

        except Exception as e:
            error_msg = str(e)
            retry_count = payment.retry_count + 1
            new_status = (
                PaymentStatus.RETRYING if retry_count < payment.max_retries else PaymentStatus.FAILED
            )
            await self.txns.create(
                payment_request_id=payment_id,
                status=TransactionStatus.FAILED,
                amount=payment.amount,
                asset_code=payment.asset_code,
                fee=Decimal("0"),
                source_account=source_account,
                destination_account=payment.destination_address,
                error_message=error_msg,
            )
            await self.payments.update(
                payment,
                status=new_status,
                retry_count=retry_count,
                error_message=error_msg,
            )
            await AuditService(self.db).log(
                AuditAction.PAYMENT_FAIL, "PaymentRequest", str(payment_id),
                changes={"error": error_msg},
            )
            raise PaymentError(error_msg) from e

    async def queue_batch(self, org_id: UUID, payment_ids: list[UUID], user_id: UUID) -> BatchPaymentResult:
        queued = 0
        failed: list[str] = []
        for pid in payment_ids:
            try:
                payment = await self.payments.get(pid)
                if payment and payment.status == PaymentStatus.PENDING:
                    await self.payments.update(payment, status=PaymentStatus.QUEUED)
                    queued += 1
                else:
                    failed.append(f"{pid}: not found or not pending")
            except Exception as e:
                failed.append(f"{pid}: {e}")
        return BatchPaymentResult(queued=queued, failed=failed)

    async def list_transactions(self, payment_id: UUID) -> list[Transaction]:
        return await self.txns.list_by_payment(payment_id)
