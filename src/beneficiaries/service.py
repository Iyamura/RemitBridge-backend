import csv
import io
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.beneficiaries.models import Beneficiary, VerificationStatus
from src.beneficiaries.repository import BeneficiaryRepository
from src.beneficiaries.schemas import BeneficiaryCreate, BeneficiaryImportRow, BeneficiaryUpdate, BulkImportResult
from src.core.exceptions import ConflictError


class BeneficiaryService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = BeneficiaryRepository(db)

    async def create(self, org_id: UUID, data: BeneficiaryCreate) -> Beneficiary:
        if data.email and await self.repo.get_by_email(data.email, org_id):
            raise ConflictError(f"Beneficiary with email {data.email} already exists in this organization")
        return await self.repo.create(organization_id=org_id, **data.model_dump())

    async def get(self, beneficiary_id: UUID) -> Beneficiary:
        return await self.repo.get_or_raise(beneficiary_id)

    async def update(self, beneficiary_id: UUID, data: BeneficiaryUpdate) -> Beneficiary:
        b = await self.repo.get_or_raise(beneficiary_id)
        return await self.repo.update(b, **{k: v for k, v in data.model_dump().items() if v is not None})

    async def list(self, org_id: UUID, offset: int = 0, limit: int = 50) -> list[Beneficiary]:
        return await self.repo.list_by_org(org_id, offset=offset, limit=limit)

    async def verify(self, beneficiary_id: UUID, status: VerificationStatus) -> Beneficiary:
        b = await self.repo.get_or_raise(beneficiary_id)
        return await self.repo.update(b, verification_status=status)

    async def bulk_import_csv(self, org_id: UUID, content: bytes) -> BulkImportResult:
        reader = csv.DictReader(io.StringIO(content.decode("utf-8")))
        created = 0
        skipped = 0
        errors: list[str] = []

        for i, row in enumerate(reader, start=2):  # row 1 is header
            try:
                data = BeneficiaryImportRow(**{k.strip().lower(): v.strip() for k, v in row.items() if v.strip()})
                if data.email and await self.repo.get_by_email(data.email, org_id):
                    skipped += 1
                    continue
                await self.repo.create(organization_id=org_id, **data.model_dump())
                created += 1
            except Exception as e:
                errors.append(f"Row {i}: {e}")

        return BulkImportResult(created=created, skipped=skipped, errors=errors)
