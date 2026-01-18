"""Tests for Etherscan client module."""

import pytest

from src.client import EtherscanClient, ContractSource, ContractCreation
from src.config import SUPPORTED_CHAINS, DEFAULT_CHAIN


class TestEtherscanClientInit:
    """Tests for EtherscanClient initialization."""

    def test_init_default_chain(self):
        """Should initialize with default chain."""
        client = EtherscanClient()
        assert client.chain == DEFAULT_CHAIN
        assert client.base_url == SUPPORTED_CHAINS[DEFAULT_CHAIN].etherscan_url

    def test_init_with_chain(self):
        """Should initialize with specified chain."""
        client = EtherscanClient(chain="polygon")
        assert client.chain == "polygon"
        assert client.base_url == SUPPORTED_CHAINS["polygon"].etherscan_url

    def test_init_with_api_key(self):
        """Should store API key."""
        client = EtherscanClient(api_key="test_key")
        assert client.api_key == "test_key"

    def test_init_invalid_chain(self):
        """Should raise error for invalid chain."""
        with pytest.raises(ValueError) as exc_info:
            EtherscanClient(chain="invalid_chain")
        assert "Unsupported chain" in str(exc_info.value)

    def test_explorer_url_set(self):
        """Explorer URL should be set from config."""
        client = EtherscanClient(chain="ethereum")
        assert client.explorer_url == "https://etherscan.io"

    def test_rpc_url_set(self):
        """RPC URL should be set from config."""
        client = EtherscanClient(chain="ethereum")
        assert "publicnode.com" in client.rpc_url


class TestGetExplorerUrl:
    """Tests for get_explorer_url method."""

    @pytest.fixture
    def client(self):
        """Create client for testing."""
        return EtherscanClient(chain="ethereum")

    def test_tx_url(self, client):
        """Should generate correct transaction URL."""
        tx_hash = "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef"
        url = client.get_explorer_url("tx", tx_hash)
        assert url == f"https://etherscan.io/tx/{tx_hash}"

    def test_address_url(self, client):
        """Should generate correct address URL."""
        address = "0x1234567890123456789012345678901234567890"
        url = client.get_explorer_url("address", address)
        assert url == f"https://etherscan.io/address/{address}"

    def test_polygon_explorer_url(self):
        """Should use correct explorer for Polygon."""
        client = EtherscanClient(chain="polygon")
        address = "0x1234567890123456789012345678901234567890"
        url = client.get_explorer_url("address", address)
        assert "polygonscan.com" in url


class TestContractSource:
    """Tests for ContractSource dataclass."""

    def test_unverified_contract(self):
        """Unverified contract should have correct fields."""
        source = ContractSource(
            verified=False,
            address="0x1234567890123456789012345678901234567890",
            message="Contract source code not verified",
        )
        assert source.verified is False
        assert source.contract_name == ""
        assert source.abi == []
        assert source.sources == {}

    def test_verified_contract(self):
        """Verified contract should store all fields."""
        source = ContractSource(
            verified=True,
            address="0x1234567890123456789012345678901234567890",
            contract_name="TestContract",
            compiler_version="v0.8.20",
            optimization_used=True,
            optimization_runs=200,
            abi=[{"type": "function", "name": "test"}],
            sources={"main.sol": {"content": "contract Test {}"}},
        )
        assert source.verified is True
        assert source.contract_name == "TestContract"
        assert source.optimization_used is True
        assert len(source.abi) == 1


class TestContractCreation:
    """Tests for ContractCreation dataclass."""

    def test_empty_creation(self):
        """Empty creation info should have empty strings."""
        creation = ContractCreation(deployer="", creation_tx="")
        assert creation.deployer == ""
        assert creation.creation_tx == ""

    def test_creation_with_data(self):
        """Creation info should store deployer and tx."""
        creation = ContractCreation(
            deployer="0x1234567890123456789012345678901234567890",
            creation_tx="0xabcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890ab",
        )
        assert creation.deployer.startswith("0x")
        assert creation.creation_tx.startswith("0x")


class TestGetRpcUrl:
    """Tests for get_rpc_url method."""

    def test_returns_rpc_url(self):
        """Should return the RPC URL for the chain."""
        client = EtherscanClient(chain="ethereum")
        rpc = client.get_rpc_url()
        assert rpc == SUPPORTED_CHAINS["ethereum"].rpc_url
        assert rpc.startswith("https://")
