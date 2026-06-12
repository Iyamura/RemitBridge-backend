from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from src.compliance.models import AuditAction, NotificationStatus, NotificationType, RiskLevel


class AuditLogRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    organization_id: UUID | None
    user_id: UUID | None
    action: AuditAction
    resource_type: str
    resource_id: str | None
    changes: dict | None
    ip_address: str | None
    created_at: datetime


class ComplianceFlagCreate(BaseModel):
    resource_type: str
    resource_id: str
    risk_level: RiskLevel
    reason: str


class ComplianceFlagRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    organization_id: UUID
    resource_type: str
    resource_id: str
    risk_level: RiskLevel
    reason: str
    resolved: bool
    resolved_by: UUID | None
    notes: str | None
    created_at: datetime


class ResolveFlag(BaseModel):
    notes: str | None = None


class NotificationRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    organization_id: UUID | None
    notification_type: NotificationType
    status: NotificationStatus
    subject: str
    recipient: str
    retry_count: int
    error_message: str | None
    created_at: datetime
