from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth.dependencies import get_current_user, require_auditor
from src.auth.models import User
from src.db.base import get_db
from src.reporting.service import DashboardStats, ReportingService

router = APIRouter(prefix="/organizations/{org_id}/reports", tags=["reporting"])


@router.get("/dashboard", response_model=DashboardStats)
async def dashboard(
    org_id: UUID,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await ReportingService(db).dashboard_stats(org_id)


@router.get("/payments/export")
async def export_payments(
    org_id: UUID,
    _: User = Depends(require_auditor),
    db: AsyncSession = Depends(get_db),
):
    data = await ReportingService(db).payment_summary_csv(org_id)
    return Response(
        content=data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=payments_{org_id}.csv"},
    )
