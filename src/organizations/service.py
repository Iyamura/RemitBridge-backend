from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ConflictError
from src.organizations.models import Organization
from src.organizations.repository import OrganizationRepository
from src.organizations.schemas import OrganizationCreate, OrganizationUpdate


class OrganizationService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = OrganizationRepository(db)

    async def create(self, data: OrganizationCreate) -> Organization:
        if await self.repo.get_by_slug(data.slug):
            raise ConflictError(f"Slug '{data.slug}' is already taken")
        return await self.repo.create(**data.model_dump())

    async def get(self, org_id: UUID) -> Organization:
        return await self.repo.get_or_raise(org_id)

    async def update(self, org_id: UUID, data: OrganizationUpdate) -> Organization:
        org = await self.repo.get_or_raise(org_id)
        return await self.repo.update(org, **{k: v for k, v in data.model_dump().items() if v is not None})

    async def list(self, offset: int = 0, limit: int = 50) -> list[Organization]:
        return await self.repo.list(offset=offset, limit=limit)

    async def deactivate(self, org_id: UUID) -> Organization:
        org = await self.repo.get_or_raise(org_id)
        return await self.repo.update(org, is_active=False)
