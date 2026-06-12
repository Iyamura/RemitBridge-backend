from dataclasses import dataclass
from decimal import Decimal

from stellar_sdk import (
    Asset,
    Keypair,
    Network,
    Server,
    TransactionBuilder,
    exceptions as stellar_exceptions,
)
from stellar_sdk.sep.stellar_web_authentication import build_challenge_transaction

from src.core.config import get_settings
from src.core.exceptions import StellarError
from src.core.logging import logger

settings = get_settings()


@dataclass
class WalletInfo:
    public_key: str
    secret_key: str


@dataclass
class SubmittedTx:
    hash: str
    ledger: int
    fee: Decimal


class StellarService:
    def __init__(self) -> None:
        self.network = (
            Network.TESTNET_NETWORK_PASSPHRASE
            if settings.stellar_network == "testnet"
            else Network.PUBLIC_NETWORK_PASSPHRASE
        )
        self.server = Server(horizon_url=settings.stellar_horizon_url)

    def generate_wallet(self) -> WalletInfo:
        keypair = Keypair.random()
        return WalletInfo(public_key=keypair.public_key, secret_key=keypair.secret)

    def get_asset(self, code: str, issuer: str | None = None) -> Asset:
        if code == "XLM":
            return Asset.native()
        if issuer is None:
            issuer = settings.usdc_asset_issuer
        return Asset(code, issuer)

    async def get_account(self, public_key: str) -> dict:
        try:
            account = self.server.accounts().account_id(public_key).call()
            return account
        except stellar_exceptions.NotFoundError:
            raise StellarError(f"Account {public_key} not found on {settings.stellar_network}")
        except Exception as e:
            raise StellarError(f"Failed to fetch account: {e}") from e

    async def get_balance(self, public_key: str, asset_code: str = "USDC") -> Decimal:
        try:
            account = self.server.accounts().account_id(public_key).call()
            for balance in account["balances"]:
                if balance.get("asset_code") == asset_code:
                    return Decimal(balance["balance"])
                if asset_code == "XLM" and balance["asset_type"] == "native":
                    return Decimal(balance["balance"])
            return Decimal("0")
        except Exception as e:
            raise StellarError(f"Failed to get balance: {e}") from e

    async def submit_payment(
        self,
        source_secret: str,
        destination: str,
        amount: Decimal,
        asset_code: str = "USDC",
        asset_issuer: str | None = None,
        memo: str | None = None,
    ) -> SubmittedTx:
        try:
            source_keypair = Keypair.from_secret(source_secret)
            source_account = self.server.load_account(source_keypair.public_key)
            asset = self.get_asset(asset_code, asset_issuer)

            builder = TransactionBuilder(
                source_account=source_account,
                network_passphrase=self.network,
                base_fee=100,
            )
            builder.append_payment_op(
                destination=destination,
                asset=asset,
                amount=str(amount),
            )
            if memo:
                builder.add_text_memo(memo[:28])

            tx = builder.set_timeout(30).build()
            tx.sign(source_keypair)
            response = self.server.submit_transaction(tx)

            return SubmittedTx(
                hash=response["hash"],
                ledger=response["ledger"],
                fee=Decimal(response.get("fee_charged", "100")) / Decimal("10000000"),
            )
        except stellar_exceptions.BadRequestError as e:
            extras = getattr(e, "extras", {}) or {}
            result_codes = extras.get("result_codes", {})
            raise StellarError(f"Transaction failed: {result_codes}") from e
        except StellarError:
            raise
        except Exception as e:
            raise StellarError(f"Stellar submission error: {e}") from e

    async def check_transaction(self, tx_hash: str) -> dict:
        try:
            return self.server.transactions().transaction(tx_hash).call()
        except Exception as e:
            raise StellarError(f"Failed to fetch transaction {tx_hash}: {e}") from e

    async def fund_testnet_account(self, public_key: str) -> None:
        """Fund a new account on testnet via Friendbot."""
        if settings.stellar_network != "testnet":
            raise StellarError("Friendbot only available on testnet")
        import httpx
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"https://friendbot.stellar.org?addr={public_key}")
            if resp.status_code != 200:
                raise StellarError(f"Friendbot failed: {resp.text}")


stellar_service = StellarService()
