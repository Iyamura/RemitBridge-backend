import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from src.organizations.models import Organization
    from src.beneficiaries.models import Beneficiary
    from src.payments.models import PaymentRequest


class GrantStatus(str, enum.Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class RecipientStatus(str, enum.Enum):
    ENROLLED = "enrolled"
    APPROVED = "approved"
    DISBURSED = "disbursed"
    INELIGIBLE = "ineligible"


class GrantProgram(Base, TimestampMixin):
    __tablename__ = "grant_programs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[GrantStatus] = mapped_column(Enum(GrantStatus), default=GrantStatus.DRAFT, nullable=False)
    total_budget: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    disbursed_amount: Mapped[Decimal] = mapped_column(Numeric(18, 6), default=0, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    asset_code: Mapped[str] = mapped_column(String(12), default="USDC", nullable=False)
    start_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    organization: Mapped["Organization"] = relationship("Organization", back_populates="grant_programs")
    recipients: Mapped[list["GrantRecipient"]] = relationship(
        "GrantRecipient", back_populates="grant_program", cascade="all, delete-orphan"
    )


class GrantRecipient(Base, TimestampMixin):
    __tablename__ = "grant_recipients"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    grant_program_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("grant_programs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    beneficiary_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("beneficiaries.id", ondelete="RESTRICT"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    status: Mapped[RecipientStatus] = mapped_column(
        Enum(RecipientStatus), default=RecipientStatus.ENROLLED, nullable=False
    )
    payment_request_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payment_requests.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    grant_program: Mapped[GrantProgram] = relationship("GrantProgram", back_populates="recipients")
    beneficiary: Mapped["Beneficiary"] = relationship("Beneficiary", back_populates="grant_recipients")
    payment_request: Mapped["PaymentRequest | None"] = relationship("PaymentRequest", foreign_keys=[payment_request_id])
