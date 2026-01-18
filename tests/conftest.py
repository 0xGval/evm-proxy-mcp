"""Pytest configuration and shared fixtures."""

import pytest


# Well-known contract addresses for testing
WETH_ADDRESS = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
USDC_ADDRESS = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
AAVE_V3_POOL = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"


@pytest.fixture
def weth_address():
    """WETH9 contract address on Ethereum mainnet."""
    return WETH_ADDRESS


@pytest.fixture
def usdc_address():
    """USDC proxy contract address on Ethereum mainnet."""
    return USDC_ADDRESS


@pytest.fixture
def aave_pool_address():
    """Aave V3 Pool proxy contract address on Ethereum mainnet."""
    return AAVE_V3_POOL


@pytest.fixture
def sample_abi():
    """Sample ABI for testing."""
    return [
        {
            "type": "function",
            "name": "transfer",
            "inputs": [
                {"name": "to", "type": "address"},
                {"name": "amount", "type": "uint256"},
            ],
            "outputs": [{"name": "", "type": "bool"}],
            "stateMutability": "nonpayable",
        },
        {
            "type": "function",
            "name": "balanceOf",
            "inputs": [{"name": "account", "type": "address"}],
            "outputs": [{"name": "", "type": "uint256"}],
            "stateMutability": "view",
        },
        {
            "type": "function",
            "name": "pause",
            "inputs": [],
            "outputs": [],
            "stateMutability": "nonpayable",
        },
        {
            "type": "function",
            "name": "mint",
            "inputs": [
                {"name": "to", "type": "address"},
                {"name": "amount", "type": "uint256"},
            ],
            "outputs": [],
            "stateMutability": "nonpayable",
        },
        {
            "type": "event",
            "name": "Transfer",
            "inputs": [
                {"name": "from", "type": "address", "indexed": True},
                {"name": "to", "type": "address", "indexed": True},
                {"name": "value", "type": "uint256", "indexed": False},
            ],
            "anonymous": False,
        },
    ]
