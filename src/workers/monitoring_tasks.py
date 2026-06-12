import asyncio

from src.workers.celery_app import celery_app
from src.core.logging import logger


def _run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


@celery_app.task(name="src.workers.monitoring_tasks.check_pending_transactions")
def check_pending_transactions() -> dict:
    """Check Stellar for confirmations of submitted transactions."""
    from src.db.base import AsyncSessionLocal
    from src.payments.repository import TransactionRepository
    from src.payments.models import TransactionStatus
    from src.stellar.service import stellar_service
    from datetime import datetime, timezone

    async def _check():
        async with AsyncSessionLocal() as db:
            repo = TransactionRepository(db)
            submitted = await repo.list(
                TransactionRepository.model.status == TransactionStatus.SUBMITTED
            )
            confirmed = 0
            for txn in submitted:
                if not txn.stellar_tx_hash:
                    continue
                try:
                    result = await stellar_service.check_transaction(txn.stellar_tx_hash)
                    if result.get("successful"):
                        await repo.update(
                            txn,
                            status=TransactionStatus.SUCCESS,
                            confirmed_at=datetime.now(timezone.utc),
                        )
                        confirmed += 1
                except Exception as e:
                    logger.warning("Tx check failed", hash=txn.stellar_tx_hash, error=str(e))
            await db.commit()
            return {"confirmed": confirmed}

    return _run(_check())
