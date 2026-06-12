"""
Seed script for local development.
Run: python scripts/seed.py
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.db.base import AsyncSessionLocal
from src.auth.models import User, UserRole
from src.auth.security import hash_password
from src.organizations.models import Organization
from src.beneficiaries.models import Beneficiary
import uuid


async def seed():
    async with AsyncSessionLocal() as db:
        # Organization
        org_id = uuid.uuid4()
        org = Organization(
            id=org_id,
            name="Iyamura Foundation",
            slug="iyamura",
            country="US",
            currency="USD",
            description="Global humanitarian aid disbursement",
            settings={"stellar_network": "testnet"},
        )
        db.add(org)

        # Super admin
        admin = User(
            email="admin@iyamura.org",
            hashed_password=hash_password("Admin123!"),
            full_name="Super Admin",
            role=UserRole.SUPER_ADMIN,
            is_verified=True,
        )
        db.add(admin)

        # Org admin
        org_admin = User(
            email="orgadmin@iyamura.org",
            hashed_password=hash_password("Admin123!"),
            full_name="Org Admin",
            role=UserRole.ORG_ADMIN,
            organization_id=org_id,
            is_verified=True,
        )
        db.add(org_admin)

        # Finance manager
        finance = User(
            email="finance@iyamura.org",
            hashed_password=hash_password("Admin123!"),
            full_name="Finance Manager",
            role=UserRole.FINANCE_MANAGER,
            organization_id=org_id,
            is_verified=True,
        )
        db.add(finance)

        # Beneficiaries
        for i, (name, country, currency, stellar) in enumerate([
            ("Alice Mwangi", "KE", "KES", "GAAZI4TCR3TY5OJHCTJC2A4QSY6CJWJH5IAJTGKIN2ER7LBNVKOCCWN"),
            ("Carlos Osei", "GH", "GHS", None),
            ("Fatima Al-Hassan", "NG", "NGN", None),
        ]):
            db.add(Beneficiary(
                organization_id=org_id,
                full_name=name,
                email=f"beneficiary{i+1}@example.com",
                country=country,
                currency=currency,
                stellar_address=stellar,
            ))

        await db.commit()
        print("✓ Seed complete:")
        print("  admin@iyamura.org / Admin123!  (super_admin)")
        print("  orgadmin@iyamura.org / Admin123!  (org_admin)")
        print("  finance@iyamura.org / Admin123!  (finance_manager)")
        print(f"  Organization: Iyamura Foundation ({org_id})")


if __name__ == "__main__":
    asyncio.run(seed())
