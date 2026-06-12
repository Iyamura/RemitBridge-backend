import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from src.auth.models import User, Invitation
    from src.beneficiaries.models import Beneficiary
    from src.payroll.models import PayrollRun
    from src.grants.models import GrantProgram
    from src.payments.models import PaymentRequest


class Organization(Base, TimestampMixin):
    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    country: Mapped[str] = mapped_column(String(2), nullable=False)  # ISO 3166-1 alpha-2
    currency: Mapped[str] = mapped_column(String(3), nullable=False)  # ISO 4217
    stellar_account: Mapped[str | None] = mapped_column(String(56), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    settings: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    webhook_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    members: Mapped[list["User"]] = relationship("User", back_populates="organization")
    invitations: Mapped[list["Invitation"]] = relationship("Invitation", back_populates="organization")
    beneficiaries: Mapped[list["Beneficiary"]] = relationship("Beneficiary", back_populates="organization")
    payroll_runs: Mapped[list["PayrollRun"]] = relationship("PayrollRun", back_populates="organization")
    grant_programs: Mapped[list["GrantProgram"]] = relationship("GrantProgram", back_populates="organization")
    payment_requests: Mapped[list["PaymentRequest"]] = relationship("PaymentRequest", back_populates="organization")
