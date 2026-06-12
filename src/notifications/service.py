from uuid import UUID

import httpx
from aiosmtplib import SMTP
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from sqlalchemy.ext.asyncio import AsyncSession

from src.compliance.models import Notification, NotificationStatus, NotificationType
from src.compliance.repository import NotificationRepository
from src.core.config import get_settings
from src.core.logging import logger

settings = get_settings()


class NotificationService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = NotificationRepository(db)

    async def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        org_id: UUID | None = None,
        user_id: UUID | None = None,
        payload: dict | None = None,
    ) -> Notification:
        notif = await self.repo.create(
            organization_id=org_id,
            user_id=user_id,
            notification_type=NotificationType.EMAIL,
            subject=subject,
            body=body,
            recipient=to,
            payload=payload,
        )
        try:
            await self._dispatch_email(to, subject, body)
            await self.repo.update(notif, status=NotificationStatus.SENT)
        except Exception as e:
            await self.repo.update(
                notif,
                status=NotificationStatus.FAILED,
                error_message=str(e),
                retry_count=notif.retry_count + 1,
            )
            logger.warning("Email dispatch failed", to=to, error=str(e))
        return notif

    async def send_webhook(
        self,
        url: str,
        event: str,
        payload: dict,
        org_id: UUID | None = None,
    ) -> Notification:
        notif = await self.repo.create(
            organization_id=org_id,
            notification_type=NotificationType.WEBHOOK,
            subject=event,
            body=str(payload),
            recipient=url,
            payload=payload,
        )
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(url, json={"event": event, "data": payload})
                resp.raise_for_status()
            await self.repo.update(notif, status=NotificationStatus.SENT)
        except Exception as e:
            await self.repo.update(
                notif,
                status=NotificationStatus.FAILED,
                error_message=str(e),
                retry_count=notif.retry_count + 1,
            )
            logger.warning("Webhook dispatch failed", url=url, error=str(e))
        return notif

    async def _dispatch_email(self, to: str, subject: str, body: str) -> None:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = settings.email_from
        msg["To"] = to
        msg.attach(MIMEText(body, "html"))

        async with SMTP(hostname=settings.smtp_host, port=settings.smtp_port) as smtp:
            if settings.smtp_user:
                await smtp.login(settings.smtp_user, settings.smtp_password)
            await smtp.send_message(msg)
