import asyncio
from uuid import UUID

from src.workers.celery_app import celery_app
from src.core.logging import logger


def _run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


@celery_app.task(name="src.workers.notification_tasks.send_email")
def send_email(to: str, subject: str, body: str, org_id: str | None = None) -> dict:
    from src.db.base import AsyncSessionLocal
    from src.notifications.service import NotificationService

    async def _send():
        async with AsyncSessionLocal() as db:
            svc = NotificationService(db)
            notif = await svc.send_email(
                to=to, subject=subject, body=body,
                org_id=UUID(org_id) if org_id else None,
            )
            await db.commit()
            return {"notification_id": str(notif.id), "status": notif.status}

    return _run(_send())


@celery_app.task(name="src.workers.notification_tasks.send_webhook")
def send_webhook(url: str, event: str, payload: dict, org_id: str | None = None) -> dict:
    from src.db.base import AsyncSessionLocal
    from src.notifications.service import NotificationService

    async def _send():
        async with AsyncSessionLocal() as db:
            svc = NotificationService(db)
            notif = await svc.send_webhook(
                url=url, event=event, payload=payload,
                org_id=UUID(org_id) if org_id else None,
            )
            await db.commit()
            return {"notification_id": str(notif.id), "status": notif.status}

    return _run(_send())


@celery_app.task(name="src.workers.notification_tasks.flush_pending_notifications")
def flush_pending_notifications() -> dict:
    """Retry failed notifications."""
    from src.db.base import AsyncSessionLocal
    from src.compliance.repository import NotificationRepository
    from src.compliance.models import NotificationStatus, NotificationType
    from src.notifications.service import NotificationService

    async def _flush():
        async with AsyncSessionLocal() as db:
            repo = NotificationRepository(db)
            pending = await repo.list_pending(limit=50)
            for notif in pending:
                if notif.notification_type == NotificationType.EMAIL:
                    send_email.delay(
                        notif.recipient, notif.subject, notif.body, str(notif.organization_id)
                    )
                elif notif.notification_type == NotificationType.WEBHOOK and notif.payload:
                    send_webhook.delay(
                        notif.recipient, notif.subject, notif.payload, str(notif.organization_id)
                    )
            return {"flushed": len(pending)}

    return _run(_flush())
