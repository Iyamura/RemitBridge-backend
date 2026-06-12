from uuid import UUID

from sqlalchemy import select

from src.auth.models import User, Invitation, InvitationStatus
from src.db.repository import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def list_by_org(self, org_id: UUID, offset: int = 0, limit: int = 50) -> list[User]:
        return await self.list(User.organization_id == org_id, offset=offset, limit=limit)


class InvitationRepository(BaseRepository[Invitation]):
    model = Invitation

    async def get_by_token(self, token: str) -> Invitation | None:
        result = await self.session.execute(
            select(Invitation).where(Invitation.token == token)
        )
        return result.scalar_one_or_none()

    async def list_by_org(self, org_id: UUID, offset: int = 0, limit: int = 50) -> list[Invitation]:
        return await self.list(Invitation.organization_id == org_id, offset=offset, limit=limit)
