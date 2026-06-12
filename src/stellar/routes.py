from decimal import Decimal

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from src.auth.dependencies import get_current_user, require_finance
from src.auth.models import User
from src.core.exceptions import RemitBridgeError, to_http_exception
from src.stellar.service import stellar_service

router = APIRouter(prefix="/stellar", tags=["stellar"])


class WalletResponse(BaseModel):
    public_key: str
    secret_key: str


class BalanceResponse(BaseModel):
    public_key: str
    asset_code: str
    balance: Decimal


@router.post("/wallets/generate", response_model=WalletResponse)
async def generate_wallet(_: User = Depends(require_finance)):
    """Generate a new Stellar keypair. Store the secret key securely."""
    wallet = stellar_service.generate_wallet()
    return WalletResponse(public_key=wallet.public_key, secret_key=wallet.secret_key)


@router.get("/accounts/{public_key}/balance", response_model=BalanceResponse)
async def get_balance(
    public_key: str,
    asset_code: str = "USDC",
    _: User = Depends(get_current_user),
):
    try:
        balance = await stellar_service.get_balance(public_key, asset_code)
        return BalanceResponse(public_key=public_key, asset_code=asset_code, balance=balance)
    except RemitBridgeError as e:
        raise to_http_exception(e)


@router.post("/accounts/{public_key}/fund-testnet", status_code=status.HTTP_200_OK)
async def fund_testnet(public_key: str, _: User = Depends(require_finance)):
    """Fund account via Stellar Friendbot (testnet only)."""
    try:
        await stellar_service.fund_testnet_account(public_key)
        return {"message": f"Account {public_key} funded on testnet"}
    except RemitBridgeError as e:
        raise to_http_exception(e)
