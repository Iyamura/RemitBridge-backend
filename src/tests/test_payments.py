import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch, MagicMock
from decimal import Decimal


async def _auth_headers(client: AsyncClient, email: str = "pay@example.com") -> dict:
    await client.post("/api/v1/auth/register", json={
        "email": email, "password": "Pass123!", "full_name": "Pay User",
        "role": "finance_manager",
    })
    r = await client.post("/api/v1/auth/login", json={"email": email, "password": "Pass123!"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.mark.asyncio
async def test_payment_requires_auth(client: AsyncClient):
    r = await client.get("/api/v1/organizations/00000000-0000-0000-0000-000000000001/payments")
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_create_and_list_payment(client: AsyncClient, db):
    """Create org + beneficiary + payment request."""
    from src.organizations.models import Organization
    from src.beneficiaries.models import Beneficiary
    import uuid

    # seed org and beneficiary directly
    org_id = uuid.uuid4()
    ben_id = uuid.uuid4()
    org = Organization(id=org_id, name="Test Org", slug=f"test-org-{org_id.hex[:6]}", country="US", currency="USD", settings={})
    ben = Beneficiary(
        id=ben_id, organization_id=org_id, full_name="Alice", country="NG", currency="NGN",
        stellar_address="GAAZI4TCR3TY5OJHCTJC2A4QSY6CJWJH5IAJTGKIN2ER7LBNVKOCCWN",
    )
    db.add(org)
    db.add(ben)
    await db.flush()

    headers = await _auth_headers(client, "paycreate@example.com")

    r = await client.post(
        f"/api/v1/organizations/{org_id}/payments",
        json={
            "beneficiary_id": str(ben_id),
            "amount": "100.00",
            "asset_code": "USDC",
            "destination_address": "GAAZI4TCR3TY5OJHCTJC2A4QSY6CJWJH5IAJTGKIN2ER7LBNVKOCCWN",
            "payment_type": "manual",
        },
        headers=headers,
    )
    assert r.status_code == 201
    payment_id = r.json()["id"]
    assert r.json()["status"] == "pending"

    r2 = await client.get(f"/api/v1/organizations/{org_id}/payments", headers=headers)
    assert r2.status_code == 200
    assert any(p["id"] == payment_id for p in r2.json())


@pytest.mark.asyncio
async def test_cancel_payment(client: AsyncClient, db):
    from src.organizations.models import Organization
    from src.beneficiaries.models import Beneficiary
    import uuid

    org_id = uuid.uuid4()
    ben_id = uuid.uuid4()
    db.add(Organization(id=org_id, name="Org2", slug=f"org2-{org_id.hex[:6]}", country="US", currency="USD", settings={}))
    db.add(Beneficiary(id=ben_id, organization_id=org_id, full_name="Bob", country="GH", currency="GHS",
                       stellar_address="GAAZI4TCR3TY5OJHCTJC2A4QSY6CJWJH5IAJTGKIN2ER7LBNVKOCCWN"))
    await db.flush()

    headers = await _auth_headers(client, "paycancel@example.com")

    create = await client.post(
        f"/api/v1/organizations/{org_id}/payments",
        json={
            "beneficiary_id": str(ben_id), "amount": "50.00", "asset_code": "USDC",
            "destination_address": "GAAZI4TCR3TY5OJHCTJC2A4QSY6CJWJH5IAJTGKIN2ER7LBNVKOCCWN",
            "payment_type": "manual",
        },
        headers=headers,
    )
    pid = create.json()["id"]

    r = await client.post(f"/api/v1/organizations/{org_id}/payments/{pid}/cancel", headers=headers)
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"
