from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.grants.models import GrantProgram, GrantRecipient
from src.db.repository import BaseRepository


class GrantProgramRepository(BaseRepository[GrantProgram]):
    model = GrantProgram

    async def list_by_org(self, org_id: UUID, offset: int = 0, limit: int = 50) -> list[GrantProgram]:
        return await self.list(
            GrantProgram.organization_id == org_id,
            offset=offset,
            limit=limit,
            order_by=GrantProgram.created_at.desc(),
        )

    async def get_with_recipients(self, program_id: UUID) -> GrantProgram | None:
        result = await self.session.execute(
            select(GrantProgram)
            .options(selectinload(GrantProgram.recipients))
            .where(GrantProgram.id == program_id)
        )
        return result.scalar_one_or_none()


class GrantRecipientRepository(BaseRepository[GrantRecipient]):
    model = GrantRecipient

    async def list_by_program(self, program_id: UUID) -> list[GrantRecipient]:
        return await self.list(GrantRecipient.grant_program_id == program_id)
