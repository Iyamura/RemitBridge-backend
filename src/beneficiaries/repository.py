from uuid import UUID

from sqlalchemy import select

from src.beneficiaries.models import Beneficiary, VerificationStatus
from src.db.repository import BaseRepository


class BeneficiaryRepository(BaseRepository[Beneficiary]):
    model = Beneficiary

    async def list_by_org(self, org_id: UUID, offset: int = 0, limit: int = 50) -> list[Beneficiary]:
        return await self.list(
            Beneficiary.organization_id == org_id,
            Beneficiary.is_active == True,
            offset=offset,
            limit=limit,
        )

    async def get_by_stellar(self, address: str, org_id: UUID) -> Beneficiary | None:
        result = await self.session.execute(
            select(Beneficiary).where(
                Beneficiary.stellar_address == address,
                Beneficiary.organization_id == org_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str, org_id: UUID) -> Beneficiary | None:
        result = await self.session.execute(
            select(Beneficiary).where(
                Beneficiary.email == email,
                Beneficiary.organization_id == org_id,
            )
        )
        return result.scalar_one_or_none()
