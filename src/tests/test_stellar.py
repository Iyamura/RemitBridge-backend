import pytest
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

from src.stellar.service import StellarService, WalletInfo, SubmittedTx
from src.core.exceptions import StellarError


def test_generate_wallet():
    svc = StellarService()
    wallet = svc.generate_wallet()
    assert len(wallet.public_key) == 56
    assert wallet.public_key.startswith("G")
    assert len(wallet.secret_key) == 56
    assert wallet.secret_key.startswith("S")


def test_generate_wallet_unique():
    svc = StellarService()
    w1 = svc.generate_wallet()
    w2 = svc.generate_wallet()
    assert w1.public_key != w2.public_key


def test_get_asset_xlm():
    from stellar_sdk import Asset
    svc = StellarService()
    asset = svc.get_asset("XLM")
    assert asset.is_native()


def test_get_asset_usdc():
    svc = StellarService()
    asset = svc.get_asset("USDC")
    assert asset.code == "USDC"
    assert asset.issuer is not None


@pytest.mark.asyncio
async def test_get_account_not_found():
    svc = StellarService()
    wallet = svc.generate_wallet()

    with patch.object(svc.server.accounts(), "account_id", return_value=MagicMock()) as mock_call:
        from stellar_sdk import exceptions
        mock_builder = MagicMock()
        mock_builder.call.side_effect = exceptions.NotFoundError(
            status_code=404, headers={}, body="", envelope_xdr=None
        )
        svc.server.accounts = MagicMock(return_value=mock_builder)

        with pytest.raises(StellarError, match="not found"):
            await svc.get_account(wallet.public_key)


@pytest.mark.asyncio
async def test_submit_payment_success():
    svc = StellarService()
    source = svc.generate_wallet()
    dest = svc.generate_wallet()

    mock_response = {
        "hash": "abc123" * 10,
        "ledger": 12345,
        "fee_charged": "100",
    }

    with patch.object(svc.server, "load_account") as mock_load, \
         patch.object(svc.server, "submit_transaction", return_value=mock_response):
        from stellar_sdk import Account
        mock_load.return_value = Account(source.public_key, 1)

        result = await svc.submit_payment(
            source_secret=source.secret_key,
            destination=dest.public_key,
            amount=Decimal("10.00"),
            asset_code="XLM",
        )
        assert result.hash == mock_response["hash"]
        assert result.ledger == 12345


@pytest.mark.asyncio
async def test_fund_testnet_only():
    svc = StellarService()
    wallet = svc.generate_wallet()

    with patch.object(svc, "_StellarService__class__", create=True):
        pass

    # Override network to mainnet
    svc.network = "Public Global Stellar Network ; September 2015"
    from stellar_sdk import Network
    svc.network = Network.PUBLIC_NETWORK_PASSPHRASE

    # Temporarily patch settings
    with patch("src.stellar.service.settings") as mock_settings:
        mock_settings.stellar_network = "mainnet"
        with pytest.raises(StellarError, match="testnet"):
            await svc.fund_testnet_account(wallet.public_key)
