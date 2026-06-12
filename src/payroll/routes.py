from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_current_user, require_finance, require_payroll
from src.auth.models import User
from src.core.exceptions import RemitBridgeError, to_http_exception
from src.db.base import get_db
from src.payroll.schemas import (
    PayrollItemCreate,
    PayrollItemRead,
    PayrollRunCreate,
    PayrollRunDetail,
    PayrollRunRead,
    PayrollRunUpdate,
)
from src.payroll.service import PayrollService

router = APIRouter(prefix="/organizations/{org_id}/payroll", tags=["payroll"])


@router.post("/runs", response_model=PayrollRunRead, status_code=status.HTTP_201_CREATED)
async def create_run(
    org_id: UUID,
    data: PayrollRunCreate,
    current_user: User = Depends(require_payroll),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await PayrollService(db).create_run(org_id, data, current_user.id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.get("/runs", response_model=list[PayrollRunRead])
async def list_runs(
    org_id: UUID,
    offset: int = 0,
    limit: int = 50,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await PayrollService(db).list_runs(org_id, offset=offset, limit=limit)


@router.get("/runs/{run_id}", response_model=PayrollRunDetail)
async def get_run(
    org_id: UUID,
    run_id: UUID,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await PayrollService(db).get_run(run_id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.patch("/runs/{run_id}", response_model=PayrollRunRead)
async def update_run(
    org_id: UUID,
    run_id: UUID,
    data: PayrollRunUpdate,
    current_user: User = Depends(require_payroll),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await PayrollService(db).update_run(run_id, data, current_user.id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/runs/{run_id}/items", response_model=PayrollItemRead, status_code=status.HTTP_201_CREATED)
async def add_item(
    org_id: UUID,
    run_id: UUID,
    data: PayrollItemCreate,
    _: User = Depends(require_payroll),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await PayrollService(db).add_item(run_id, data)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/runs/{run_id}/submit", response_model=PayrollRunRead)
async def submit(
    org_id: UUID,
    run_id: UUID,
    current_user: User = Depends(require_payroll),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await PayrollService(db).submit_for_approval(run_id, current_user.id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/runs/{run_id}/approve", response_model=PayrollRunRead)
async def approve(
    org_id: UUID,
    run_id: UUID,
    current_user: User = Depends(require_finance),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await PayrollService(db).approve(run_id, current_user.id)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/runs/{run_id}/cancel", response_model=PayrollRunRead)
async def cancel(
    org_id: UUID,
    run_id: UUID,
    current_user: User = Depends(require_payroll),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await PayrollService(db).cancel(run_id, current_user.id)
    except RemitBridgeError as e:
        raise to_http_exception(e)
