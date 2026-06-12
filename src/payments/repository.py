from uuid import UUID

from sqlalchemy import select

from src.payments.models import PaymentRequest, PaymentStatus, Transaction
from src.db.repository import BaseRepository


class PaymentRequestRepository(BaseRepository[PaymentRequest]):
    model = PaymentRequest

    async def list_by_org(self, org_id: UUID, offset: int = 0, limit: int = 50) -> list[PaymentRequest]:
        return await self.list(
            PaymentRequest.organization_id == org_id,
            offset=offset,
            limit=limit,
            order_by=PaymentRequest.created_at.desc(),
        )

    async def list_pending_retry(self, max_retries: int = 3) -> list[PaymentRequest]:
        result = await self.session.execute(
            select(PaymentRequest).where(
                PaymentRequest.status.in_([PaymentStatus.FAILED, PaymentStatus.RETRYING]),
                PaymentRequest.retry_count < max_retries,
            )
        )
        return list(result.scalars().all())

    async def list_scheduled(self) -> list[PaymentRequest]:
        from datetime import datetime, timezone
        result = await self.session.execute(
            select(PaymentRequest).where(
                PaymentRequest.status == PaymentStatus.PENDING,
                PaymentRequest.scheduled_at <= datetime.now(timezone.utc),
            )
        )
        return list(result.scalars().all())


class TransactionRepository(BaseRepository[Transaction]):
    model = Transaction

    async def get_by_hash(self, tx_hash: str) -> Transaction | None:
        result = await self.session.execute(
            select(Transaction).where(Transaction.stellar_tx_hash == tx_hash)
        )
        return result.scalar_one_or_none()

    async def list_by_payment(self, payment_id: UUID) -> list[Transaction]:
        return await self.list(Transaction.payment_request_id == payment_id)
