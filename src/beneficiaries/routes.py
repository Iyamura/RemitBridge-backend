from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_current_user, require_finance
from src.auth.models import User
from src.beneficiaries.models import VerificationStatus
from src.beneficiaries.schemas import BeneficiaryCreate, BeneficiaryRead, BeneficiaryUpdate, BulkImportResult
from src.beneficiaries.service import BeneficiaryService
from src.core.exceptions import RemitBridgeError, to_http_exception
from src.db.base import get_db

router = APIRouter(prefix="/organizations/{org_id}/beneficiaries", tags=["beneficiaries"])


@router.post("", response_model=BeneficiaryRead, status_code=status.HTTP_201_CREATED)
async def create(
    org_id: UUID,
    data: BeneficiaryCreate,
    _: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await BeneficiaryService(db).create(org_id, data)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.get("", response_model=list[BeneficiaryRead])
async def list_beneficiaries(
    org_id: UUID,
    offset: int = 0,
    limit: int = 50,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await BeneficiaryService(db).list(org_id, offset=offset, limit=limit)


@router.get("/{beneficiary_id}", response_model=BeneficiaryRead)
async def get(
    org_id: UUID,
    beneficiary_id: UUID,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await BeneficiaryService(db).get(beneficiary_id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.patch("/{beneficiary_id}", response_model=BeneficiaryRead)
async def update(
    org_id: UUID,
    beneficiary_id: UUID,
    data: BeneficiaryUpdate,
    _: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await BeneficiaryService(db).update(beneficiary_id, data)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/{beneficiary_id}/verify", response_model=BeneficiaryRead)
async def verify(
    org_id: UUID,
    beneficiary_id: UUID,
    verification_status: VerificationStatus,
    _: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await BeneficiaryService(db).verify(beneficiary_id, verification_status)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/import", response_model=BulkImportResult, status_code=status.HTTP_200_OK)
async def bulk_import(
    org_id: UUID,
    file: UploadFile = File(...),
    _: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    return await BeneficiaryService(db).bulk_import_csv(org_id, content)
