from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr

from src.auth.models import UserRole


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: UserRole = UserRole.ORG_ADMIN
    organization_id: UUID | None = None


class UserRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    email: str
    full_name: str
    role: UserRole
    organization_id: UUID | None
    is_active: bool
    is_verified: bool
    created_at: datetime


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class InvitationCreate(BaseModel):
    email: EmailStr
    role: UserRole


class InvitationRead(BaseModel):
    model_config = {"from_attributes": True}

    id: UUID
    email: str
    role: UserRole
    organization_id: UUID
    status: str
    expires_at: datetime
    created_at: datetime


class AcceptInvitation(BaseModel):
    token: str
    password: str
    full_name: str


class PasswordChange(BaseModel):
    current_password: str
    new_password: str
