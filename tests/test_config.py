"""Tests for configuration module."""

import pytest

from src.config import (
    SUPPORTED_CHAINS,
    DEFAULT_CHAIN,
    EIP1967_IMPLEMENTATION_SLOT,
    EIP1967_ADMIN_SLOT,
    EIP1967_BEACON_SLOT,
    ADMIN_KEYWORDS,
    ADMIN_SELECTORS,
    ChainConfig,
)


class TestChainConfig:
    """Tests for chain configuration."""

    def test_default_chain_exists(self):
        """Default chain should exist in supported chains."""
        assert DEFAULT_CHAIN in SUPPORTED_CHAINS

    def test_default_chain_is_ethereum(self):
        """Default chain should be ethereum."""
        assert DEFAULT_CHAIN == "ethereum"

    def test_all_chains_have_required_fields(self):
        """All chain configs should have required fields."""
        for name, config in SUPPORTED_CHAINS.items():
            assert isinstance(config, ChainConfig), f"{name} is not a ChainConfig"
            assert config.name, f"{name} missing name"
            assert config.chain_id > 0, f"{name} has invalid chain_id"
            assert config.etherscan_url.startswith("https://"), f"{name} has invalid etherscan_url"
            assert config.rpc_url.startswith("https://"), f"{name} has invalid rpc_url"
            assert config.explorer_url.startswith("https://"), f"{name} has invalid explorer_url"

    def test_ethereum_config(self):
        """Ethereum config should have correct values."""
        eth = SUPPORTED_CHAINS["ethereum"]
        assert eth.chain_id == 1
        assert "etherscan.io" in eth.explorer_url

    def test_no_deprecated_testnets(self):
        """Deprecated testnets should not be included."""
        assert "goerli" not in SUPPORTED_CHAINS
        assert "ropsten" not in SUPPORTED_CHAINS
        assert "rinkeby" not in SUPPORTED_CHAINS
        assert "kovan" not in SUPPORTED_CHAINS


class TestStorageSlots:
    """Tests for EIP storage slots."""

    def test_eip1967_slots_are_valid_hex(self):
        """EIP-1967 slots should be valid 32-byte hex strings."""
        slots = [
            EIP1967_IMPLEMENTATION_SLOT,
            EIP1967_ADMIN_SLOT,
            EIP1967_BEACON_SLOT,
        ]
        for slot in slots:
            assert slot.startswith("0x"), f"Slot {slot} should start with 0x"
            assert len(slot) == 66, f"Slot {slot} should be 66 chars (0x + 64 hex)"
            # Verify it's valid hex
            int(slot, 16)

    def test_eip1967_implementation_slot_value(self):
        """EIP-1967 implementation slot should match spec."""
        # keccak256("eip1967.proxy.implementation") - 1
        expected = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
        assert EIP1967_IMPLEMENTATION_SLOT == expected


class TestAdminKeywords:
    """Tests for admin function detection keywords."""

    def test_admin_keywords_not_empty(self):
        """Admin keywords list should not be empty."""
        assert len(ADMIN_KEYWORDS) > 0

    def test_critical_keywords_present(self):
        """Critical admin keywords should be present."""
        critical = ["pause", "mint", "burn", "upgrade", "owner", "admin"]
        for keyword in critical:
            assert keyword in ADMIN_KEYWORDS, f"Missing critical keyword: {keyword}"

    def test_admin_selectors_not_empty(self):
        """Admin selectors dict should not be empty."""
        assert len(ADMIN_SELECTORS) > 0

    def test_selectors_are_valid_format(self):
        """Admin selectors should be valid 4-byte selectors."""
        for selector, name in ADMIN_SELECTORS.items():
            assert selector.startswith("0x"), f"Selector {selector} should start with 0x"
            assert len(selector) == 10, f"Selector {selector} should be 10 chars (0x + 8 hex)"
            assert name.endswith(")"), f"Function name {name} should end with )"
