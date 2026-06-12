from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class OrganizationCreate(BaseModel):
    name: str
    slug: str
    country: str
    currency: str
    description: str | None = None
    webhook_url: str | None = None


class OrganizationUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    webhook_url: str | None = None
    settings: dict | None = None
    stellar_account: str | None = None


class OrganizationRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    name: str
    slug: str
    country: str
    currency: str
    stellar_account: str | None
    is_active: bool
    settings: dict
    description: str | None
    webhook_url: str | None
    created_at: datetime
