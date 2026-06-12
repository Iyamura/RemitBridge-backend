# RemitBridge Backend

Production-ready backend for cross-border payroll, grant distribution, contractor payments, and humanitarian aid disbursement — built on the Stellar blockchain.

Maintained by the [Iyamura](https://github.com/iyamura) organization.

---

## Stack

| Layer | Technology |
|---|---|
| API | FastAPI + Uvicorn |
| Database | PostgreSQL + SQLAlchemy 2.0 (async) |
| Migrations | Alembic |
| Cache / Queue | Redis |
| Background jobs | Celery + Celery Beat |
| Blockchain | Stellar SDK (testnet & mainnet) |
| Auth | JWT (HS256) + bcrypt |
| Config | Pydantic Settings |
| Logging | structlog (JSON in prod) |

---

## Project Structure

```
src/
├── api/            FastAPI app, middleware, routers
├── auth/           JWT auth, RBAC, invitation workflow
├── organizations/  Multi-tenant org management
├── beneficiaries/  Beneficiary CRUD + CSV bulk import
├── payroll/        Payroll runs, approval workflow
├── grants/         Grant programs + recipient management
├── payments/       Payment engine — batch, schedule, retry
├── compliance/     Audit logs, risk flags
├── notifications/  Email + webhook delivery
├── reporting/      Dashboard stats + CSV exports
├── stellar/        Wallet generation, Stellar transactions
├── workers/        Celery tasks (payments, notifications, monitoring)
├── db/             SQLAlchemy base, session, generic repository
├── core/           Config, logging, exceptions
└── tests/          pytest test suite
```

---

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.13 (for local dev without Docker)

### 1. Clone & configure

```bash
git clone https://github.com/iyamura/RemitBridge-backend.git
cd RemitBridge-backend
cp .env.example .env
# Edit .env — set SECRET_KEY and STELLAR_MASTER_SECRET at minimum
```

### 2. Run with Docker

```bash
# Start all services
docker compose up -d

# Run migrations
docker compose --profile migrate up migrate

# Seed dev data
docker compose exec api python scripts/seed.py
```

API: http://localhost:8000  
Docs: http://localhost:8000/docs

### 3. Local development (without Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env  # set DATABASE_URL and REDIS_URL to local instances

alembic upgrade head
python scripts/seed.py
uvicorn src.api.app:app --reload
```

---

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `SECRET_KEY` | JWT signing key (required) | — |
| `DATABASE_URL` | PostgreSQL async URL | — |
| `REDIS_URL` | Redis URL | `redis://localhost:6379/0` |
| `STELLAR_NETWORK` | `testnet` or `mainnet` | `testnet` |
| `STELLAR_MASTER_SECRET` | Source account secret key | — |
| `STELLAR_HORIZON_URL` | Horizon endpoint | testnet URL |
| `USDC_ASSET_ISSUER` | USDC issuer address | testnet USDC |
| `SMTP_HOST` / `SMTP_PORT` | Email delivery | `localhost:587` |
| `ALLOWED_ORIGINS` | CORS origins (comma-separated) | `http://localhost:3000` |

---

## API Overview

Base path: `/api/v1`

| Domain | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `/auth/login`, `/auth/refresh`, `/auth/invite`, `/auth/accept-invitation` |
| Organizations | `POST /organizations`, `GET /organizations/{id}`, `PATCH /organizations/{id}` |
| Beneficiaries | `CRUD /organizations/{id}/beneficiaries`, `POST /import` (CSV) |
| Payroll | `CRUD /organizations/{id}/payroll/runs`, submit/approve/cancel |
| Grants | `CRUD /organizations/{id}/grants/programs`, recipients, activate |
| Payments | `CRUD /organizations/{id}/payments`, batch queue, cancel, transaction history |
| Compliance | `GET /compliance/audit-logs`, `POST/GET /compliance/flags`, resolve |
| Reporting | `GET /reports/dashboard`, `GET /reports/payments/export` |
| Stellar | `POST /stellar/wallets/generate`, `GET /stellar/accounts/{key}/balance` |
| Health | `GET /health`, `GET /health/db` |

Full OpenAPI spec: `/docs` or `/openapi.json`

---

## Roles

| Role | Capabilities |
|---|---|
| `super_admin` | Full access across all organizations |
| `org_admin` | Manage org, invite members, full domain access |
| `finance_manager` | Create payments, manage beneficiaries, compliance |
| `payroll_manager` | Create and submit payroll runs |
| `auditor` | Read-only access to audit logs, reports |
| `beneficiary` | View own profile only |

---

## Running Tests

```bash
pip install -e ".[dev]"
pytest src/tests/ -v --cov=src --cov-report=term-missing
```

---

## Background Workers

```bash
# Worker
celery -A src.workers.celery_app worker --loglevel=info

# Beat scheduler (scheduled payments, retries, notification flush)
celery -A src.workers.celery_app beat --loglevel=info
```

Beat tasks:
- Every 60s — process scheduled payments
- Every 5m — retry failed payments (up to `max_retries`)
- Every 30s — flush pending notifications

---

## Stellar Integration

- Testnet and mainnet via `STELLAR_NETWORK`
- Generates Stellar keypairs (`/stellar/wallets/generate`)
- Submits USDC (or any Stellar asset) payments using org's master account
- Friendbot funding on testnet (`/stellar/accounts/{key}/fund-testnet`)
- SEP architecture is abstracted for future SEP-6/SEP-24/SEP-31 implementation

---

## License

MIT — open-source infrastructure for the Iyamura organization.
