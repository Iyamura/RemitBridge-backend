import asyncio
from uuid import UUID

from src.workers.celery_app import celery_app
from src.core.logging import logger


def _run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


@celery_app.task(name="src.workers.payment_tasks.process_payment", bind=True, max_retries=3)
def process_payment(self, payment_id: str) -> dict:
    """Process a single payment request against Stellar."""
    from src.db.base import AsyncSessionLocal
    from src.payments.service import PaymentService
    from src.core.exceptions import PaymentError

    async def _process():
        async with AsyncSessionLocal() as db:
            service = PaymentService(db)
            try:
                txn = await service.process_payment(UUID(payment_id))
                return {"status": "success", "tx_hash": txn.stellar_tx_hash}
            except PaymentError as e:
                logger.error("Payment failed", payment_id=payment_id, error=str(e))
                raise self.retry(exc=e, countdown=60 * (self.request.retries + 1))

    return _run(_process())


@celery_app.task(name="src.workers.payment_tasks.process_scheduled_payments")
def process_scheduled_payments() -> dict:
    """Pick up payments whose scheduled_at has passed and queue them."""
    from src.db.base import AsyncSessionLocal
    from src.payments.repository import PaymentRequestRepository
    from src.payments.models import PaymentStatus

    async def _run_scheduled():
        async with AsyncSessionLocal() as db:
            repo = PaymentRequestRepository(db)
            payments = await repo.list_scheduled()
            for p in payments:
                await repo.update(p, status=PaymentStatus.QUEUED)
                process_payment.delay(str(p.id))
            await db.commit()
            return {"queued": len(payments)}

    return _run(_run_scheduled())


@celery_app.task(name="src.workers.payment_tasks.retry_failed_payments")
def retry_failed_payments() -> dict:
    """Re-queue failed payments that are eligible for retry."""
    from src.db.base import AsyncSessionLocal
    from src.payments.repository import PaymentRequestRepository
    from src.payments.models import PaymentStatus

    async def _retry():
        async with AsyncSessionLocal() as db:
            repo = PaymentRequestRepository(db)
            payments = await repo.list_pending_retry()
            for p in payments:
                await repo.update(p, status=PaymentStatus.QUEUED)
                process_payment.delay(str(p.id))
            await db.commit()
            return {"retried": len(payments)}

    return _run(_retry())
