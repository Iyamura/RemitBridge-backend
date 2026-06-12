from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.compliance.models import AuditAction
from src.compliance.service import AuditService
from src.core.exceptions import ValidationError
from src.grants.models import GrantProgram, GrantRecipient, GrantStatus, RecipientStatus
from src.grants.repository import GrantProgramRepository, GrantRecipientRepository
from src.grants.schemas import GrantProgramCreate, GrantProgramUpdate, GrantRecipientCreate


class GrantService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.programs = GrantProgramRepository(db)
        self.recipients = GrantRecipientRepository(db)

    async def create_program(self, org_id: UUID, data: GrantProgramCreate, user_id: UUID) -> GrantProgram:
        program = await self.programs.create(
            organization_id=org_id, created_by=user_id, **data.model_dump()
        )
        await AuditService(self.db).log(AuditAction.CREATE, "GrantProgram", str(program.id), user_id, org_id)
        return program

    async def get_program(self, program_id: UUID) -> GrantProgram:
        program = await self.programs.get_with_recipients(program_id)
        if not program:
            from src.core.exceptions import NotFoundError
            raise NotFoundError("GrantProgram", str(program_id))
        return program

    async def list_programs(self, org_id: UUID, offset: int = 0, limit: int = 50) -> list[GrantProgram]:
        return await self.programs.list_by_org(org_id, offset=offset, limit=limit)

    async def update_program(self, program_id: UUID, data: GrantProgramUpdate, user_id: UUID) -> GrantProgram:
        program = await self.programs.get_or_raise(program_id)
        if program.status not in (GrantStatus.DRAFT, GrantStatus.ACTIVE):
            raise ValidationError("Cannot update a completed or cancelled grant program")
        return await self.programs.update(
            program, **{k: v for k, v in data.model_dump().items() if v is not None}
        )

    async def activate(self, program_id: UUID, user_id: UUID) -> GrantProgram:
        program = await self.programs.get_or_raise(program_id)
        if program.status != GrantStatus.DRAFT:
            raise ValidationError("Only draft programs can be activated")
        program = await self.programs.update(program, status=GrantStatus.ACTIVE)
        await AuditService(self.db).log(AuditAction.APPROVE, "GrantProgram", str(program_id), user_id)
        return program

    async def add_recipient(self, program_id: UUID, data: GrantRecipientCreate) -> GrantRecipient:
        program = await self.programs.get_or_raise(program_id)
        if program.status not in (GrantStatus.DRAFT, GrantStatus.ACTIVE):
            raise ValidationError("Cannot add recipients to this program")
        return await self.recipients.create(grant_program_id=program_id, **data.model_dump())

    async def approve_recipient(self, recipient_id: UUID, user_id: UUID) -> GrantRecipient:
        recipient = await self.recipients.get_or_raise(recipient_id)
        if recipient.status != RecipientStatus.ENROLLED:
            raise ValidationError("Recipient is not in enrolled status")
        recipient = await self.recipients.update(recipient, status=RecipientStatus.APPROVED)
        await AuditService(self.db).log(AuditAction.APPROVE, "GrantRecipient", str(recipient_id), user_id)
        return recipient
