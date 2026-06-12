import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.models import Invitation, InvitationStatus, User, UserRole
from src.auth.repository import InvitationRepository, UserRepository
from src.auth.schemas import AcceptInvitation, InvitationCreate, LoginRequest, PasswordChange, UserCreate
from src.auth.security import create_access_token, create_refresh_token, decode_token, hash_password, verify_password
from src.compliance.models import AuditAction
from src.compliance.service import AuditService
from src.core.exceptions import ConflictError, NotFoundError, ValidationError


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.invitations = InvitationRepository(db)

    async def register(self, data: UserCreate, ip: str | None = None) -> User:
        if await self.users.get_by_email(data.email):
            raise ConflictError(f"Email {data.email} is already registered")
        user = await self.users.create(
            email=data.email,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
            role=data.role,
            organization_id=data.organization_id,
        )
        await AuditService(self.db).log(
            action=AuditAction.CREATE,
            resource_type="User",
            resource_id=str(user.id),
            user_id=user.id,
            organization_id=data.organization_id,
            ip_address=ip,
        )
        return user

    async def login(self, data: LoginRequest, ip: str | None = None) -> tuple[str, str]:
        user = await self.users.get_by_email(data.email)
        if not user or not verify_password(data.password, user.hashed_password):
            raise ValidationError("Invalid email or password")
        if not user.is_active:
            raise ValidationError("Account is deactivated")
        await self.users.update(user, last_login=datetime.now(timezone.utc))
        await AuditService(self.db).log(
            action=AuditAction.LOGIN,
            resource_type="User",
            resource_id=str(user.id),
            user_id=user.id,
            organization_id=user.organization_id,
            ip_address=ip,
        )
        return (
            create_access_token(user.email, {"role": user.role, "org": str(user.organization_id)}),
            create_refresh_token(user.email),
        )

    async def refresh(self, refresh_token: str) -> str:
        try:
            payload = decode_token(refresh_token)
        except ValueError:
            raise ValidationError("Invalid refresh token")
        if payload.get("type") != "refresh":
            raise ValidationError("Invalid token type")
        user = await self.users.get_by_email(payload["sub"])
        if not user or not user.is_active:
            raise ValidationError("User not found or inactive")
        return create_access_token(user.email, {"role": user.role, "org": str(user.organization_id)})

    async def invite(self, data: InvitationCreate, org_id: UUID, invited_by: UUID) -> Invitation:
        existing = await self.users.get_by_email(data.email)
        if existing:
            raise ConflictError(f"User {data.email} already exists")
        token = secrets.token_urlsafe(32)
        return await self.invitations.create(
            email=data.email,
            role=data.role,
            organization_id=org_id,
            invited_by=invited_by,
            token=token,
            expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        )

    async def accept_invitation(self, data: AcceptInvitation, ip: str | None = None) -> User:
        inv = await self.invitations.get_by_token(data.token)
        if not inv or inv.status != InvitationStatus.PENDING:
            raise ValidationError("Invalid or expired invitation")
        if datetime.now(timezone.utc) > inv.expires_at:
            await self.invitations.update(inv, status=InvitationStatus.EXPIRED)
            raise ValidationError("Invitation has expired")
        return await self.register(
            UserCreate(
                email=inv.email,
                password=data.password,
                full_name=data.full_name,
                role=inv.role,
                organization_id=inv.organization_id,
            ),
            ip=ip,
        )

    async def change_password(self, user: User, data: PasswordChange) -> None:
        if not verify_password(data.current_password, user.hashed_password):
            raise ValidationError("Current password is incorrect")
        await self.users.update(user, hashed_password=hash_password(data.new_password))
