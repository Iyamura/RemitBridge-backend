import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
import structlog

from src.core.config import get_settings
from src.core.exceptions import RemitBridgeError, to_http_exception
from src.core.logging import configure_logging
from src.db.base import engine

# Import all models so Alembic sees them
import src.auth.models  # noqa: F401
import src.organizations.models  # noqa: F401
import src.beneficiaries.models  # noqa: F401
import src.payroll.models  # noqa: F401
import src.grants.models  # noqa: F401
import src.payments.models  # noqa: F401
import src.compliance.models  # noqa: F401

from src.auth.routes import router as auth_router
from src.organizations.routes import router as org_router
from src.beneficiaries.routes import router as beneficiary_router
from src.payroll.routes import router as payroll_router
from src.grants.routes import router as grants_router
from src.payments.routes import router as payments_router
from src.compliance.routes import router as compliance_router
from src.reporting.routes import router as reporting_router
from src.stellar.routes import router as stellar_router

configure_logging()
settings = get_settings()
logger = structlog.get_logger()

limiter = Limiter(key_func=get_remote_address, default_limits=[f"{settings.rate_limit_per_minute}/minute"])


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("RemitBridge starting", env=settings.app_env, network=settings.stellar_network)
    yield
    await engine.dispose()
    logger.info("RemitBridge shutdown complete")


app = FastAPI(
    title="RemitBridge API",
    description="Cross-border payroll, grant distribution, and humanitarian aid disbursement on Stellar",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# Middleware
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_logging(request: Request, call_next):
    start = time.perf_counter()
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        method=request.method,
        path=request.url.path,
    )
    response = await call_next(request)
    logger.info("request", status=response.status_code, duration_ms=round((time.perf_counter() - start) * 1000, 1))
    return response


@app.exception_handler(RemitBridgeError)
async def remitbridge_error_handler(request: Request, exc: RemitBridgeError):
    return JSONResponse(
        status_code=to_http_exception(exc).status_code,
        content={"code": exc.code, "message": exc.message},
    )


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    logger.error("unhandled_error", error=str(exc), exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"code": "INTERNAL_ERROR", "message": "An unexpected error occurred"},
    )


# Health check
@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok", "env": settings.app_env, "stellar_network": settings.stellar_network}


@app.get("/health/db", tags=["health"])
async def health_db():
    from sqlalchemy import text
    from src.db.base import AsyncSessionLocal
    async with AsyncSessionLocal() as db:
        await db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


# Routers
API_PREFIX = "/api/v1"
for router in [
    auth_router,
    org_router,
    beneficiary_router,
    payroll_router,
    grants_router,
    payments_router,
    compliance_router,
    reporting_router,
    stellar_router,
]:
    app.include_router(router, prefix=API_PREFIX)
